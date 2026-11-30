"""Shared LangGraph state and Pydantic structured output schemas."""

from typing import Any, TypedDict
from pydantic import BaseModel, Field


# TODO: 定義個股分析輸出格式 (StockAnalysisSchema)
class StockAnalysisSchema(BaseModel):
    """Structured analysis for a single stock produced by financial_analyst."""

    symbol: str = Field(..., description="股票代號，例如 2330.TW 或 NVDA")
    # TODO: 擴充今日核心風險、機會、短/中/長期趨勢欄位


# TODO: 定義總編輯圖卡文案輸出格式 (DailyCardSchema)
class DailyCardSchema(BaseModel):
    """Structured briefing payload produced by chief_editor for card rendering."""

    market_summary: str = Field(..., description="一句話市場總結")
    # TODO: 擴充圖卡各股精簡摘要與日期等欄位


class AgentState(TypedDict):
    """Shared state passed across LangGraph nodes."""

    tickers: list[str]
    raw_market_data: dict[str, Any]
    analyst_reports: list[dict[str, Any]]
    card_payload: dict[str, Any]
    card_image_path: str
