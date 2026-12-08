import os
import mysql.connector

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "",
    "database": "lost_and_found_db",
}


def get_connection():
    return mysql.connector.connect(**DB_CONFIG)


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