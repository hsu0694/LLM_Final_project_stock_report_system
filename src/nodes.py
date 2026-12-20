"""LangGraph node implementations: Collector, Analyst, Editor, and CardGenerator."""

from __future__ import annotations

import json
import shutil
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path
from typing import Any, TypeVar

from dotenv import load_dotenv
from jinja2 import Environment, FileSystemLoader, select_autoescape
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq
from playwright.sync_api import sync_playwright
from pydantic import BaseModel

from src.state import AgentState, DailyCardSchema, StockAnalysisSchema
from src.tools import fetch_stock_bundle

SchemaT = TypeVar("SchemaT", bound=BaseModel)

load_dotenv()

ANALYST_SYSTEM_PROMPT = """你是一位專業的台美股投資分析師。請根據提供的即時股價、技術指標（5MA、20MA、RSI、量能變化）、估值數據（P/E、52週高低點）與近期財經新聞，產出客觀、精準、直擊重點的繁體中文個股分析。
要求：
1. 所有內容必須基於提供的數據與新聞事實，不可捏造數字。
2. 機會與風險各條列 2-3 點，簡潔具體。
3. 短/中/長期趨勢分析請各控制在 60-100 字內，避免空泛套話。"""

EDITOR_SYSTEM_PROMPT = """你是一位財經早報的總編輯，擅長將分析師報告濃縮成適合手機圖卡閱讀的極簡文案。
要求：
1. 全程使用繁體中文。
2. 嚴格遵守各欄位字數限制：market_summary 限 30-45 字、one_liner 限 25-35 字、trend_tag 限 12 字內（例如：站上5MA・量增偏強）。
3. stock_cards 中的 latest_price、daily_change_pct、currency 必須與原始市場數據一致，不可更改數字。"""


def _get_analyst_llm() -> ChatGroq:
    """Initialize ChatGroq for financial_analyst (openai/gpt-oss-120b)."""
    return ChatGroq(
        model="openai/gpt-oss-120b",
        reasoning_format="parsed",
        temperature=0.2,
    )


def _get_editor_llm() -> ChatGroq:
    """Initialize ChatGroq for chief_editor (openai/gpt-oss-20b)."""
    return ChatGroq(
        model="openai/gpt-oss-20b",
        reasoning_format="parsed",
        temperature=0.2,
    )


def _invoke_structured(
    llm: ChatGroq,
    schema: type[SchemaT],
    system_prompt: str,
    user_prompt: str,
) -> SchemaT:
    """Invoke ChatGroq with structured output, falling back across Groq JSON modes."""
    last_exc: Exception | None = None
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]

    for method in ("json_schema", "function_calling"):
        try:
            structured = llm.with_structured_output(schema, method=method)
            res = structured.invoke(messages)
            return res if isinstance(res, schema) else schema.model_validate(res)
        except Exception as exc:
            last_exc = exc

    # Final fallback: json_mode with explicit JSON schema in system prompt
    schema_json = json.dumps(schema.model_json_schema(), ensure_ascii=False)
    json_messages = [
        SystemMessage(
            content=(
                f"{system_prompt}\n\n"
                "請務必僅輸出符合以下 JSON Schema 的純 JSON 物件：\n"
                f"{schema_json}"
            )
        ),
        HumanMessage(content=user_prompt),
    ]
    try:
        structured = llm.with_structured_output(schema, method="json_mode")
        res = structured.invoke(json_messages)
        return res if isinstance(res, schema) else schema.model_validate(res)
    except Exception as exc:
        raise exc from last_exc


def data_collector_node(state: AgentState) -> dict[str, Any]:
    """Collect real-time stock data and news in parallel."""
    tickers = [t.strip().upper() for t in state.get("tickers", []) if t.strip()]
    raw_market_data: dict[str, Any] = {}

    if not tickers:
        return {"raw_market_data": raw_market_data}

    max_workers = min(6, len(tickers))
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_symbol = {
            executor.submit(fetch_stock_bundle, symbol): symbol for symbol in tickers
        }
        for future in as_completed(future_to_symbol):
            symbol = future_to_symbol[future]
            try:
                raw_market_data[symbol] = future.result()
            except Exception as exc:
                raw_market_data[symbol] = {
                    "market_data": {"symbol": symbol, "error": str(exc)},
                    "news": [],
                }

    # Preserve input ticker order
    ordered_data = {sym: raw_market_data[sym] for sym in tickers if sym in raw_market_data}
    return {"raw_market_data": ordered_data}


