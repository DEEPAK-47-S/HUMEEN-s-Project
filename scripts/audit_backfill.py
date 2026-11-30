import sqlite3

b = sqlite3.connect('backend/humeen.db.backup_stage_k7_pre_audit')
c = sqlite3.connect('backend/humeen.db')

print("=== CHECK SYSTEM USER IN USERS TABLE ===")
sys_users = c.execute("SELECT id, email FROM users WHERE email LIKE '%system%' OR email LIKE '%migration%'").fetchall()
print("System users found:", sys_users)

print("\n=== INVESTIGATE THE 17 ORPHAN ATTENDANCE EVENTS IN BACKUP ===")
events = b.execute("SELECT id, attendance_record_id, employee_id, event_type, timestamp FROM attendance_events ORDER BY timestamp").fetchall()
for ev in events:
    print(ev)
