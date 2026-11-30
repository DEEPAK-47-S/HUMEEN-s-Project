import os, sys
sys.path.insert(0, os.path.abspath('backend'))
from app.core.security import get_password_hash
import pymysql

with open('backend/.env.test_k9') as f:
    for line in f:
        if line.startswith('TEST_MYSQL_PASS='):
            mysql_pass = line.strip().split('=', 1)[1]

h = get_password_hash('Password123!')
conn = pymysql.connect(host='127.0.0.1', port=3307, user='humeen_app', password=mysql_pass, database='humeen_prod')
with conn.cursor() as cur:
    cur.execute("UPDATE users SET password_hash=%s WHERE email='founder@humeen.ai';", (h,))
    if cur.rowcount == 0:
        # Check if founder@humeen.ai exists
        cur.execute("SELECT id FROM users WHERE email='founder@humeen.com';")
        r = cur.fetchone()
        if r:
            cur.execute("UPDATE users SET email='founder@humeen.ai', password_hash=%s WHERE id=%s;", (h, r[0]))
conn.commit()
conn.close()
print("Updated founder@humeen.ai password hash")
