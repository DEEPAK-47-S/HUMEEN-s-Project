import uuid
import json
import time
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.ai import AIApproval, AIAgentExecution, AIToolExecution
from app.models.identity import AuditLog, User
from app.middleware.auth_middleware import get_user_roles
from app.ai.schemas.approval import ApprovalCreate, ApprovalAction
from app.ai.context import AIExecutionContext
from app.ai.policies import FOUNDER_ROLES
from app.ai.tools import APPROVED_LEVEL_B_EXECUTORS, execute_tool


VALID_APPROVAL_DECISIONS = {"APPROVED", "REJECTED"}


class ApprovalService:
    @classmethod
    def create_approval_request(
        cls,
        db: Session,
        company_id: str,
        execution_id: str,
        requesting_agent_id: str,
        requesting_user_id: str,
        action_type: str,
        action_description: str,
        payload: Dict[str, Any],
        risk_level: str = "HIGH",
        expires_in_hours: int = 24,
    ) -> AIApproval:
        create_payload = ApprovalCreate(
            execution_id=execution_id,
            requesting_agent_id=requesting_agent_id,
            action_type=action_type,
            action_description=action_description,
            payload_json=json.dumps(payload),
            risk_level=risk_level,
            expires_in_hours=expires_in_hours,
        )
        return cls.create_approval(db, company_id, requesting_user_id, create_payload)

    @staticmethod
    def create_approval(
        db: Session,
        company_id: str,
        user_id: str,
        payload: ApprovalCreate,
    ) -> AIApproval:
        expires = datetime.now(timezone.utc) + timedelta(hours=payload.expires_in_hours)
        app = AIApproval(
            id=str(uuid.uuid4()),
            company_id=company_id,
            execution_id=payload.execution_id,
            requesting_agent_id=payload.requesting_agent_id,
            requesting_user_id=user_id,
            action_type=payload.action_type,
            action_description=payload.action_description,
            payload_json=payload.payload_json,
            risk_level=payload.risk_level,
            status="PENDING",
            expires_at=expires,
        )
        db.add(app)
        db.flush()

        db.add(AuditLog(
            user_id=user_id,
            action=f"AI_APPROVAL_REQUESTED_{payload.action_type}",
            entity_type="ai_approval",
            entity_id=app.id,
            details=payload.action_description,
        ))
        db.commit()
        db.refresh(app)
        return app

    @staticmethod
    def list_pending_approvals(db: Session, company_id: str) -> List[AIApproval]:
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        return (
            db.query(AIApproval)
            .filter(
                AIApproval.company_id == company_id,
                AIApproval.status == "PENDING",
                AIApproval.expires_at > now,
            )
            .order_by(AIApproval.created_at.desc())
            .all()
        )

    @staticmethod
    def action_approval(
        db: Session,
        approval_id: str,
        reviewer_id: str,
        payload: ApprovalAction,
        company_id: Optional[str] = None,
    ) -> AIApproval:
        """
        Level B governance approval workflow:
        PENDING -> REJECTED | (APPROVED -> EXECUTING -> EXECUTED | FAILED)
        - Verifies reviewer role is Founder/Super Admin.
        - Verifies company scope match when provided.
        - Enforces self-approval prevention (requesting_user_id != reviewer_id).
        - Validates status decision strictly in {'APPROVED', 'REJECTED'}.
        - Executes strictly the persisted allowlisted tool payload, never arbitrary code.
        """
        decision = (payload.status or "").strip().upper()
        if decision not in VALID_APPROVAL_DECISIONS:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid approval decision '{payload.status}'. Must be APPROVED or REJECTED.",
            )

        reviewer = db.query(User).filter(User.id == reviewer_id, User.is_active == True).first()
        if not reviewer:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Reviewer account is inactive or missing.")
        reviewer_roles = get_user_roles(reviewer, db)
        if not (set(reviewer_roles) & FOUNDER_ROLES):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only authorized Founders or Super Admins may review AI approvals.",
            )

        query = db.query(AIApproval).filter(AIApproval.id == approval_id)
        if company_id:
            query = query.filter(AIApproval.company_id == company_id)
        app = query.with_for_update().first()
        if not app:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval request not found")

        if app.status != "PENDING":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Approval is already {app.status} and cannot be re-processed.",
            )

        exp = app.expires_at.replace(tzinfo=None) if app.expires_at.tzinfo else app.expires_at
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if exp < now:
            app.status = "EXPIRED"
            db.add(AuditLog(
                user_id=reviewer_id,
                action="AI_APPROVAL_EXPIRED",
                entity_type="ai_approval",
                entity_id=app.id,
                details="Approval expired before review.",
            ))
            db.commit()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Approval request has expired")

        # Prevent self-approval in code
        if decision == "APPROVED" and app.requesting_user_id == reviewer_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Self-approval violation: Requester cannot approve their own AI action request.",
            )

        app.reviewed_by = reviewer_id
        app.reviewed_at = datetime.now(timezone.utc)
        app.review_comments = payload.review_comments

        parent_exec = db.query(AIAgentExecution).filter(AIAgentExecution.id == app.execution_id).first()

        if decision == "REJECTED":
            app.status = "REJECTED"
            db.add(AuditLog(
                user_id=reviewer_id,
                action="AI_APPROVAL_REJECTED",
                entity_type="ai_approval",
                entity_id=app.id,
                details=payload.review_comments or "Rejected by reviewer",
            ))
            if parent_exec and parent_exec.status == "WAITING_APPROVAL":
                parent_exec.status = "REJECTED"
                parent_exec.output = f"Action rejected by reviewer: {payload.review_comments or 'Rejected'}"
                parent_exec.completed_at = datetime.now(timezone.utc)
            db.commit()
            db.refresh(app)
            return app

        # decision == "APPROVED": APPROVED -> EXECUTING -> EXECUTED | FAILED
        app.status = "APPROVED"
        db.add(AuditLog(
            user_id=reviewer_id,
            action="AI_APPROVAL_APPROVED",
            entity_type="ai_approval",
            entity_id=app.id,
            details=payload.review_comments or "Approved by Founder",
        ))
        db.flush()

        app.status = "EXECUTING"
        db.add(AuditLog(
            user_id=reviewer_id,
            action="AI_APPROVAL_EXECUTING",
            entity_type="ai_approval",
            entity_id=app.id,
            details=f"Executing allowlisted action '{app.action_type}'",
        ))
        db.commit()

        t0 = time.time()
        try:
            persisted = json.loads(app.payload_json or "{}")
            tool_name = persisted.get("tool_name")
            args = persisted.get("args") or {}

            if not tool_name or tool_name not in APPROVED_LEVEL_B_EXECUTORS:
                raise ValueError(
                    f"Action tool '{tool_name or app.action_type}' is NOT_IMPLEMENTED or not in approved execution allowlist."
                )

            requester = db.query(User).filter(User.id == app.requesting_user_id).first()
            requester_roles = get_user_roles(requester, db) if requester else []
            requester_is_founder = bool(set(requester_roles) & FOUNDER_ROLES)
            reviewer_is_founder = bool(set(reviewer_roles) & FOUNDER_ROLES)
            branch_scope = persisted.get("branch_scope")
            if branch_scope is None and not requester_is_founder and requester:
                branch_scope = requester.default_branch_id

            exec_ctx = AIExecutionContext(
                user=reviewer,
                company_id=app.company_id,
                branch_scope=None if requester_is_founder else branch_scope,
                is_founder=reviewer_is_founder,
                user_roles=reviewer_roles,
                execution_id=app.execution_id,
                db=db,
                allow_approved_level_b=True,
            )

            # Bound non-founder requester scope onto branch_id if missing so Founder approval preserves requested branch
            if not requester_is_founder and branch_scope and "branch_id" not in args:
                # Re-validate branch boundary for tools accepting branch_id
                if tool_name in {"create_deal", "create_project"}:
                    args["branch_id"] = branch_scope

            result = execute_tool(tool_name=tool_name, args=args, context=exec_ctx)
            dur = int((time.time() - t0) * 1000)

            app.status = "EXECUTED"
            app.execution_result = json.dumps(result, default=str)

            if parent_exec:
                db.add(AIToolExecution(
                    id=str(uuid.uuid4()),
                    execution_id=parent_exec.id,
                    agent_id=app.requesting_agent_id,
                    tool_name=tool_name,
                    input_args_json=json.dumps(args, default=str),
                    output_result_json=app.execution_result,
                    status="SUCCESS",
                    execution_policy="LEVEL_B_APPROVED",
                    duration_ms=dur,
                ))
                if parent_exec.status == "WAITING_APPROVAL":
                    parent_exec.status = "COMPLETED"
                    parent_exec.output = f"Approved action '{tool_name}' executed successfully: {app.execution_result}"
                    parent_exec.tool_calls_count = (parent_exec.tool_calls_count or 0) + 1
                    parent_exec.completed_at = datetime.now(timezone.utc)

            db.add(AuditLog(
                user_id=reviewer_id,
                action="AI_APPROVAL_EXECUTED",
                entity_type="ai_approval",
                entity_id=app.id,
                details=f"Executed {tool_name} cleanly",
            ))
            db.commit()
            db.refresh(app)
            return app

        except Exception as ex:
            db.rollback()
            app = db.query(AIApproval).filter(AIApproval.id == approval_id).first()
            dur = int((time.time() - t0) * 1000)
            err_payload = json.dumps({"error": str(ex)})
            if app:
                app.status = "FAILED"
                app.execution_result = err_payload
                parent_exec = db.query(AIAgentExecution).filter(AIAgentExecution.id == app.execution_id).first()
                if parent_exec:
                    db.add(AIToolExecution(
                        id=str(uuid.uuid4()),
                        execution_id=parent_exec.id,
                        agent_id=app.requesting_agent_id,
                        tool_name=app.action_type,
                        input_args_json=app.payload_json,
                        error=str(ex),
                        status="FAILED",
                        execution_policy="LEVEL_B_APPROVED",
                        duration_ms=dur,
                    ))
                    parent_exec.status = "FAILED"
                    parent_exec.error_message = str(ex)
                    parent_exec.completed_at = datetime.now(timezone.utc)
                db.add(AuditLog(
                    user_id=reviewer_id,
                    action="AI_APPROVAL_FAILED",
                    entity_type="ai_approval",
                    entity_id=app.id,
                    details=str(ex),
                ))
                db.commit()
                db.refresh(app)
            return app
