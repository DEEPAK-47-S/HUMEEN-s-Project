"""stage_f_autonomous_workflows

Revision ID: a1b2c3d4e5f6
Revises: 807fb55feeb5
Create Date: 2026-11-27 23:00:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = 'a1b2c3d4e5f6'
down_revision: Union[str, None] = '807fb55feeb5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Workflow Definitions
    op.create_table('workflow_definitions',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('company_id', sa.String(length=36), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('trigger_type', sa.String(length=30), nullable=False),
        sa.Column('trigger_config_json', sa.Text(), nullable=True),
        sa.Column('status', sa.String(length=30), nullable=False),
        sa.Column('is_active', sa.Boolean(), nullable=True),
        sa.Column('category', sa.String(length=50), nullable=False),
        sa.Column('priority', sa.String(length=20), nullable=False),
        sa.Column('max_run_duration_seconds', sa.Integer(), nullable=True),
        sa.Column('max_concurrent_runs', sa.Integer(), nullable=True),
        sa.Column('created_by', sa.String(length=36), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_workflow_definitions_company_id'), 'workflow_definitions', ['company_id'], unique=False)
    op.create_index('ix_wf_def_company_status', 'workflow_definitions', ['company_id', 'status'], unique=False)
    op.create_index('ix_wf_def_company_category', 'workflow_definitions', ['company_id', 'category'], unique=False)

    # Workflow Steps
    op.create_table('workflow_steps',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('workflow_id', sa.String(length=36), nullable=False),
        sa.Column('step_order', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('agent_id', sa.String(length=50), nullable=False),
        sa.Column('tool_name', sa.String(length=100), nullable=False),
        sa.Column('params_template_json', sa.Text(), nullable=True),
        sa.Column('depends_on_json', sa.Text(), nullable=True),
        sa.Column('execution_level', sa.String(length=20), nullable=False),
        sa.Column('retry_max', sa.Integer(), nullable=True),
        sa.Column('retry_delay_seconds', sa.Integer(), nullable=True),
        sa.Column('timeout_seconds', sa.Integer(), nullable=True),
        sa.Column('is_parallel_safe', sa.Boolean(), nullable=True),
        sa.Column('requires_ai', sa.Boolean(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['workflow_id'], ['workflow_definitions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_workflow_steps_workflow_id'), 'workflow_steps', ['workflow_id'], unique=False)
    op.create_index('ix_wf_step_workflow_order', 'workflow_steps', ['workflow_id', 'step_order'], unique=False)

    # Workflow Runs
    op.create_table('workflow_runs',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('workflow_id', sa.String(length=36), nullable=False),
        sa.Column('company_id', sa.String(length=36), nullable=False),
        sa.Column('branch_id', sa.String(length=36), nullable=True),
        sa.Column('triggered_by', sa.String(length=36), nullable=True),
        sa.Column('trigger_type', sa.String(length=30), nullable=False),
        sa.Column('status', sa.String(length=30), nullable=False),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('idempotency_key', sa.String(length=100), nullable=True),
        sa.Column('parent_run_id', sa.String(length=36), nullable=True),
        sa.Column('execution_context_json', sa.Text(), nullable=True),
        sa.Column('total_steps', sa.Integer(), nullable=True),
        sa.Column('completed_steps', sa.Integer(), nullable=True),
        sa.Column('failed_steps', sa.Integer(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['branch_id'], ['branches.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['parent_run_id'], ['workflow_runs.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['triggered_by'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['workflow_id'], ['workflow_definitions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_workflow_runs_company_id'), 'workflow_runs', ['company_id'], unique=False)
    op.create_index(op.f('ix_workflow_runs_workflow_id'), 'workflow_runs', ['workflow_id'], unique=False)
    op.create_index(op.f('ix_workflow_runs_idempotency_key'), 'workflow_runs', ['idempotency_key'], unique=False)
    op.create_index('ix_wf_run_company_status', 'workflow_runs', ['company_id', 'status'], unique=False)
    op.create_index('ix_wf_run_workflow_status', 'workflow_runs', ['workflow_id', 'status'], unique=False)
    op.create_index('ix_wf_run_created', 'workflow_runs', ['company_id', 'created_at'], unique=False)

    # Workflow Step Runs
    op.create_table('workflow_step_runs',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('run_id', sa.String(length=36), nullable=False),
        sa.Column('step_id', sa.String(length=36), nullable=False),
        sa.Column('step_order', sa.Integer(), nullable=False),
        sa.Column('status', sa.String(length=30), nullable=False),
        sa.Column('input_json', sa.Text(), nullable=True),
        sa.Column('output_json', sa.Text(), nullable=True),
        sa.Column('error_message', sa.Text(), nullable=True),
        sa.Column('attempts', sa.Integer(), nullable=True),
        sa.Column('max_attempts', sa.Integer(), nullable=True),
        sa.Column('started_at', sa.DateTime(), nullable=True),
        sa.Column('completed_at', sa.DateTime(), nullable=True),
        sa.Column('agent_execution_id', sa.String(length=36), nullable=True),
        sa.Column('approval_id', sa.String(length=36), nullable=True),
        sa.Column('idempotency_key', sa.String(length=100), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['agent_execution_id'], ['ai_agent_executions.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['approval_id'], ['ai_approvals.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['run_id'], ['workflow_runs.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['step_id'], ['workflow_steps.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_workflow_step_runs_run_id'), 'workflow_step_runs', ['run_id'], unique=False)
    op.create_index(op.f('ix_workflow_step_runs_step_id'), 'workflow_step_runs', ['step_id'], unique=False)
    op.create_index('ix_wf_step_run_run_order', 'workflow_step_runs', ['run_id', 'step_order'], unique=False)
    op.create_index('ix_wf_step_run_status', 'workflow_step_runs', ['run_id', 'status'], unique=False)

    # Scheduled Jobs
    op.create_table('scheduled_jobs',
        sa.Column('id', sa.String(length=36), nullable=False),
        sa.Column('company_id', sa.String(length=36), nullable=False),
        sa.Column('workflow_id', sa.String(length=36), nullable=False),
        sa.Column('name', sa.String(length=200), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('cron_expression', sa.String(length=100), nullable=False),
        sa.Column('next_run_at', sa.DateTime(), nullable=True),
        sa.Column('last_run_at', sa.DateTime(), nullable=True),
        sa.Column('last_run_status', sa.String(length=30), nullable=True),
        sa.Column('last_run_id', sa.String(length=36), nullable=True),
        sa.Column('is_enabled', sa.Boolean(), nullable=True),
        sa.Column('max_retries', sa.Integer(), nullable=True),
        sa.Column('timeout_seconds', sa.Integer(), nullable=True),
        sa.Column('created_by', sa.String(length=36), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['company_id'], ['companies.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['created_by'], ['users.id'], ondelete='SET NULL'),
        sa.ForeignKeyConstraint(['workflow_id'], ['workflow_definitions.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_scheduled_jobs_company_id'), 'scheduled_jobs', ['company_id'], unique=False)
    op.create_index(op.f('ix_scheduled_jobs_workflow_id'), 'scheduled_jobs', ['workflow_id'], unique=False)
    op.create_index('ix_sched_job_company_enabled', 'scheduled_jobs', ['company_id', 'is_enabled'], unique=False)
    op.create_index('ix_sched_job_next_run', 'scheduled_jobs', ['next_run_at', 'is_enabled'], unique=False)


def downgrade() -> None:
    op.drop_table('scheduled_jobs')
    op.drop_table('workflow_step_runs')
    op.drop_table('workflow_runs')
    op.drop_table('workflow_steps')
    op.drop_table('workflow_definitions')
