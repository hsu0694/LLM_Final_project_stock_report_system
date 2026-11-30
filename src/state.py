"""Shared LangGraph state and Pydantic structured output schemas."""

from __future__ import annotations

from typing import Any, Literal, TypedDict

from pydantic import BaseModel, Field


SentimentLabel = Literal["偏多", "中性", "偏空"]
MarketSentimentLabel = Literal["樂觀偏多", "震盪觀望", "謹慎偏空"]


class StockAnalysisSchema(BaseModel):
    """Structured deep-dive analysis for a single stock (financial_analyst)."""

    symbol: str = Field(..., description="股票代號，例如 2330.TW 或 NVDA")
    name: str = Field(..., description="公司名稱")
    sentiment: SentimentLabel = Field(..., description="今日綜合多空評級：偏多、中性或偏空")
    key_opportunities: list[str] = Field(
        ...,
        min_length=1,
        max_length=4,
        description="今日核心機會（條列 2-3 點，簡明扼要）",
    )
    key_risks: list[str] = Field(
        ...,
        min_length=1,
        max_length=4,
        description="今日核心風險（條列 2-3 點，簡明扼要）",
    )
    short_term_trend: str = Field(
        ...,
        description="短期趨勢分析（結合 5MA/20MA、RSI、成交量與近 5 日走勢，約 60-100 字）",
    )
    mid_term_trend: str = Field(
        ...,
        description="中期趨勢分析（1-3 個月產業動能與近期新聞催化劑，約 60-100 字）",
    )
    long_term_trend: str = Field(
        ...,
        description="長期趨勢分析（P/E 估值位階、52 週高低點位置與長線護城河，約 60-100 字）",
    )


class StockCardItem(BaseModel):
    """Concise per-stock card entry rendered on the daily PNG card."""

    symbol: str = Field(..., description="股票代號，例如 2330.TW")
    name: str = Field(..., description="精簡公司名稱（例如 台積電 或 NVIDIA）")
    currency: str = Field(..., description="幣別，例如 TWD 或 USD")
    latest_price: float | None = Field(None, description="最新收盤價或即時價")
    daily_change_pct: float | None = Field(None, description="今日漲跌幅 (%)")
    sentiment: SentimentLabel = Field(..., description="多空評級：偏多、中性或偏空")
    one_liner: str = Field(
        ...,
        description="一句話核心焦點（限 25-35 字內，點出今日最大風險或機會）",
    )
    trend_tag: str = Field(
        ...,
        description="短線技術面標籤（限 12 字內，例如：站上5MA・量增偏強）",
    )


class DailyCardSchema(BaseModel):
    """Structured briefing payload produced by chief_editor for card rendering."""

    date: str = Field(..., description="早報日期 (YYYY-MM-DD)")
    market_sentiment: MarketSentimentLabel = Field(
        ...,
        description="整體市場氛圍：樂觀偏多、震盪觀望或謹慎偏空",
    )
    market_summary: str = Field(
        ...,
        description="一句話市場總結（限 30-45 字內，直擊今日觀察清單核心脈動）",
    )
    stock_cards: list[StockCardItem] = Field(
        ...,
        description="各股精簡圖卡資訊清單",
    )


class AgentState(TypedDict):
    """Shared state passed across LangGraph nodes."""

    tickers: list[str]
    raw_market_data: dict[str, Any]
    analyst_reports: list[dict[str, Any]]
    card_payload: dict[str, Any]
    card_image_path: str

