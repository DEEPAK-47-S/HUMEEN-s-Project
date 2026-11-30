from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum


class ModuleStatus(str, Enum):
    READY = "READY"
    NOT_READY = "NOT_READY"
    ERROR = "ERROR"


class AgentStatus(str, Enum):
    ACTIVE = "ACTIVE"
    AVAILABLE = "AVAILABLE"
    CONFIGURED = "CONFIGURED"
    EXECUTABLE = "EXECUTABLE"
    BLOCKED = "BLOCKED"
    DISABLED = "DISABLED"
    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"
    NOT_READY = "NOT_READY"
    ERROR = "ERROR"


class AgentMetadata(BaseModel):
    id: str
    display_name: str
    department: str
    department_code: Optional[str] = None
    description: str
    module_status: ModuleStatus
    agent_status: AgentStatus
    model: str
    allowed_tools: List[str] = Field(default_factory=list)
    max_turns: int = 10
    execution_policy: str = "RESTRICTED"
    is_enabled: bool = False


class AgentRegistryResponse(BaseModel):
    total_agents: int
    active_agents: int
    agents: List[AgentMetadata]
