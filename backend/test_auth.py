"""Setup admin user + test auth flow."""
import pymysql
import sys
sys.path.insert(0, ".")

# 1. Update user role to OWNER
conn = pymysql.connect(host="localhost", user="root", password="", database="botfb")
cur = conn.cursor()
cur.execute("UPDATE users SET role='OWNER' WHERE email='cahrur26@gmail.com'")
conn.commit()
print(f"[OK] Updated user to OWNER (rows={cur.rowcount})")

# 2. Show all users
cur.execute("SELECT id, email, full_name, role, is_active FROM users")
for row in cur.fetchall():
    print(f"  User: id={row[0]} email={row[1]} name={row[2]} role={row[3]} active={row[4]}")
conn.close()

# 3. Test login via API
import httpx
print("\n[TEST] Login...")
try:
    r = httpx.post("http://localhost:8000/api/v1/auth/login",
                   json={"email": "cahrur26@gmail.com", "password": "test"},
                   timeout=5.0)
    print(f"  Status: {r.status_code}")
    print(f"  Body: {r.text[:300]}")

    if r.status_code == 200:
        token = r.json().get("access_token")
        print(f"\n[TEST] GET /workspaces with token...")
        r2 = httpx.get("http://localhost:8000/api/v1/workspaces/",
                       headers={"Authorization": f"Bearer {token}"},
                       timeout=5.0)
        print(f"  Status: {r2.status_code}")
        print(f"  Body: {r2.text[:300]}")
except Exception as e:
    print(f"  Error: {e}")
