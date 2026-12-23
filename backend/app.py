import os
from datetime import datetime, timedelta, timezone
from functools import wraps
import bcrypt
import jwt
import mysql.connector
from mysql.connector import pooling
from flask import Flask, request, jsonify
from flask_cors import CORS
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
CORS(app)

JWT_SECRET = os.getenv("JWT_SECRET")

# Connection Pool sesuai kebutuhan stress test Tahap 4
db_pool = pooling.MySQLConnectionPool(
    pool_name="tokokita_pool",
    pool_size=10,
    host=os.getenv("DB_HOST"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASS"),
    database=os.getenv("DB_NAME"),
)

def get_conn():
    return db_pool.get_connection()


def require_role(*allowed_roles):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            auth_header = request.headers.get("Authorization", "")
            if not auth_header.startswith("Bearer "):
                return jsonify({"error": "Silakan login terlebih dahulu (token tidak ada)"}), 401

            token = auth_header.split(" ", 1)[1]
            try:
                payload = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
            except jwt.ExpiredSignatureError:
                return jsonify({"error": "Sesi habis, silakan login ulang"}), 401
            except jwt.InvalidTokenError:
                return jsonify({"error": "Token tidak valid"}), 401

            if payload.get("role") not in allowed_roles:
                return jsonify({"error": "Akses ditolak"}), 403
            return f(*args, **kwargs)

        return wrapper

    return decorator


# 1. LOGIN (POST /api/login)
@app.route("/api/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = data.get("email", "")
    sandi = data.get("sandi", "")

    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    cur.execute("SELECT id_user, email, password_hash, role FROM users WHERE email = %s", (email,))
    user = cur.fetchone()
    cur.close()
    conn.close()

    if not user or not bcrypt.checkpw(sandi.encode(), user["password_hash"].encode()):
        return jsonify({"error": "Email atau sandi salah"}), 401

    role = {"pelanggan": "seller", "staf": "staff"}.get(user["role"], user["role"])
    token = jwt.encode(
        {
            "id": user["id_user"],
            "role": role,
            "exp": datetime.now(timezone.utc) + timedelta(hours=2),
        },
        JWT_SECRET,
        algorithm="HS256",
    )
    return jsonify({"role": role, "token": token}), 200

# 1B. REGISTER AKUN BARU (POST /api/register)
@app.route("/api/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    email = data.get("email", "").strip()
    sandi = data.get("sandi", "")
    db_role = "pelanggan"
    role = "seller"

    if not email or not sandi:
        return jsonify({"error": "Email dan kata sandi wajib diisi"}), 400

    pw_hash = bcrypt.hashpw(sandi.encode(), bcrypt.gensalt()).decode()

    conn = get_conn()
    cur = conn.cursor()
    try:
        cur.execute(
            "INSERT INTO users (email, password_hash, role) VALUES (%s, %s, %s)",
            (email, pw_hash, db_role),
        )
        conn.commit()
        return jsonify({"status": "ok", "email": email, "role": role}), 201
    except mysql.connector.IntegrityError:
        return jsonify({"error": "Email sudah terdaftar"}), 409
    finally:
        cur.close()
        conn.close()

# 2. CRUD PRODUK (GET, POST, DELETE)
@app.route("/api/produk", methods=["GET"])
def list_produk():
    q = (request.args.get("q") or "").strip()
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    if q:
        cur.execute(
            "SELECT id_produk, nama_produk, id_kategori, harga, stok FROM produk WHERE nama_produk LIKE %s ORDER BY id_produk DESC LIMIT 50",
            (f"%{q}%",),
        )
    else:
        cur.execute("SELECT id_produk, nama_produk, id_kategori, harga, stok FROM produk ORDER BY id_produk DESC LIMIT 50")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify({"data": rows}), 200

@app.route("/api/produk", methods=["POST"])
@require_role("admin", "seller", "staff")
def tambah_produk():
    d = request.get_json() or {}
    conn = get_conn()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO produk (nama_produk, id_kategori, harga, stok) VALUES (%s, %s, %s, %s)",
        (d["nama_produk"], d["id_kategori"], d["harga"], d["stok"]),
    )
    conn.commit()
    new_id = cur.lastrowid
    cur.close()
    conn.close()
    return jsonify({"id_produk": new_id, "status": "ok"}), 201

@app.route("/api/produk/<int:id_produk>", methods=["DELETE"])
@require_role("admin")
def hapus_produk(id_produk):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("DELETE FROM produk WHERE id_produk = %s", (id_produk,))
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"status": "deleted"}), 200

# 3. PENCARIAN & PAGINASI TABEL BESAR (GET /api/pesanan?pelanggan=..&page=..)
@app.route("/api/pesanan", methods=["GET"])
def cari_pesanan():
    pelanggan = request.args.get("pelanggan")
    page = max(int(request.args.get("page", 1)), 1)
    limit = 20
    offset = (page - 1) * limit

    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    if pelanggan:
        cur.execute(
            """SELECT id_pesanan, id_pelanggan, tanggal_pesanan, total_harga, status
               FROM pesanan WHERE id_pelanggan = %s
               ORDER BY id_pesanan DESC LIMIT %s OFFSET %s""",
            (int(pelanggan), limit, offset),
        )
    else:
        cur.execute(
            """SELECT id_pesanan, id_pelanggan, tanggal_pesanan, total_harga, status
               FROM pesanan ORDER BY id_pesanan DESC LIMIT %s OFFSET %s""",
            (limit, offset),
        )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify({"data": rows, "page": page}), 200


