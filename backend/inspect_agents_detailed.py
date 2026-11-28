import sys
sys.path.insert(0, '.')
from app.ai.registry import agent_registry
import inspect

methods = [m for m in dir(agent_registry) if not m.startswith('_')]
print("AgentRegistry methods:", methods)

# get list of agents
agents = agent_registry.list_agents() if hasattr(agent_registry, 'list_agents') else getattr(agent_registry, '_agents', {})
print(f"Total Agents Found: {len(agents)}")
if isinstance(agents, dict):
    for k, v in agents.items():
        print(f"ID: {k:20} | Type: {type(v)} | Name: {getattr(v, 'name', 'N/A')}")
elif isinstance(agents, list):
    for a in agents:
        print(f"ID: {getattr(a, 'id', 'N/A'):20} | Name: {getattr(a, 'name', 'N/A')}")
