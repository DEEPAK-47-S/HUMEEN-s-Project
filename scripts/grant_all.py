import pymysql

with open('backend/.env.test_k9') as f:
    for line in f:
        if line.startswith('TEST_MYSQL_PASS='):
            mysql_pass = line.strip().split('=', 1)[1]

conn = pymysql.connect(host='127.0.0.1', port=3307, user='root', password='')
with conn.cursor() as cur:
    for host in ['localhost', '%', '127.0.0.1']:
        cur.execute(f"CREATE USER IF NOT EXISTS 'humeen_app'@'{host}' IDENTIFIED BY '{mysql_pass}';")
        cur.execute(f"GRANT ALL PRIVILEGES ON *.* TO 'humeen_app'@'{host}';")
    cur.execute("FLUSH PRIVILEGES;")
conn.commit()
conn.close()
print("Granted ALL on *.* to all hosts")
