import pymysql
import os

with open('backend/.env.test_k9') as f:
    for line in f:
        if line.startswith('TEST_MYSQL_PASS='):
            new_pass = line.strip().split('=', 1)[1]

conn = pymysql.connect(host='127.0.0.1', port=3307, user='root', password='')
with conn.cursor() as cur:
    cur.execute(f"ALTER USER 'humeen_app'@'127.0.0.1' IDENTIFIED BY '{new_pass}';")
    cur.execute("FLUSH PRIVILEGES;")
conn.commit()
conn.close()
print("Password rotated successfully on MySQL 8.4 port 3307")
