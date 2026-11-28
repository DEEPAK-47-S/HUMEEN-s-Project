import pymysql

conn = pymysql.connect(
    host='127.0.0.1',
    user='root',
    password='HumeenRootPass2026!',
    port=3306
)
c = conn.cursor()

print("--- CURRENT GRANTS FOR humeen_app ---")
c.execute("SHOW GRANTS FOR 'humeen_app'@'127.0.0.1';")
for r in c.fetchall():
    print(" ", r[0])

# Separate schema-owner / migrator user from application runtime user:
# 1. Create humeen_migrator (for DDL, migrations, schema updates)
c.execute("CREATE USER IF NOT EXISTS 'humeen_migrator'@'127.0.0.1' IDENTIFIED WITH caching_sha2_password BY 'HumeenMigratorPass2026!';")
c.execute("CREATE USER IF NOT EXISTS 'humeen_migrator'@'localhost' IDENTIFIED WITH caching_sha2_password BY 'HumeenMigratorPass2026!';")
c.execute("GRANT ALL PRIVILEGES ON humeen_prod.* TO 'humeen_migrator'@'127.0.0.1';")
c.execute("GRANT ALL PRIVILEGES ON humeen_prod.* TO 'humeen_migrator'@'localhost';")

# 2. Restrict humeen_app to strictly DML only (SELECT, INSERT, UPDATE, DELETE)
# No DROP DATABASE, No ALTER, No DROP TABLE
c.execute("REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'humeen_app'@'127.0.0.1';")
c.execute("REVOKE ALL PRIVILEGES, GRANT OPTION FROM 'humeen_app'@'localhost';")
c.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON humeen_prod.* TO 'humeen_app'@'127.0.0.1';")
c.execute("GRANT SELECT, INSERT, UPDATE, DELETE ON humeen_prod.* TO 'humeen_app'@'localhost';")
c.execute("FLUSH PRIVILEGES;")

print("\n--- UPDATED LEAST-PRIVILEGE GRANTS FOR humeen_app (DML ONLY) ---")
c.execute("SHOW GRANTS FOR 'humeen_app'@'127.0.0.1';")
for r in c.fetchall():
    print(" ", r[0])

print("\n--- GRANTS FOR humeen_migrator (DDL & MIGRATIONS) ---")
c.execute("SHOW GRANTS FOR 'humeen_migrator'@'127.0.0.1';")
for r in c.fetchall():
    print(" ", r[0])

conn.close()