@app.route("/api/pesanan/<int:id_pesanan>/status", methods=["PUT", "PATCH"])
@require_role("admin", "seller", "staff")
def update_status_pesanan(id_pesanan):
    d = request.get_json() or {}
    status = (d.get("status") or "").strip().lower()
    if status not in ("diproses", "dikirim", "selesai", "dibatalkan"):
        return jsonify({"error": "Status tidak valid"}), 400

    conn = get_conn()
    cur = conn.cursor()
    cur.execute("SELECT 1 FROM pesanan WHERE id_pesanan = %s", (id_pesanan,))
    if not cur.fetchone():
        cur.close()
        conn.close()
        return jsonify({"error": "Pesanan tidak ditemukan"}), 404
    cur.execute("UPDATE pesanan SET status = %s WHERE id_pesanan = %s", (status, id_pesanan))
    conn.commit()
    cur.close()
    conn.close()
    return jsonify({"id_pesanan": id_pesanan, "status": status}), 200


# 3B. DATA PELANGGAN (GET /api/pelanggan?q=..&page=..)
@app.route("/api/pelanggan", methods=["GET"])
@require_role("admin", "seller", "staff")
def list_pelanggan():
    q = (request.args.get("q") or "").strip()
    page = max(int(request.args.get("page", 1)), 1)
    limit = 20
    offset = (page - 1) * limit

    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    if q:
        like_q = f"%{q}%"
        cur.execute(
            """SELECT id_pelanggan, nama_lengkap, email, no_hp, kota, tgl_daftar
               FROM pelanggan
               WHERE nama_lengkap LIKE %s OR email LIKE %s OR kota LIKE %s
               ORDER BY id_pelanggan DESC LIMIT %s OFFSET %s""",
            (like_q, like_q, like_q, limit, offset),
        )
    else:
        cur.execute(
            """SELECT id_pelanggan, nama_lengkap, email, no_hp, kota, tgl_daftar
               FROM pelanggan ORDER BY id_pelanggan DESC LIMIT %s OFFSET %s""",
            (limit, offset),
        )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify({"data": rows, "page": page}), 200

# 4. TRANSAKSI CHECKOUT (POST /api/checkout)
@app.route("/api/checkout", methods=["POST"])
def checkout():
    d = request.get_json() or {}
    id_pelanggan = int(d.get("id_pelanggan", 1))
    id_produk = int(d.get("id_produk", 1))
    jumlah = int(d.get("jumlah", 1))

    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()
        cur.execute("SELECT harga, stok FROM produk WHERE id_produk = %s FOR UPDATE", (id_produk,))
        prod = cur.fetchone()
        if not prod or prod["stok"] < jumlah:
            conn.rollback()
            return jsonify({"error": "Stok tidak cukup"}), 400

        subtotal = float(prod["harga"]) * jumlah
        cur.execute("UPDATE produk SET stok = stok - %s WHERE id_produk = %s", (jumlah, id_produk))
        cur.execute(
            "INSERT INTO pesanan (id_pelanggan, tanggal_pesanan, total_harga, status) VALUES (%s, CURDATE(), %s, 'diproses')",
            (id_pelanggan, subtotal),
        )
        id_pesanan = cur.lastrowid
        cur.execute(
            "INSERT INTO detail_pesanan (id_pesanan, id_produk, jumlah, subtotal) VALUES (%s, %s, %s, %s)",
            (id_pesanan, id_produk, jumlah, subtotal),
        )
        conn.commit()
        return jsonify({"id_pesanan": id_pesanan, "total": subtotal}), 201
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        cur.close()
        conn.close()


# 4B. RIWAYAT HASIL CHECKOUT (GET /api/checkout/riwayat)
@app.route("/api/checkout/riwayat", methods=["GET"])
@require_role("admin", "seller", "staff")
def riwayat_checkout():
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    cur.execute(
        """SELECT dp.id_detail, dp.id_pesanan, dp.id_produk, p.nama_produk,
                  dp.jumlah, dp.subtotal, ps.id_pelanggan, pl.nama_lengkap AS nama_pelanggan,
                  ps.tanggal_pesanan, ps.status
           FROM detail_pesanan dp
           JOIN pesanan ps ON ps.id_pesanan = dp.id_pesanan
           JOIN produk p ON p.id_produk = dp.id_produk
           LEFT JOIN pelanggan pl ON pl.id_pelanggan = ps.id_pelanggan
           ORDER BY dp.id_detail DESC
           LIMIT 30"""
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify({"data": rows}), 200

# 5. LAPORAN / AGREGASI BULANAN (GET /api/laporan/bulanan)
@app.route("/api/laporan/bulanan", methods=["GET"])
@require_role("admin")
def laporan_bulanan():
    conn = get_conn()
    cur = conn.cursor(dictionary=True)
    cur.execute(
        """SELECT DATE_FORMAT(tanggal_pesanan, '%Y-%m') AS bulan,
                  COUNT(*) AS jumlah_pesanan,
                  SUM(total_harga) AS omzet
           FROM pesanan
           GROUP BY bulan
           ORDER BY bulan DESC
           LIMIT 12"""
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return jsonify({"data": rows}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True, threaded=True)