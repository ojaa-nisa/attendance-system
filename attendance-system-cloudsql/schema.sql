CREATE DATABASE IF NOT EXISTS attendance_db;
USE attendance_db;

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
);
