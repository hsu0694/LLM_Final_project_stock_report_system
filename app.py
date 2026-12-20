"""Phase 1 Frontend: Commercial-grade Streamlit web app for AI Stock Briefing."""

from __future__ import annotations

import html
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any

import streamlit as st
from dotenv import load_dotenv

from src.graph import build_graph
from src.state import AgentState

load_dotenv()

# Sync Streamlit Cloud Secrets into environment variables when deployed
try:
    for _secret_key in ("GROQ_API_KEY", "TAVILY_API_KEY"):
        if _secret_key not in os.environ and _secret_key in st.secrets:
            os.environ[_secret_key] = str(st.secrets[_secret_key])
except Exception:
    pass

st.set_page_config(
    page_title="AI Pulse Briefing｜個人化投資早報",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

PROJECT_ROOT = Path(__file__).resolve().parent
OUTPUT_DIR = PROJECT_ROOT / "output"

PRESET_WATCHLISTS: dict[str, str] = {
    "🇹🇼 台股權值焦點": "2330.TW, 2317.TW, 2454.TW",
    "🇺🇸 AI 晶片核心": "NVDA, AMD, TSM",
    "🌐 美股科技巨頭": "AAPL, MSFT, GOOGL",
}

CUSTOM_CSS = """
<style>
/* Hide default Streamlit chrome */
#MainMenu {visibility: hidden;}
footer {visibility: hidden;}
[data-testid="stDecoration"] {display: none;}

/* Page spacing & typography */
.block-container {
    padding-top: 1.5rem;
    padding-bottom: 3rem;
    max-width: 1360px;
}

/* Top Commercial Navbar */
.top-navbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 1.05rem 1.6rem;
    background: linear-gradient(135deg, rgba(15, 23, 42, 0.94), rgba(17, 24, 39, 0.98));
    border: 1px solid rgba(56, 189, 248, 0.24);
    border-top: 1px solid rgba(125, 211, 252, 0.35);
    border-radius: 18px;
    margin-bottom: 1.35rem;
    box-shadow: 0 12px 36px rgba(0, 0, 0, 0.42), inset 0 1px 0 rgba(255, 255, 255, 0.05);
}
.brand-left {
    display: flex;
    align-items: center;
    gap: 1rem;
}
.brand-logo {
    width: 44px;
    height: 44px;
    border-radius: 12px;
    background: linear-gradient(135deg, #0ea5e9 0%, #38bdf8 50%, #818cf8 100%);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 1.3rem;
    font-weight: 800;
    color: #070b14;
    box-shadow: 0 4px 16px rgba(56, 189, 248, 0.35);
}
.brand-eyebrow {
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 2.2px;
    text-transform: uppercase;
    color: #38bdf8;
    margin: 0 0 0.15rem 0;
}
.brand-title {
    font-size: 1.42rem;
    font-weight: 800;
    letter-spacing: 0.6px;
    margin: 0;
    background: linear-gradient(90deg, #ffffff 0%, #e0f2fe 55%, #7dd3fc 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
}
.brand-divider {
    color: rgba(148, 163, 184, 0.45);
    font-weight: 400;
    margin: 0 0.45rem;
    -webkit-text-fill-color: rgba(148, 163, 184, 0.45);
}
.nav-badges {
    display: flex;
    align-items: center;
    gap: 0.6rem;
}
.pill-badge {
    font-size: 0.75rem;
    font-weight: 700;
    padding: 0.3rem 0.75rem;
    border-radius: 999px;
    border: 1px solid rgba(148, 163, 184, 0.25);
    background: rgba(30, 41, 59, 0.75);
    color: #cbd5e1;
}
.pill-live {
    border-color: rgba(16, 185, 129, 0.45);
    background: rgba(16, 185, 129, 0.14);
    color: #6ee7b7;
}
.pill-warn {
    border-color: rgba(245, 158, 11, 0.45);
    background: rgba(245, 158, 11, 0.14);
    color: #fcd34d;
}

/* Summary Banner */
.summary-banner {
    background: linear-gradient(135deg, rgba(15, 23, 42, 0.95), rgba(30, 41, 59, 0.85));
    border: 1px solid rgba(56, 189, 248, 0.25);
    border-left: 4px solid #38bdf8;
    border-radius: 14px;
    padding: 1.1rem 1.3rem;
    margin-bottom: 1.1rem;
}
.summary-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.5rem;
}
.summary-date {
    font-size: 0.82rem;
    font-weight: 700;
    color: #38bdf8;
    letter-spacing: 0.5px;
}
.summary-body {
    font-size: 1.02rem;
    line-height: 1.6;
    color: #f1f5f9;
    font-weight: 500;
}

/* Stock Analysis Card */
.report-card {
    background: rgba(17, 24, 39, 0.88);
    border: 1px solid rgba(148, 163, 184, 0.16);
    border-radius: 16px;
    padding: 1.2rem 1.35rem;
    margin-bottom: 1rem;
}
.report-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 0.75rem;
    padding-bottom: 0.85rem;
    border-bottom: 1px solid rgba(148, 163, 184, 0.14);
    margin-bottom: 0.95rem;
}
.report-sym {
    font-size: 1.22rem;
    font-weight: 800;
    color: #f8fafc;
}
.report-name {
    font-size: 0.88rem;
    color: #94a3b8;
    margin-left: 0.45rem;
}
.report-price-group {
    display: flex;
    align-items: center;
    gap: 0.6rem;
}
.report-price {
    font-size: 1.1rem;
    font-weight: 700;
    color: #f8fafc;
    font-variant-numeric: tabular-nums;
}

/* Taiwan Convention: Red = Up/Bull, Green = Down/Bear */
.tag-up {
    background: rgba(239, 68, 68, 0.18);
    color: #fca5a5;
    border: 1px solid rgba(239, 68, 68, 0.38);
    padding: 0.22rem 0.65rem;
    border-radius: 8px;
    font-size: 0.82rem;
    font-weight: 700;
}
.tag-down {
    background: rgba(16, 185, 129, 0.18);
    color: #6ee7b7;
    border: 1px solid rgba(16, 185, 129, 0.38);
    padding: 0.22rem 0.65rem;
    border-radius: 8px;
    font-size: 0.82rem;
    font-weight: 700;
}
.tag-neutral {
    background: rgba(245, 158, 11, 0.16);
    color: #fcd34d;
    border: 1px solid rgba(245, 158, 11, 0.35);
    padding: 0.22rem 0.65rem;
    border-radius: 8px;
    font-size: 0.82rem;
    font-weight: 700;
}

.metrics-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 0.6rem;
    margin-bottom: 1rem;
}
.metric-box {
    background: rgba(15, 23, 42, 0.85);
    border: 1px solid rgba(148, 163, 184, 0.12);
    border-radius: 10px;
    padding: 0.55rem 0.75rem;
}
.metric-label {
    font-size: 0.72rem;
    color: #94a3b8;
    margin-bottom: 0.15rem;
}
.metric-val {
    font-size: 0.95rem;
    font-weight: 700;
    color: #f8fafc;
    font-variant-numeric: tabular-nums;
}

.callout-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0.75rem;
    margin-bottom: 0.95rem;
}
.callout-opp {
    background: rgba(239, 68, 68, 0.07);
    border: 1px solid rgba(239, 68, 68, 0.24);
    border-radius: 12px;
    padding: 0.8rem 0.95rem;
}
.callout-risk {
    background: rgba(16, 185, 129, 0.07);
    border: 1px solid rgba(16, 185, 129, 0.24);
    border-radius: 12px;
    padding: 0.8rem 0.95rem;
}
.callout-title {
    font-size: 0.82rem;
    font-weight: 700;
    margin-bottom: 0.45rem;
}
.callout-list {
    margin: 0;
    padding-left: 1.1rem;
    font-size: 0.88rem;
    line-height: 1.55;
    color: #e2e8f0;
}

.trend-box {
    background: rgba(15, 23, 42, 0.7);
    border: 1px solid rgba(148, 163, 184, 0.12);
    border-radius: 12px;
    padding: 0.85rem 1rem;
    font-size: 0.88rem;
    line-height: 1.6;
    color: #cbd5e1;
}
.trend-row {
    margin-bottom: 0.4rem;
}
.trend-row:last-child {
    margin-bottom: 0;
}
.trend-badge {
    display: inline-block;
    font-size: 0.74rem;
    font-weight: 700;
    color: #38bdf8;
    background: rgba(56, 189, 248, 0.12);
    padding: 0.1rem 0.45rem;
    border-radius: 5px;
    margin-right: 0.45rem;
}

/* Feature Cards in Empty State */
.feature-card {
    background: rgba(17, 24, 39, 0.82);
    border: 1px solid rgba(148, 163, 184, 0.15);
    border-radius: 14px;
    padding: 1.2rem 1.25rem;
    height: 100%;
}
.feature-step {
    font-size: 0.74rem;
    font-weight: 700;
    color: #38bdf8;
    letter-spacing: 0.8px;
    margin-bottom: 0.4rem;
}
.feature-title {
    font-size: 1.02rem;
    font-weight: 700;
    color: #f8fafc;
    margin-bottom: 0.45rem;
}
.feature-desc {
    font-size: 0.87rem;
    color: #94a3b8;
    line-height: 1.55;
}

/* Cute Multi-Agent Live Animation */
@keyframes agentBounce {
    0%, 100% { transform: translateY(0px) rotate(0deg); }
    35% { transform: translateY(-7px) rotate(-3deg); }
    70% { transform: translateY(-3px) rotate(3deg); }
}
@keyframes cardGlow {
    0%, 100% { box-shadow: 0 0 0 1px rgba(56, 189, 248, 0.45), 0 8px 24px rgba(56, 189, 248, 0.14); }
    50% { box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.8), 0 10px 30px rgba(56, 189, 248, 0.28); }
}
@keyframes dotPulse {
    0%, 80%, 100% { opacity: 0.25; transform: scale(0.85); }
    40% { opacity: 1; transform: scale(1.15); }
}

.agent-stage {
    background: linear-gradient(145deg, rgba(15, 23, 42, 0.96), rgba(17, 24, 39, 0.95));
    border: 1px solid rgba(56, 189, 248, 0.26);
    border-radius: 16px;
    padding: 1.15rem 1.25rem;
    margin-bottom: 1.2rem;
}
.agent-stage-title {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 0.9rem;
    font-size: 0.95rem;
    font-weight: 700;
    color: #f8fafc;
}
.agent-grid {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 0.8rem;
}
@media (max-width: 900px) {
    .agent-grid { grid-template-columns: repeat(2, 1fr); }
}
.agent-card {
    border-radius: 14px;
    padding: 0.9rem 0.85rem;
    text-align: center;
    transition: all 0.25s ease;
    position: relative;
}
.agent-pending {
    background: rgba(15, 23, 42, 0.65);
    border: 1px dashed rgba(148, 163, 184, 0.22);
    opacity: 0.58;
}
.agent-working {
    background: linear-gradient(160deg, rgba(14, 116, 144, 0.22), rgba(30, 41, 59, 0.92));
    border: 1px solid rgba(56, 189, 248, 0.65);
    animation: cardGlow 1.6s ease-in-out infinite;
}
.agent-done {
    background: linear-gradient(160deg, rgba(16, 185, 129, 0.14), rgba(15, 23, 42, 0.9));
    border: 1px solid rgba(16, 185, 129, 0.45);
}
.agent-avatar {
    font-size: 2.15rem;
    line-height: 1.2;
    margin-bottom: 0.35rem;
    display: inline-block;
}
.agent-working .agent-avatar {
    animation: agentBounce 1.1s ease-in-out infinite;
}
.agent-role {
    font-size: 0.9rem;
    font-weight: 800;
    color: #f8fafc;
    margin-bottom: 0.15rem;
}
.agent-model {
    font-size: 0.72rem;
    color: #94a3b8;
    margin-bottom: 0.5rem;
}
.agent-bubble {
    font-size: 0.78rem;
    line-height: 1.4;
    padding: 0.35rem 0.55rem;
    border-radius: 10px;
    background: rgba(15, 23, 42, 0.75);
    color: #cbd5e1;
    min-height: 2.3rem;
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 4px;
}
.agent-working .agent-bubble {
    color: #7dd3fc;
    background: rgba(2, 132, 199, 0.18);
}
.agent-done .agent-bubble {
    color: #6ee7b7;
    background: rgba(16, 185, 129, 0.15);
}
.dot {
    width: 5px;
    height: 5px;
    border-radius: 50%;
    background: #38bdf8;
    display: inline-block;
    animation: dotPulse 1.2s infinite ease-in-out;
}
.dot:nth-child(2) { animation-delay: 0.2s; }
.dot:nth-child(3) { animation-delay: 0.4s; }

/* Footer */
.app-footer {
    margin-top: 2.5rem;
    padding-top: 1rem;
    border-top: 1px solid rgba(148, 163, 184, 0.14);
    display: flex;
    justify-content: space-between;
    flex-wrap: wrap;
    gap: 0.5rem;
    font-size: 0.78rem;
    color: #64748b;
}
</style>
"""

st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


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


def _sentiment_class(sentiment: str) -> str:
    if "多" in sentiment:
        return "tag-up"
    if "空" in sentiment:
        return "tag-down"
    return "tag-neutral"


def _clean_html(raw: str) -> str:
    """Strip leading indentation so Streamlit Markdown never treats HTML as a code block."""
    return "\n".join(line.strip() for line in raw.splitlines() if line.strip())


def _render_agent_stage(
    statuses: dict[str, str],
    notes: dict[str, str],
    tickers: list[str],
) -> str:
    """Build cute animated HTML showing the 4 AI agents working in sequence."""
    agents = [
        ("data_collector", "🕵️‍♂️", "情報小偵探", "yfinance × Tavily"),
        ("financial_analyst", "🧠", "分析小博士", "GPT-OSS 120B"),
        ("chief_editor", "✍️", "總編小記者", "GPT-OSS 20B"),
        ("card_generator", "🎨", "繪圖小畫家", "Jinja2 × Playwright"),
    ]
    done_count = sum(1 for key, *_ in agents if statuses.get(key) == "done")
    cards_html = []
    for key, avatar, role, model in agents:
        st_state = statuses.get(key, "pending")
        note = html.escape(notes.get(key, ""))
        if st_state == "working":
            cls = "agent-card agent-working"
            bubble = (
                f'<span>{note}</span>'
                '<span class="dot"></span><span class="dot"></span><span class="dot"></span>'
            )
        elif st_state == "done":
            cls = "agent-card agent-done"
            bubble = f"✅ {note}"
        else:
            cls = "agent-card agent-pending"
            bubble = f"⏳ {note or '排隊待命中...'}"

        cards_html.append(
            f"""
            <div class="{cls}">
              <div class="agent-avatar">{avatar}</div>
              <div class="agent-role">{role}</div>
              <div class="agent-model">{model}</div>
              <div class="agent-bubble">{bubble}</div>
            </div>
            """
        )

    ticker_preview = html.escape(", ".join(tickers))
    return _clean_html(
        f"""
        <div class="agent-stage">
          <div class="agent-stage-title">
            <span>🤖 AI 小隊出動中｜目標：{ticker_preview}</span>
            <span style="color:#38bdf8;font-size:0.82rem;">進度 {done_count} / 4</span>
          </div>
          <div class="agent-grid">
            {"".join(cards_html)}
          </div>
        </div>
        """
    )


def _build_share_text(card_payload: dict[str, Any]) -> str:
    """Format concise plain-text briefing suitable for Line or chat sharing."""
    if not card_payload:
        return ""
    lines = [
        f"📈 【每日 AI 投資快報｜{card_payload.get('date', '')}】",
        f"市場氛圍：{card_payload.get('market_sentiment', '')}",
        f"總結：{card_payload.get('market_summary', '')}",
        "",
    ]
    for item in card_payload.get("stock_cards", []):
        price = item.get("latest_price")
        currency = item.get("currency", "")
        chg = item.get("daily_change_pct")
        price_str = f"{currency} {price:.2f}" if price is not None else "N/A"
        chg_str = _format_pct(chg)
        lines.append(
            f"▪️ {item.get('symbol')} ({item.get('name')})｜{price_str} ({chg_str})｜{item.get('sentiment')}"
        )
        lines.append(f"   [{item.get('trend_tag')}] {item.get('one_liner')}")
    lines.append("\n※ 僅供投資研究參考，非買賣建議")
    return "\n".join(lines)


def _render_stock_report_card(report: dict[str, Any], market_info: dict[str, Any]) -> None:
    """Render a styled commercial HTML card for one stock analysis."""
    sym = html.escape(str(report.get("symbol", "")))
    name = html.escape(str(report.get("name") or market_info.get("name", sym)))
    sentiment = str(report.get("sentiment", "中性"))
    sent_cls = _sentiment_class(sentiment)

    price = market_info.get("latest_price")
    currency = html.escape(str(market_info.get("currency", "")))
    price_str = f"{currency} {price:,.2f}" if price is not None else "N/A"

    chg = market_info.get("daily_change_pct")
    chg_str = _format_pct(chg)
    chg_cls = "tag-up" if (chg is not None and chg > 0) else ("tag-down" if (chg is not None and chg < 0) else "tag-neutral")

    ma5 = market_info.get("ma_5")
    ma20 = market_info.get("ma_20")
    rsi = market_info.get("rsi_14")
    pe = market_info.get("pe_ratio")

    opp_items = "".join(f"<li>{html.escape(str(x))}</li>" for x in report.get("key_opportunities", []))
    risk_items = "".join(f"<li>{html.escape(str(x))}</li>" for x in report.get("key_risks", []))

    short_t = html.escape(str(report.get("short_term_trend", "")))
    mid_t = html.escape(str(report.get("mid_term_trend", "")))
    long_t = html.escape(str(report.get("long_term_trend", "")))

    card_html = f"""
    <div class="report-card">
      <div class="report-top">
        <div>
          <span class="report-sym">{sym}</span>
          <span class="report-name">{name}</span>
        </div>
        <div class="report-price-group">
          <span class="report-price">{price_str}</span>
          <span class="{chg_cls}">{chg_str}</span>
          <span class="{sent_cls}">{html.escape(sentiment)}</span>
        </div>
      </div>

      <div class="metrics-grid">
        <div class="metric-box">
          <div class="metric-label">5MA 短線均價</div>
          <div class="metric-val">{ma5 if ma5 is not None else 'N/A'}</div>
        </div>
        <div class="metric-box">
          <div class="metric-label">20MA 月線均價</div>
          <div class="metric-val">{ma20 if ma20 is not None else 'N/A'}</div>
        </div>
        <div class="metric-box">
          <div class="metric-label">RSI (14)</div>
          <div class="metric-val">{rsi if rsi is not None else 'N/A'}</div>
        </div>
        <div class="metric-box">
          <div class="metric-label">本益比 P/E</div>
          <div class="metric-val">{pe if pe is not None else 'N/A'}</div>
        </div>
      </div>

      <div class="callout-grid">
        <div class="callout-opp">
          <div class="callout-title" style="color:#fca5a5;">🔺 今日核心機會</div>
          <ul class="callout-list">{opp_items}</ul>
        </div>
        <div class="callout-risk">
          <div class="callout-title" style="color:#6ee7b7;">🔻 今日核心風險</div>
          <ul class="callout-list">{risk_items}</ul>
        </div>
      </div>

      <div class="trend-box">
        <div class="trend-row"><span class="trend-badge">短期</span>{short_t}</div>
        <div class="trend-row"><span class="trend-badge">中期</span>{mid_t}</div>
        <div class="trend-row"><span class="trend-badge">長期</span>{long_t}</div>
      </div>
    </div>
    """
    st.markdown(_clean_html(card_html), unsafe_allow_html=True)


# Session state defaults
if "tickers_text" not in st.session_state:
    st.session_state["tickers_text"] = "2330.TW, NVDA, AAPL"

has_groq = bool(os.getenv("GROQ_API_KEY"))
has_tavily = bool(os.getenv("TAVILY_API_KEY"))
api_ready = has_groq and has_tavily
status_pill = (
    '<span class="pill-badge pill-live">● API 就緒</span>'
    if api_ready
    else '<span class="pill-badge pill-warn">● 請檢查 .env 金鑰</span>'
)

# Top Commercial Navbar
st.markdown(
    _clean_html(
        f"""
        <div class="top-navbar">
          <div class="brand-left">
            <div class="brand-logo">✦</div>
            <div>
              <p class="brand-eyebrow">INTELLIGENT MARKET BRIEFING</p>
              <p class="brand-title">AI Pulse<span class="brand-divider">|</span>個人化投資早報</p>
            </div>
          </div>
          <div class="nav-badges">
            <span class="pill-badge">台股紅漲綠跌</span>
            {status_pill}
          </div>
        </div>
        """
    ),
    unsafe_allow_html=True,
)

# Sidebar: System status & historical cards
with st.sidebar:
    st.header("🗂️ 系統與歷史紀錄")
    st.write(f"- Groq API: {'✅ 已設定' if has_groq else '❌ 未設定'}")
    st.write(f"- Tavily API: {'✅ 已設定' if has_tavily else '❌ 未設定'}")

    st.divider()
    st.subheader("🖼️ 近期生成圖卡")
    history_files = sorted(OUTPUT_DIR.glob("daily_briefing_*.png"), reverse=True)[:8]
    if not history_files:
        st.caption("尚無歷史圖卡紀錄。")
    else:
        selected_hist = st.selectbox(
            "選擇歷史圖卡檢視",
            options=history_files,
            format_func=lambda p: p.name,
        )
        if selected_hist and selected_hist.exists():
            hist_bytes = selected_hist.read_bytes()
            st.image(hist_bytes, use_container_width=True)
            st.download_button(
                "⬇️ 下載此歷史圖卡",
                data=hist_bytes,
                file_name=selected_hist.name,
                mime="image/png",
                use_container_width=True,
            )

# Main Command Bar (Watchlist & Presets)
with st.container(border=True):
    preset_cols = st.columns([1.2, 1, 1, 1])
    preset_cols[0].markdown("**⚡ 快速帶入觀察清單：**")
    for idx, (label, preset_val) in enumerate(PRESET_WATCHLISTS.items(), start=1):
        if preset_cols[idx].button(label, use_container_width=True):
            st.session_state["tickers_text"] = preset_val

    input_col, btn_col = st.columns([4, 1.15], vertical_alignment="bottom")
    with input_col:
        tickers_input = st.text_input(
            "持股或觀察中的股票代號（逗號或空白分隔，台股請加 .TW / .TWO）",
            key="tickers_text",
            placeholder="例如：2330.TW, NVDA, AAPL",
        )
    with btn_col:
        generate_btn = st.button("🚀 生成今日投資早報", type="primary", use_container_width=True)

# Execution workflow with live animated Agent stage
if generate_btn:
    tickers = _parse_tickers(tickers_input)
    if not tickers:
        st.error("請至少輸入一個有效的股票代號。")
    elif not has_groq:
        st.error("找不到 `GROQ_API_KEY`，請先於 `.env` 或雲端 Secrets 設定後重試。")
    else:
        stage_placeholder = st.empty()
        agent_statuses = {
            "data_collector": "working",
            "financial_analyst": "pending",
            "chief_editor": "pending",
            "card_generator": "pending",
        }
        agent_notes = {
            "data_collector": f"正在抓取 {len(tickers)} 檔行情與新聞",
            "financial_analyst": "準備深度研判風險與趨勢",
            "chief_editor": "準備提煉早報精簡文案",
            "card_generator": "準備繪製高解析早報圖卡",
        }
        stage_placeholder.markdown(
            _render_agent_stage(agent_statuses, agent_notes, tickers),
            unsafe_allow_html=True,
        )

        accumulated_state: AgentState = {
            "tickers": tickers,
            "raw_market_data": {},
            "analyst_reports": [],
            "card_payload": {},
            "card_image_path": "",
        }
        graph = get_compiled_graph()

        for event in graph.stream(accumulated_state, stream_mode="updates"):
            for node_name, node_output in event.items():
                if isinstance(node_output, dict):
                    accumulated_state.update(node_output)

                if node_name == "data_collector":
                    valid_cnt = sum(
                        1
                        for b in accumulated_state["raw_market_data"].values()
                        if not b.get("market_data", {}).get("error")
                    )
                    agent_statuses["data_collector"] = "done"
                    agent_notes["data_collector"] = f"已蒐集 {valid_cnt} 檔有效數據"
                    agent_statuses["financial_analyst"] = "working"
                    agent_notes["financial_analyst"] = "分析師研判風險與趨勢中"
                elif node_name == "financial_analyst":
                    rep_cnt = len(accumulated_state["analyst_reports"])
                    agent_statuses["financial_analyst"] = "done"
                    agent_notes["financial_analyst"] = f"完成 {rep_cnt} 檔深度報告"
                    agent_statuses["chief_editor"] = "working"
                    agent_notes["chief_editor"] = "總編輯濃縮圖卡文案中"
                elif node_name == "chief_editor":
                    agent_statuses["chief_editor"] = "done"
                    agent_notes["chief_editor"] = "早報文案定稿完成"
                    agent_statuses["card_generator"] = "working"
                    agent_notes["card_generator"] = "小畫家渲染高解析 PNG 中"
                elif node_name == "card_generator":
                    agent_statuses["card_generator"] = "done"
                    agent_notes["card_generator"] = "投資早報圖卡繪製完成！"

                stage_placeholder.markdown(
                    _render_agent_stage(agent_statuses, agent_notes, tickers),
                    unsafe_allow_html=True,
                )

        st.session_state["briefing_result"] = accumulated_state
        st.session_state["generated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

result = st.session_state.get("briefing_result")

if result:
    raw_market_data = result.get("raw_market_data", {})
    analyst_reports = result.get("analyst_reports", [])
    card_payload = result.get("card_payload", {})
    card_image_path = result.get("card_image_path", "")
    generated_at = st.session_state.get("generated_at", "")

    failed_tickers = [
        (sym, bundle.get("market_data", {}).get("error"))
        for sym, bundle in raw_market_data.items()
        if bundle.get("market_data", {}).get("error")
    ]
    if failed_tickers:
        for sym, err in failed_tickers:
            st.warning(f"⚠️ `{sym}` 資料抓取失敗已略過：{err}")

    col_card, col_report = st.columns([0.95, 1.35], gap="large")

    with col_card:
        st.subheader("🖼️ 每日投資快報圖卡")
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
                type="primary",
            )
        else:
            st.info("尚未產生圖卡檔案。")

        share_text = _build_share_text(card_payload)
        if share_text:
            with st.expander("📋 複製 Line / 社群純文字早報", expanded=False):
                st.code(share_text, language="markdown")

    with col_report:
        if card_payload:
            m_sent = str(card_payload.get("market_sentiment", ""))
            m_cls = _sentiment_class(m_sent)
            st.markdown(
                _clean_html(
                    f"""
                    <div class="summary-banner">
                      <div class="summary-header">
                        <span class="summary-date">📅 {html.escape(str(card_payload.get('date', '')))}｜更新於 {html.escape(generated_at)}</span>
                        <span class="{m_cls}">{html.escape(m_sent)}</span>
                      </div>
                      <div class="summary-body">{html.escape(str(card_payload.get('market_summary', '')))}</div>
                    </div>
                    """
                ),
                unsafe_allow_html=True,
            )

        tab_analysis, tab_sources = st.tabs(["📊 深度分析報告", "📰 市場數據與新聞來源"])

        with tab_analysis:
            if not analyst_reports:
                st.warning("今日無可用的個股分析報告。")
            else:
                for report in analyst_reports:
                    sym = report.get("symbol", "")
                    if report.get("error"):
                        st.error(f"**{sym}** 分析失敗：{report['error']}")
                        continue
                    market_info = raw_market_data.get(sym, {}).get("market_data", {})
                    _render_stock_report_card(report, market_info)

        with tab_sources:
            for sym, bundle in raw_market_data.items():
                m_data = bundle.get("market_data", {})
                news_list = bundle.get("news", [])
                if m_data.get("error"):
                    continue
                with st.expander(f"📌 {sym}（{m_data.get('name', sym)}）數據與新聞依據", expanded=True):
                    d1, d2, d3, d4 = st.columns(4)
                    d1.metric("5日漲跌幅", _format_pct(m_data.get("five_day_change_pct")))
                    d2.metric("量能日變動", _format_pct(m_data.get("volume_change_pct")))
                    d3.metric("52週高點", f"{m_data.get('week_52_high') or 'N/A'}")
                    d4.metric("52週低點", f"{m_data.get('week_52_low') or 'N/A'}")

                    st.markdown("**相關財經新聞來源（Tavily Search）：**")
                    if not news_list:
                        st.caption("查無近期新聞。")
                    else:
                        for item in news_list:
                            if item.get("error"):
                                st.caption(f"⚠️ {item['error']}")
                                continue
                            title = item.get("title") or "無標題"
                            url = item.get("url") or "#"
                            pub = item.get("published_date") or ""
                            snippet = (item.get("content") or "")[:160]
                            st.markdown(f"- [{title}]({url}) `{pub}`  \n  <small style='color:#94a3b8;'>{html.escape(snippet)}...</small>", unsafe_allow_html=True)
else:
    c1, c2, c3 = st.columns(3, gap="medium")
    c1.markdown(
        """
        <div class="feature-card">
          <div class="feature-step">STEP 01 · DATA COLLECTOR</div>
          <div class="feature-title">⚡ 即時行情與新聞平行蒐集</div>
          <div class="feature-desc">同步呼叫 yfinance 與 Tavily Search API，自動計算 5MA、20MA、RSI(14)、量能變化與近期關鍵財經新聞。</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c2.markdown(
        """
        <div class="feature-card">
          <div class="feature-step">STEP 02 · FINANCIAL ANALYST</div>
          <div class="feature-title">🧠 120B 深度風險與趨勢研判</div>
          <div class="feature-desc">由 Groq 託管 OpenAI GPT-OSS 120B 模型產出結構化繁體中文報告，涵蓋核心機會、風險與短/中/長期趨勢。</div>
        </div>
        """,
        unsafe_allow_html=True,
    )
    c3.markdown(
        """
        <div class="feature-card">
          <div class="feature-step">STEP 03 · EDITOR & CARD GEN</div>
          <div class="feature-title">🎨 20B 精煉文案與圖卡生成</div>
          <div class="feature-desc">GPT-OSS 20B 提煉極簡早報摘要，透過 Jinja2 與 Playwright 無頭瀏覽器輸出 2x 高解析度 Line 分享圖卡。</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    """
    <div class="app-footer">
      <span>AI Pulse Briefing · Powered by LangGraph &amp; Groq GPT-OSS</span>
      <span>免責聲明：本系統產出內容僅供金融資訊研究參考，不構成任何投資買賣建議。</span>
    </div>
    """,
    unsafe_allow_html=True,
)
