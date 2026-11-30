"""Data collection tools wrapping yfinance and Tavily Search API."""

from __future__ import annotations

import math
import os
import time
from typing import Any

import pandas as pd
import yfinance as yf
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()


def _safe_float(value: Any, ndigits: int = 2) -> float | None:
    """Convert numeric values to rounded Python float, returning None for NaN/invalid."""
    if value is None:
        return None
    try:
        num = float(value)
    except (TypeError, ValueError):
        return None
    if math.isnan(num) or math.isinf(num):
        return None
    return round(num, ndigits)


def _compute_rsi(close: pd.Series, period: int = 14) -> float | None:
    """Compute Wilder's 14-day RSI from a closing price series."""
    if len(close) < period + 1:
        return None
    delta = close.diff()
    gain = delta.clip(lower=0.0)
    loss = -delta.clip(upper=0.0)

    avg_gain = gain.ewm(com=period - 1, min_periods=period, adjust=False).mean()
    avg_loss = loss.ewm(com=period - 1, min_periods=period, adjust=False).mean()

    last_gain = avg_gain.iloc[-1]
    last_loss = avg_loss.iloc[-1]
    if pd.isna(last_gain) or pd.isna(last_loss):
        return None
    if last_loss == 0:
        return 100.0
    rs = last_gain / last_loss
    return _safe_float(100.0 - (100.0 / (1.0 + rs)), 2)


def _pct_change(current: float | None, previous: float | None) -> float | None:
    """Calculate percentage change between two values safely."""
    if current is None or previous is None or previous == 0:
        return None
    return _safe_float(((current - previous) / previous) * 100.0, 2)


def fetch_stock_data(symbol: str) -> dict[str, Any]:
    """Fetch price, change %, valuation, and technical indicators via yfinance."""
    symbol = symbol.strip().upper()
    ticker = yf.Ticker(symbol)

    hist = pd.DataFrame()
    last_exc: Exception | None = None
    for attempt in range(2):
        try:
            hist = ticker.history(period="3mo", interval="1d")
            if not hist.empty:
                break
        except Exception as exc:
            last_exc = exc
        if attempt == 0:
            time.sleep(0.8)

    if hist.empty:
        try:
            hist = yf.download(symbol, period="3mo", interval="1d", progress=False)
            if isinstance(hist.columns, pd.MultiIndex):
                hist.columns = hist.columns.get_level_values(0)
        except Exception as exc:
            last_exc = exc

    if hist.empty:
        msg = f"yfinance history fetch failed: {last_exc}" if last_exc else f"No historical price data found for {symbol}"
        return {"symbol": symbol, "error": msg}

    try:
        info = ticker.info or {}
    except Exception:
        info = {}

    close = hist["Close"].dropna()
    volume = hist["Volume"].dropna()

    latest_price = _safe_float(close.iloc[-1]) if len(close) >= 1 else None
    prev_close = _safe_float(close.iloc[-2]) if len(close) >= 2 else None
    close_5d_ago = _safe_float(close.iloc[-6]) if len(close) >= 6 else None

    latest_volume = int(volume.iloc[-1]) if len(volume) >= 1 else None
    prev_volume = float(volume.iloc[-2]) if len(volume) >= 2 else None
    avg_20d_volume = float(volume.tail(20).mean()) if len(volume) >= 20 else None

    ma_5 = _safe_float(close.tail(5).mean()) if len(close) >= 5 else None
    ma_20 = _safe_float(close.tail(20).mean()) if len(close) >= 20 else None
    rsi_14 = _compute_rsi(close, period=14)

    return {
        "symbol": symbol,
        "name": info.get("shortName") or info.get("longName") or symbol,
        "currency": info.get("currency") or ("TWD" if symbol.endswith((".TW", ".TWO")) else "USD"),
        "latest_price": latest_price,
        "daily_change_pct": _pct_change(latest_price, prev_close),
        "five_day_change_pct": _pct_change(latest_price, close_5d_ago),
        "pe_ratio": _safe_float(info.get("trailingPE") or info.get("forwardPE")),
        "market_cap": info.get("marketCap"),
        "week_52_high": _safe_float(info.get("fiftyTwoWeekHigh")),
        "week_52_low": _safe_float(info.get("fiftyTwoWeekLow")),
        "volume": latest_volume,
        "volume_change_pct": _pct_change(
            float(latest_volume) if latest_volume is not None else None,
            prev_volume,
        ),
        "volume_vs_20d_avg_pct": _pct_change(
            float(latest_volume) if latest_volume is not None else None,
            avg_20d_volume,
        ),
        "ma_5": ma_5,
        "ma_20": ma_20,
        "rsi_14": rsi_14,
    }


def _build_news_query(symbol: str, company_name: str | None = None) -> str:
    """Build localized search query for Taiwan (.TW/.TWO) vs US/global stocks."""
    symbol_upper = symbol.strip().upper()
    if symbol_upper.endswith((".TW", ".TWO")):
        code = symbol_upper.split(".")[0]
        if company_name and company_name.upper() != symbol_upper:
            return f"{code} {company_name} 台股 股價 新聞"
        return f"{code} 台股 股價 財經新聞"

    if company_name and company_name.upper() != symbol_upper:
        return f"{symbol_upper} {company_name} stock news today"
    return f"{symbol_upper} stock news today"


def fetch_stock_news(
    symbol: str,
    company_name: str | None = None,
    max_results: int = 5,
    days: int = 3,
) -> list[dict[str, Any]]:
    """Fetch recent key financial news for a stock via Tavily Search API."""
    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        raise ValueError("TAVILY_API_KEY is not set in environment or .env")

    client = TavilyClient(api_key=api_key)
    query = _build_news_query(symbol, company_name=company_name)

    response = client.search(
        query=query,
        search_depth="basic",
        topic="news",
        days=days,
        max_results=max_results,
    )

    results = []
    for item in response.get("results", []):
        results.append(
            {
                "title": item.get("title", ""),
                "url": item.get("url", ""),
                "content": item.get("content", ""),
                "published_date": item.get("published_date", ""),
            }
        )
    return results


def fetch_stock_bundle(symbol: str, max_news: int = 5, days: int = 3) -> dict[str, Any]:
    """Fetch both market metrics and recent news for a single stock."""
    market_data = fetch_stock_data(symbol)
    company_name = market_data.get("name")

    try:
        news = fetch_stock_news(
            symbol,
            company_name=company_name,
            max_results=max_news,
            days=days,
        )
    except Exception as exc:
        news = [{"error": f"Tavily news fetch failed: {exc}"}]

    return {
        "market_data": market_data,
        "news": news,
    }


if __name__ == "__main__":
    import json

    test_symbols = ["2330.TW", "NVDA"]
    has_tavily = bool(os.getenv("TAVILY_API_KEY"))

    for sym in test_symbols:
        print(f"\n=== Testing {sym} ===")
        if has_tavily:
            bundle = fetch_stock_bundle(sym, max_news=3)
            print(json.dumps(bundle, ensure_ascii=False, indent=2))
        else:
            data = fetch_stock_data(sym)
            print(json.dumps(data, ensure_ascii=False, indent=2))
            print("[Info] TAVILY_API_KEY 未設定，略過新聞抓取測試。")

