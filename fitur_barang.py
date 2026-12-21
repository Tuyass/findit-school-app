from mysql.connector import Error
from db import (
    ensure_jawaban_rahasia_column,
    generate_next_code,
    get_connection,
    get_enum_options,
    get_user_role,
    input_non_empty,
    input_pilihan,
    insert_into_table,
    resolve_user,
)

DEFAULT_KATEGORI = [
    "Elektronik",
    "Dokumen / Kartu",
    "Aksesoris",
    "Perlengkapan",
    "Lainnya",
]


def pilih_kategori(conn):
    """Pilih kategori barang dari menu bernomor (mengikuti ENUM tabel jika ada)."""
    enum_opts = get_enum_options(conn, "items", "kategori")
    opsi = enum_opts if enum_opts else DEFAULT_KATEGORI

    print("Pilih Kategori Barang:")
    for idx, nama in enumerate(opsi, start=1):
        print(f"  {idx}. {nama}")

    valid = [str(i) for i in range(1, len(opsi) + 1)]
    pilihan = input_pilihan(f"Pilih kategori (1-{len(opsi)}): ", valid)
    terpilih = opsi[int(pilihan) - 1]

    if not enum_opts and terpilih == "Lainnya":
        custom = input("Masukkan nama kategori (Enter untuk 'Lainnya'): ").strip()
        return custom if custom else "Lainnya"
    return terpilih


def tampilkan_daftar_barang(hanya_tipe=None, hanya_bisa_diklaim=False):
    judul = (
        f"DAFTAR BARANG {str(hanya_tipe).upper()}"
        if hanya_tipe
        else "DAFTAR BARANG HILANG & TEMUAN"
    )
    print(f"\n=== {judul} (FR-04) ===")
    conditions = ["i.deleted_at IS NULL"]
    params = []
    if hanya_tipe:
        conditions.append("i.tipe_laporan = %s")
        params.append(hanya_tipe)
    if hanya_bisa_diklaim:
        conditions.append("i.status IN ('Aktif', 'Diklaim')")
    where_clause = "WHERE " + " AND ".join(conditions)
    sql = f"""
        SELECT
            i.item_id,
            i.kode_tiket,
            i.tipe_laporan,
            i.nama_barang,
            i.kategori,
            i.lokasi,
            i.status,
            COALESCE(u.nama_lengkap, '-') AS nama_pelapor
        FROM items i
        LEFT JOIN users u ON i.pelapor_id = u.user_id
        {where_clause}
        ORDER BY i.item_id DESC
    """
    try:
        with get_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(sql, tuple(params))
                rows = cur.fetchall()
    except Error as e:
        print(f"Gagal memuat daftar barang: {e}")
        return []

    if not rows:
        if hanya_bisa_diklaim and hanya_tipe:
            pesan_kosong = f"Belum ada barang bertipe {hanya_tipe} yang dapat diklaim."
        elif hanya_bisa_diklaim:
            pesan_kosong = "Belum ada barang yang dapat diklaim."
        elif hanya_tipe:
            pesan_kosong = f"Belum ada data barang bertipe {hanya_tipe}."
        else:
            pesan_kosong = "Belum ada data barang."
        print(pesan_kosong)
        return []

    print(
        f"{'ID':<4} | {'Tiket':<9} | {'Tipe':<6} | {'Nama Barang':<26} | "
        f"{'Kategori':<16} | {'Lokasi':<20} | {'Status':<8} | {'Pelapor'}"
    )
    print("-" * 125)
    for r in rows:
        kode_tiket = str(r["kode_tiket"] or "-")[:9]
        tipe_laporan = str(r["tipe_laporan"] or "-")[:6]
        nama_barang = str(r["nama_barang"] or "-")[:26]
        kategori = str(r["kategori"] or "-")[:16]
        lokasi = str(r["lokasi"] or "-")[:20]
        status = str(r["status"] or "-")[:8]
        nama_pelapor = str(r["nama_pelapor"] or "-")
        print(
            f"{str(r['item_id']):<4} | {kode_tiket:<9} | {tipe_laporan:<6} | "
            f"{nama_barang:<26} | {kategori:<16} | "
            f"{lokasi:<20} | {status:<8} | {nama_pelapor}"
        )
    return rows


def tambah_laporan_barang():
    print("\n=== TAMBAH LAPORAN BARANG (FR-03) ===")
    try:
        with get_connection() as conn:
            ensure_jawaban_rahasia_column(conn)
            nim = input_non_empty("NIM/NIP Pelapor/Penemu: ")
            user = resolve_user(conn, nim, allow_user_id=False, offer_register=True)
            if not user:
                print("Laporan dibatalkan karena user belum terdaftar.")
                return

            user_role = get_user_role(conn, user["user_id"])
            role_lower = str(user_role or "").strip().lower()

            if "penemu" in role_lower or "temu" in role_lower:
                tipe_text = "Temuan"
                print(f"Tipe Laporan (Otomatis dari role '{user_role}'): Temuan")
            elif "pelapor" in role_lower or "hilang" in role_lower:
                tipe_text = "Hilang"
                print(f"Tipe Laporan (Otomatis dari role '{user_role}'): Hilang")
            else:
                tipe_laporan = input_pilihan(
                    "Tipe Laporan (1. Hilang / 2. Temuan): ", ["1", "2"]
                )
                tipe_text = "Hilang" if tipe_laporan == "1" else "Temuan"

            nama_barang = input_non_empty("Nama Barang: ")
            kategori = pilih_kategori(conn)

            lokasi = input_non_empty("Lokasi: ")
            pertanyaan_rahasia = input_non_empty("Pertanyaan Rahasia Verifikasi: ")
            jawaban_rahasia = input_non_empty("Jawaban Rahasia Verifikasi: ")

            max_percobaan = 3
            item_id = None
            kode_tiket = None
            for percobaan in range(max_percobaan):
                kode_tiket = generate_next_code(conn, "items", "kode_tiket", "TKT-")
                try:
                    item_id = insert_into_table(
                        conn,
                        "items",
                        {
                            "kode_tiket": kode_tiket,
                            "pelapor_id": user["user_id"],
                            "tipe_laporan": tipe_text,
                            "nama_barang": nama_barang,
                            "kategori": kategori,
                            "lokasi": lokasi,
                            "pertanyaan_rahasia": pertanyaan_rahasia,
                            "jawaban_rahasia": jawaban_rahasia,
                            "status": "Aktif",
                        },
                    )
                    conn.commit()
                    break
                except Error as e:
                    conn.rollback()
                    if e.errno == 1062 and percobaan < max_percobaan - 1:
                        continue
                    raise

        print(
            f"Laporan barang berhasil disimpan (ID: {item_id}, Tiket: {kode_tiket}) "
            f"atas nama {user['nama_lengkap']} (NIM/NIP: {user['nim_nip']}) dengan status 'Aktif'."
        )
    except Error as e:
        print(f"Gagal menyimpan laporan: {e}")