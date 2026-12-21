# FindIt School App — Sistem Penemuan Barang Hilang (Lost & Found)

Aplikasi berbasis **CLI (Command Line Interface)** menggunakan **Python** dan **MySQL** untuk mengelola laporan barang hilang dan temuan, pengajuan klaim dengan verifikasi pertanyaan rahasia, verifikasi oleh petugas, pengelolaan data pengguna, serta rekapitulasi statistik per kategori di lingkungan kampus/sekolah.

---

## (a) Deskripsi Aplikasi dan Studi Kasus

### Latar Belakang / Studi Kasus
Di lingkungan kampus atau sekolah, barang pribadi milik mahasiswa, dosen, maupun staf sering kali tertinggal atau ditemukan di berbagai lokasi seperti ruang kelas, laboratorium, kantin, lobi, dan area parkir. Pencatatan manual rentan hilang, sulit dicari kembali, dan menyulitkan proses pembuktian kepemilikan barang saat ada klaim.

### Solusi Aplikasi
**FindIt School App** menyediakan sistem terpusat berbasis basis data MySQL (`lost_and_found_db`) yang memungkinkan:
- Pencatatan laporan **barang hilang** maupun **barang temuan** lengkap dengan kode tiket otomatis (`TKT-001`, `TKT-002`, dst.) dan **pertanyaan rahasia verifikasi**.
- Pendaftaran pengguna baru langsung saat melapor/mengklaim maupun melalui menu manajemen user.
- Pengajuan klaim kepemilikan dengan validasi kode klaim unik dan jawaban atas pertanyaan rahasia.
- Verifikasi klaim oleh petugas yang otomatis memperbarui status klaim dan status barang (termasuk menolak klaim lain yang masih `Menunggu` jika salah satu klaim disetujui).
- Penghapusan data barang (dengan konfirmasi dan penanganan klaim terkait) serta laporan statistik per kategori.

### Struktur File Proyek
| File | Keterangan |
| :--- | :--- |
| `main.py` | Titik masuk aplikasi, menampilkan menu utama (0–9) dan memanggil fungsi setiap modul. |
| `db.py` | Koneksi MySQL (`DB_CONFIG`), helper input/validasi, generator kode tiket otomatis, `insert_into_table`, registrasi otomatis `resolve_user`, serta menu manajemen user (Menu 8 & 9). |
| `fitur_barang.py` | Modul daftar barang (FR-04) dan tambah laporan barang hilang/temuan (FR-03) beserta pemilihan kategori. |
| `fitur_klaim.py` | Modul pengajuan klaim (FR-05 & FR-07), daftar klaim masuk (FR-08), dan verifikasi klaim oleh petugas (FR-05 & FR-09). |
| `fitur_admin_rekap.py` | Modul hapus data barang (FR-06) dan laporan statistik per kategori (FR-10). |
| `screenshots/` | Kumpulan tangkapan layar hasil pengujian setiap fitur aplikasi. |

---

## (b) Struktur Basis Data (`lost_and_found_db`)

Aplikasi menggunakan basis data MySQL **`lost_and_found_db`** dengan **3 tabel utama**: `users`, `items`, dan `claims`.

### Diagram Relasi (ERD)
```mermaid
erDiagram
    users ||--o{ items : "melaporkan (pelapor_id)"
    users ||--o{ claims : "mengklaim (pengklaim_id)"
    items ||--o{ claims : "memiliki klaim (item_id)"

    users {
        int user_id PK
        varchar nim_nip UK
        varchar nama_lengkap
        varchar email UK
        varchar no_hp
        enum peran
    }

    items {
        int item_id PK
        varchar kode_tiket UK
        int pelapor_id FK
        enum tipe_laporan
        varchar nama_barang
        varchar kategori
        varchar lokasi
        varchar pertanyaan_rahasia
        enum status
        datetime tanggal_lapor
    }

    claims {
        int claim_id PK
        varchar kode_klaim UK
        int item_id FK
        int pengklaim_id FK
        varchar jawaban_verifikasi
        enum status_klaim
        datetime tanggal_klaim
    }
```

### Detail Tabel

#### 1. Tabel `users`
Menyimpan data pengguna sistem (pelapor, penemu, maupun petugas).

| Kolom | Tipe Data | Keterangan |
| :--- | :--- | :--- |
| `user_id` | `INT(11) AUTO_INCREMENT` | **Primary Key** |
| `nim_nip` | `VARCHAR(30) NOT NULL` | **Unique Key**, nomor identitas (NIM/NIP) |
| `nama_lengkap` | `VARCHAR(100) NOT NULL` | Nama lengkap pengguna |
| `email` | `VARCHAR(100) NOT NULL` | **Unique Key**, alamat email |
| `no_hp` | `VARCHAR(20) NOT NULL` | Nomor telepon/HP aktif |
| `peran` | `ENUM('Pelapor','Penemu','Petugas') NOT NULL` | Peran pengguna di dalam sistem |