def _analyze_single_stock(symbol: str, bundle: dict[str, Any]) -> dict[str, Any] | None:
    """Run structured analysis for a single stock using financial_analyst LLM."""
    market_data = bundle.get("market_data", {})
    if market_data.get("error"):
        return None

    news = bundle.get("news", [])
    user_prompt = (
        f"請分析以下股票：\n"
        f"股票代號：{symbol}\n"
        f"市場數據：\n{json.dumps(market_data, ensure_ascii=False, indent=2)}\n\n"
        f"近期新聞：\n{json.dumps(news, ensure_ascii=False, indent=2)}"
    )

    result = _invoke_structured(
        _get_analyst_llm(),
        StockAnalysisSchema,
        ANALYST_SYSTEM_PROMPT,
        user_prompt,
    )
    return result.model_dump()


def financial_analyst_node(state: AgentState) -> dict[str, Any]:
    """Analyze risks, opportunities, and short/mid/long-term trends per stock."""
    raw_market_data = state.get("raw_market_data", {})
    valid_symbols = [
        sym
        for sym, bundle in raw_market_data.items()
        if not bundle.get("market_data", {}).get("error")
    ]

    if not valid_symbols:
        return {"analyst_reports": []}

    results_map: dict[str, dict[str, Any]] = {}
    max_workers = min(4, len(valid_symbols))
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        future_to_sym = {
            executor.submit(_analyze_single_stock, sym, raw_market_data[sym]): sym
            for sym in valid_symbols
        }
        for future in as_completed(future_to_sym):
            sym = future_to_sym[future]
            try:
                report = future.result()
                if report is not None:
                    results_map[sym] = report
            except Exception as exc:
                results_map[sym] = {
                    "symbol": sym,
                    "name": raw_market_data[sym].get("market_data", {}).get("name", sym),
                    "error": f"Analyst LLM failed: {exc}",
                }

    ordered_reports = [results_map[sym] for sym in valid_symbols if sym in results_map]
    return {"analyst_reports": ordered_reports}


def chief_editor_node(state: AgentState) -> dict[str, Any]:
    """Distill one-line market summary and concise card copy in strict JSON."""
    analyst_reports = state.get("analyst_reports", [])
    raw_market_data = state.get("raw_market_data", {})
    today_str = datetime.now().strftime("%Y-%m-%d")

    valid_reports = [r for r in analyst_reports if not r.get("error")]
    if not valid_reports:
        return {
            "card_payload": DailyCardSchema(
                date=today_str,
                market_sentiment="震盪觀望",
                market_summary="今日無有效個股數據可生成分析，請確認股票代號後重試。",
                stock_cards=[],
            ).model_dump()
        }

    price_snapshot = {
        sym: {
            "name": bundle.get("market_data", {}).get("name", sym),
            "currency": bundle.get("market_data", {}).get("currency", "USD"),
            "latest_price": bundle.get("market_data", {}).get("latest_price"),
            "daily_change_pct": bundle.get("market_data", {}).get("daily_change_pct"),
        }
        for sym, bundle in raw_market_data.items()
        if not bundle.get("market_data", {}).get("error")
    }

    user_prompt = (
        f"今日日期：{today_str}\n\n"
        f"原始股價快照（請精確沿用價格、漲跌幅與幣別）：\n"
        f"{json.dumps(price_snapshot, ensure_ascii=False, indent=2)}\n\n"
        f"分析師報告：\n{json.dumps(valid_reports, ensure_ascii=False, indent=2)}"
    )

    result = _invoke_structured(
        _get_editor_llm(),
        DailyCardSchema,
        EDITOR_SYSTEM_PROMPT,
        user_prompt,
    )
    return {"card_payload": result.model_dump()}


def card_generator_node(state: AgentState) -> dict[str, Any]:
    """Render templates/daily_card.html with Jinja2 and export PNG via Playwright."""
    card_payload = state.get("card_payload", {})
    project_root = Path(__file__).resolve().parent.parent
    templates_dir = project_root / "templates"
    output_dir = project_root / "output"
    output_dir.mkdir(parents=True, exist_ok=True)

    env = Environment(
        loader=FileSystemLoader(str(templates_dir)),
        autoescape=select_autoescape(["html", "xml"]),
    )
    template = env.get_template("daily_card.html")
    html_content = template.render(**card_payload)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = output_dir / f"daily_briefing_{timestamp}.png"

    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=True)
        except Exception:
            system_chromium = shutil.which("chromium") or shutil.which("chromium-browser") or shutil.which("google-chrome")
            if not system_chromium:
                raise
            browser = p.chromium.launch(headless=True, executable_path=system_chromium)
        try:
            page = browser.new_page(
                viewport={"width": 760, "height": 900},
                device_scale_factor=2,
            )
            page.set_content(html_content, wait_until="load")
            card_locator = page.locator("#card-root")
            card_locator.screenshot(path=str(output_path))
        finally:
            browser.close()

    return {"card_image_path": str(output_path)}
