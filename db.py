import os
import re
import mysql.connector
from mysql.connector import Error

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "",
    "database": "lost_and_found_db",
}


def get_connection():
    conn = mysql.connector.connect(**DB_CONFIG)
    conn.autocommit = False
    return conn


def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def pause():
    input("\nTekan Enter untuk melanjutkan...")


def input_non_empty(prompt):
    while True:
        val = input(prompt).strip()
        if val:
            return val
        print("Input tidak boleh kosong.")


def input_int(prompt):
    while True:
        raw = input(prompt).strip()
        try:
            return int(raw)
        except ValueError:
            print("Masukkan harus berupa angka bulat.")


def input_pilihan(prompt, valid_options):
    while True:
        val = input(prompt).strip()
        if val in valid_options:
            return val
        print(f"Pilihan tidak valid. Pilih salah satu dari: {', '.join(valid_options)}")


def _parse_enum_options(col_type):
    if not col_type or not str(col_type).lower().startswith("enum("):
        return []
    return re.findall(r"'([^']*)'", str(col_type))


def get_enum_options(conn, table_name, column_name):
    """Ambil daftar opsi ENUM kolom dari database, atau [] jika bukan ENUM."""
    with conn.cursor(dictionary=True) as cur:
        cur.execute(f"SHOW COLUMNS FROM `{table_name}` LIKE %s", (column_name,))
        col = cur.fetchone()
    if not col:
        return []
    return _parse_enum_options(col.get("Type"))


def insert_into_table(conn, table_name, known_values):
    """Sisipkan baris ke tabel sambil menangani kolom wajib tambahan atau kecocokan ENUM."""
    with conn.cursor(dictionary=True) as cur:
        cur.execute(f"SHOW COLUMNS FROM `{table_name}`")
        columns = cur.fetchall()

        fields = []
        values = []

        for col in columns:
            field = col["Field"]
            extra = (col.get("Extra") or "").lower()
            if "auto_increment" in extra:
                continue

            enum_opts = _parse_enum_options(col.get("Type"))
            if field in known_values:
                val = known_values[field]
                if enum_opts:
                    matched = next(
                        (opt for opt in enum_opts if opt.lower() == str(val).lower()),
                        None,
                    )
                    if matched is not None:
                        val = matched
                    else:
                        print(f"Nilai '{val}' tidak cocok dengan ENUM kolom {field}: {', '.join(enum_opts)}")
                        val = input_pilihan(f"Pilih {field}: ", enum_opts)
                fields.append(field)
                values.append(val)
            elif col.get("Null") == "NO" and col.get("Default") is None:
                if enum_opts:
                    print(f"Pilih {field}:")
                    for idx, opt in enumerate(enum_opts, start=1):
                        print(f"  {idx}. {opt}")
                    valid_nums = [str(i) for i in range(1, len(enum_opts) + 1)]
                    chosen = input_pilihan(
                        f"Pilih {field} (1-{len(enum_opts)}): ", valid_nums
                    )
                    val = enum_opts[int(chosen) - 1]
                else:
                    val = input_non_empty(f"Masukkan {field} ({col.get('Type')}): ")
                fields.append(field)
                values.append(val)

        placeholders = ", ".join(["%s"] * len(fields))
        col_list = ", ".join(f"`{f}`" for f in fields)
        cur.execute(
            f"INSERT INTO `{table_name}` ({col_list}) VALUES ({placeholders})",
            tuple(values),
        )
        return cur.lastrowid


def _register_user_with_conn(conn, nim_nip):
    nama_lengkap = input_non_empty("Nama Lengkap User Baru: ")
    new_id = insert_into_table(
        conn,
        "users",
        {
            "nim_nip": nim_nip,
            "nama_lengkap": nama_lengkap,
        },
    )
    return {
        "user_id": new_id,
        "nim_nip": nim_nip,
        "nama_lengkap": nama_lengkap,
    }


