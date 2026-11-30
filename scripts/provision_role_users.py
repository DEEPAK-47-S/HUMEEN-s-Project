import os, sys, uuid
sys.path.insert(0, os.path.abspath('backend'))
from app.core.security import get_password_hash
import pymysql

with open('backend/.env.test_k9') as f:
    for line in f:
        if line.startswith('TEST_MYSQL_PASS='):
            mysql_pass = line.strip().split('=', 1)[1]

conn = pymysql.connect(host='127.0.0.1', port=3307, user='humeen_app', password=mysql_pass, database='humeen_prod')
cur = conn.cursor()

# Get existing roles
cur.execute("SELECT id, name FROM roles;")
roles_by_name = {r[1]: r[0] for r in cur.fetchall()}

# Roles required:
# System Administrator, HR Manager, Finance Manager, Sales Manager, Project Manager, Department Manager, Team Leader, Employee, Client
needed_roles = [
    "System Administrator", "HR Manager", "Finance Manager",
    "Sales Manager", "Project Manager", "Department Manager",
    "Team Leader", "Employee", "Client"
]
for nr in needed_roles:
    if nr not in roles_by_name:
        rid = str(uuid.uuid4())
        cur.execute("INSERT INTO roles (id, name, description) VALUES (%s, %s, %s);",
                    (rid, nr, f"{nr} enterprise role"))
        roles_by_name[nr] = rid

test_users = [
    ("admin@humeen.ai", "System Administrator"),
    ("hr.manager@humeen.ai", "HR Manager"),
    ("finance.manager@humeen.ai", "Finance Manager"),
    ("sales.manager@humeen.ai", "Sales Manager"),
    ("project.manager@humeen.ai", "Project Manager"),
    ("dept.manager@humeen.ai", "Department Manager"),
    ("team.lead@humeen.ai", "Team Leader"),
    ("employee@humeen.ai", "Employee"),
    ("client@humeen.ai", "Client"),
]

cur.execute("SELECT id FROM companies LIMIT 1;")
comp_id = cur.fetchone()[0]
cur.execute("SELECT id FROM branches LIMIT 1;")
branch_id = cur.fetchone()[0]

pwd_hash = get_password_hash("Password123!")

for email, role_name in test_users:
    cur.execute("SELECT id FROM users WHERE email=%s;", (email,))
    row = cur.fetchone()
    if not row:
        uid = str(uuid.uuid4())
        cur.execute("""
            INSERT INTO users (id, email, password_hash, is_active, is_mfa_enabled, default_branch_id, created_at, updated_at)
            VALUES (%s, %s, %s, 1, 0, %s, NOW(), NOW());
        """, (uid, email, pwd_hash, branch_id))
    else:
        uid = row[0]
        cur.execute("UPDATE users SET password_hash=%s, is_active=1 WHERE id=%s;", (pwd_hash, uid))
    
    # Assign role
    role_id = roles_by_name[role_name]
    cur.execute("DELETE FROM user_roles WHERE user_id=%s;", (uid,))
    cur.execute("INSERT INTO user_roles (id, user_id, role_id) VALUES (%s, %s, %s);",
                (str(uuid.uuid4()), uid, role_id))
    print(f"Provisioned role-user: {email} -> {role_name}")

conn.commit()
conn.close()
print("All 10 role users successfully provisioned in humeen_prod!")
