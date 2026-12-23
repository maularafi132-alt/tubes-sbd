import csv
import random
import time
from datetime import date, timedelta
from faker import Faker

fake = Faker('id_ID')
start_time = time.time()

NUM_KATEGORI = 30
NUM_PRODUK = 3500
NUM_PELANGGAN = 3500
NUM_PESANAN = 1_000_000
NUM_DETAIL = 10000

print("1. Membuat kategori.csv...")
kategori_list = [
    "Elektronik", "Fashion Pria", "Fashion Wanita", "Komputer & Laptop",
    "Handphone", "Kesehatan", "Kecantikan", "Rumah Tangga", "Dapur",
    "Olahraga", "Otomotif", "Hobi & Koleksi", "Buku & Alat Tulis",
    "Makanan & Minuman", "Ibu & Bayi", "Mainan", "Pertukangan",
    "Keamanan", "Kamera", "Audio", "Gaming", "Travel", "Perlengkapan Hewan",
    "Dekorasi", "Sepatu", "Tas", "Jam Tangan", "Aksesoris", "Musik", "Software"
]
with open('kategori.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    for i, nama in enumerate(kategori_list, 1):
        w.writerow([i, nama])

print("2. Membuat produk.csv (3.500 baris)...")
harga_produk = {}
with open('produk.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    for i in range(1, NUM_PRODUK + 1):
        nama = f"{fake.word().capitalize()} {fake.word().capitalize()} {i}"
        id_kat = random.randint(1, NUM_KATEGORI)
        harga = random.choice([15000, 25000, 50000, 75000, 120000, 250000, 500000, 1200000, 3500000])
        stok = random.randint(5, 200)
        harga_produk[i] = harga
        w.writerow([i, nama, id_kat, harga, stok])

print("3. Membuat pelanggan.csv (3.500 baris)...")
base_daftar = date(2023, 1, 1)
with open('pelanggan.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    for i in range(1, NUM_PELANGGAN + 1):
        nama = fake.name().replace(',', '')
        email = f"user{i}@tokokita.test"
        no_hp = f"08{random.randint(1100000000, 9999999999)}"
        kota = fake.city().replace(',', '')
        tgl = base_daftar + timedelta(days=random.randint(0, 700))
        w.writerow([i, nama, email, no_hp, kota, tgl])

print("4. Membuat pesanan.csv (1.000.000 baris)...")
statuses = ['selesai', 'dikirim', 'diproses', 'dibatalkan']
weights = [0.55, 0.25, 0.12, 0.08]  # Distribusi tidak seragam
base_pesanan = date(2024, 1, 1)

with open('pesanan.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    for i in range(1, NUM_PESANAN + 1):
        id_pel = random.randint(1, NUM_PELANGGAN)
        tgl = base_pesanan + timedelta(days=random.randint(0, 720))
        total = random.choice([25000, 50000, 75000, 100000, 150000, 250000, 500000, 1000000])
        status = random.choices(statuses, weights=weights, k=1)[0]
        w.writerow([i, id_pel, tgl, total, status])

print("5. Membuat detail_pesanan.csv (10.000 baris)...")
with open('detail_pesanan.csv', 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    for i in range(1, NUM_DETAIL + 1):
        id_pes = random.randint(1, NUM_PESANAN)
        id_prod = random.randint(1, NUM_PRODUK)
        jml = random.randint(1, 5)
        subtotal = harga_produk[id_prod] * jml
        w.writerow([i, id_pes, id_prod, jml, subtotal])

elapsed = time.time() - start_time
print(f"Selesai! Total waktu generate: {elapsed:.2f} detik")