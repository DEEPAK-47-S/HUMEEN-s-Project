import pymysql
import os

print("Connecting to isolated MySQL 8.4 on port 3307 as root...")
conn = pymysql.connect(host="127.0.0.1", port=3307, user="root", password="")
c = conn.cursor()
c.execute("SELECT VERSION();")
print("MySQL Version:", c.fetchone()[0])

c.execute("CREATE DATABASE IF NOT EXISTS humeen_prod;")
c.execute("CREATE USER IF NOT EXISTS 'humeen_app'@'127.0.0.1' IDENTIFIED BY 'HumeenAppPass2026!';")
c.execute("GRANT ALL PRIVILEGES ON humeen_prod.* TO 'humeen_app'@'127.0.0.1';")
c.execute("FLUSH PRIVILEGES;")
print("Created database humeen_prod and user humeen_app successfully.")
conn.close()
