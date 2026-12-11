from mysql.connector import Error
from db import get_connection, input_int, input_pilihan
from fitur_barang import tampilkan_daftar_barang


def hapus_data_barang():
    print("\n=== HAPUS DATA BARANG (FR-06) ===")
    tampilkan_daftar_barang()
    item_id = input_int("\nMasukkan item_id barang yang ingin dihapus: ")
    konfirmasi = input_pilihan(
        f"Yakin menghapus barang ID {item_id}? (y/n): ", ["y", "Y", "n", "N"]
    ).lower()

    if konfirmasi != "y":
        print("Penghapusan dibatalkan.")
        return

    try:
        with get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM items WHERE item_id = %s", (item_id,))
                affected = cur.rowcount
            conn.commit()
        if affected > 0:
            print("Data barang berhasil dihapus.")
        else:
            print("Barang dengan item_id tersebut tidak ditemukan.")
    except Error as e:
        print(f"Gagal menghapus data barang: {e}")


def statistik_per_kategori():
    print("\n=== LAPORAN STATISTIK PER KATEGORI (FR-10) ===")
    sql = """
        SELECT
            kategori,
            COUNT(*) AS total_barang,
            SUM(CASE WHEN tipe_laporan = 'Hilang' THEN 1 ELSE 0 END) AS jumlah_hilang,
            SUM(CASE WHEN tipe_laporan = 'Temuan' THEN 1 ELSE 0 END) AS jumlah_temuan,
            SUM(CASE WHEN status = 'Selesai' THEN 1 ELSE 0 END) AS jumlah_selesai
        FROM items
        GROUP BY kategori
        ORDER BY total_barang DESC, kategori ASC
    """
    try:
        with get_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(sql)
                rows = cur.fetchall()
    except Error as e:
        print(f"Gagal mengambil statistik: {e}")
        return

    if not rows:
        print("Belum ada data untuk direkap.")
        return

    print(
        f"{'Kategori':<20} | {'Total':<6} | {'Hilang':<7} | {'Temuan':<7} | {'Selesai':<8}"
    )
    print("-" * 60)
    for r in rows:
        print(
            f"{r['kategori'][:20]:<20} | {r['total_barang']:<6} | "
            f"{int(r['jumlah_hilang'] or 0):<7} | {int(r['jumlah_temuan'] or 0):<7} | "
            f"{int(r['jumlah_selesai'] or 0):<8}"
        )
    
