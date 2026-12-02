from app.database.session import Base
from app.models.core import Company, LegalEntity, Branch, Department, Designation
from app.models.identity import User, Role, Permission, UserRole, RolePermission, UserSession, AuditLog
from app.models.employee import Employee, EmployeeProfile
from app.models.crm import (
    LeadSource, SalesPipeline, PipelineStage, Lead, LeadActivity,
    LeadFollowUp, Client, ClientContact, Deal, Contract, SalesNote
)
from app.models.projects import (
    Project, ProjectMember, ProjectMilestone, ProjectTask, ProjectSubtask,
    TaskDependency, TaskComment, TaskAttachment, TaskTimeEntry,
    ProjectApproval, DailyWorkReport, ProjectBudget
)
from app.models.hrms import (
    JobOpening, Candidate, JobApplication, Interview, InterviewFeedback,
    OfferLetter, OnboardingChecklist, OnboardingTask, EmployeeEmergencyContact,
    EmployeeDocument, EmployeeHistory
)
from app.models.attendance import (
    Shift, ShiftAssignment, AttendanceRecord, AttendanceEvent,
    AttendanceCorrection, Holiday
)
from app.models.leave import (
    LeaveType, LeavePolicy, LeaveBalance, LeaveApplication,
    LeaveApproval, LeaveAccrual
)
from app.models.performance import (
    PerformanceCycle, KPI, PerformanceGoal, EmployeeReview, ImprovementPlan
)
from app.models.workflow import (
    WorkflowDefinition,
    WorkflowStep,
    WorkflowRun,
    WorkflowStepRun,
    ScheduledJob,
)
from app.models.ai import (
    AIConversation, AIMessage, AIAgentExecution, AIToolExecution,
    AIUsageRecord, AIApproval, AIAgentEvent
)
from app.models.finance import (
    Invoice, InvoiceItem, Payment, CashFlowEntry
)
from app.models.support import (
    SupportCategory, SupportTicket, TicketComment
)
from app.models.procurement import (
    Vendor, PurchaseRequest, PurchaseRequestItem, PurchaseOrder, InventoryItem, StockMovement
)

__all__ = [
    "Base",
    "Company", "LegalEntity", "Branch", "Department", "Designation",
    "User", "Role", "Permission", "UserRole", "RolePermission", "UserSession", "AuditLog",
    "Employee", "EmployeeProfile",
    "LeadSource", "SalesPipeline", "PipelineStage", "Lead", "LeadActivity",
    "LeadFollowUp", "Client", "ClientContact", "Deal", "Contract", "SalesNote",
    "Project", "ProjectMember", "ProjectMilestone", "ProjectTask", "ProjectSubtask",
    "TaskDependency", "TaskComment", "TaskAttachment", "TaskTimeEntry",
    "ProjectApproval", "DailyWorkReport", "ProjectBudget",
    "JobOpening", "Candidate", "JobApplication", "Interview", "InterviewFeedback",
    "OfferLetter", "OnboardingChecklist", "OnboardingTask", "EmployeeEmergencyContact",
    "EmployeeDocument", "EmployeeHistory",
    "Shift", "ShiftAssignment", "AttendanceRecord", "AttendanceEvent",
    "AttendanceCorrection", "Holiday",
    "LeaveType", "LeavePolicy", "LeaveBalance", "LeaveApplication",
    "LeaveApproval", "LeaveAccrual",
    "PerformanceCycle", "KPI", "PerformanceGoal", "EmployeeReview", "ImprovementPlan",
    "AIConversation", "AIMessage", "AIAgentExecution", "AIToolExecution",
    "AIUsageRecord", "AIApproval", "AIAgentEvent",
    "Invoice", "InvoiceItem", "Payment", "CashFlowEntry",
    "SupportCategory", "SupportTicket", "TicketComment",
    "Vendor", "PurchaseRequest", "PurchaseRequestItem", "PurchaseOrder", "InventoryItem", "StockMovement"
]

from app.models.shared import ProjectService, ProjectPhase, CalendarEvent, Notification  # noqa: F401
