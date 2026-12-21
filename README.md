# FindIt School App — Sistem Penemuan Barang Hilang (Lost & Found)

Aplikasi berbasis **CLI (Command Line Interface)** menggunakan **Python** dan **MySQL** untuk mengelola laporan barang hilang dan temuan, pengajuan klaim dengan verifikasi pertanyaan rahasia, verifikasi oleh petugas, pengelolaan data pengguna, serta rekapitulasi statistik per kategori di lingkungan kampus/sekolah.

---

## (a) Deskripsi Aplikasi dan Studi Kasus

### Latar Belakang / Studi Kasus
Di lingkungan kampus atau sekolah, barang pribadi milik mahasiswa, dosen, maupun staf sering kali tertinggal atau ditemukan di berbagai lokasi seperti ruang kelas, laboratorium, kantin, lobi, dan area parkir. Pencatatan manual rentan hilang, sulit dicari kembali, dan menyulitkan proses pembuktian kepemilikan barang saat ada klaim.

### Solusi Aplikasi
**FindIt School App** menyediakan sistem terpusat berbasis basis data MySQL (`lost_and_found_db`) yang memungkinkan:
- Pencatatan laporan **barang hilang** maupun **barang temuan** lengkap dengan kode tiket otomatis (`TKT-001`, `TKT-002`, dst.), **pertanyaan rahasia**, dan **jawaban rahasia** untuk verifikasi petugas.
- Pendaftaran pengguna baru langsung saat melapor/mengklaim maupun melalui menu manajemen user (dengan pilihan peran publik `Pelapor` dan `Penemu`).
- Pengajuan klaim kepemilikan khusus barang bertipe `Temuan` dengan identifikasi `NIM/NIP` + konfirmasi, pencegahan klaim milik sendiri dan klaim ganda, serta pembuatan kode klaim otomatis (`KLM-001`, `KLM-002`, dst.).
- Verifikasi klaim **khusus `Petugas`** yang menampilkan jawaban pengklaim berdampingan dengan jawaban asli, menggunakan transaksi aman (`SELECT ... FOR UPDATE`), serta memperbarui status klaim dan status barang.
- Penghapusan data barang **khusus `Petugas`** menggunakan metode *soft delete* (`deleted_at`) sehingga riwayat klaim tetap terjaga, serta laporan statistik per kategori.

### Struktur File Proyek
| File | Keterangan |
| :--- | :--- |
| `main.py` | Titik masuk aplikasi, menampilkan menu utama (0–9), memanggil fungsi setiap modul, dan menangani pembatalan (`Ctrl+C` / `EOF`). |
| `db.py` | Koneksi MySQL (`DB_CONFIG` dari variabel lingkungan `DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`), helper input/validasi, generator kode otomatis (`TKT-` & `KLM-`), `insert_into_table`, verifikasi `require_petugas`, registrasi `resolve_user`, serta menu manajemen user (Menu 8 & 9). |
| `fitur_barang.py` | Modul daftar barang aktif (FR-04) dan tambah laporan barang hilang/temuan (FR-03) beserta penentuan tipe otomatis dari peran dan pemilihan kategori. |
| `fitur_klaim.py` | Modul pengajuan klaim barang `Temuan` (FR-05 & FR-07), daftar klaim masuk (FR-08), dan verifikasi klaim khusus petugas (FR-05 & FR-09). |
| `fitur_admin_rekap.py` | Modul *soft delete* data barang khusus petugas (FR-06) dan laporan statistik per kategori (FR-10). |
| `requirements.txt` | Daftar dependensi Python (`mysql-connector-python`). |
| `.env.example` | Contoh konfigurasi variabel lingkungan koneksi database MySQL. |
| `.gitignore` | Mengecualikan `__pycache__/`, `*.pyc`, dan `.env` dari pelacakan Git. |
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
        varchar jawaban_rahasia
        enum status
        datetime tanggal_lapor
        datetime deleted_at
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
| `jawaban_rahasia` | `VARCHAR(255) NULL` | Jawaban asli untuk verifikasi petugas |
| `status` | `ENUM('Aktif','Diklaim','Selesai') NOT NULL DEFAULT 'Aktif'` | Status penanganan barang |
| `tanggal_lapor` | `DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP` | Waktu laporan dibuat |
| `deleted_at` | `DATETIME NULL` | Waktu penghapusan (*soft delete*); `NULL` jika masih aktif |

#### 3. Tabel `claims`
Menyimpan data pengajuan klaim atas suatu barang.

