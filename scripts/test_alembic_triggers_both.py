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
    # 1. Reset humeen_fresh_test (for full blank DB migration)
    cur.execute("DROP DATABASE IF EXISTS humeen_fresh_test;")
    cur.execute("CREATE DATABASE humeen_fresh_test;")
    
    # 2. Reset humeen_existing_test (for upgrade test from b2c3d4e5f6a7)
    cur.execute("DROP DATABASE IF EXISTS humeen_existing_test;")
    cur.execute("CREATE DATABASE humeen_existing_test;")
conn.commit()
conn.close()

# Test Case A: Fresh DB migration from 0 to head
env_fresh = os.environ.copy()
env_fresh["DATABASE_URL"] = f"mysql+pymysql://humeen_app:{mysql_pass}@127.0.0.1:3307/humeen_fresh_test"
res_fresh = subprocess.run(
    [sys.executable, "-m", "alembic", "upgrade", "head"],
    cwd="backend",
    env=env_fresh,
    capture_output=True,
    text=True
)
print("=== FRESH DB MIGRATION ===")
print("Exit code:", res_fresh.returncode)
print("Stdout:", res_fresh.stdout[-300:] if res_fresh.stdout else "")
print("Stderr:", res_fresh.stderr[-300:] if res_fresh.stderr else "")
if res_fresh.returncode != 0:
    sys.exit(1)

# Verify fresh triggers
conn = pymysql.connect(host='127.0.0.1', port=3307, user='humeen_app', password=mysql_pass, database='humeen_fresh_test')
with conn.cursor() as cur:
    cur.execute("SHOW TABLES;")
    tables = cur.fetchall()
    cur.execute("SHOW TRIGGERS;")
    triggers = [t[0] for t in cur.fetchall()]
    cur.execute("SELECT version_num FROM alembic_version;")
    v = cur.fetchone()[0]
conn.close()
print(f"Fresh DB: {len(tables)} tables, {len(triggers)} triggers, alembic_version={v}")
print(f"Triggers: {triggers}")
assert v == "c3d4e5f6a7b8"
assert len(triggers) == 3

# Test Case B: Existing DB already at b2c3d4e5f6a7 upgrading to c3d4e5f6a7b8
env_existing = os.environ.copy()
env_existing["DATABASE_URL"] = f"mysql+pymysql://humeen_app:{mysql_pass}@127.0.0.1:3307/humeen_existing_test"
# Migrate only up to b2c3d4e5f6a7 first
res_old = subprocess.run(
    [sys.executable, "-m", "alembic", "upgrade", "b2c3d4e5f6a7"],
    cwd="backend",
    env=env_existing,
    capture_output=True,
    text=True
)
print("Old upgrade returncode:", res_old.returncode)
print("Old upgrade stdout:", res_old.stdout[-300:] if res_old.stdout else "")
print("Old upgrade stderr:", res_old.stderr[-300:] if res_old.stderr else "")
assert res_old.returncode == 0
conn = pymysql.connect(host='127.0.0.1', port=3307, user='humeen_app', password=mysql_pass, database='humeen_existing_test')
with conn.cursor() as cur:
    cur.execute("SHOW TRIGGERS;")
    old_triggers = cur.fetchall()
conn.close()
print(f"Existing DB before upgrade: {len(old_triggers)} triggers")
assert len(old_triggers) == 0

# Now upgrade existing DB to head
res_up = subprocess.run(
    [sys.executable, "-m", "alembic", "upgrade", "head"],
    cwd="backend",
    env=env_existing,
    capture_output=True,
    text=True
)
print("=== EXISTING DB UPGRADE TO HEAD ===")
print("Exit code:", res_up.returncode)
assert res_up.returncode == 0
conn = pymysql.connect(host='127.0.0.1', port=3307, user='humeen_app', password=mysql_pass, database='humeen_existing_test')
with conn.cursor() as cur:
    cur.execute("SHOW TRIGGERS;")
    new_triggers = [t[0] for t in cur.fetchall()]
    cur.execute("SELECT version_num FROM alembic_version;")
    v2 = cur.fetchone()[0]
conn.close()
print(f"Existing DB after upgrade: {len(new_triggers)} triggers, alembic_version={v2}")
print(f"Triggers: {new_triggers}")
assert v2 == "c3d4e5f6a7b8"
assert len(new_triggers) == 3

print("ALL TRIGGER MIGRATION TESTS PASSED CLEANLY!")
