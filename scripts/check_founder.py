import pymysql

with open('backend/.env.test_k9') as f:
    for line in f:
        if line.startswith('TEST_MYSQL_PASS='):
            mysql_pass = line.strip().split('=', 1)[1]
conn = pymysql.connect(host='127.0.0.1', port=3307, user='humeen_app', password=mysql_pass, database='humeen_prod')
with conn.cursor() as cur:
    cur.execute("DESCRIBE users;")
    print('Columns:', [c[0] for c in cur.fetchall()])
    cur.execute("SELECT email, password_hash, is_active FROM users;")
    print('Users:', cur.fetchall())
conn.close()