def generate_next_code(conn, table_name, column_name, prefix, width=3):
    """Buat kode berurutan otomatis berdasarkan angka terbesar yang sudah ada (misal TKT-001)."""
    pattern = re.compile(rf"^{re.escape(prefix)}(\d+)$", re.IGNORECASE)
    max_num = 0
    with conn.cursor() as cur:
        cur.execute(
            f"SELECT `{column_name}` FROM `{table_name}` WHERE `{column_name}` LIKE %s",
            (f"{prefix}%",),
        )
        for (existing_code,) in cur.fetchall():
            if not existing_code:
                continue
            match = pattern.match(str(existing_code).strip())
            if match:
                max_num = max(max_num, int(match.group(1)))
    return f"{prefix}{max_num + 1:0{width}d}"


def get_user_role(conn, user_id):
    """Ambil nilai kolom role/peran user jika kolom tersebut ada di tabel users."""
    with conn.cursor(dictionary=True) as cur:
        cur.execute("SHOW COLUMNS FROM `users`")
        col_names = {col["Field"].lower(): col["Field"] for col in cur.fetchall()}
        role_col = col_names.get("role") or col_names.get("peran")
        if not role_col:
            return None
        cur.execute(
            f"SELECT `{role_col}` FROM `users` WHERE `user_id` = %s",
            (user_id,),
        )
        row = cur.fetchone()
        return row.get(role_col) if row else None


def resolve_user(conn, identifier, allow_user_id=False, offer_register=True):
    """Cari user berdasarkan nim_nip (atau user_id jika diizinkan); tawarkan registrasi bila belum ada."""
    with conn.cursor(dictionary=True) as cur:
        cur.execute(
            "SELECT user_id, nim_nip, nama_lengkap FROM users WHERE nim_nip = %s",
            (identifier,),
        )
        user = cur.fetchone()
        if not user and allow_user_id and identifier.isdigit():
            cur.execute(
                "SELECT user_id, nim_nip, nama_lengkap FROM users WHERE user_id = %s",
                (int(identifier),),
            )
            user = cur.fetchone()

    if user:
        return user

    print(f"User dengan NIM/NIP '{identifier}' tidak ditemukan di tabel users.")
    if not offer_register:
        return None

    daftar = input_pilihan(
        f"Daftarkan user baru dengan NIM/NIP '{identifier}' sekarang? (y/n): ",
        ["y", "Y", "n", "N"],
    ).lower()
    if daftar != "y":
        return None

    new_user = _register_user_with_conn(conn, identifier)
    conn.commit()
    print(f"User baru '{new_user['nama_lengkap']}' (NIM/NIP: {identifier}) berhasil didaftarkan.")
    return new_user


def tampilkan_daftar_user():
    print("\n=== DAFTAR USER TERDAFTAR ===")
    try:
        with get_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute("SELECT user_id, nim_nip, nama_lengkap FROM users ORDER BY user_id ASC")
                rows = cur.fetchall()
    except Error as e:
        print(f"Gagal memuat daftar user: {e}")
        return []

    if not rows:
        print("Belum ada data user.")
        return []

    print(f"{'ID':<4} | {'NIM/NIP':<18} | {'Nama Lengkap'}")
    print("-" * 55)
    for r in rows:
        print(
            f"{str(r['user_id']):<4} | {str(r['nim_nip'] or '-'):<18} | "
            f"{str(r['nama_lengkap'] or '-')}"
        )
    return rows


def tambah_user():
    print("\n=== TAMBAH USER BARU ===")
    nim_nip = input_non_empty("NIM/NIP: ")
    try:
        with get_connection() as conn:
            with conn.cursor(dictionary=True) as cur:
                cur.execute(
                    "SELECT user_id, nama_lengkap FROM users WHERE nim_nip = %s",
                    (nim_nip,),
                )
                existing = cur.fetchone()
                if existing:
                    print(
                        f"NIM/NIP '{nim_nip}' sudah terdaftar atas nama {existing['nama_lengkap']} "
                        f"(ID: {existing['user_id']})."
                    )
                    return

            new_user = _register_user_with_conn(conn, nim_nip)
            conn.commit()
        print(
            f"User '{new_user['nama_lengkap']}' (ID: {new_user['user_id']}, NIM/NIP: {nim_nip}) "
            "berhasil ditambahkan."
        )
    except Error as e:
        print(f"Gagal menambahkan user: {e}")