import uuid
import json
from datetime import datetime, timezone, timedelta
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.ai import AIApproval
from app.models.identity import AuditLog
from app.ai.schemas.approval import ApprovalCreate, ApprovalAction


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
        expires_in_hours: int = 24
    ) -> AIApproval:
        create_payload = ApprovalCreate(
            execution_id=execution_id,
            requesting_agent_id=requesting_agent_id,
            action_type=action_type,
            action_description=action_description,
            payload_json=json.dumps(payload),
            risk_level=risk_level,
            expires_in_hours=expires_in_hours
        )
        return cls.create_approval(db, company_id, requesting_user_id, create_payload)

    @staticmethod
    def create_approval(
        db: Session,
        company_id: str,
        user_id: str,
        payload: ApprovalCreate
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
            expires_at=expires
        )
        db.add(app)
        db.flush()

        db.add(AuditLog(
            user_id=user_id,
            action=f"AI_APPROVAL_REQUESTED_{payload.action_type}",
            entity_type="ai_approval",
            entity_id=app.id,
            details=payload.action_description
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
                AIApproval.expires_at > now
            )
            .order_by(AIApproval.created_at.desc())
            .all()
        )

    @staticmethod
    def action_approval(
        db: Session,
        approval_id: str,
        reviewer_id: str,
        payload: ApprovalAction
    ) -> AIApproval:
        app = db.query(AIApproval).filter(AIApproval.id == approval_id).first()
        if not app:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Approval request not found")
        
        if app.status != "PENDING":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Approval is already {app.status}")
        
        exp = app.expires_at.replace(tzinfo=None) if app.expires_at.tzinfo else app.expires_at
        now = datetime.now(timezone.utc).replace(tzinfo=None)
        if exp < now:
            app.status = "EXPIRED"
            db.commit()
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Approval request has expired")

        # An agent cannot approve its own action
        app.status = payload.status.upper()
        app.reviewed_by = reviewer_id
        app.reviewed_at = datetime.now(timezone.utc)
        app.review_comments = payload.review_comments

        db.add(AuditLog(
            user_id=reviewer_id,
            action=f"AI_APPROVAL_{app.status}",
            entity_type="ai_approval",
            entity_id=app.id,
            details=payload.review_comments or ""
        ))
        db.commit()
        db.refresh(app)
        return app
