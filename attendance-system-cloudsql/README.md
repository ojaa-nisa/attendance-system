# Attendance System with Cloud SQL (Topik 3 - Cloud Computing)

Aplikasi web pencatatan kehadiran kuliah online menggunakan **Cloud Run** (Flask) dan **Cloud SQL (MySQL)** di **Google Cloud Platform (GCP)** region `asia-southeast2` (Jakarta).

## Fitur Utama & Kepatuhan Syarat Wajib
- **Database Terkelola + Backup Otomatis:** Menggunakan Cloud SQL for MySQL 8.0 dengan jadwal backup otomatis harian.
- **Tanpa Password di Dalam Kode:** Kredensial database diambil saat runtime dari **Secret Manager** / environment variables (`DB_USER`, `DB_PASS`, `DB_NAME`, `INSTANCE_CONNECTION_NAME`).
- **HTTPS & IAM Least Privilege:** URL publik HTTPS bawaan Cloud Run; hanya 1 anggota sebagai `Owner` project GCP.

---

## Struktur Folder
```text
.
├── .gitignore
├── README.md
├── architecture.drawio
├── schema.sql
└── web-app/
    ├── app.py
    ├── Dockerfile
    ├── requirements.txt
    └── templates/
        └── index.html
```

---

## Langkah Setup & Deploy di GCP

### 1. Set Project & Aktifkan API
```bash
export PROJECT_ID="ganti-dengan-project-id"
export REGION="asia-southeast2"
export SQL_INSTANCE="attendance-mysql"
export DB_NAME="attendance_db"
export DB_USER="appuser"

gcloud config set project $PROJECT_ID

gcloud services enable \
  run.googleapis.com \
  sqladmin.googleapis.com \
  secretmanager.googleapis.com \
  cloudbuild.googleapis.com
```

### 2. Buat Cloud SQL (MySQL) dengan Backup Otomatis
```bash
gcloud sql instances create $SQL_INSTANCE \
  --database-version=MYSQL_8_0 \
  --tier=db-f1-micro \
  --region=$REGION \
  --backup-start-time=02:00

gcloud sql databases create $DB_NAME --instance=$SQL_INSTANCE

# Buat user database (ganti PASSWORD_KUAT saat menjalankan di terminal)
gcloud sql users create $DB_USER \
  --instance=$SQL_INSTANCE \
  --password="PASSWORD_KUAT"
```

### 3. Simpan Password di Secret Manager (Bukan di Kode)
```bash
echo -n "PASSWORD_KUAT" | gcloud secrets create db-pass --data-file=-
```

### 4. Deploy Web App Flask ke Cloud Run
```bash
INSTANCE_CONN=$(gcloud sql instances describe $SQL_INSTANCE --format="value(connectionName)")

cd web-app
gcloud run deploy attendance-web-app \
  --source=. \
  --region=$REGION \
  --allow-unauthenticated \
  --add-cloudsql-instances=$INSTANCE_CONN \
  --set-env-vars="DB_USER=${DB_USER},DB_NAME=${DB_NAME},INSTANCE_CONNECTION_NAME=${INSTANCE_CONN}" \
  --set-secrets="DB_PASS=db-pass:latest"
cd ..
```

---

## Kontrol Biaya
- Pasang **Budget Alert** di menu Billing GCP.
- Buat estimasi biaya bulanan untuk Cloud Run dan Cloud SQL (`db-f1-micro`) di **Google Cloud Pricing Calculator**.
