import sys
import os
import uuid
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from fastapi.testclient import TestClient
from app.database.session import engine, Base
import app.models  # noqa: F401
from app.main import app

# Ensure all Phase 2 tables exist
Base.metadata.create_all(bind=engine)
client = TestClient(app)

def _login(email: str, password: str) -> str:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, f"Login failed for {email}: {res.text}"
    return res.json()["access_token"]

def test_phase2_crm_and_projects_workflow():
    founder_token = _login("founder@humeen.com", "founder12345")
    chn_token = _login("kavitha.r@humeen.com", "humeen12345")
    f_headers = {"Authorization": f"Bearer {founder_token}"}

    # Get branches
    branches = client.get("/api/v1/branches", headers=f_headers).json()
    chn = next(b for b in branches if b["code"] == "CHN")
    cbe = next(b for b in branches if b["code"] == "CBE")

    # 1. Pipeline has 8 stages
    pipe_res = client.get("/api/v1/crm/pipeline", headers=f_headers)
    assert pipe_res.status_code == 200
    stages = pipe_res.json()["stages"]
    assert len(stages) >= 8
    stage_names = [s["name"] for s in stages]
    assert "New Lead" in stage_names and "Won" in stage_names and "Lost" in stage_names

    # 2. Create Lead in Coimbatore
    unique_suffix = uuid.uuid4().hex[:6]
    lead_res = client.post("/api/v1/crm/leads", headers=f_headers, json={
        "branch_id": cbe["id"],
        "business_name": f"Coimbatore Textiles {unique_suffix}",
        "contact_person": "Arun Kumar",
        "email": f"arun.{unique_suffix}@cbetex.in",
        "estimated_value": 250000,
        "priority": "High"
    })
    assert lead_res.status_code == 200
    lead = lead_res.json()

    # 3. Chennai employee cannot see Coimbatore lead (Branch Isolation)
    chn_leads = client.get("/api/v1/crm/leads", headers={"Authorization": f"Bearer {chn_token}"}).json()
    assert not any(l["id"] == lead["id"] for l in chn_leads)

    # 4. Move Lead Stage to Proposal Sent
    proposal_stage = next(s for s in stages if s["name"] == "Proposal Sent")
    move_res = client.post(
        f"/api/v1/crm/leads/{lead['id']}/move-stage",
        headers=f_headers,
        json={"stage_id": proposal_stage["id"], "notes": "Sent Q4 ERP proposal"}
    )
    assert move_res.status_code == 200
    assert move_res.json()["stage_id"] == proposal_stage["id"]

    # 5. Convert Lead to Client & Verify Duplicate Prevention
    conv_res = client.post(f"/api/v1/crm/leads/{lead['id']}/convert", headers=f_headers)
    assert conv_res.status_code == 200
    converted_client = conv_res.json()
    assert converted_client["name"] == lead["business_name"]

    dup_res = client.post(f"/api/v1/crm/leads/{lead['id']}/convert", headers=f_headers)
    assert dup_res.status_code == 409

    # 6. Create Project linked to Client
    proj_res = client.post("/api/v1/projects", headers=f_headers, json={
        "branch_id": cbe["id"],
        "client_id": converted_client["id"],
        "name": f"ERP Rollout {unique_suffix}",
        "code": f"ERP-{unique_suffix}",
        "budget": 250000,
        "start_date": "2026-11-27",
        "deadline": "2026-12-31"
    })
    assert proj_res.status_code == 200
    project = proj_res.json()

    # 7. Create Tasks, Dependencies & Kanban Persistence
    t1 = client.post(f"/api/v1/projects/{project['id']}/tasks", headers=f_headers, json={
        "title": "Database Schema Setup",
        "priority": "High",
        "estimated_hours": 10
    }).json()
    t2 = client.post(f"/api/v1/projects/{project['id']}/tasks", headers=f_headers, json={
        "title": "API Integration",
        "priority": "Medium",
        "estimated_hours": 16
    }).json()

    # Add dependency t2 -> t1, reject circular t1 -> t2
    dep_ok = client.post(f"/api/v1/tasks/{t2['id']}/dependencies", headers=f_headers, json={"depends_on_task_id": t1["id"]})
    assert dep_ok.status_code == 200
    dep_circ = client.post(f"/api/v1/tasks/{t1['id']}/dependencies", headers=f_headers, json={"depends_on_task_id": t2["id"]})
    assert dep_circ.status_code == 400

    # Kanban move t1 -> Completed
    upd = client.patch(f"/api/v1/tasks/{t1['id']}", headers=f_headers, json={"status": "Completed"})
    assert upd.status_code == 200
    assert upd.json()["completion_pct"] == 100

    # 8. Gantt Data
    gantt_res = client.get(f"/api/v1/projects/{project['id']}/gantt", headers=f_headers)
    assert gantt_res.status_code == 200
    assert len(gantt_res.json()["tasks"]) == 2
    assert len(gantt_res.json()["dependencies"]) == 1

    # 9. Daily Work Report (Employee submits, Founder reviews)
    dwr_res = client.post("/api/v1/work-reports", headers={"Authorization": f"Bearer {chn_token}"}, json={
        "completed_tasks": "Completed Phase 2 UI components",
        "wip_tasks": "Integration tests",
        "hours_worked": 8.0,
        "tomorrows_plan": "Phase 3 HRMS"
    })
    assert dwr_res.status_code == 200
    dwr = dwr_res.json()

    rev_res = client.patch(f"/api/v1/work-reports/{dwr['id']}/review", headers=f_headers, json={
        "manager_status": "Reviewed",
        "manager_comment": "Verified and approved"
    })
    assert rev_res.status_code == 200
    assert rev_res.json()["manager_status"] == "Reviewed"

    print("✅ Phase 2 CRM & Project Management Integration Tests Passed!")

if __name__ == "__main__":
    test_phase2_crm_and_projects_workflow()
