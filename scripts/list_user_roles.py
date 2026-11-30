import pymysql

with open('backend/.env.test_k9') as f:
    for line in f:
        if line.startswith('TEST_MYSQL_PASS='):
            mysql_pass = line.strip().split('=', 1)[1]
conn = pymysql.connect(host='127.0.0.1', port=3307, user='humeen_app', password=mysql_pass, database='humeen_prod')
with conn.cursor() as cur:
    cur.execute("SELECT u.email, r.name FROM users u JOIN user_roles ur ON u.id=ur.user_id JOIN roles r ON ur.role_id=r.id;")
    print('User Roles in humeen_prod:')
    for row in cur.fetchall():
        print(f"  {row[0]} -> {row[1]}")
conn.close()
