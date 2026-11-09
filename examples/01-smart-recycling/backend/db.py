import os
import pymysql
import datetime
import secrets

def generate_id():
    #TahunBulanTanggalJamMenitDetik_Random
    # Format: YYYYMMDDHHMMSS_xxxxxx (contoh: 20261108221530_a1b2c3)
    waktu = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
    random_hex = secrets.token_hex(3)
    return f"{waktu}_{random_hex}"

def conn():
    return pymysql.connect(
        host=os.getenv("DB_HOST", "localhost"), port=int(os.getenv("DB_PORT", 3306)),
        user=os.getenv("DB_USER", "root"), password=os.getenv("DB_PASSWORD", ""),
        database=os.getenv("DB_NAME", "nano_recycling"),
        cursorclass=pymysql.cursors.DictCursor, autocommit=True)

def query(sql, args=(), one=False):
    with conn() as c, c.cursor() as cur:
        cur.execute(sql, args)
        rows = cur.fetchall()
        return (rows[0] if rows else None) if one else rows

def execute(sql, args=()):
    with conn() as c, c.cursor() as cur:
        cur.execute(sql, args)
        return cur.lastrowid