#### 2. Tabel `items`
Menyimpan data laporan barang hilang maupun barang temuan.

| Kolom | Tipe Data | Keterangan |
| :--- | :--- | :--- |
| `item_id` | `INT(11) AUTO_INCREMENT` | **Primary Key** |
| `kode_tiket` | `VARCHAR(20) NOT NULL` | **Unique Key**, kode tiket laporan (otomatis `TKT-XXX`) |
| `pelapor_id` | `INT(11) NOT NULL` | **Foreign Key** -> `users.user_id` (`ON DELETE CASCADE ON UPDATE CASCADE`) |
| `tipe_laporan` | `ENUM('Hilang','Temuan') NOT NULL` | Jenis laporan |
| `nama_barang` | `VARCHAR(120) NOT NULL` | Nama barang yang dilaporkan |
| `kategori` | `VARCHAR(60) NOT NULL` | Kategori barang (Elektronik, Dokumen / Kartu, Aksesoris, Perlengkapan, Lainnya) |
| `lokasi` | `VARCHAR(120) NOT NULL` | Lokasi kehilangan/penemuan |
| `pertanyaan_rahasia` | `VARCHAR(255) NOT NULL` | Pertanyaan verifikasi kepemilikan barang |
| `status` | `ENUM('Aktif','Diklaim','Selesai') NOT NULL DEFAULT 'Aktif'` | Status penanganan barang |
| `tanggal_lapor` | `DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP` | Waktu laporan dibuat |

#### 3. Tabel `claims`
Menyimpan data pengajuan klaim atas suatu barang.

| Kolom | Tipe Data | Keterangan |
| :--- | :--- | :--- |
| `claim_id` | `INT(11) AUTO_INCREMENT` | **Primary Key** |
| `kode_klaim` | `VARCHAR(20) NOT NULL` | **Unique Key**, kode unik klaim (misal `KLM-003`) |
| `item_id` | `INT(11) NOT NULL` | **Foreign Key** -> `items.item_id` (`ON DELETE CASCADE ON UPDATE CASCADE`) |
| `pengklaim_id` | `INT(11) NOT NULL` | **Foreign Key** -> `users.user_id` (`ON DELETE CASCADE ON UPDATE CASCADE`) |
| `jawaban_verifikasi` | `VARCHAR(255) NOT NULL` | Jawaban pengklaim atas `pertanyaan_rahasia` |
| `status_klaim` | `ENUM('Menunggu','Disetujui','Ditolak') NOT NULL DEFAULT 'Menunggu'` | Status verifikasi klaim |
| `tanggal_klaim` | `DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP` | Waktu klaim diajukan |

### Ringkasan Relasi Antar Tabel
- **`users` (1) -> (N) `items`**: Satu user dapat membuat banyak laporan barang melalui `items.pelapor_id -> users.user_id`.
- **`users` (1) -> (N) `claims`**: Satu user dapat mengajukan banyak klaim melalui `claims.pengklaim_id -> users.user_id`.
- **`items` (1) -> (N) `claims`**: Satu barang dapat memiliki banyak pengajuan klaim melalui `claims.item_id -> items.item_id`.

---

## (c) Daftar Fitur Disertai Tangkapan Layar

Aplikasi memiliki **10 menu utama** (`0`–`9`) pada `main.py`.

### 1. Lihat Daftar Barang (FR-04)
Menampilkan seluruh laporan barang hilang dan temuan beserta ID, kode tiket, tipe, nama barang, kategori, lokasi, status, dan nama pelapor (`LEFT JOIN` ke tabel `users`).

![Lihat Daftar Barang](screenshots/01-daftar-barang.png)

*Perubahan status barang menjadi `Diklaim` setelah ada klaim yang diajukan:*

![Daftar Barang Setelah Diklaim](screenshots/01b-daftar-barang-diklaim.png)

### 2. Tambah Laporan Barang (FR-03)
Mencatat laporan barang `Hilang` atau `Temuan`. Jika `NIM/NIP` pelapor belum terdaftar, aplikasi menawarkan pendaftaran user baru secara langsung. Kode tiket dibuat otomatis (`TKT-XXX`), dan kategori dipilih dari menu bernomor.

*Registrasi user baru otomatis, pembuatan kode tiket otomatis, dan pemilihan kategori:*

