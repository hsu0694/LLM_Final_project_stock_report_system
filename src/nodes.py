"""LangGraph node implementations: Collector, Analyst, Editor, and CardGenerator."""

from langchain_groq import ChatGroq

from src.state import AgentState


def _get_analyst_llm() -> ChatGroq:
    """Initialize ChatGroq for financial_analyst (openai/gpt-oss-120b)."""
    return ChatGroq(
        model="openai/gpt-oss-120b",
        reasoning_format="parsed",
    )


def _get_editor_llm() -> ChatGroq:
    """Initialize ChatGroq for chief_editor (openai/gpt-oss-20b)."""
    return ChatGroq(
        model="openai/gpt-oss-20b",
        reasoning_format="parsed",
    )


def data_collector_node(state: AgentState) -> dict:
    """Collect real-time stock data and news in parallel."""
    # TODO: 實作平行呼叫 yfinance 與 Tavily 的邏輯
    raise NotImplementedError("data_collector_node is not implemented yet.")


def financial_analyst_node(state: AgentState) -> dict:
    """Analyze risks, opportunities, and short/mid/long-term trends per stock."""
    # TODO: 使用 _get_analyst_llm().with_structured_output(...) 實作分析邏輯
    raise NotImplementedError("financial_analyst_node is not implemented yet.")


def chief_editor_node(state: AgentState) -> dict:
    """Distill one-line market summary and concise card copy in strict JSON."""
    # TODO: 使用 _get_editor_llm().with_structured_output(...) 實作總編輯精簡邏輯
    raise NotImplementedError("chief_editor_node is not implemented yet.")


def card_generator_node(state: AgentState) -> dict:
    """Render templates/daily_card.html with Jinja2 and export PNG via Playwright."""
    # TODO: 實作 Jinja2 注入與 Playwright 截圖輸出邏輯
    raise NotImplementedError("card_generator_node is not implemented yet.")
