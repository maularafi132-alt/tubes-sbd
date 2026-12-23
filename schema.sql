CREATE DATABASE IF NOT EXISTS db_tokokita;
USE db_tokokita;

-- 1. Tabel Master: Kategori Produk
CREATE TABLE kategori (
    id_kategori INT AUTO_INCREMENT PRIMARY KEY,
    nama_kategori VARCHAR(100) NOT NULL UNIQUE
) ENGINE=InnoDB;

-- 2. Tabel Master: Produk (minimal 3.000 baris)
CREATE TABLE produk (
    id_produk INT AUTO_INCREMENT PRIMARY KEY,
    nama_produk VARCHAR(150) NOT NULL,
    id_kategori INT NOT NULL,
    harga DECIMAL(12, 2) NOT NULL CHECK (harga >= 0),
    stok INT NOT NULL CHECK (stok >= 0),
    FOREIGN KEY (id_kategori) REFERENCES kategori(id_kategori)
) ENGINE=InnoDB;

-- 3. Tabel Master: Pelanggan (minimal 3.000 baris)
CREATE TABLE pelanggan (
    id_pelanggan INT AUTO_INCREMENT PRIMARY KEY,
    nama_lengkap VARCHAR(150) NOT NULL,
    email VARCHAR(150) NOT NULL UNIQUE,
    no_hp VARCHAR(20) NOT NULL,
    kota VARCHAR(100) NOT NULL,
    tgl_daftar DATE NOT NULL
) ENGINE=InnoDB;

-- 4. Tabel Transaksi Besar: Pesanan (1.000.000 baris)
CREATE TABLE pesanan (
    id_pesanan INT AUTO_INCREMENT PRIMARY KEY,
    id_pelanggan INT NOT NULL,
    tanggal_pesanan DATE NOT NULL,
    total_harga DECIMAL(14, 2) NOT NULL CHECK (total_harga >= 0),
    status ENUM('selesai', 'dikirim', 'diproses', 'dibatalkan') NOT NULL,
    FOREIGN KEY (id_pelanggan) REFERENCES pelanggan(id_pelanggan)
) ENGINE=InnoDB;

-- 5. Tabel Transaksi Pendukung: Detail Pesanan (minimal 5.000 baris)
CREATE TABLE detail_pesanan (
    id_detail INT AUTO_INCREMENT PRIMARY KEY,
    id_pesanan INT NOT NULL,
    id_produk INT NOT NULL,
    jumlah INT NOT NULL CHECK (jumlah > 0),
    subtotal DECIMAL(14, 2) NOT NULL CHECK (subtotal >= 0),
    FOREIGN KEY (id_pesanan) REFERENCES pesanan(id_pesanan),
    FOREIGN KEY (id_produk) REFERENCES produk(id_produk)
) ENGINE=InnoDB;