![Tambah Laporan Barang - User Baru dan Kategori](screenshots/02a-tambah-laporan-user-baru.png)

*Pengisian detail barang dan konfirmasi laporan berhasil disimpan:*

![Tambah Laporan Barang - Berhasil Disimpan](screenshots/02b-tambah-laporan-selesai.png)

### 3. Ajukan Klaim Barang (FR-05 & FR-07)
Menampilkan daftar barang yang tersedia, memvalidasi `item_id`, status barang, identitas pengklaim (`NIM/NIP` atau `user_id`), serta mencegah duplikasi `kode_klaim`. Setelah klaim diajukan, status barang otomatis berubah menjadi `Diklaim`.

*Tampilan daftar barang saat memulai pengajuan klaim:*

![Ajukan Klaim Barang - Daftar Barang](screenshots/03a-ajukan-klaim-daftar-barang.png)

*Validasi kode klaim duplikat, pengisian jawaban pertanyaan rahasia, dan penyimpanan klaim:*

![Ajukan Klaim Barang - Input dan Konfirmasi](screenshots/03b-ajukan-klaim-input.png)

### 4. Lihat Daftar Klaim (FR-08)
Menampilkan seluruh klaim yang masuk beserta barang terkait, nama pengklaim, status klaim, pertanyaan rahasia, dan jawaban pengklaim.

![Lihat Daftar Klaim](screenshots/04-daftar-klaim.png)

### 5. Verifikasi Klaim Petugas (FR-05 & FR-09)
Petugas meninjau klaim berstatus `Menunggu`, lalu memilih keputusan **`1. Disetujui`** atau **`2. Ditolak`**. Input `claim_id` divalidasi harus berupa angka bulat. Jika disetujui, status barang menjadi `Selesai` dan klaim lain untuk barang yang sama otomatis ditolak.

*Daftar klaim yang ditampilkan saat verifikasi:*

![Verifikasi Klaim - Daftar Klaim](screenshots/05a-verifikasi-klaim-daftar.png)

*Validasi input `claim_id` dan pembaruan status klaim menjadi `Disetujui` serta barang menjadi `Selesai`:*

![Verifikasi Klaim - Proses Keputusan](screenshots/05b-verifikasi-klaim-proses.png)

### 6. Hapus Data Barang (FR-06)
Menghapus data barang berdasarkan `item_id` dengan konfirmasi (`y/n`). Jika barang memiliki klaim terkait, sistem memberi peringatan dan ikut menghapus klaim terkait dalam satu transaksi.

![Hapus Data Barang](screenshots/06-hapus-data-barang.png)

### 7. Laporan Statistik per Kategori (FR-10)
Menampilkan rekapitulasi jumlah barang per kategori menggunakan agregasi SQL (`COUNT`, `SUM`, `CASE WHEN`, `GROUP BY`), mencakup total barang, jumlah `Hilang`, jumlah `Temuan`, dan jumlah `Selesai`.

![Laporan Statistik per Kategori](screenshots/07-statistik-per-kategori.png)

### 8. Lihat Daftar User
Menampilkan seluruh pengguna terdaftar (`user_id`, `nim_nip`, `nama_lengkap`) diurutkan berdasarkan `user_id`.

![Lihat Daftar User](screenshots/08-daftar-user.png)

### 9. Tambah User Baru
Menambahkan pengguna baru secara manual dengan pemeriksaan duplikasi `NIM/NIP` dan pengisian otomatis kolom wajib (`email`, `no_hp`, `peran`).

![Tambah User Baru](screenshots/09-tambah-user.png)

### 0. Keluar
Menutup aplikasi dengan aman.

![Keluar Aplikasi](screenshots/00-keluar.png)

---

## (d) Pembagian Tugas Setiap Anggota

