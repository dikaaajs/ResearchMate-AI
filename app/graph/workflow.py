"""Build and compile the LangGraph workflow."""

from langgraph.graph import END, START, StateGraph

from app.config import MAX_RESEARCH_RETRIES
from app.graph.nodes import analyst_node, planner_node, researcher_node, responder_node
from app.graph.state import ResearchState


def route_after_analysis(state: ResearchState) -> str:
    """Retry only if the latest research run was insufficient and retries remain."""
    insufficient = not state.get("evidence_sufficient", False)
    attempts = state.get("retry_count", 0)
    if insufficient and attempts <= MAX_RESEARCH_RETRIES:
        return "researcher"
    return "responder"


def build_graph(checkpointer=None):
    graph = StateGraph(ResearchState)
    graph.add_node("planner", planner_node)
    graph.add_node("researcher", researcher_node)
    graph.add_node("analyst", analyst_node)
    graph.add_node("responder", responder_node)

    graph.add_edge(START, "planner")
    graph.add_edge("planner", "researcher")
    graph.add_edge("researcher", "analyst")
    graph.add_conditional_edges(
        "analyst",
        route_after_analysis,
        {"researcher": "researcher", "responder": "responder"},
    )
    graph.add_edge("responder", END)
    return graph.compile(checkpointer=checkpointer)
