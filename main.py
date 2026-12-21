import sys
from db import (
    clear_screen,
    input_pilihan,
    pause,
    tambah_user,
    tampilkan_daftar_user,
)
from fitur_admin_rekap import hapus_data_barang, statistik_per_kategori
from fitur_barang import tampilkan_daftar_barang, tambah_laporan_barang
from fitur_klaim import (
    ajukan_klaim_barang,
    tampilkan_daftar_klaim,
    verifikasi_klaim_petugas,
)


def tampilkan_menu():
    print("\n==============================================")
    print("   SISTEM PENEMUAN BARANG HILANG (LOST & FOUND)")
    print("==============================================")
    print("1. Lihat Daftar Barang")
    print("2. Tambah Laporan Barang")
    print("3. Ajukan Klaim Barang")
    print("4. Lihat Daftar Klaim")
    print("5. Verifikasi Klaim Petugas")
    print("6. Hapus Data Barang")
    print("7. Laporan Statistik per Kategori")
    print("8. Lihat Daftar User")
    print("9. Tambah User Baru")
    print("0. Keluar")
    print("==============================================")


def main():
    menu_actions = {
        "1": tampilkan_daftar_barang,
        "2": tambah_laporan_barang,
        "3": ajukan_klaim_barang,
        "4": tampilkan_daftar_klaim,
        "5": verifikasi_klaim_petugas,
        "6": hapus_data_barang,
        "7": statistik_per_kategori,
        "8": tampilkan_daftar_user,
        "9": tambah_user,
    }

    while True:
        clear_screen()
        tampilkan_menu()
        try:
            pilihan = input_pilihan(
                "Pilih menu (0-9): ",
                ["0", "1", "2", "3", "4", "5", "6", "7", "8", "9"],
            )
        except (KeyboardInterrupt, EOFError):
            print("\nProgram selesai. Sampai jumpa.")
            sys.exit(0)

        if pilihan == "0":
            print("Program selesai. Sampai jumpa.")
            sys.exit(0)

        try:
            menu_actions[pilihan]()
        except (KeyboardInterrupt, EOFError):
            print("\nDibatalkan.")

        try:
            pause()
        except (KeyboardInterrupt, EOFError):
            print()


if __name__ == "__main__":
    main()