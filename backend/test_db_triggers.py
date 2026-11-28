import pymysql
import uuid
import datetime

conn = pymysql.connect(
    host='127.0.0.1',
    user='humeen_app',
    password='HumeenAppPass2026!',
    database='humeen_prod',
    port=3306
)
c = conn.cursor()

# 1. Insert parent Company and User first to satisfy FK constraints
comp_id = str(uuid.uuid4())
u1 = str(uuid.uuid4())
u2 = str(uuid.uuid4())
exec_id = str(uuid.uuid4())
app_id = str(uuid.uuid4())

c.execute("INSERT INTO companies (id, name, code) VALUES (%s, 'Trigger Test Co', %s)", (comp_id, f"TEST_{uuid.uuid4().hex[:4]}"))
c.execute("INSERT INTO users (id, email, password_hash, is_active) VALUES (%s, %s, 'hash', 1)", (u1, f"test1_{uuid.uuid4().hex[:4]}@humeen.com"))
c.execute("INSERT INTO users (id, email, password_hash, is_active) VALUES (%s, %s, 'hash', 1)", (u2, f"test2_{uuid.uuid4().hex[:4]}@humeen.com"))
c.execute("INSERT INTO ai_agent_executions (id, user_id, agent_id, status, instruction, started_at) VALUES (%s, %s, 'test_agent', 'PENDING', 'Test instruction', %s)", (exec_id, u1, datetime.datetime.now()))

insert_sql = """
INSERT INTO ai_approvals (
    id, company_id, execution_id, requesting_agent_id, requesting_user_id,
    action_type, action_description, payload_json, risk_level, status, expires_at, created_at
) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
"""
c.execute(insert_sql, (
    app_id, comp_id, exec_id, 'test_agent', u1,
    'test_action', 'desc', '{"val": 1}', 'HIGH', 'PENDING',
    datetime.datetime.now() + datetime.timedelta(days=1),
    datetime.datetime.now()
))
conn.commit()
print("Test approval inserted successfully!")

# 2. Test tampering requesting_user_id -> MUST FAIL
try:
    c.execute("UPDATE ai_approvals SET requesting_user_id = %s WHERE id = %s", (u2, app_id))
    conn.commit()
    print("ERROR: Requester tampering was allowed!")
except Exception as e:
    print("SUCCESS: Requester tampering blocked by DB trigger ->", e)

# 3. Test tampering payload_json -> MUST FAIL
try:
    c.execute("UPDATE ai_approvals SET payload_json = %s WHERE id = %s", ('{"val": 999}', app_id))
    conn.commit()
    print("ERROR: Payload tampering was allowed!")
except Exception as e:
    print("SUCCESS: Payload tampering blocked by DB trigger ->", e)

# 4. Test legitimate status update -> MUST SUCCEED
try:
    c.execute(
        "UPDATE ai_approvals SET status = %s, reviewed_by = %s, review_comments = %s WHERE id = %s",
        ('APPROVED', u2, 'Legit review comments', app_id)
    )
    conn.commit()
    print("SUCCESS: Legitimate approval transition succeeded!")
except Exception as e:
    print("ERROR: Legitimate update failed ->", e)

# 5. Test audit_logs append-only
audit_id = str(uuid.uuid4())
insert_audit = """
INSERT INTO audit_logs (id, user_id, action, entity_type, entity_id, details, ip_address, created_at)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
"""
c.execute(insert_audit, (audit_id, u2, 'TEST_ACTION', 'ai_approval', app_id, 'details', '127.0.0.1', datetime.datetime.now()))
conn.commit()
print("Audit log inserted successfully!")

try:
    c.execute("UPDATE audit_logs SET details = %s WHERE id = %s", ('tampered details', audit_id))
    conn.commit()
    print("ERROR: Audit log update was allowed!")
except Exception as e:
    print("SUCCESS: Audit log update blocked by DB trigger ->", e)

try:
    c.execute("DELETE FROM audit_logs WHERE id = %s", (audit_id,))
    conn.commit()
    print("ERROR: Audit log delete was allowed!")
except Exception as e:
    print("SUCCESS: Audit log delete blocked by DB trigger ->", e)

# Clean up test rows
c.execute("DELETE FROM ai_approvals WHERE id = %s", (app_id,))
c.execute("DELETE FROM ai_agent_executions WHERE id = %s", (exec_id,))
c.execute("DELETE FROM users WHERE id IN (%s, %s)", (u1, u2))
c.execute("DELETE FROM companies WHERE id = %s", (comp_id,))
conn.commit()

conn.close()
