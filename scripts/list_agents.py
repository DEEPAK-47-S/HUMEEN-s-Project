import os, sys
sys.path.insert(0, os.path.abspath('backend'))
from app.ai.registry import AgentRegistry

agents = AgentRegistry.get_all_agents()
print(f"Total agents: {len(agents)}")
for a in agents:
    dept = a.get("department_id") or a.get("department")
    print(f"[{dept}] ID: {a['id']} | Name: {a['display_name']} | Role: {a.get('role', '')}")
