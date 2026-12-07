import os
from datetime import date
import pymysql
from flask import Flask, render_template, request, redirect, url_for, flash

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-change-in-prod")

DB_USER = os.environ.get("DB_USER", "")
DB_PASS = os.environ.get("DB_PASS", "")
DB_NAME = os.environ.get("DB_NAME", "attendance_db")
DB_HOST = os.environ.get("DB_HOST", "127.0.0.1")
DB_PORT = int(os.environ.get("DB_PORT", "3306"))
INSTANCE_CONNECTION_NAME = os.environ.get("INSTANCE_CONNECTION_NAME", "")


def get_connection():
    """Membuat koneksi ke Cloud SQL (MySQL) tanpa hardcode password di kode.
    Di Cloud Run menggunakan Unix socket (/cloudsql/<INSTANCE_CONNECTION_NAME>),
    sedangkan secara lokal menggunakan TCP (DB_HOST:DB_PORT).
    """
    if not DB_USER or not DB_PASS:
        raise RuntimeError("Environment variable DB_USER dan DB_PASS wajib diatur.")

    common = {
        "user": DB_USER,
        "password": DB_PASS,
        "database": DB_NAME,
        "cursorclass": pymysql.cursors.DictCursor,
        "autocommit": True,
    }
    if INSTANCE_CONNECTION_NAME:
        return pymysql.connect(
            unix_socket=f"/cloudsql/{INSTANCE_CONNECTION_NAME}",
            **common,
        )
    return pymysql.connect(host=DB_HOST, port=DB_PORT, **common)


def ensure_table():
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS attendance (
                    id INT AUTO_INCREMENT PRIMARY KEY,
                    mata_kuliah VARCHAR(120) NOT NULL,
                    pertemuan INT NOT NULL,
                    tanggal DATE NOT NULL,
                    nim VARCHAR(30) NOT NULL,
                    nama_mahasiswa VARCHAR(120) NOT NULL,
                    status ENUM('Hadir', 'Izin', 'Sakit', 'Alfa') NOT NULL DEFAULT 'Hadir',
                    catatan VARCHAR(255) DEFAULT '',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
    finally:
        conn.close()


@app.route("/health")
def health():
    return {
        "status": "ok",
        "cloud_sql_configured": bool(INSTANCE_CONNECTION_NAME or DB_HOST),
    }, 200


@app.route("/")
def index():
    records = []
    summary = {"Hadir": 0, "Izin": 0, "Sakit": 0, "Alfa": 0}
    error_msg = None

    try:
        ensure_table()
        conn = get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT id, mata_kuliah, pertemuan, tanggal, nim, nama_mahasiswa, status, catatan "
                    "FROM attendance ORDER BY id DESC LIMIT 50"
                )
                records = cur.fetchall()

                cur.execute("SELECT status, COUNT(*) AS total FROM attendance GROUP BY status")
                for row in cur.fetchall():
                    if row["status"] in summary:
                        summary[row["status"]] = row["total"]
        finally:
            conn.close()
    except Exception as e:
        error_msg = f"Gagal terhubung ke Cloud SQL: {e}"

    return render_template(
        "index.html",
        records=records,
        summary=summary,
        today=date.today().isoformat(),
        error_msg=error_msg,
    )


@app.route("/attendance", methods=["POST"])
def add_attendance():
    mata_kuliah = request.form.get("mata_kuliah", "").strip()
    pertemuan = request.form.get("pertemuan", "1").strip()
    tanggal = request.form.get("tanggal", date.today().isoformat()).strip()
    nim = request.form.get("nim", "").strip()
    nama_mahasiswa = request.form.get("nama_mahasiswa", "").strip()
    status = request.form.get("status", "Hadir").strip()
    catatan = request.form.get("catatan", "").strip()

    if not mata_kuliah or not nim or not nama_mahasiswa:
        flash("Mata kuliah, NIM, dan Nama Mahasiswa wajib diisi.", "error")
        return redirect(url_for("index"))

    if status not in ("Hadir", "Izin", "Sakit", "Alfa"):
        status = "Hadir"

    try:
        ensure_table()
        conn = get_connection()
        try:
            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO attendance (mata_kuliah, pertemuan, tanggal, nim, nama_mahasiswa, status, catatan)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """,
                    (mata_kuliah, int(pertemuan), tanggal, nim, nama_mahasiswa, status, catatan),
                )
            flash(f"Kehadiran {nama_mahasiswa} ({status}) berhasil dicatat ke Cloud SQL.", "success")
        finally:
            conn.close()
    except Exception as e:
        flash(f"Gagal menyimpan kehadiran: {e}", "error")

    return redirect(url_for("index"))


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=False)