| Kolom | Tipe Data | Keterangan |
| :--- | :--- | :--- |
| `claim_id` | `INT(11) AUTO_INCREMENT` | **Primary Key** |
| `kode_klaim` | `VARCHAR(20) NOT NULL` | **Unique Key**, kode unik klaim (otomatis `KLM-XXX`) |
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
Menampilkan seluruh laporan barang hilang dan temuan yang masih aktif (`deleted_at IS NULL`) beserta ID, kode tiket, tipe, nama barang, kategori, lokasi, status, dan nama pelapor (`LEFT JOIN` ke tabel `users`).

![Daftar Barang Hilang dan Temuan](screenshots/01a-daftar-barang.png)

*Perubahan status barang menjadi `Diklaim` setelah ada klaim yang diajukan:*

![Daftar Barang Setelah Diklaim](screenshots/01b-daftar-barang-diklaim.png)

### 2. Tambah Laporan Barang (FR-03)
Mencatat laporan barang `Hilang` atau `Temuan` dengan kode tiket otomatis (`TKT-XXX`). Jika `NIM/NIP` pelapor belum terdaftar, aplikasi menawarkan pendaftaran user baru secara langsung (hanya peran `Pelapor` dan `Penemu`; opsi `Petugas` tidak tersedia pada pendaftaran publik). Untuk peran `Penemu`, tipe otomatis menjadi `Temuan`; untuk peran `Pelapor`, tipe otomatis menjadi `Hilang`; untuk peran lain (`Petugas`), sistem menanyakan pilihan `1. Hilang / 2. Temuan`. Urutan input barang seragam (`nama_barang`, pilihan `kategori` bernomor, `lokasi`, `pertanyaan_rahasia`, dan `jawaban_rahasia`).

*Registrasi user baru otomatis, pembuatan kode tiket otomatis, dan pemilihan kategori:*

![Tambah Laporan Barang - User Baru dan Kategori](screenshots/02a-tambah-laporan-user-baru.png)

*Pengisian detail barang dan konfirmasi laporan berhasil disimpan:*

![Tambah Laporan Barang - Berhasil Disimpan](screenshots/02b-tambah-laporan-selesai.png)

### 3. Ajukan Klaim Barang (FR-05 & FR-07)
Menampilkan daftar barang bertipe **`Temuan`** yang masih aktif dan dapat diklaim (`deleted_at IS NULL` dan berstatus `Aktif` atau `Diklaim`), memvalidasi `item_id` (menolak barang bertipe `Hilang` maupun barang yang sudah `Selesai`/terhapus), mencari pengklaim berdasarkan **`NIM/NIP`** (dengan konfirmasi `y/n` untuk user lama, serta peran otomatis `Pelapor` bila mendaftar saat klaim), menolak klaim atas laporan milik sendiri (`pelapor_id == pengklaim_id`), dan mencegah klaim ganda yang masih berstatus `Menunggu` atau `Disetujui`. Kode klaim dibuat otomatis (`KLM-XXX`) dengan transaksi aman (`SELECT ... FOR UPDATE`) dan retry otomatis jika terjadi duplikasi, lalu status barang berubah menjadi `Diklaim`.

*Tampilan daftar barang saat memulai pengajuan klaim:*

![Ajukan Klaim Barang - Daftar Barang](screenshots/03a-ajukan-klaim-daftar-barang.png)

*Proses pengisian jawaban pertanyaan rahasia dan penyimpanan klaim:*

![Ajukan Klaim Barang - Input dan Konfirmasi](screenshots/03b-ajukan-klaim-input.png)

### 4. Lihat Daftar Klaim (FR-08)
**Khusus peran `Petugas`** (diverifikasi melalui NIM/NIP pada `require_petugas`). Menampilkan seluruh klaim yang masuk untuk barang aktif (`deleted_at IS NULL`) beserta barang terkait, nama pengklaim, status klaim, dan pertanyaan rahasia (tanpa menampilkan jawaban pengklaim maupun `jawaban_rahasia` asli).

*Verifikasi akses petugas dan daftar klaim masuk tanpa menampilkan jawaban:*

![Verifikasi Petugas dan Daftar Klaim Masuk](screenshots/04-daftar-klaim-petugas.png)

### 5. Verifikasi Klaim Petugas (FR-05 & FR-09)
**Khusus peran `Petugas`** (diverifikasi melalui NIM/NIP pada `require_petugas`). Petugas meninjau klaim berstatus `Menunggu` sambil membandingkan **Jawaban Pengklaim** dengan **`jawaban_rahasia` asli** (keduanya hanya ditampilkan setelah akses `Petugas` terverifikasi), lalu memilih keputusan **`1. Disetujui`** atau **`2. Ditolak`**. Sebelum pembaruan, sistem mengunci baris `items` dan `claims` (`SELECT ... FOR UPDATE`) serta mengecek ulang status `'Menunggu'`. Jika disetujui, status barang menjadi `Selesai` dan klaim lain untuk barang yang sama otomatis ditolak.

