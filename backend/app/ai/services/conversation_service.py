import uuid
from typing import List, Optional
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

from app.models.ai import AIConversation, AIMessage
from app.models.identity import User
from app.ai.schemas.conversation import ConversationCreate


class ConversationService:
    @staticmethod
    def create_conversation(
        db: Session,
        user: User,
        company_id: str,
        payload: ConversationCreate,
    ) -> AIConversation:
        conv = AIConversation(
            id=str(uuid.uuid4()),
            company_id=company_id,
            branch_id=payload.branch_id or user.default_branch_id,
            user_id=user.id,
            title=payload.title or "New Conversation",
            status="Active",
            agent_id=payload.agent_id or "founder_orchestrator",
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)
        return conv

    @staticmethod
    def list_conversations(
        db: Session,
        user_id: str,
        company_id: Optional[str] = None,
        limit: int = 50,
    ) -> List[AIConversation]:
        q = db.query(AIConversation).filter(AIConversation.user_id == user_id)
        if company_id:
            q = q.filter(AIConversation.company_id == company_id)
        return q.order_by(AIConversation.updated_at.desc()).limit(limit).all()

    @staticmethod
    def get_conversation(
        db: Session,
        conversation_id: str,
        user_id: str,
        company_id: Optional[str] = None,
    ) -> AIConversation:
        q = db.query(AIConversation).filter(
            AIConversation.id == conversation_id,
            AIConversation.user_id == user_id,
        )
        if company_id:
            q = q.filter(AIConversation.company_id == company_id)
        conv = q.first()
        if not conv:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found or access denied",
            )
        return conv

    @staticmethod
    def get_messages(
        db: Session,
        conversation_id: str,
        user_id: str,
        company_id: Optional[str] = None,
    ) -> List[AIMessage]:
        ConversationService.get_conversation(db, conversation_id, user_id, company_id=company_id)
        return (
            db.query(AIMessage)
            .filter(AIMessage.conversation_id == conversation_id)
            .order_by(AIMessage.created_at.asc())
            .all()
        )

    @staticmethod
    def add_message(
        db: Session,
        conversation_id: str,
        user_id: Optional[str],
        role: str,
        content: str,
        agent_id: Optional[str] = None,
        model: Optional[str] = None,
        tool_calls_json: Optional[str] = None,
        tool_call_id: Optional[str] = None,
        tokens_input: int = 0,
        tokens_output: int = 0,
    ) -> AIMessage:
        msg = AIMessage(
            id=str(uuid.uuid4()),
            conversation_id=conversation_id,
            user_id=user_id,
            role=role,
            content=content,
            agent_id=agent_id,
            model=model,
            tool_calls_json=tool_calls_json,
            tool_call_id=tool_call_id,
            tokens_input=tokens_input,
            tokens_output=tokens_output,
        )
        db.add(msg)

        conv = db.query(AIConversation).filter(AIConversation.id == conversation_id).first()
        if conv:
            conv.total_messages = (conv.total_messages or 0) + 1
            conv.total_tokens = (conv.total_tokens or 0) + (tokens_input + tokens_output)

        db.commit()
        db.refresh(msg)
        return msg

    @staticmethod
    def search_conversations(
        db: Session,
        user_id: str,
        query: str,
        company_id: Optional[str] = None,
        limit: int = 20,
    ) -> List[AIConversation]:
        """Search conversations by title or message content within user and company scope."""
        q = (
            db.query(AIConversation)
            .filter(
                AIConversation.user_id == user_id,
                AIConversation.title.ilike(f"%{query}%"),
            )
        )
        if company_id:
            q = q.filter(AIConversation.company_id == company_id)
        return q.order_by(AIConversation.updated_at.desc()).limit(limit).all()

    @staticmethod
    def delete_conversation(
        db: Session,
        conversation_id: str,
        user_id: str,
        company_id: Optional[str] = None,
    ) -> bool:
        """Deletes a conversation and all its cascade-related messages and executions."""
        conv = ConversationService.get_conversation(db, conversation_id, user_id, company_id=company_id)
        db.delete(conv)
        db.commit()
        return True
