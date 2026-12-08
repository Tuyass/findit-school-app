tesimport sys
from db import clear_screen, input_pilihan, pause
from fitur_barang import tampilkan_daftar_barang, tambah_laporan_barang
from fitur_klaim import ajukan_klaim_barang, verifikasi_klaim_petugas


def tampilkan_menu():
    print("\n==============================================")
    print("   SISTEM PENEMUAN BARANG HILANG (LOST & FOUND)")
    print("==============================================")
    print("1. Lihat Daftar Barang")
    print("2. Tambah Laporan Barang")
    print("3. Ajukan Klaim Barang")
    print("4. Verifikasi Klaim Petugas")
    print("0. Keluar")
    print("==============================================")


def main():
    while True:
        clear_screen()
        tampilkan_menu()
        pilihan = input_pilihan(
            "Pilih menu (0-4): ", ["0", "1", "2", "3", "4"]
        )

        if pilihan == "0":
            print("Program selesai. Sampai jumpa.")
            sys.exit(0)
        elif pilihan == "1":
            tampilkan_daftar_barang()
        elif pilihan == "2":
            tambah_laporan_barang()
        elif pilihan == "3":
            ajukan_klaim_barang()
        elif pilihan == "4":
            verifikasi_klaim_petugas()

        pause()


if __name__ == "__main__":
    main()