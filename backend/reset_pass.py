"""Reset admin password to admin123!"""
import sys
sys.path.insert(0, ".")
from app.security import hash_password
import pymysql

new_pass = hash_password("admin123!")
conn = pymysql.connect(host="localhost", user="root", password="", database="botfb")
cur = conn.cursor()
cur.execute("UPDATE users SET hashed_password=%s WHERE email='cahrur26@gmail.com'", (new_pass,))
conn.commit()
print(f"[OK] Password reset to: admin123!")
print(f"[OK] Email: cahrur26@gmail.com")
print(f"[OK] Role: OWNER")
conn.close()
