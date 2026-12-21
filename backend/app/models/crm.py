from datetime import datetime, date
from sqlalchemy import Column, String, DateTime, Date, Boolean, ForeignKey, Text, Integer, Numeric
from sqlalchemy.orm import relationship
from app.database.session import Base
from app.models.core import generate_uuid, utc_now

class LeadSource(Base):
    __tablename__ = "lead_sources"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    description = Column(String(255), nullable=True)

class SalesPipeline(Base):
    __tablename__ = "sales_pipelines"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    is_default = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utc_now)

    stages = relationship("PipelineStage", back_populates="pipeline", order_by="PipelineStage.order_index", cascade="all, delete-orphan")

class PipelineStage(Base):
    __tablename__ = "pipeline_stages"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    pipeline_id = Column(String(36), ForeignKey("sales_pipelines.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    order_index = Column(Integer, nullable=False, default=0)
    is_won = Column(Boolean, default=False)
    is_lost = Column(Boolean, default=False)
    probability = Column(Integer, default=10)

    pipeline = relationship("SalesPipeline", back_populates="stages")

class Lead(Base):
    __tablename__ = "leads"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    lead_code = Column(String(30), unique=True, nullable=True, index=True)
    profile_details = Column(Text, nullable=True)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    source_id = Column(String(36), ForeignKey("lead_sources.id", ondelete="SET NULL"), nullable=True)
    pipeline_id = Column(String(36), ForeignKey("sales_pipelines.id", ondelete="SET NULL"), nullable=True)
    stage_id = Column(String(36), ForeignKey("pipeline_stages.id", ondelete="SET NULL"), nullable=True)
    assigned_to = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True)

    business_name = Column(String(150), nullable=False, index=True)
    contact_person = Column(String(100), nullable=False)
    original_source = Column(String(100), nullable=True)
    utm_source = Column(String(100), nullable=True)
    utm_medium = Column(String(100), nullable=True)
    utm_campaign = Column(String(150), nullable=True)
    utm_term = Column(String(100), nullable=True)
    utm_content = Column(String(100), nullable=True)
    instagram_url = Column(String(255), nullable=True)
    facebook_url = Column(String(255), nullable=True)
    linkedin_url = Column(String(255), nullable=True)
    youtube_url = Column(String(255), nullable=True)
    website_url = Column(String(255), nullable=True)
    lost_reason = Column(String(150), nullable=True)
    lost_date = Column(DateTime, nullable=True)
    lost_competitor = Column(String(150), nullable=True)
    lost_deal_value = Column(Numeric(12, 2), nullable=True)
    can_reapproach = Column(Boolean, nullable=True)
    reapproach_date = Column(DateTime, nullable=True)
    future_category = Column(String(150), nullable=True)
    future_notes = Column(Text, nullable=True)
    email = Column(String(100), nullable=True, index=True)
    phone = Column(String(30), nullable=True)
    industry = Column(String(100), nullable=True)
    location = Column(String(150), nullable=True)
    requirements = Column(Text, nullable=True)
    estimated_value = Column(Numeric(14, 2), default=0)
    priority = Column(String(20), default="Medium")  # Low, Medium, High, Urgent
    score = Column(Integer, default=0)
    status = Column(String(30), default="Active")  # Active, Converted, Lost, Archived
    next_followup_at = Column(DateTime, nullable=True)
    is_archived = Column(Boolean, default=False)

    created_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    stage = relationship("PipelineStage")
    activities = relationship("LeadActivity", back_populates="lead", cascade="all, delete-orphan")
    followups = relationship("LeadFollowUp", back_populates="lead", cascade="all, delete-orphan")

class LeadActivity(Base):
    __tablename__ = "lead_activities"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    lead_id = Column(String(36), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    activity_type = Column(String(50), nullable=False)  # Call, Email, Meeting, StageChange, Note
    summary = Column(String(255), nullable=False)
    details = Column(Text, nullable=True)
    created_at = Column(DateTime, default=utc_now)

    lead = relationship("Lead", back_populates="activities")

class LeadFollowUp(Base):
    __tablename__ = "lead_followups"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    lead_id = Column(String(36), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True)
    assigned_to = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    scheduled_at = Column(DateTime, nullable=False)
    status = Column(String(30), default="Pending")  # Pending, Completed, Cancelled
    notes = Column(Text, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    lead = relationship("Lead", back_populates="followups")

class Client(Base):
    __tablename__ = "clients"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    lead_id = Column(String(36), ForeignKey("leads.id", ondelete="SET NULL"), nullable=True, unique=True)
    name = Column(String(150), nullable=False, index=True)
    industry = Column(String(100), nullable=True)
    email = Column(String(100), nullable=True, index=True)
    phone = Column(String(30), nullable=True)
    address = Column(Text, nullable=True)
    account_manager_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    converted_at = Column(DateTime, default=utc_now)
    total_deal_value = Column(Numeric(14, 2), default=0)
    status = Column(String(30), default="Active")
    created_at = Column(DateTime, default=utc_now)

    contacts = relationship("ClientContact", back_populates="client", cascade="all, delete-orphan")
    contracts = relationship("Contract", back_populates="client", cascade="all, delete-orphan")

class ClientContact(Base):
    __tablename__ = "client_contacts"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    client_id = Column(String(36), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(100), nullable=False)
    email = Column(String(100), nullable=True)
    phone = Column(String(30), nullable=True)
    designation = Column(String(100), nullable=True)
    is_primary = Column(Boolean, default=True)

    client = relationship("Client", back_populates="contacts")

class Deal(Base):
    __tablename__ = "deals"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    company_id = Column(String(36), ForeignKey("companies.id", ondelete="CASCADE"), nullable=False)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    lead_id = Column(String(36), ForeignKey("leads.id", ondelete="SET NULL"), nullable=True)
    client_id = Column(String(36), ForeignKey("clients.id", ondelete="SET NULL"), nullable=True)
    pipeline_id = Column(String(36), ForeignKey("sales_pipelines.id", ondelete="SET NULL"), nullable=True)
    stage_id = Column(String(36), ForeignKey("pipeline_stages.id", ondelete="SET NULL"), nullable=True)
    owner_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    title = Column(String(150), nullable=False)
    value = Column(Numeric(14, 2), default=0)
    expected_close_date = Column(Date, nullable=True)
    status = Column(String(30), default="Open")  # Open, Won, Lost
    closed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=utc_now)

    stage = relationship("PipelineStage")

class Contract(Base):
    __tablename__ = "contracts"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    client_id = Column(String(36), ForeignKey("clients.id", ondelete="CASCADE"), nullable=False)
    deal_id = Column(String(36), ForeignKey("deals.id", ondelete="SET NULL"), nullable=True)
    title = Column(String(150), nullable=False)
    value = Column(Numeric(14, 2), default=0)
    start_date = Column(Date, nullable=True)
    end_date = Column(Date, nullable=True)
    status = Column(String(30), default="Active")

    client = relationship("Client", back_populates="contracts")

class SalesNote(Base):
    __tablename__ = "sales_notes"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    lead_id = Column(String(36), ForeignKey("leads.id", ondelete="CASCADE"), nullable=True)
    deal_id = Column(String(36), ForeignKey("deals.id", ondelete="CASCADE"), nullable=True)
    client_id = Column(String(36), ForeignKey("clients.id", ondelete="CASCADE"), nullable=True)
    user_id = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=utc_now)


class LeadMeeting(Base):
    __tablename__ = "lead_meetings"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    lead_id = Column(String(36), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    meeting_mode = Column(String(40), default="Video", nullable=False)
    meeting_date = Column(DateTime, nullable=False)
    location = Column(String(255), nullable=True)
    online_link = Column(String(255), nullable=True)
    agenda = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    outcome = Column(String(100), nullable=True)
    next_action = Column(String(255), nullable=True)
    status = Column(String(40), default="Scheduled", nullable=False)
    calendar_event_id = Column(String(36), ForeignKey("calendar_events.id", ondelete="SET NULL"), nullable=True)
    created_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utc_now)


class LeadProposal(Base):
    __tablename__ = "lead_proposals"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    lead_id = Column(String(36), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(String(36), ForeignKey("clients.id", ondelete="SET NULL"), nullable=True, index=True)
    service_name = Column(String(150), nullable=False)
    package_name = Column(String(150), nullable=True)
    quotation_amount = Column(Numeric(12, 2), default=0, nullable=False)
    discount = Column(Numeric(12, 2), default=0, nullable=False)
    tax = Column(Numeric(12, 2), default=0, nullable=False)
    final_amount = Column(Numeric(12, 2), default=0, nullable=False)
    valid_until = Column(DateTime, nullable=True)
    status = Column(String(40), default="Draft", nullable=False)
    approval_status = Column(String(40), default="Pending", nullable=False)
    created_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utc_now)


class CrmSegment(Base):
    __tablename__ = "crm_segments"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(150), nullable=False)
    description = Column(Text, nullable=True)
    filters_json = Column(Text, default="{}", nullable=False)
    branch_id = Column(String(36), ForeignKey("branches.id", ondelete="SET NULL"), nullable=True, index=True)
    created_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utc_now)


class LeadDocument(Base):
    __tablename__ = "lead_documents"

    id = Column(String(36), primary_key=True, default=generate_uuid)
    lead_id = Column(String(36), ForeignKey("leads.id", ondelete="CASCADE"), nullable=False, index=True)
    client_id = Column(String(36), ForeignKey("clients.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(200), nullable=False)
    category = Column(String(60), default="General", nullable=False)
    file_name = Column(String(255), nullable=False)
    file_url = Column(String(500), nullable=False)
    file_size = Column(Integer, nullable=True)
    mime_type = Column(String(120), nullable=True)
    notes = Column(Text, nullable=True)
    uploaded_by = Column(String(36), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=utc_now)
