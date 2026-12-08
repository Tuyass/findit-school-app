from mysql.connector import Error
from db import get_connection, input_int, input_non_empty, input_pilihan
from fitur_barang import tampilkan_daftar_barang


def ajukan_klaim_barang():
    print("\n=== AJUKAN KLAIM BARANG (FR-05 & FR-07) ===")
    tampilkan_daftar_barang()

    item_id = input_int("\nMasukkan item_id barang yang ingin diklaim: ")
    pengklaim_id = input_int("Masukkan user_id pengklaim: ")
    kode_klaim = input_non_empty("Kode Klaim (contoh KLM-003): ").upper()

    try:
        with get_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(
                    "SELECT item_id, nama_barang, pertanyaan_rahasia, status FROM items WHERE item_id = %s",
                    (item_id,),
                )
                item = cur.fetchone()

                if not item:
                    print("Barang dengan item_id tersebut tidak ditemukan.")
                    return

                if item["status"] not in ("Aktif", "Diklaim"):
                    print(f"Barang berstatus '{item['status']}' dan tidak dapat diklaim.")
                    return

                print(f"\nBarang terpilih : {item['nama_barang']}")
                print(f"Pertanyaan      : {item['pertanyaan_rahasia']}")
                jawaban = input_non_empty("Jawaban Verifikasi Anda: ")

                cur.execute(
                    """
                    INSERT INTO claims (kode_klaim, item_id, pengklaim_id, jawaban_verifikasi, status_klaim)
                    VALUES (%s, %s, %s, %s, 'Menunggu')
                    """,
                    (kode_klaim, item_id, pengklaim_id, jawaban),
                )
                cur.execute(
                    "UPDATE items SET status = 'Diklaim' WHERE item_id = %s",
                    (item_id,),
                )
            conn.commit()
        print("Klaim berhasil diajukan. Status barang diperbarui menjadi 'Diklaim'.")
    except Error as e:
        print(f"Gagal mengajukan klaim: {e}")


def tampilkan_daftar_klaim():
    print("\n=== DAFTAR KLAIM MASUK (FR-08) ===")
    sql = """
        SELECT
            c.claim_id,
            c.kode_klaim,
            c.item_id,
            i.nama_barang,
            i.pertanyaan_rahasia,
            u.nama_lengkap AS nama_pengklaim,
            c.jawaban_verifikasi,
            c.status_klaim
        FROM claims c
        JOIN items i ON c.item_id = i.item_id
        JOIN users u ON c.pengklaim_id = u.user_id
        ORDER BY c.claim_id DESC
    """
    try:
        with get_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(sql)
                rows = cur.fetchall()
    except Error as e:
        print(f"Gagal memuat daftar klaim: {e}")
        return []

    if not rows:
        print("Belum ada data klaim.")
        return []

    for r in rows:
        print(
            f"[{r['claim_id']}] {r['kode_klaim']} | Barang: {r['nama_barang']} (Item ID: {r['item_id']}) "
            f"| Pengklaim: {r['nama_pengklaim']} | Status: {r['status_klaim']}"
        )
        print(f"     Pertanyaan : {r['pertanyaan_rahasia']}")
        print(f"     Jawaban    : {r['jawaban_verifikasi']}")
    return rows


def verifikasi_klaim_petugas():
    print("\n=== VERIFIKASI KLAIM PETUGAS (FR-05 & FR-09) ===")
    rows = tampilkan_daftar_klaim()
    if not rows:
        return

    claim_id = input_int("\nMasukkan claim_id yang akan diproses: ")
    keputusan = input_pilihan("Keputusan (1. Disetujui / 2. Ditolak): ", ["1", "2"])
    status_klaim = "Disetujui" if keputusan == "1" else "Ditolak"
    status_barang = "Selesai" if status_klaim == "Disetujui" else "Aktif"

    try:
        with get_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(
                    "SELECT claim_id, item_id FROM claims WHERE claim_id = %s",
                    (claim_id,),
                )
                klaim = cur.fetchone()
                if not klaim:
                    print("Data klaim dengan claim_id tersebut tidak ditemukan.")
                    return

                cur.execute(
                    "UPDATE claims SET status_klaim = %s WHERE claim_id = %s",
                    (status_klaim, claim_id),
                )
                cur.execute(
                    "UPDATE items SET status = %s WHERE item_id = %s",
                    (status_barang, klaim["item_id"]),
                )
            conn.commit()
        print(
            f"Klaim diperbarui menjadi '{status_klaim}' dan status barang menjadi '{status_barang}'."
        )
    except Error as e:
        print(f"Gagal memproses verifikasi klaim: {e}")