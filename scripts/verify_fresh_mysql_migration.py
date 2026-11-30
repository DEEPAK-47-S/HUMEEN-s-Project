import pymysql
import subprocess
import os

print("Connecting to MySQL 8.4 port 3307 as root...")
conn = pymysql.connect(host="127.0.0.1", port=3307, user="root", password="")
cur = conn.cursor()

# 1. Drop database completely to guarantee 100% blank database
cur.execute("DROP DATABASE IF EXISTS humeen_fresh_test;")
cur.execute("CREATE DATABASE humeen_fresh_test;")
cur.execute("GRANT ALL PRIVILEGES ON humeen_fresh_test.* TO 'humeen_app'@'127.0.0.1';")
cur.execute("FLUSH PRIVILEGES;")
conn.close()
print("Created blank database 'humeen_fresh_test'")

# 2. Run Alembic upgrade head from 0 to head
db_url = "mysql+pymysql://humeen_app:HumeenAppPass2026!@127.0.0.1:3307/humeen_fresh_test"
python_exe = os.path.abspath(r"backend\.venv\Scripts\python.exe")
print(f"Running Alembic upgrade head on fresh DB...")
res = subprocess.run(
    [python_exe, "-m", "alembic", "upgrade", "head"],
    cwd="backend",
    env=dict(os.environ, DATABASE_URL=db_url),
    capture_output=True,
    text=True
)
print("Alembic Return Code:", res.returncode)
print("Alembic Stdout:", res.stdout)
print("Alembic Stderr:", res.stderr)

# 3. Connect and verify tables and triggers
conn2 = pymysql.connect(host="127.0.0.1", port=3307, user="humeen_app", password="HumeenAppPass2026!", database="humeen_fresh_test")
cur2 = conn2.cursor()

cur2.execute("SHOW TABLES;")
tables = [r[0] for r in cur2.fetchall()]
print(f"Total tables created in fresh DB: {len(tables)}")

cur2.execute("SELECT version_num FROM alembic_version;")
ver = cur2.fetchone()[0]
print(f"Alembic version in fresh DB: {ver}")

cur2.execute("SHOW TRIGGERS;")
triggers = [r[0] for r in cur2.fetchall()]
print("Triggers automatically installed via Alembic in fresh DB:", triggers)

assert "trg_ai_approvals_immutability" in triggers
assert "trg_audit_logs_no_update" in triggers
assert "trg_audit_logs_no_delete" in triggers
assert ver == "b2c3d4e5f6a7"
assert len(tables) == 91
print(">>> ALEMBIC MIGRATION ON FRESH MYSQL 8.4 PASSED WITH ZERO ERRORS AND ALL 3 TRIGGERS INSTALLED! <<<")
conn2.close()
