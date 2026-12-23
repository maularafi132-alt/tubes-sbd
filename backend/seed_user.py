import os
import bcrypt
import mysql.connector
from dotenv import load_dotenv

load_dotenv("backend/.env")

conn = mysql.connector.connect(
    host=os.getenv("DB_HOST"),
    user=os.getenv("DB_USER"),
    password=os.getenv("DB_PASS"),
    database=os.getenv("DB_NAME"),
)
cur = conn.cursor()

cur.execute("UPDATE users SET role = 'seller' WHERE role = 'pelanggan'")
cur.execute("UPDATE users SET role = 'staff' WHERE role = 'staf'")

users = [
    ("admin@tokokita.test", "sandi123", "admin"),
    ("staf@tokokita.test", "sandi123", "staff"),
]

for email, pw, role in users:
    pw_hash = bcrypt.hashpw(pw.encode(), bcrypt.gensalt()).decode()
    cur.execute(
        "INSERT IGNORE INTO users (email, password_hash, role) VALUES (%s, %s, %s)",
        (email, pw_hash, role),
    )

conn.commit()
print("Akun uji berhasil ditambahkan!")