*Verifikasi akses petugas, perbandingan jawaban pengklaim vs jawaban asli, dan proses keputusan klaim:*

![Verifikasi Klaim Petugas dan Keputusan Klaim](screenshots/05-verifikasi-klaim-petugas.png)

### 6. Hapus Data Barang (FR-06)
**Khusus peran `Petugas`** (diverifikasi melalui NIM/NIP pada `require_petugas`). Melakukan *soft delete* pada data barang aktif berdasarkan `item_id` dengan mengisi `deleted_at = NOW()` setelah konfirmasi (`y/n`), sementara data pada tabel `claims` tetap dipertahankan.

*Verifikasi akses petugas dan penghapusan data barang (soft delete):*

![Verifikasi Petugas dan Hapus Data Barang](screenshots/06-hapus-data-barang-petugas.png)

### 7. Laporan Statistik per Kategori (FR-10)
Menampilkan rekapitulasi jumlah barang aktif (`deleted_at IS NULL`) per kategori menggunakan agregasi SQL (`COUNT`, `SUM`, `CASE WHEN`, `GROUP BY`), mencakup total barang, jumlah `Hilang`, jumlah `Temuan`, dan jumlah `Selesai`.

![Laporan Statistik per Kategori](screenshots/07-statistik-per-kategori.png)

### 8. Lihat Daftar User
**Khusus peran `Petugas`** (diverifikasi melalui NIM/NIP pada `require_petugas`). Menampilkan seluruh pengguna terdaftar (`user_id`, `nim_nip`, `nama_lengkap`) diurutkan berdasarkan `user_id`.

*Verifikasi akses petugas dan daftar user terdaftar:*

![Verifikasi Petugas dan Daftar User Terdaftar](screenshots/08-daftar-user-petugas.png)

### 9. Tambah User Baru
Menambahkan pengguna baru secara manual melalui pendaftaran publik dengan pemeriksaan duplikasi `NIM/NIP` dan pengisian kolom wajib (`email`, `no_hp`, `peran` terbatas pada `Pelapor` dan `Penemu`).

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
Pasang pustaka dari `requirements.txt` (`mysql-connector-python`):
```bash
pip install -r requirements.txt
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
  jawaban_rahasia VARCHAR(255) NULL DEFAULT NULL,
  status ENUM('Aktif','Diklaim','Selesai') NOT NULL DEFAULT 'Aktif',
  tanggal_lapor DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
  deleted_at DATETIME NULL DEFAULT NULL,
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

Jika database sudah dibuat sebelumnya, jalankan perintah `ALTER TABLE` berikut untuk menambahkan kolom `jawaban_rahasia` dan `deleted_at`:

```sql
ALTER TABLE items
  ADD COLUMN jawaban_rahasia VARCHAR(255) NULL DEFAULT NULL AFTER pertanyaan_rahasia,
  ADD COLUMN deleted_at DATETIME NULL DEFAULT NULL AFTER tanggal_lapor;
```

3. Karena pendaftaran akun melalui aplikasi menonaktifkan opsi peran `Petugas`, tambahkan minimal satu akun `Petugas` langsung di MySQL agar Menu 4 (Daftar Klaim), Menu 5 (Verifikasi Klaim), Menu 6 (Hapus Data Barang), dan Menu 8 (Daftar User) dapat digunakan:

```sql
INSERT INTO users (nim_nip, nama_lengkap, email, no_hp, peran)
VALUES ('PTG-001', 'Petugas Piket', 'petugas@sekolah.sch.id', '081234567890', 'Petugas');
```

### Langkah 4 — Sesuaikan Konfigurasi Koneksi Database
Konfigurasi koneksi pada `db.py` membaca variabel lingkungan (`DB_HOST`, `DB_PORT`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`) dengan nilai default lokal:

```python
DB_CONFIG = {
    "host": os.environ.get("DB_HOST", "localhost"),
    "port": int(os.environ.get("DB_PORT") or 3306),
    "user": os.environ.get("DB_USER", "root"),
    "password": os.environ.get("DB_PASSWORD", ""),
    "database": os.environ.get("DB_NAME", "lost_and_found_db"),
}
```

Jika pengaturan MySQL Anda berbeda dari nilai default, salin `.env.example` menjadi `.env` lalu muat variabel lingkungan tersebut sebelum menjalankan aplikasi (`.env` sudah masuk ke `.gitignore` agar kredensial tidak ikut ter-commit).

### Langkah 5 — Jalankan Aplikasi
```bash
python main.py
```

Setelah dijalankan, pilih menu `1`–`9` untuk menggunakan fitur yang tersedia atau `0` untuk keluar dari aplikasi.
