"""Shared canonical models: ProjectService, ProjectPhase, CalendarEvent, Notification."""

import uuid
from datetime import datetime, timezone
from sqlalchemy import Column, String, Integer, Boolean, DateTime, Text, ForeignKey, Numeric
from app.database.session import Base


def _uuid() -> str:
    return str(uuid.uuid4())


class ProjectService(Base):
    __tablename__ = "project_services"

    id = Column(String(36), primary_key=True, default=_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(String(36), ForeignKey("clients.id", ondelete="SET NULL"), nullable=True, index=True)
    department_id = Column(String(36), ForeignKey("departments.id", ondelete="SET NULL"), nullable=True)
    name = Column(String(200), nullable=False)
    scope = Column(Text, nullable=True)
    status = Column(String(50), default="ACTIVE", nullable=False)
    progress_pct = Column(Numeric(5, 2), default=0)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class ProjectPhase(Base):
    __tablename__ = "project_phases"

    id = Column(String(36), primary_key=True, default=_uuid)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    service_id = Column(String(36), ForeignKey("project_services.id", ondelete="SET NULL"), nullable=True, index=True)
    name = Column(String(150), nullable=False)
    sequence_order = Column(Integer, default=1)
    status = Column(String(50), default="PENDING", nullable=False)
    progress_pct = Column(Numeric(5, 2), default=0)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class CalendarEvent(Base):
    __tablename__ = "calendar_events"

    id = Column(String(36), primary_key=True, default=_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=True)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)
    project_id = Column(String(36), ForeignKey("projects.id", ondelete="SET NULL"), nullable=True, index=True)
    client_id = Column(String(36), ForeignKey("clients.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(255), nullable=False)
    event_type = Column(String(60), default="MEETING", nullable=False)
    start_at = Column(DateTime(timezone=True), nullable=False)
    end_at = Column(DateTime(timezone=True), nullable=True)
    visibility = Column(String(30), default="INTERNAL", nullable=False)  # INTERNAL | CLIENT_VISIBLE
    related_entity_type = Column(String(60), nullable=True)
    related_entity_id = Column(String(36), nullable=True)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(String(36), primary_key=True, default=_uuid)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type = Column(String(80), nullable=False)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=True)
    related_entity_type = Column(String(60), nullable=True)
    related_entity_id = Column(String(36), nullable=True)
    source_event_id = Column(String(100), nullable=True, unique=True)
    is_read = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=lambda: datetime.now(timezone.utc))
