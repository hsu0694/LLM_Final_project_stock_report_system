"""Assemble and compile the LangGraph StateGraph workflow."""

from langgraph.graph import END, START, StateGraph

from src.nodes import (
    card_generator_node,
    chief_editor_node,
    data_collector_node,
    financial_analyst_node,
)
from src.state import AgentState


def build_graph():
    """Build and compile the 4-node AI stock briefing StateGraph."""
    workflow = StateGraph(AgentState)

    workflow.add_node("data_collector", data_collector_node)
    workflow.add_node("financial_analyst", financial_analyst_node)
    workflow.add_node("chief_editor", chief_editor_node)
    workflow.add_node("card_generator", card_generator_node)

    workflow.add_edge(START, "data_collector")
    workflow.add_edge("data_collector", "financial_analyst")
    workflow.add_edge("financial_analyst", "chief_editor")
    workflow.add_edge("chief_editor", "card_generator")
    workflow.add_edge("card_generator", END)

    return workflow.compile()


if __name__ == "__main__":
    app_graph = build_graph()
    print("LangGraph compiled successfully:", app_graph)
