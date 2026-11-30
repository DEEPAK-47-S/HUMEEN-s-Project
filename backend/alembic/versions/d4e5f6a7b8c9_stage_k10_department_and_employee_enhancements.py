"""stage_k10_department_and_employee_enhancements

Revision ID: d4e5f6a7b8c9
Revises: c3d4e5f6a7b8
Create Date: 2026-11-30 23:05:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'd4e5f6a7b8c9'
down_revision: Union[str, None] = 'c3d4e5f6a7b8'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Enhance departments table with dynamic budgeting and organizational fields
    with op.batch_alter_table('departments') as batch_op:
        batch_op.add_column(sa.Column('head_id', sa.String(36), nullable=True))
        batch_op.add_column(sa.Column('cost_center', sa.String(50), nullable=True))
        batch_op.add_column(sa.Column('budget', sa.Numeric(14, 2), server_default="0.0", nullable=True))
        batch_op.add_column(sa.Column('employee_capacity', sa.Integer(), server_default="50", nullable=True))
        batch_op.add_column(sa.Column('is_active', sa.Boolean(), server_default=sa.text("1"), nullable=True))
        batch_op.add_column(sa.Column('updated_at', sa.DateTime(), nullable=True))

    # 2. Enhance employees table with login_identifier and personal email
    with op.batch_alter_table('employees') as batch_op:
        batch_op.add_column(sa.Column('login_identifier', sa.String(120), nullable=True))
        batch_op.add_column(sa.Column('personal_email', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('alternate_phone', sa.String(20), nullable=True))
        batch_op.add_column(sa.Column('date_of_birth', sa.Date(), nullable=True))
        batch_op.add_column(sa.Column('gender', sa.String(20), nullable=True))
        batch_op.add_column(sa.Column('blood_group', sa.String(10), nullable=True))
        batch_op.add_column(sa.Column('marital_status', sa.String(20), nullable=True))
        batch_op.add_column(sa.Column('confirmation_date', sa.Date(), nullable=True))
        batch_op.add_column(sa.Column('probation_end_date', sa.Date(), nullable=True))
        batch_op.add_column(sa.Column('work_mode', sa.String(30), server_default="On-site", nullable=True))
        batch_op.add_column(sa.Column('employment_type', sa.String(30), server_default="Full-Time", nullable=True))

    # 3. Enhance employee_profiles with 13-section fields
    with op.batch_alter_table('employee_profiles') as batch_op:
        batch_op.add_column(sa.Column('father_name', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('father_phone', sa.String(30), nullable=True))
        batch_op.add_column(sa.Column('mother_name', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('mother_phone', sa.String(30), nullable=True))
        batch_op.add_column(sa.Column('guardian_name', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('guardian_relation', sa.String(50), nullable=True))
        batch_op.add_column(sa.Column('guardian_phone', sa.String(30), nullable=True))
        batch_op.add_column(sa.Column('current_address_line', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('current_city', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('current_district', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('current_state', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('current_pincode', sa.String(20), nullable=True))
        batch_op.add_column(sa.Column('is_permanent_same_as_current', sa.Boolean(), server_default=sa.text("1"), nullable=True))
        batch_op.add_column(sa.Column('permanent_address_line', sa.Text(), nullable=True))
        batch_op.add_column(sa.Column('permanent_city', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('permanent_district', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('permanent_state', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('permanent_pincode', sa.String(20), nullable=True))
        batch_op.add_column(sa.Column('pan_verified', sa.Boolean(), server_default=sa.text("0"), nullable=True))
        batch_op.add_column(sa.Column('aadhaar_masked', sa.String(30), nullable=True))
        batch_op.add_column(sa.Column('aadhaar_verified', sa.Boolean(), server_default=sa.text("0"), nullable=True))
        batch_op.add_column(sa.Column('passport_number', sa.String(50), nullable=True))
        batch_op.add_column(sa.Column('passport_expiry', sa.Date(), nullable=True))
        batch_op.add_column(sa.Column('bank_name', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('bank_branch', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('upi_id', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('bank_verified', sa.Boolean(), server_default=sa.text("0"), nullable=True))
        batch_op.add_column(sa.Column('highest_qualification', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('total_experience_years', sa.Numeric(4, 1), server_default="0.0", nullable=True))
        batch_op.add_column(sa.Column('previous_employer', sa.String(150), nullable=True))
        batch_op.add_column(sa.Column('previous_designation', sa.String(100), nullable=True))
        batch_op.add_column(sa.Column('contract_title', sa.String(150), nullable=True))
        batch_op.add_column(sa.Column('contract_type', sa.String(50), nullable=True))
        batch_op.add_column(sa.Column('contract_start_date', sa.Date(), nullable=True))
        batch_op.add_column(sa.Column('contract_end_date', sa.Date(), nullable=True))
        batch_op.add_column(sa.Column('notice_period_days', sa.Integer(), server_default="30", nullable=True))
        batch_op.add_column(sa.Column('is_contract_signed', sa.Boolean(), server_default=sa.text("0"), nullable=True))


def downgrade() -> None:
    pass
