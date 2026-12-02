from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Dict, Any, List
import uuid

from app.database.session import get_db
from app.middleware.auth_middleware import get_current_user, require_roles
from app.models.identity import User, AuditLog

router = APIRouter()

_WORKFLOWS: Dict[str, Dict[str, Any]] = {}
_EXECUTIONS: Dict[str, Dict[str, Any]] = {}


@router.get("/workflows", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Branch Manager", "Sales Manager", "HR Manager", "Finance Manager", "Project Manager"]))])
def list_workflows():
    return list(_WORKFLOWS.values())


@router.post("/workflows", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Branch Manager"]))])
def create_workflow(payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    wid = str(uuid.uuid4())
    wf = {
        "id": wid,
        "name": payload.get("name", "Untitled Workflow"),
        "trigger_event": payload.get("trigger_event", "lead.created"),
        "condition": payload.get("condition", {}),
        "action": payload.get("action", "mock_notify"),
        "requires_approval": bool(payload.get("requires_approval", False)),
        "max_retries": int(payload.get("max_retries", 3)),
        "status": "active",
        "created_by": current_user.id,
    }
    _WORKFLOWS[wid] = wf
    db.add(AuditLog(user_id=current_user.id, action="AUTOMATION_CREATE", resource_type="Workflow", resource_id=wid))
    db.commit()
    return wf


@router.post("/workflows/{workflow_id}/pause", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Branch Manager"]))])
def pause_workflow(workflow_id: str):
    if workflow_id not in _WORKFLOWS:
        raise HTTPException(status_code=404, detail="Workflow not found")
    _WORKFLOWS[workflow_id]["status"] = "paused"
    return _WORKFLOWS[workflow_id]


@router.post("/workflows/{workflow_id}/resume", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Branch Manager"]))])
def resume_workflow(workflow_id: str):
    if workflow_id not in _WORKFLOWS:
        raise HTTPException(status_code=404, detail="Workflow not found")
    _WORKFLOWS[workflow_id]["status"] = "active"
    return _WORKFLOWS[workflow_id]


@router.post("/workflows/{workflow_id}/trigger", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Branch Manager", "Sales Manager", "HR Manager", "Finance Manager", "Project Manager"]))])
def trigger_workflow(workflow_id: str, payload: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    wf = _WORKFLOWS.get(workflow_id)
    if not wf:
        raise HTTPException(status_code=404, detail="Workflow not found")
    if wf["status"] == "paused":
        raise HTTPException(status_code=409, detail="Workflow is paused")
    idem = payload.get("idempotency_key")
    if idem and idem in _EXECUTIONS:
        return {"duplicate_skipped": True, "execution": _EXECUTIONS[idem]}
    dry_run = bool(payload.get("dry_run", False))
    exec_id = idem or str(uuid.uuid4())
    status = "dry_run" if dry_run else ("pending_approval" if wf["requires_approval"] else "completed_mock")
    rec = {"execution_id": exec_id, "workflow_id": workflow_id, "status": status, "dry_run": dry_run, "mock_delivery": True}
    _EXECUTIONS[exec_id] = rec
    db.add(AuditLog(user_id=current_user.id, action=f"AUTOMATION_TRIGGER:{status}", resource_type="Workflow", resource_id=workflow_id))
    db.commit()
    return rec


@router.get("/executions", dependencies=[Depends(require_roles(["Founder", "Super Admin", "Branch Manager"]))])
def list_executions():
    return list(_EXECUTIONS.values())