Pengelolaan kode dilakukan menggunakan repository GitHub kelompok ([`Tuyass/findit-school-app`](https://github.com/Tuyass/findit-school-app)) dengan branch terpisah dan penggabungan melalui **Pull Request (PR)**:

| Anggota | NIM | Branch | Pull Request | File / Modul Utama | Tugas & Fitur |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Putu Gendhis Mutiara Yogeswara** (`kambing`) | `2601010051` | `fitur/klaim` | PR #1 | `fitur_klaim.py`, `main.py` | Implementasi fitur pengajuan klaim barang (FR-05 & FR-07), daftar klaim masuk (FR-08), dan verifikasi klaim petugas (FR-05 & FR-09). |
| **I Putu Yasa Widhyadana Putra** (`Tuyass`) | `2601010042` | `feat/fitur_barang` | PR #2 | `db.py`, `fitur_barang.py`, `main.py` | Pembuatan koneksi & helper database (`db.py`), daftar barang (FR-04), tambah laporan barang (FR-03), dan integrasi menu utama. |
| **Linkca Zahrotussita** (`akmanusyia`) | `2601010049` | `feat/fitur_admin_rekap` | PR #3 & PR #4 | `fitur_admin_rekap.py`, `db.py`, `fitur_barang.py`, `fitur_klaim.py`, `main.py` | Implementasi hapus data barang (FR-06), laporan statistik per kategori (FR-10), serta perbaikan penyimpanan database, kode tiket otomatis, pilihan kategori, dan menu utama (Menu 8 & 9). |

---

## (e) Cara Instalasi serta Cara Menjalankan Aplikasi

### Prasyarat
- **Python 3.10+** (disarankan Python 3.12 atau lebih baru)
- **MySQL Server** (misalnya melalui XAMPP atau Laragon)
- Pustaka Python `mysql-connector-python`

### Langkah 1 — Clone Repository
```bash
git clone https://github.com/Tuyass/findit-school-app.git
cd findit-school-app
```

### Langkah 2 — Instalasi Dependensi
```bash
pip install mysql-connector-python
```

### Langkah 3 — Siapkan Database MySQL
1. Jalankan layanan **MySQL** melalui XAMPP Control Panel atau Laragon.
2. Buka **phpMyAdmin**, HeidiSQL, atau terminal MySQL, lalu buat database beserta tabel berikut:

```sql
CREATE DATABASE IF NOT EXISTS lost_and_found_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE lost_and_found_db;

CREATE TABLE users (
  user_id INT(11) NOT NULL AUTO_INCREMENT,
  nim_nip VARCHAR(30) NOT NULL,
  nama_lengkap VARCHAR(100) NOT NULL,
  email VARCHAR(100) NOT NULL,
  no_hp VARCHAR(20) NOT NULL,
  peran ENUM('Pelapor','Penemu','Petugas') NOT NULL,
  PRIMARY KEY (user_id),
  UNIQUE KEY nim_nip (nim_nip),
  UNIQUE KEY email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE items (
  item_id INT(11) NOT NULL AUTO_INCREMENT,
  kode_tiket VARCHAR(20) NOT NULL,
  pelapor_id INT(11) NOT NULL,
  tipe_laporan ENUM('Hilang','Temuan') NOT NULL,
  nama_barang VARCHAR(120) NOT NULL,
  kategori VARCHAR(60) NOT NULL,
  lokasi VARCHAR(120) NOT NULL,
  pertanyaan_rahasia VARCHAR(255) NOT NULL,
  status ENUM('Aktif','Diklaim','Selesai') NOT NULL DEFAULT 'Aktif',
  tanggal_lapor DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (item_id),
  UNIQUE KEY kode_tiket (kode_tiket),
  KEY fk_items_pelapor (pelapor_id),
  CONSTRAINT fk_items_pelapor FOREIGN KEY (pelapor_id)
    REFERENCES users (user_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

CREATE TABLE claims (
  claim_id INT(11) NOT NULL AUTO_INCREMENT,
  kode_klaim VARCHAR(20) NOT NULL,
  item_id INT(11) NOT NULL,
  pengklaim_id INT(11) NOT NULL,
  jawaban_verifikasi VARCHAR(255) NOT NULL,
  status_klaim ENUM('Menunggu','Disetujui','Ditolak') NOT NULL DEFAULT 'Menunggu',
  tanggal_klaim DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  PRIMARY KEY (claim_id),
  UNIQUE KEY kode_klaim (kode_klaim),
  KEY fk_claims_item (item_id),
  KEY fk_claims_pengklaim (pengklaim_id),
  CONSTRAINT fk_claims_item FOREIGN KEY (item_id)
    REFERENCES items (item_id) ON DELETE CASCADE ON UPDATE CASCADE,
  CONSTRAINT fk_claims_pengklaim FOREIGN KEY (pengklaim_id)
    REFERENCES users (user_id) ON DELETE CASCADE ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

### Langkah 4 — Sesuaikan Konfigurasi Koneksi Database
Periksa `DB_CONFIG` pada file `db.py` dan sesuaikan dengan konfigurasi MySQL lokal Anda:

```python
DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "",
    "database": "lost_and_found_db",
}
```

### Langkah 5 — Jalankan Aplikasi
```bash
python main.py
```

Setelah dijalankan, pilih menu `1`–`9` untuk menggunakan fitur yang tersedia atau `0` untuk keluar dari aplikasi.
