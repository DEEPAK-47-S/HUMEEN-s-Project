import pymysql

conn = pymysql.connect(host='127.0.0.1', port=3307, user='root', password='')
with conn.cursor() as cur:
    cur.execute("SELECT user, host FROM mysql.user WHERE user='humeen_app';")
    print('Users:', cur.fetchall())
    cur.execute("SHOW GRANTS FOR 'humeen_app'@'localhost';")
    print('localhost grants:', cur.fetchall())
    cur.execute("SHOW GRANTS FOR 'humeen_app'@'127.0.0.1';")
    print('127.0.0.1 grants:', cur.fetchall())
