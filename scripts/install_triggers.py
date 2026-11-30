import pymysql
import os

port = int(os.environ.get("TEST_MYSQL_PORT", 3307))
user = os.environ.get("TEST_MYSQL_USER", "humeen_app")
password = os.environ.get("TEST_MYSQL_PASS", "HumeenAppPass2026!")
database = os.environ.get("TEST_MYSQL_DB", "humeen_prod")

print(f"Connecting to MySQL on port {port} to install security triggers...")
conn = pymysql.connect(
    host="127.0.0.1",
    port=port,
    user="root",
    password="",
    database=database
)
c = conn.cursor()

# 1. trg_ai_approvals_immutability
c.execute("DROP TRIGGER IF EXISTS trg_ai_approvals_immutability;")
c.execute("""
CREATE TRIGGER trg_ai_approvals_immutability
BEFORE UPDATE ON ai_approvals
FOR EACH ROW
BEGIN
    IF OLD.requesting_user_id != NEW.requesting_user_id THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Security Violation: requesting_user_id is strictly immutable.';
    END IF;
    IF OLD.payload_json != NEW.payload_json THEN
        SIGNAL SQLSTATE '45000'
        SET MESSAGE_TEXT = 'Security Violation: payload_json is strictly immutable.';
    END IF;
END;
""")

# 2. trg_audit_logs_no_update
c.execute("DROP TRIGGER IF EXISTS trg_audit_logs_no_update;")
c.execute("""
CREATE TRIGGER trg_audit_logs_no_update
BEFORE UPDATE ON audit_logs
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000'
    SET MESSAGE_TEXT = 'Security Violation: audit_logs is append-only. UPDATE operations are forbidden.';
END;
""")

# 3. trg_audit_logs_no_delete
c.execute("DROP TRIGGER IF EXISTS trg_audit_logs_no_delete;")
c.execute("""
CREATE TRIGGER trg_audit_logs_no_delete
BEFORE DELETE ON audit_logs
FOR EACH ROW
BEGIN
    SIGNAL SQLSTATE '45000'
    SET MESSAGE_TEXT = 'Security Violation: audit_logs is append-only. DELETE operations are forbidden.';
END;
""")

c.execute("SHOW TRIGGERS;")
triggers = [t[0] for t in c.fetchall()]
print("Triggers installed:", triggers)

conn.close()
