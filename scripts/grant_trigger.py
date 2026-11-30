import pymysql

conn = pymysql.connect(host="127.0.0.1", port=3307, user="root", password="")
cur = conn.cursor()
cur.execute("SET GLOBAL log_bin_trust_function_creators = 1;")
cur.execute("GRANT TRIGGER, SUPER ON *.* TO 'humeen_app'@'127.0.0.1';")
cur.execute("FLUSH PRIVILEGES;")
print("Granted TRIGGER and set log_bin_trust_function_creators=1.")
conn.close()
