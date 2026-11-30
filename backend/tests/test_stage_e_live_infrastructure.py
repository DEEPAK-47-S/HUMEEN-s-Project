import os
import uuid
import datetime
import pytest
import pymysql

from app.tasks.worker import get_redis_celery_status, health_ping
from app.ai.workflow_scheduler import WorkflowScheduler
from app.database.session import get_database_status

MYSQL_PROD_URL = os.environ.get(
    "TEST_MYSQL_URL",
    "mysql+pymysql://humeen_app:HumeenAppPass2026!@127.0.0.1:3306/humeen_prod"
)
TEST_MYSQL_PORT = int(os.environ.get("TEST_MYSQL_PORT", 3306))
TEST_MYSQL_HOST = os.environ.get("TEST_MYSQL_HOST", "127.0.0.1")
TEST_MYSQL_USER = os.environ.get("TEST_MYSQL_USER", "humeen_app")
TEST_MYSQL_PASS = os.environ.get("TEST_MYSQL_PASS", "HumeenAppPass2026!")
TEST_MYSQL_DB = os.environ.get("TEST_MYSQL_DB", "humeen_prod")


def test_mysql_production_connectivity_and_schema_integrity():
    """Verify live MySQL 8.4 connectivity, tables, and Alembic head version."""
    conn = pymysql.connect(
        host=TEST_MYSQL_HOST,
        user=TEST_MYSQL_USER,
        password=TEST_MYSQL_PASS,
        database=TEST_MYSQL_DB,
        port=TEST_MYSQL_PORT,
        connect_timeout=3,
    )
    try:
        c = conn.cursor()
        c.execute("SELECT VERSION();")
        ver = c.fetchone()[0]
        assert ver.startswith("8.4"), f"Expected MySQL 8.4, got: {ver}"

        c.execute("SHOW TABLES;")
        tables = [r[0] for r in c.fetchall()]
        assert len(tables) >= 78, f"Expected at least 78 tables, found: {len(tables)}"

        # Assert key core and workflow tables exist
        for required_table in [
            "companies", "users", "roles", "branches", "departments",
            "ai_approvals", "audit_logs", "workflow_definitions",
            "workflow_runs", "workflow_steps", "workflow_step_runs", "scheduled_jobs"
        ]:
            assert required_table in tables, f"Missing required table: {required_table}"

        # Assert Alembic version is at head
        c.execute("SELECT version_num FROM alembic_version;")
        row = c.fetchone()
        assert row is not None
        assert row[0] in ["a1b2c3d4e5f6", "b2c3d4e5f6a7", "c3d4e5f6a7b8"]
    finally:
        conn.close()


