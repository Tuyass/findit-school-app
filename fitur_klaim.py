from mysql.connector import Error
from db import (
    ensure_jawaban_rahasia_column,
    generate_next_code,
    get_connection,
    input_int,
    input_non_empty,
    input_pilihan,
    insert_into_table,
    require_petugas,
    resolve_user,
)
from fitur_barang import tampilkan_daftar_barang


def ajukan_klaim_barang():
    print("\n=== AJUKAN KLAIM BARANG (FR-05 & FR-07) ===")
    rows = tampilkan_daftar_barang(hanya_tipe="Temuan", hanya_bisa_diklaim=True)
    if not rows:
        return

    item_id = input_int("\nMasukkan item_id barang yang ingin diklaim: ")

    try:
        with get_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(
                    """
                    SELECT item_id, pelapor_id, tipe_laporan, nama_barang, pertanyaan_rahasia, status
                    FROM items
                    WHERE item_id = %s AND deleted_at IS NULL
                    """,
                    (item_id,),
                )
                item = cur.fetchone()
    except Error as e:
        print(f"Gagal memuat data barang: {e}")
        return

    if not item:
        print("Barang dengan item_id tersebut tidak ditemukan.")
        return

    if str(item["tipe_laporan"] or "").lower() != "temuan":
        print(
            f"Laporan bertipe '{item['tipe_laporan']}' tidak dapat diklaim. "
            "Hanya barang bertipe 'Temuan' yang dapat diklaim."
        )
        return

    if str(item["status"] or "").lower() not in ("aktif", "diklaim"):
        print(f"Barang berstatus '{item['status']}' dan tidak dapat diklaim.")
        return

    pengklaim_ident = input_non_empty("NIM/NIP Pengklaim: ")
    try:
        with get_connection() as conn:
            pengklaim = resolve_user(
                conn,
                pengklaim_ident,
                allow_user_id=False,
                offer_register=True,
                default_peran="Pelapor",
            )
    except Error as e:
        print(f"Gagal memverifikasi pengklaim: {e}")
        return

    if not pengklaim:
        print("Pengajuan klaim dibatalkan karena user pengklaim belum terdaftar.")
        return

    if not pengklaim.get("baru_didaftar"):
        konfirmasi_user = input_pilihan(
            f"Pengklaim: {pengklaim['nama_lengkap']} (NIM/NIP: {pengklaim['nim_nip']}). Lanjutkan? (y/n): ",
            ["y", "Y", "n", "N"],
        ).lower()
        if konfirmasi_user != "y":
            print("Pengajuan klaim dibatalkan.")
            return

    if pengklaim["user_id"] == item["pelapor_id"]:
        print("Anda tidak dapat mengklaim barang yang Anda laporkan sendiri.")
        return

    try:
        with get_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(
                    """
                    SELECT claim_id, status_klaim
                    FROM claims
                    WHERE item_id = %s
                      AND pengklaim_id = %s
                      AND status_klaim IN ('Menunggu', 'Disetujui')
                    LIMIT 1
                    """,
                    (item_id, pengklaim["user_id"]),
                )
                klaim_ada = cur.fetchone()
    except Error as e:
        print(f"Gagal memeriksa klaim pengklaim: {e}")
        return

    if klaim_ada:
        print(
            f"Anda sudah memiliki klaim untuk barang ini dengan status '{klaim_ada['status_klaim']}'."
        )
        return

    print(f"\nBarang terpilih : {item['nama_barang']}")
    print(f"Pertanyaan      : {item['pertanyaan_rahasia'] or '-'}")
    jawaban = input_non_empty("Jawaban Verifikasi Anda: ")

    try:
        with get_connection() as conn:
            max_percobaan = 3
            claim_id = None
            kode_klaim = None
            for percobaan in range(max_percobaan):
                try:
                    with conn.cursor(dictionary=True) as cur:
                        cur.execute(
                            """
                            SELECT item_id, tipe_laporan, status
                            FROM items
                            WHERE item_id = %s AND deleted_at IS NULL
                            FOR UPDATE
                            """,
                            (item_id,),
                        )
                        item_terkunci = cur.fetchone()
                        if not item_terkunci:
                            conn.rollback()
                            print("Barang dengan item_id tersebut sudah dihapus atau tidak ditemukan.")
                            return
                        if str(item_terkunci["tipe_laporan"] or "").lower() != "temuan":
                            conn.rollback()
                            print("Hanya barang bertipe 'Temuan' yang dapat diklaim.")
                            return
                        if str(item_terkunci["status"] or "").lower() not in ("aktif", "diklaim"):
                            conn.rollback()
                            print(
                                f"Barang berstatus '{item_terkunci['status']}' dan tidak dapat diklaim."
                            )
                            return

                        cur.execute(
                            """
                            SELECT claim_id, status_klaim
                            FROM claims
                            WHERE item_id = %s
                              AND pengklaim_id = %s
                              AND status_klaim IN ('Menunggu', 'Disetujui')
                            LIMIT 1
                            FOR UPDATE
                            """,
                            (item_id, pengklaim["user_id"]),
                        )
                        klaim_ada = cur.fetchone()
                        if klaim_ada:
                            conn.rollback()
                            print(
                                f"Anda sudah memiliki klaim untuk barang ini dengan status '{klaim_ada['status_klaim']}'."
                            )
                            return

                    kode_klaim = generate_next_code(conn, "claims", "kode_klaim", "KLM-")
                    claim_id = insert_into_table(
                        conn,
                        "claims",
                        {
                            "kode_klaim": kode_klaim,
                            "item_id": item_id,
                            "pengklaim_id": pengklaim["user_id"],
                            "jawaban_verifikasi": jawaban,
                            "status_klaim": "Menunggu",
                        },
                    )
                    with conn.cursor() as cur:
                        cur.execute(
                            """
                            UPDATE items
                            SET status = 'Diklaim'
                            WHERE item_id = %s
                              AND deleted_at IS NULL
                              AND status IN ('Aktif', 'Diklaim')
                            """,
                            (item_id,),
                        )
                    conn.commit()
                    break
                except Error as e:
                    conn.rollback()
                    if e.errno == 1062 and percobaan < max_percobaan - 1:
                        continue
                    raise

        print(
            f"Klaim berhasil diajukan (Claim ID: {claim_id}, Kode: {kode_klaim}) "
            f"atas nama {pengklaim['nama_lengkap']}. Status barang diperbarui menjadi 'Diklaim'."
        )
    except Error as e:
        print(f"Gagal mengajukan klaim: {e}")


