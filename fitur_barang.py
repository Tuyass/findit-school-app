from mysql.connector import Error
from db import get_connection, input_non_empty, input_pilihan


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


def tambah_laporan_barang():
    print("\n=== TAMBAH LAPORAN BARANG (FR-03) ===")
    kode_tiket = input_non_empty("Kode Tiket (contoh TKT-005): ").upper()
    nim = input_non_empty("NIM Pelapor/Penemu: ")
    tipe_laporan = input_pilihan("Tipe Laporan (1. Hilang / 2. Temuan): ", ["1", "2"])
    tipe_text = "Hilang" if tipe_laporan == "1" else "Temuan"
    nama_barang = input_non_empty("Nama Barang: ")
    kategori = input_non_empty("Kategori: ")
    lokasi = input_non_empty("Lokasi: ")
    pertanyaan_rahasia = input_non_empty("Pertanyaan Rahasia Verifikasi: ")

    sql_user = "SELECT user_id, nama_lengkap FROM users WHERE nim_nip = %s"
    sql_insert = """
        INSERT INTO items (
            kode_tiket, pelapor_id, tipe_laporan, nama_barang,
            kategori, lokasi, pertanyaan_rahasia, status
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, 'Aktif')
    """

    try:
        with get_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(sql_user, (nim,))
                user = cur.fetchone()

                if not user:
                    print(f"User dengan NIM '{nim}' tidak ditemukan di tabel users.")
                    return

                params = (
                    kode_tiket,
                    user["user_id"],
                    tipe_text,
                    nama_barang,
                    kategori,
                    lokasi,
                    pertanyaan_rahasia,
                )
                cur.execute(sql_insert, params)
            conn.commit()
        print(
            f"Laporan barang berhasil disimpan atas nama {user['nama_lengkap']} "
            f"(NIM: {nim}) dengan status 'Aktif'."
        )
    except Error as e:
        print(f"Gagal menyimpan laporan: {e}")