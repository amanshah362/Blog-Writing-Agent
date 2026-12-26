from langgraph.graph import StateGraph , START , END
from app.schemas.state import State
from app.agents.orchestrator import orchestrator
from app.agents.router import router_node , route_next
from app.agents.research import research_node
from app.agents.worker import worker , fanout , reducer

g = StateGraph(State)
# Nodes
g.add_node('router', router_node)
g.add_node('orchestrator', orchestrator)
g.add_node('research', research_node)
g.add_node('worker', worker)
g.add_node('reducer', reducer)


# Edges
g.add_edge(START, 'router')
g.add_conditional_edges("router" , route_next , {"research": "research", "orchestrator": "orchestrator"})

g.add_edge('research' , 'orchestrator')

g.add_conditional_edges('orchestrator', fanout, ['worker'])
g.add_edge('worker', 'reducer')
g.add_edge('reducer', END)

app = g.compile()

print(app)