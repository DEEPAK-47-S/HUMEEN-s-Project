import pymysql

conn = pymysql.connect(
    host="127.0.0.1",
    user="humeen_app",
    password="HumeenAppPass2026!",
    database="humeen_prod",
    port=3307
)
c = conn.cursor()
c.execute("SHOW TABLES;")
tables = [r[0] for r in c.fetchall()]
print(f"Total tables created by Alembic in MySQL 8.4: {len(tables)}")

c.execute("SELECT version_num FROM alembic_version;")
ver = c.fetchone()[0]
print(f"Alembic version in MySQL 8.4: {ver}")

conn.close()
