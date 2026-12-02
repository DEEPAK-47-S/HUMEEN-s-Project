from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime, date
from decimal import Decimal

class PipelineStageResponse(BaseModel):
    id: str
    pipeline_id: str
    name: str
    order_index: int
    is_won: bool
    is_lost: bool
    probability: int

    class Config:
        from_attributes = True

class PipelineStageCreate(BaseModel):
    name: str
    order_index: int
    is_won: bool = False
    is_lost: bool = False
    probability: int = 10

class LeadCreate(BaseModel):
    branch_id: Optional[str] = None
    source_id: Optional[str] = None
    pipeline_id: Optional[str] = None
    stage_id: Optional[str] = None
    assigned_to: Optional[str] = None
    business_name: str
    contact_person: str
    email: Optional[str] = None
    phone: Optional[str] = None
    industry: Optional[str] = None
    location: Optional[str] = None
    requirements: Optional[str] = None
    estimated_value: Decimal = Decimal("0.00")
    priority: str = "Medium"
    score: int = 0
    next_followup_at: Optional[datetime] = None
    original_source: Optional[str] = None
    utm_source: Optional[str] = None
    utm_medium: Optional[str] = None
    utm_campaign: Optional[str] = None
    utm_term: Optional[str] = None
    utm_content: Optional[str] = None
    instagram_url: Optional[str] = None
    facebook_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    youtube_url: Optional[str] = None
    website_url: Optional[str] = None

class LeadUpdate(BaseModel):
    business_name: Optional[str] = None
    contact_person: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    industry: Optional[str] = None
    location: Optional[str] = None
    requirements: Optional[str] = None
    estimated_value: Optional[Decimal] = None
    priority: Optional[str] = None
    score: Optional[int] = None
    status: Optional[str] = None
    assigned_to: Optional[str] = None
    stage_id: Optional[str] = None
    next_followup_at: Optional[datetime] = None

class LeadResponse(BaseModel):
    id: str
    company_id: str
    branch_id: Optional[str] = None
    source_id: Optional[str] = None
    pipeline_id: Optional[str] = None
    stage_id: Optional[str] = None
    assigned_to: Optional[str] = None
    business_name: str
    contact_person: str
    email: Optional[str] = None
    phone: Optional[str] = None
    industry: Optional[str] = None
    location: Optional[str] = None
    requirements: Optional[str] = None
    estimated_value: Decimal
    priority: str
    original_source: Optional[str] = None
    utm_source: Optional[str] = None
    utm_medium: Optional[str] = None
    utm_campaign: Optional[str] = None
    utm_term: Optional[str] = None
    utm_content: Optional[str] = None
    instagram_url: Optional[str] = None
    facebook_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    youtube_url: Optional[str] = None
    website_url: Optional[str] = None
    score: int
    status: str
    next_followup_at: Optional[datetime] = None
    is_archived: bool
    created_at: datetime

    class Config:
        from_attributes = True

class LeadBulkAssignRequest(BaseModel):
    lead_ids: List[str]
    assigned_to: str

class LeadStageMoveRequest(BaseModel):
    stage_id: str
    notes: Optional[str] = None

class LeadActivityCreate(BaseModel):
    activity_type: str
    summary: str
    details: Optional[str] = None

class LeadActivityResponse(BaseModel):
    id: str
    lead_id: str
    user_id: Optional[str] = None
    activity_type: str
    summary: str
    details: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True

class LeadFollowUpCreate(BaseModel):
    scheduled_at: datetime
    notes: Optional[str] = None
    assigned_to: Optional[str] = None

class DealCreate(BaseModel):
    lead_id: Optional[str] = None
    client_id: Optional[str] = None
    branch_id: Optional[str] = None
    title: str
    value: Decimal = Decimal("0.00")
    expected_close_date: Optional[date] = None

class DealResponse(BaseModel):
    id: str
    company_id: str
    branch_id: Optional[str] = None
    lead_id: Optional[str] = None
    client_id: Optional[str] = None
    stage_id: Optional[str] = None
    owner_id: Optional[str] = None
    title: str
    value: Decimal
    expected_close_date: Optional[date] = None
    status: str
    closed_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True

class ClientContactResponse(BaseModel):
    id: str
    name: str
    email: Optional[str] = None
    phone: Optional[str] = None
    designation: Optional[str] = None
    is_primary: bool

    class Config:
        from_attributes = True

class ClientResponse(BaseModel):
    id: str
    company_id: str
    branch_id: Optional[str] = None
    lead_id: Optional[str] = None
    name: str
    industry: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    total_deal_value: Decimal
    status: str
    converted_at: Optional[datetime] = None
    contacts: List[ClientContactResponse] = []

    class Config:
        from_attributes = True
