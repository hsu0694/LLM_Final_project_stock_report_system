"""Phase 1 Frontend: Streamlit interactive web app for AI Stock Briefing."""

from __future__ import annotations

import os
import re
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from src.graph import build_graph
from src.state import AgentState

load_dotenv()

st.set_page_config(
    page_title="個人化 AI 投資早報",
    page_icon="📈",
    layout="wide",
)


@st.cache_resource
def get_compiled_graph():
    """Compile and cache the LangGraph workflow across Streamlit reruns."""
    return build_graph()


def _parse_tickers(raw_text: str) -> list[str]:
    """Parse comma-, space-, or newline-separated stock tickers."""
    tokens = re.split(r"[,\n\s]+", raw_text.strip())
    seen: set[str] = set()
    tickers: list[str] = []
    for token in tokens:
        sym = token.strip().upper()
        if sym and sym not in seen:
            seen.add(sym)
            tickers.append(sym)
    return tickers


def _format_pct(value: float | None) -> str:
    if value is None:
        return "N/A"
    sign = "+" if value > 0 else ""
    return f"{sign}{value:.2f}%"


st.title("📈 個人化 AI 投資早報與視覺圖卡生成系統")
st.caption("LangGraph Multi-Agent × Groq (OpenAI GPT-OSS 120B / 20B) × yfinance & Tavily")

with st.sidebar:
    st.header("⚙️ 觀察清單設定")
    tickers_input = st.text_area(
        "輸入股票代號（逗號或換行分隔）",
        value="2330.TW, NVDA, AAPL",
        height=100,
        help="台股請加上 .TW 或 .TWO（如 2330.TW），美股直接輸入代號（如 NVDA）。",
    )
    generate_btn = st.button("🚀 生成今日投資早報", type="primary", use_container_width=True)

    st.divider()
    st.subheader("🔑 API 金鑰狀態")
    has_groq = bool(os.getenv("GROQ_API_KEY"))
    has_tavily = bool(os.getenv("TAVILY_API_KEY"))
    st.write(f"- Groq API: {'✅ 已設定' if has_groq else '❌ 未設定'}")
    st.write(f"- Tavily API: {'✅ 已設定' if has_tavily else '❌ 未設定'}")
    if not (has_groq and has_tavily):
        st.warning("請先在專案根目錄 `.env` 填入有效的 API Key。")

if generate_btn:
    tickers = _parse_tickers(tickers_input)
    if not tickers:
        st.error("請至少輸入一個有效的股票代號。")
    elif not os.getenv("GROQ_API_KEY"):
        st.error("找不到 `GROQ_API_KEY`，請先於 `.env` 設定後重試。")
    else:
        with st.status("正在執行 Multi-Agent 投資早報工作流...", expanded=True) as status:
            st.write(f"📊 目標股票池：{', '.join(tickers)}")
            st.write("⏳ 1. 平行抓取即時股價、技術指標與今日新聞...")
            st.write("🧠 2. AI 投資分析師 (`gpt-oss-120b`) 深度研判中...")
            st.write("✍️ 3. 總編輯 (`gpt-oss-20b`) 提煉重點與生成視覺圖卡...")

            initial_state: AgentState = {
                "tickers": tickers,
                "raw_market_data": {},
                "analyst_reports": [],
                "card_payload": {},
                "card_image_path": "",
            }
            graph = get_compiled_graph()
            st.session_state["briefing_result"] = graph.invoke(initial_state)
            status.update(label="✅ 今日投資早報生成完成！", state="complete", expanded=False)

result = st.session_state.get("briefing_result")

if result:
    raw_market_data = result.get("raw_market_data", {})
    analyst_reports = result.get("analyst_reports", [])
    card_payload = result.get("card_payload", {})
    card_image_path = result.get("card_image_path", "")

    failed_tickers = [
        (sym, bundle.get("market_data", {}).get("error"))
        for sym, bundle in raw_market_data.items()
        if bundle.get("market_data", {}).get("error")
    ]
    if failed_tickers:
        for sym, err in failed_tickers:
            st.warning(f"⚠️ `{sym}` 資料抓取失敗已略過：{err}")

    col_card, col_report = st.columns([1, 1.25], gap="large")

    with col_card:
        st.subheader("🖼️ 每日投資快報視覺圖卡")
        img_path = Path(card_image_path) if card_image_path else None
        if img_path and img_path.exists():
            image_bytes = img_path.read_bytes()
            st.image(image_bytes, use_container_width=True)
            st.download_button(
                label="⬇️ 下載高解析度早報圖卡 (PNG)",
                data=image_bytes,
                file_name=img_path.name,
                mime="image/png",
                use_container_width=True,
            )
        else:
            st.info("尚未產生圖卡檔案。")

    with col_report:
        st.subheader("📑 AI 投資分析師深度報告")
        if card_payload:
            st.info(
                f"**{card_payload.get('date', '')}｜整體市場氛圍：{card_payload.get('market_sentiment', '')}**\n\n"
                f"{card_payload.get('market_summary', '')}"
            )

        if not analyst_reports:
            st.warning("今日無可用的個股分析報告。")
        else:
            for report in analyst_reports:
                sym = report.get("symbol", "")
                if report.get("error"):
                    st.error(f"**{sym}** 分析失敗：{report['error']}")
                    continue

                market_info = raw_market_data.get(sym, {}).get("market_data", {})
                name = report.get("name") or market_info.get("name", sym)
                sentiment = report.get("sentiment", "中性")
                chg_str = _format_pct(market_info.get("daily_change_pct"))
                price = market_info.get("latest_price")
                currency = market_info.get("currency", "")
                price_str = f"{currency} {price:.2f}" if price is not None else "N/A"

                header = f"{sym}（{name}）｜{price_str} ({chg_str})｜{sentiment}"
                with st.expander(header, expanded=True):
                    m1, m2, m3, m4 = st.columns(4)
                    m1.metric("5MA", f"{market_info.get('ma_5') or 'N/A'}")
                    m2.metric("20MA", f"{market_info.get('ma_20') or 'N/A'}")
                    m3.metric("RSI(14)", f"{market_info.get('rsi_14') or 'N/A'}")
                    m4.metric("P/E", f"{market_info.get('pe_ratio') or 'N/A'}")

                    opp_col, risk_col = st.columns(2)
                    with opp_col:
                        st.markdown("**🟢 今日核心機會**")
                        for item in report.get("key_opportunities", []):
                            st.markdown(f"- {item}")
                    with risk_col:
                        st.markdown("**🔴 今日核心風險**")
                        for item in report.get("key_risks", []):
                            st.markdown(f"- {item}")

                    st.markdown("**📈 短／中／長期趨勢分析**")
                    st.markdown(f"- **短期**：{report.get('short_term_trend', '')}")
                    st.markdown(f"- **中期**：{report.get('mid_term_trend', '')}")
                    st.markdown(f"- **長期**：{report.get('long_term_trend', '')}")
else:
    st.info("👈 請在左側邊欄輸入股票代號清單，點擊「生成今日投資早報」開始分析。")
