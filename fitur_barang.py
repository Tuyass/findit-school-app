import uuid
from mysql.connector import Error
from db import get_connection, input_pilihan


def tampilkan_daftar_barang():
    print("\n=== DAFTAR BARANG HILANG & TEMUAN (FR-04) ===")
    sql = """
        SELECT
            i.item_id,
            i.kode_tiket,
            i.tipe_laporan,
            i.nama_barang,
            i.kategori,
            i.lokasi,
            i.status,
            u.nama_lengkap AS nama_pelapor
        FROM items i
        JOIN users u ON i.pelapor_id = u.user_id
        ORDER BY i.item_id DESC
    """
    try:
        with get_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(sql)
                rows = cur.fetchall()
    except Error as e:
        print(f"Gagal memuat daftar barang: {e}")
        return

    if not rows:
        print("Belum ada data barang.")
        return

    print(
        f"{'ID':<4} | {'Tiket':<9} | {'Tipe':<6} | {'Nama Barang':<26} | "
        f"{'Kategori':<16} | {'Lokasi':<20} | {'Status':<8} | {'Pelapor'}"
    )
    print("-" * 125)
    for r in rows:
        print(
            f"{r['item_id']:<4} | {r['kode_tiket']:<9} | {r['tipe_laporan']:<6} | "
            f"{r['nama_barang'][:26]:<26} | {r['kategori'][:16]:<16} | "
            f"{r['lokasi'][:20]:<20} | {r['status']:<8} | {r['nama_pelapor']}"
        )


def _input_terbatas(prompt, max_len, allow_empty=False):
    """Membaca input teks dengan batas panjang karakter sesuai kolom database."""
    while True:
        val = input(prompt).strip()
        if not val and not allow_empty:
            print("Input tidak boleh kosong.")
            continue
        if len(val) > max_len:
            print(f"Input maksimal {max_len} karakter.")
            continue
        return val


def _cari_user(cur, kolom, nilai):
    """Mencari satu data user berdasarkan kolom identitas (nim_nip atau email)."""
    if kolom not in ("nim_nip", "email"):
        raise ValueError(f"Kolom pencarian tidak valid: {kolom}")
    cur.execute(
        f"SELECT user_id, nim_nip, nama_lengkap FROM users WHERE {kolom} = %s",
        (nilai,),
    )
    return cur.fetchone()


def _siapkan_data_pelapor(cur, peran_default):
    """Mengambil user yang sudah ada atau menyiapkan data user baru (termasuk Guest)."""
    identitas = _input_terbatas(
        "NIM/NIP/No. Identitas (kosongkan jika Guest): ", 30, allow_empty=True
    )

    if identitas:
        user = _cari_user(cur, "nim_nip", identitas)
        if user:
            print(f"User ditemukan: {user['nama_lengkap']} ({user['nim_nip']}).")
            return user, None

        print(
            f"User dengan identitas '{identitas}' belum terdaftar. "
            "Silakan lengkapi data diri untuk membuat akun baru:"
        )
        nama_lengkap = _input_terbatas("Nama Lengkap: ", 100)
        while True:
            email = _input_terbatas("Email: ", 100)
            if _cari_user(cur, "email", email):
                print("Email sudah digunakan user lain. Masukkan email yang berbeda.")
                continue
            break
        no_hp = _input_terbatas("No. HP: ", 20)
        return None, (identitas, nama_lengkap, email, no_hp, peran_default)

    print("Melapor sebagai Guest. Silakan masukkan data diri:")
    email = _input_terbatas("Email: ", 100)
    user = _cari_user(cur, "email", email)
    if user:
        print(
            f"Data user ditemukan berdasarkan email: {user['nama_lengkap']} ({user['nim_nip']})."
        )
        return user, None

    nama_lengkap = _input_terbatas("Nama Lengkap: ", 100)
    no_hp = _input_terbatas("No. HP: ", 20)
    while True:
        guest_id = f"GUEST-{uuid.uuid4().hex[:8].upper()}"
        if not _cari_user(cur, "nim_nip", guest_id):
            break

    return None, (guest_id, nama_lengkap, email, no_hp, peran_default)


def tambah_laporan_barang():
    print("\n=== TAMBAH LAPORAN BARANG (FR-03) ===")
    kode_tiket = _input_terbatas("Kode Tiket (contoh TKT-005): ", 20).upper()
    tipe_laporan = input_pilihan("Tipe Laporan (1. Hilang / 2. Temuan): ", ["1", "2"])
    tipe_text = "Hilang" if tipe_laporan == "1" else "Temuan"
    peran_default = "Pelapor" if tipe_laporan == "1" else "Penemu"

    sql_insert_user = """
        INSERT INTO users (nim_nip, nama_lengkap, email, no_hp, peran)
        VALUES (%s, %s, %s, %s, %s)
    """
    sql_insert_item = """
        INSERT INTO items (
            kode_tiket, pelapor_id, tipe_laporan, nama_barang,
            kategori, lokasi, pertanyaan_rahasia, status
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, 'Aktif')
    """

    try:
        with get_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                user, new_user_data = _siapkan_data_pelapor(cur, peran_default)

                nama_barang = _input_terbatas("Nama Barang: ", 120)
                kategori = _input_terbatas("Kategori: ", 60)
                lokasi = _input_terbatas("Lokasi: ", 120)
                pertanyaan_rahasia = _input_terbatas(
                    "Pertanyaan Rahasia Verifikasi: ", 255
                )

                if user:
                    pelapor_id = user["user_id"]
                    nama_pelapor = user["nama_lengkap"]
                    identitas_pelapor = user["nim_nip"]
                else:
                    cur.execute(sql_insert_user, new_user_data)
                    pelapor_id = cur.lastrowid
                    identitas_pelapor = new_user_data[0]
                    nama_pelapor = new_user_data[1]

                params = (
                    kode_tiket,
                    pelapor_id,
                    tipe_text,
                    nama_barang,
                    kategori,
                    lokasi,
                    pertanyaan_rahasia,
                )
                cur.execute(sql_insert_item, params)
            conn.commit()

        if new_user_data:
            print(
                f"User baru berhasil dibuat dan laporan barang disimpan atas nama {nama_pelapor} "
                f"(ID: {identitas_pelapor}) dengan status 'Aktif'."
            )
        else:
            print(
                f"Laporan barang berhasil disimpan atas nama {nama_pelapor} "
                f"(ID: {identitas_pelapor}) dengan status 'Aktif'."
            )
    except Error as e:
        print(f"Gagal menyimpan laporan: {e}")