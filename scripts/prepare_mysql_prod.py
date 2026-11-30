import os
import pymysql
import subprocess
import sys

with open('backend/.env.test_k9') as f:
    for line in f:
        if line.startswith('TEST_MYSQL_PASS='):
            mysql_pass = line.strip().split('=', 1)[1]

conn = pymysql.connect(host='127.0.0.1', port=3307, user='root', password='')
with conn.cursor() as cur:
    cur.execute("CREATE DATABASE IF NOT EXISTS humeen_prod;")
conn.commit()
conn.close()

env = os.environ.copy()
env["DATABASE_URL"] = f"mysql+pymysql://humeen_app:{mysql_pass}@127.0.0.1:3307/humeen_prod"

res = subprocess.run(
    [sys.executable, "-m", "alembic", "upgrade", "head"],
    cwd="backend",
    env=env,
    capture_output=True,
    text=True
)
print("Alembic upgrade humeen_prod returncode:", res.returncode)
print(res.stderr[-300:] if res.stderr else "")

# Seed base data
res_seed = subprocess.run(
    [sys.executable, "seed.py"],
    cwd="backend",
    env=env,
    capture_output=True,
    text=True
)
print("Seed humeen_prod returncode:", res_seed.returncode)
print(res_seed.stdout[-300:] if res_seed.stdout else "")