def tampilkan_daftar_klaim(tampilkan_jawaban=False, sudah_verifikasi=False):
    print("\n=== DAFTAR KLAIM MASUK (FR-08) ===")
    kolom_jawaban = (
        ", c.jawaban_verifikasi, COALESCE(NULLIF(i.jawaban_rahasia, ''), '-') AS jawaban_asli"
        if tampilkan_jawaban
        else ""
    )
    sql = f"""
        SELECT
            c.claim_id,
            c.kode_klaim,
            c.item_id,
            COALESCE(i.nama_barang, '-') AS nama_barang,
            COALESCE(i.pertanyaan_rahasia, '-') AS pertanyaan_rahasia,
            COALESCE(u.nama_lengkap, '-') AS nama_pengklaim,
            c.status_klaim{kolom_jawaban}
        FROM claims c
        JOIN items i ON c.item_id = i.item_id
        LEFT JOIN users u ON c.pengklaim_id = u.user_id
        WHERE i.deleted_at IS NULL
        ORDER BY c.claim_id DESC
    """
    try:
        with get_connection() as conn:
            if not sudah_verifikasi and not require_petugas(conn):
                return []
            if tampilkan_jawaban:
                ensure_jawaban_rahasia_column(conn)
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
            f"[{r['claim_id']}] {r['kode_klaim'] or '-'} | Barang: {r['nama_barang']} (Item ID: {r['item_id']}) "
            f"| Pengklaim: {r['nama_pengklaim']} | Status: {r['status_klaim'] or '-'}"
        )
        print(f"     Pertanyaan        : {r['pertanyaan_rahasia']}")
        if tampilkan_jawaban:
            print(
                f"     Jawaban Pengklaim : {r.get('jawaban_verifikasi') or '-'} "
                f"| Jawaban Asli: {r.get('jawaban_asli') or '-'}"
            )
    return rows


