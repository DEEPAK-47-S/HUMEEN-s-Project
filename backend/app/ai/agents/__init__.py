from typing import Dict, Any, Type
from app.ai.agents.hr_agent import HRAgent
from app.ai.agents.crm_agent import CRMAgent
from app.ai.agents.project_agent import ProjectAgent

AGENT_CLASSES: Dict[str, Any] = {
    HRAgent.AGENT_ID: HRAgent,
    CRMAgent.AGENT_ID: CRMAgent,
    ProjectAgent.AGENT_ID: ProjectAgent
}