def test_mysql_database_security_triggers_enforcement():
    """
    Verify MySQL database-level security triggers:
    1. trg_ai_approvals_immutability: Blocks modification of requesting_user_id and payload_json
    2. trg_audit_logs_no_update & no_delete: Enforces append-only tamper-proof audit trail
    """
    conn = pymysql.connect(
        host=TEST_MYSQL_HOST,
        user=TEST_MYSQL_USER,
        password=TEST_MYSQL_PASS,
        database=TEST_MYSQL_DB,
        port=TEST_MYSQL_PORT,
    )
    try:
        c = conn.cursor()
        
        # Verify triggers are registered in information_schema
        c.execute("SHOW TRIGGERS;")
        triggers = {t[0]: (t[1], t[2], t[4]) for t in c.fetchall()}
        assert "trg_ai_approvals_immutability" in triggers
        assert "trg_audit_logs_no_update" in triggers
        assert "trg_audit_logs_no_delete" in triggers

        # Setup test company and user for FK constraints
        comp_id = str(uuid.uuid4())
        u1 = str(uuid.uuid4())
        u2 = str(uuid.uuid4())
        exec_id = str(uuid.uuid4())
        app_id = str(uuid.uuid4())

        c.execute("INSERT INTO companies (id, name, code) VALUES (%s, 'SecCo', %s)", (comp_id, f"SEC_{uuid.uuid4().hex[:4]}"))
        c.execute("INSERT INTO users (id, email, password_hash, is_active) VALUES (%s, %s, 'hash', 1)", (u1, f"sec1_{uuid.uuid4().hex[:4]}@humeen.com"))
        c.execute("INSERT INTO users (id, email, password_hash, is_active) VALUES (%s, %s, 'hash', 1)", (u2, f"sec2_{uuid.uuid4().hex[:4]}@humeen.com"))
        c.execute("INSERT INTO ai_agent_executions (id, user_id, agent_id, status, instruction, started_at) VALUES (%s, %s, 'test_agent', 'PENDING', 'test', %s)", (exec_id, u1, datetime.datetime.now()))

        c.execute("""
            INSERT INTO ai_approvals (
                id, company_id, execution_id, requesting_agent_id, requesting_user_id,
                action_type, action_description, payload_json, risk_level, status, expires_at, created_at
            ) VALUES (%s, %s, %s, 'test_agent', %s, 'test_action', 'desc', '{"v": 1}', 'HIGH', 'PENDING', %s, %s)
        """, (app_id, comp_id, exec_id, u1, datetime.datetime.now() + datetime.timedelta(days=1), datetime.datetime.now()))
        conn.commit()

        # 1. Tampering requesting_user_id must raise MySQL 1644 SQLSTATE 45000
        with pytest.raises(pymysql.err.OperationalError) as exc_info1:
            c.execute("UPDATE ai_approvals SET requesting_user_id = %s WHERE id = %s", (u2, app_id))
            conn.commit()
        assert "Security Violation: requesting_user_id is strictly immutable" in str(exc_info1.value)

        # 2. Tampering payload_json must raise MySQL 1644 SQLSTATE 45000
        with pytest.raises(pymysql.err.OperationalError) as exc_info2:
            c.execute("UPDATE ai_approvals SET payload_json = %s WHERE id = %s", ('{"v": 999}', app_id))
            conn.commit()
        assert "Security Violation: payload_json is strictly immutable" in str(exc_info2.value)

        # 3. Audit log update and delete must be rejected
        audit_id = str(uuid.uuid4())
        c.execute("""
            INSERT INTO audit_logs (id, user_id, action, entity_type, entity_id, details, ip_address, created_at)
            VALUES (%s, %s, 'SECURITY_TEST', 'ai_approval', %s, 'audit details', '127.0.0.1', %s)
        """, (audit_id, u1, app_id, datetime.datetime.now()))
        conn.commit()

        with pytest.raises(pymysql.err.OperationalError) as exc_audit_update:
            c.execute("UPDATE audit_logs SET details = 'tampered' WHERE id = %s", (audit_id,))
            conn.commit()
        assert "audit_logs is append-only" in str(exc_audit_update.value)

        with pytest.raises(pymysql.err.OperationalError) as exc_audit_del:
            c.execute("DELETE FROM audit_logs WHERE id = %s", (audit_id,))
            conn.commit()
        assert "audit_logs is append-only" in str(exc_audit_del.value)

        # Clean up
        c.execute("DELETE FROM ai_approvals WHERE id = %s", (app_id,))
        c.execute("DELETE FROM ai_agent_executions WHERE id = %s", (exec_id,))
        c.execute("DELETE FROM users WHERE id IN (%s, %s)", (u1, u2))
        c.execute("DELETE FROM companies WHERE id = %s", (comp_id,))
        conn.commit()
    finally:
        conn.close()


def test_redis_broker_operational_and_celery_task_execution():
    """Verify Redis broker is OPERATIONAL and Celery worker actively processes tasks."""
    rc_status = get_redis_celery_status()
    assert rc_status["status"] == "OPERATIONAL"
    assert rc_status["redis_connected"] is True
    assert rc_status["latency_ms"] < 1000

    # Dispatch and wait for health ping
    res = health_ping.delay().get(timeout=3.0)
    assert res["status"] == "ok"
    assert "timestamp" in res


def test_workflow_scheduler_operational_status():
    """Verify that WorkflowScheduler reports OPERATIONAL now that Redis is connected."""
    sched_status = WorkflowScheduler.get_scheduler_status()
    assert sched_status["scheduler_status"] == "OPERATIONAL"
    assert sched_status["can_execute_background"] is True
    assert "Scheduler is fully operational" in sched_status["honest_assessment"]
