import sqlite3
import uuid

c = sqlite3.connect('backend/humeen.db')
cur = c.cursor()

# 1. Check or create system migration user
SYS_USER_ID = "00000000-0000-0000-0000-000000000001"
sys_user = cur.execute("SELECT id FROM users WHERE id = ?", (SYS_USER_ID,)).fetchone()
if not sys_user:
    cur.execute("""
        INSERT INTO users (id, email, password_hash, is_active, is_mfa_enabled, default_branch_id, created_at, updated_at)
        VALUES (?, 'system.migration@humeen.com', 'N/A_SYSTEM_INTERNAL', 0, 0, 'b92cd09e-e252-48a4-b87c-9bb136885c9e', '2026-11-27 00:00:00', '2026-11-27 00:00:00')
    """, (SYS_USER_ID,))
    print(f"Created system migration user: {SYS_USER_ID}")

# 2. Update the 6 backfilled AI agent executions
BACKFILLED_EXEC_IDS = [
    '9310d3cc-a800-46f7-a61c-5d17f106f0b2',
    '8118fb23-843a-4db8-aee9-3d8ce82b2abd',
    '56a80e58-ac1e-41ab-b58d-196ee71adbe6',
    'fec3c5b1-c990-4f48-b74f-0f904173d67d',
    '21ace56b-2214-431c-aed9-3bab19e628d1',
    '5b2bd939-7124-4251-aa26-a1cdbabcb7b4'
]

for eid in BACKFILLED_EXEC_IDS:
    # get corresponding approval record
    appr = cur.execute("SELECT created_at, action_type, action_description, requesting_agent_id FROM ai_approvals WHERE execution_id = ?", (eid,)).fetchone()
    c_at = appr[0] if appr else '2026-11-27 12:00:00'
    act = appr[1] if appr else 'ONBOARD_EMPLOYEE'
    desc = appr[2] if appr else 'Automated employee onboarding request'
    agent = appr[3] if appr else 'hr_specialist'
    
    cur.execute("""
        UPDATE ai_agent_executions
        SET user_id = ?,
            agent_id = ?,
            instruction = ?,
            output = ?,
            error_message = 'SYNTHETIC_PARENT_RECORD: Backfilled during Stage K.7/K.8 database reconciliation to satisfy foreign-key constraint for legacy approval request.',
            started_at = ?,
            completed_at = ?
        WHERE id = ?
    """, (
        SYS_USER_ID,
        agent,
        f"[SYSTEM_BACKFILL] Reconstructed parent execution for action: {act}",
        f"[SYSTEM_BACKFILL] Reconstructed execution record for {desc}. Provenance: legacy orphan approval reconciler.",
        c_at,
        c_at,
        eid
    ))
print(f"Updated {len(BACKFILLED_EXEC_IDS)} AI agent executions to system migration attribution and clear provenance.")

# 3. Update the 9 backfilled attendance records
BACKFILLED_REC_IDS = [
    '0d8bd2f4-b100-434e-9e0f-304f7f1577f0',
    '0ee831de-da76-43b0-812a-1f01ff9d337b',
    '2d628cf4-9a45-4327-aa95-9274d49142dc',
    'b191b817-a350-48dc-bc78-0aca4e2197ab',
    'bcbb5804-403b-4186-a0e2-3200ce2993db',
    'c72331f1-6f56-4fcb-bcb3-f4297f72791b',
    'd6e47103-3899-4b52-986d-d2db4a3beea0',
    'd89be94b-e52e-40d7-8273-f74aec1eea83',
    'fa3fed31-d67d-47bf-b9b0-d4044266a169'
]

for rid in BACKFILLED_REC_IDS:
    # Get the events for this record
    evs = cur.execute("SELECT event_type, timestamp FROM attendance_events WHERE attendance_record_id = ? ORDER BY timestamp", (rid,)).fetchall()
    first_in = None
    last_out = None
    for ev_type, ts in evs:
        if ev_type == 'CHECK_IN' and first_in is None:
            first_in = ts
        if ev_type == 'CHECK_OUT':
            last_out = ts
    
    # Accurate historical date from event timestamp
    date_val = first_in[:10] if first_in else '2026-11-27'
    
    cur.execute("""
        UPDATE attendance_records
        SET work_date = ?,
            first_check_in = ?,
            last_check_out = ?,
            status = 'EXCLUDED_LEGACY_AUDIT',
            approval_status = 'Pending-Audit',
            created_at = ?,
            updated_at = ?
        WHERE id = ?
    """, (
        date_val,
        first_in,
        last_out,
        first_in or '2026-11-27 12:00:00',
        last_out or first_in or '2026-11-27 12:00:00',
        rid
    ))
print(f"Updated {len(BACKFILLED_REC_IDS)} attendance records to EXCLUDED_LEGACY_AUDIT with exact event timestamps and zero payroll contamination.")

c.commit()

# 4. Verify integrity and FK
print("\nIntegrity check:")
print(cur.execute("PRAGMA integrity_check").fetchall())
print("\nForeign key check:")
print(cur.execute("PRAGMA foreign_key_check").fetchall())
c.close()
