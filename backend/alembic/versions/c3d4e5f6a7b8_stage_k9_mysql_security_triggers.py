"""stage_k9_mysql_security_triggers

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-11-29 22:35:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'c3d4e5f6a7b8'
down_revision: Union[str, None] = 'b2c3d4e5f6a7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    bind = op.get_bind()
    # Guard dialect: triggers are written specifically for MySQL
    if bind.dialect.name == 'mysql':
        # Trigger 1: Immutability of requesting_user_id and payload_json on ai_approvals
        op.execute("DROP TRIGGER IF EXISTS trg_ai_approvals_immutability;")
        op.execute("""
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

        # Trigger 2: Append-only restriction on audit_logs (No UPDATE)
        op.execute("DROP TRIGGER IF EXISTS trg_audit_logs_no_update;")
        op.execute("""
            CREATE TRIGGER trg_audit_logs_no_update
            BEFORE UPDATE ON audit_logs
            FOR EACH ROW
            BEGIN
                SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Security Violation: audit_logs is append-only. UPDATE operations are forbidden.';
            END;
        """)

        # Trigger 3: Append-only restriction on audit_logs (No DELETE)
        op.execute("DROP TRIGGER IF EXISTS trg_audit_logs_no_delete;")
        op.execute("""
            CREATE TRIGGER trg_audit_logs_no_delete
            BEFORE DELETE ON audit_logs
            FOR EACH ROW
            BEGIN
                SIGNAL SQLSTATE '45000'
                SET MESSAGE_TEXT = 'Security Violation: audit_logs is append-only. DELETE operations are forbidden.';
            END;
        """)


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == 'mysql':
        op.execute("DROP TRIGGER IF EXISTS trg_audit_logs_no_delete;")
        op.execute("DROP TRIGGER IF EXISTS trg_audit_logs_no_update;")
        op.execute("DROP TRIGGER IF EXISTS trg_ai_approvals_immutability;")
