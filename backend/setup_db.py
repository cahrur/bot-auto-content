"""Quick script to create botfb database and user in Laragon MySQL."""
import pymysql

conn = pymysql.connect(host="localhost", port=3306, user="root", password="")
cur = conn.cursor()
cur.execute("CREATE DATABASE IF NOT EXISTS botfb CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
cur.execute("CREATE USER IF NOT EXISTS 'botfb'@'localhost' IDENTIFIED BY 'botfbpass123'")
cur.execute("GRANT ALL PRIVILEGES ON botfb.* TO 'botfb'@'localhost'")
cur.execute("FLUSH PRIVILEGES")
conn.commit()
conn.close()
print("OK: Database 'botfb' + user 'botfb' created!")