def verifikasi_klaim_petugas():
    print("\n=== VERIFIKASI KLAIM PETUGAS (FR-05 & FR-09) ===")
    try:
        with get_connection() as conn:
            if not require_petugas(conn):
                return
    except Error as e:
        print(f"Gagal memverifikasi akses petugas: {e}")
        return

    rows = tampilkan_daftar_klaim(tampilkan_jawaban=True, sudah_verifikasi=True)
    if not rows:
        return

    if not any(str(r["status_klaim"] or "").lower() == "menunggu" for r in rows):
        print("\nTidak ada klaim berstatus 'Menunggu' yang perlu diverifikasi.")
        return

    claim_id = input_int("\nMasukkan claim_id yang akan diproses: ")

    try:
        with get_connection() as conn:
            ensure_jawaban_rahasia_column(conn)
            with conn.cursor(dictionary=True) as cur:
                cur.execute(
                    """
                    SELECT
                        c.claim_id,
                        c.item_id,
                        c.status_klaim,
                        c.jawaban_verifikasi,
                        COALESCE(i.nama_barang, '-') AS nama_barang,
                        COALESCE(i.pertanyaan_rahasia, '-') AS pertanyaan_rahasia,
                        COALESCE(NULLIF(i.jawaban_rahasia, ''), '-') AS jawaban_asli
                    FROM claims c
                    JOIN items i ON c.item_id = i.item_id
                    WHERE c.claim_id = %s AND i.deleted_at IS NULL
                    """,
                    (claim_id,),
                )
                klaim = cur.fetchone()
    except Error as e:
        print(f"Gagal memuat detail klaim: {e}")
        return

    if not klaim:
        print("Data klaim dengan claim_id tersebut tidak ditemukan.")
        return

    if str(klaim["status_klaim"] or "").lower() != "menunggu":
        print(
            f"Klaim ID {claim_id} sudah diproses dengan status '{klaim['status_klaim']}'."
        )
        return

    print(f"\nBarang            : {klaim['nama_barang']}")
    print(f"Pertanyaan        : {klaim['pertanyaan_rahasia']}")
    print(
        f"Jawaban Pengklaim : {klaim['jawaban_verifikasi'] or '-'} "
        f"| Jawaban Asli: {klaim['jawaban_asli']}"
    )

    keputusan = input_pilihan(
        "Keputusan (1. Disetujui / 2. Ditolak): ", ["1", "2"]
    )
    status_klaim = "Disetujui" if keputusan == "1" else "Ditolak"

    try:
        with get_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                try:
                    if klaim["item_id"] is not None:
                        cur.execute(
                            "SELECT item_id, status FROM items WHERE item_id = %s AND deleted_at IS NULL FOR UPDATE",
                            (klaim["item_id"],),
                        )
                        item_terkunci = cur.fetchone()
                    else:
                        item_terkunci = None

                    cur.execute(
                        "SELECT claim_id, item_id, status_klaim FROM claims WHERE claim_id = %s FOR UPDATE",
                        (claim_id,),
                    )
                    klaim_terkunci = cur.fetchone()
                    if not klaim_terkunci:
                        conn.rollback()
                        print("Data klaim dengan claim_id tersebut tidak ditemukan.")
                        return

                    if str(klaim_terkunci["status_klaim"] or "").lower() != "menunggu":
                        conn.rollback()
                        print(
                            f"Klaim ID {claim_id} sudah diproses dengan status '{klaim_terkunci['status_klaim']}'."
                        )
                        return

                    if not item_terkunci:
                        cur.execute(
                            "SELECT item_id, status FROM items WHERE item_id = %s AND deleted_at IS NULL FOR UPDATE",
                            (klaim_terkunci["item_id"],),
                        )
                        item_terkunci = cur.fetchone()
                        if not item_terkunci:
                            conn.rollback()
                            print("Barang terkait klaim sudah dihapus atau tidak ditemukan.")
                            return

                    cur.execute(
                        "UPDATE claims SET status_klaim = %s WHERE claim_id = %s",
                        (status_klaim, claim_id),
                    )
                    if status_klaim == "Disetujui":
                        cur.execute(
                            """
                            UPDATE claims
                            SET status_klaim = 'Ditolak'
                            WHERE item_id = %s AND claim_id != %s AND status_klaim = 'Menunggu'
                            """,
                            (klaim_terkunci["item_id"], claim_id),
                        )
                        status_barang = "Selesai"
                    else:
                        cur.execute(
                            """
                            SELECT
                                SUM(CASE WHEN status_klaim = 'Disetujui' THEN 1 ELSE 0 END) AS disetujui,
                                SUM(CASE WHEN status_klaim = 'Menunggu' THEN 1 ELSE 0 END) AS menunggu
                            FROM claims
                            WHERE item_id = %s
                            """,
                            (klaim_terkunci["item_id"],),
                        )
                        rekap = cur.fetchone() or {}
                        if int(rekap.get("disetujui") or 0) > 0:
                            status_barang = "Selesai"
                        elif int(rekap.get("menunggu") or 0) > 0:
                            status_barang = "Diklaim"
                        else:
                            status_barang = "Aktif"

                    cur.execute(
                        "UPDATE items SET status = %s WHERE item_id = %s",
                        (status_barang, klaim_terkunci["item_id"]),
                    )
                    conn.commit()
                except Error:
                    conn.rollback()
                    raise

        print(
            f"Klaim diperbarui menjadi '{status_klaim}' dan status barang menjadi '{status_barang}'."
        )
    except Error as e:
        print(f"Gagal memproses verifikasi klaim: {e}")