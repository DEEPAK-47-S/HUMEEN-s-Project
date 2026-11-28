import os
import uuid
from datetime import datetime, timezone, timedelta

# Ensure connection to MySQL humeen_prod
os.environ["DATABASE_URL"] = "mysql+pymysql://humeen_app:HumeenAppPass2026!@127.0.0.1:3306/humeen_prod"

from app.database.session import SessionLocal, get_database_status
from app.models.core import Company, Branch
from app.models.identity import User, Role, UserRole
from app.models.workflow import WorkflowDefinition, WorkflowStep, WorkflowRun, WorkflowStepRun, ScheduledJob
from app.ai.workflow_engine import WorkflowEngine
from app.ai.workflow_scheduler import WorkflowScheduler
from app.ai.context import AIExecutionContext
from app.tasks.worker import get_redis_celery_status, health_ping

def run_verification():
    print("=== HUMEEN OS LIVE INFRASTRUCTURE VERIFICATION ===")
    
    # 1. Database Status
    db_status = get_database_status()
    assert db_status["connected"] is True
    assert db_status["dialect"] == "mysql"
    print(f"[OK] MySQL 8.4 Connected: {db_status['database']} ({db_status['tables_count']} tables, latency: {db_status['latency_ms']}ms)")
    
    # 2. Redis and Celery Status
    rc_status = get_redis_celery_status()
    assert rc_status["status"] == "OPERATIONAL"
    assert rc_status["redis_connected"] is True
    print(f"[OK] Redis 7/8 Connected: {rc_status['broker_url']} (latency: {rc_status['latency_ms']}ms)")
    
    # Celery Ping
    ping_res = health_ping.delay().get(timeout=3.0)
    assert ping_res["status"] == "ok"
    print(f"[OK] Celery Worker Active: ping returned {ping_res['status']} at {ping_res['timestamp']}")
    
    # 3. Seed minimal organization in MySQL for live test
    db = SessionLocal()
    try:
        comp_id = str(uuid.uuid4())
        branch_id = str(uuid.uuid4())
        founder_id = str(uuid.uuid4())
        role_id = str(uuid.uuid4())
        
        comp = Company(id=comp_id, name="Humeen Live Corp", code=f"HLC_{uuid.uuid4().hex[:4]}")
        db.add(comp)
        db.flush()
        
        branch = Branch(id=branch_id, company_id=comp_id, name="Chennai HQ", code="CHN")
        db.add(branch)
        db.flush()
        
        founder_user = User(
            id=founder_id,
            email=f"founder_{uuid.uuid4().hex[:4]}@humeen.com",
            password_hash="hashed_pw",
            is_active=True,
            default_branch_id=branch_id
        )
        db.add(founder_user)
        
        role = db.query(Role).filter(Role.name == "Founder").first()
        if not role:
            role = Role(id=role_id, name="Founder", description="Founder / Owner")
            db.add(role)
            db.flush()
        
        ur = UserRole(user_id=founder_id, role_id=role.id)
        db.add(ur)
        db.commit()
        print(f"[OK] Seeded test organization: Company={comp_id}, User={founder_id}")
        
        # 4. Create and execute a real workflow in MySQL using WorkflowEngine
        wf = WorkflowEngine.create_workflow(
            db=db,
            company_id=comp_id,
            user_id=founder_id,
            name="Daily Live System Health Check",
            description="Autonomous health and metrics aggregation workflow",
            trigger_type="SCHEDULED",
            category="OPERATIONS",
            priority="HIGH"
        )
        
        step1 = WorkflowEngine.add_step(
            db=db,
            workflow_id=wf.id,
            name="Check Pipeline Summary",
            agent_id="crm_specialist",
            tool_name="get_pipeline_summary",
            step_order=1,
            execution_level="LEVEL_A",
            is_parallel_safe=True
        )
        
        # Activate workflow
        wf = WorkflowEngine.activate_workflow(db, wf.id)
        print(f"[OK] Created and activated WorkflowDefinition '{wf.name}' (Status: {wf.status})")
        
        # 5. Create a ScheduledJob in MySQL
        job_id = str(uuid.uuid4())
        job = ScheduledJob(
            id=job_id,
            company_id=comp_id,
            workflow_id=wf.id,
            name="Morning Health Check Job",
            cron_expression="0 9 * * 1-5",
            is_enabled=True,
            next_run_at=datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(minutes=5)
        )
        db.add(job)
        db.commit()
        print(f"[OK] Created ScheduledJob '{job_id}'")
        
        # 6. Verify Scheduler detects due jobs
        due_jobs = WorkflowScheduler.get_due_jobs(db)
        assert any(j.id == job_id for j in due_jobs)
        print(f"[OK] WorkflowScheduler detected due job '{job_id}'")
        
        # 7. Execute workflow via WorkflowEngine
        ctx = AIExecutionContext(
            user=founder_user,
            company_id=comp_id,
            branch_scope=None,
            is_founder=True,
            user_roles=["Founder", "Super Admin"],
            db=db
        )
        
        run = WorkflowEngine.start_run(
            db=db,
            workflow_id=wf.id,
            context=ctx,
            trigger_type="SCHEDULED",
            idempotency_key=f"idemp_{uuid.uuid4().hex[:6]}"
        )
        print(f"[OK] Workflow Run Started: ID={run.id}, Status={run.status}")
        
        executed_run = WorkflowEngine.execute_run(db=db, run_id=run.id, context=ctx)
        print(f"[OK] Workflow Run Executed: ID={executed_run.id}, Status={executed_run.status}")
        assert executed_run.status == "COMPLETED"
        
        # 8. Verify execution records in MySQL
        step_runs = db.query(WorkflowStepRun).filter(WorkflowStepRun.run_id == run.id).all()
        assert len(step_runs) == 1
        assert step_runs[0].status == "COMPLETED"
        print(f"[OK] WorkflowStepRun verified in MySQL: Tool={step1.tool_name}, Status={step_runs[0].status}")
        
        # Mark scheduled job completed
        WorkflowScheduler.mark_job_completed(db, job, run.status)
        print(f"[OK] ScheduledJob status updated to '{job.last_run_status}'")
        
    finally:
        db.close()
        
    print("=== ALL LIVE MYSQL & REDIS VERIFICATIONS PASSED 100% ===")

if __name__ == "__main__":
    run_verification()
