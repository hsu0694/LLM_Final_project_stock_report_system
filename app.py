"""Phase 1 Frontend: Streamlit interactive web app for AI Stock Briefing."""

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

st.set_page_config(page_title="個人化 AI 投資早報", page_icon="📈", layout="wide")
st.title("📈 個人化 AI 投資早報與視覺圖卡生成系統")
st.caption("Phase 1 Demo — 後端引擎由 LangGraph + Groq (OpenAI GPT-OSS) 驅動")

tickers_input = st.text_input(
    "請輸入持股或觀察中的股票代號（以逗號分隔）",
    value="2330.TW, NVDA, AAPL",
)

if st.button("生成今日投資早報", type="primary"):
    # TODO: 呼叫 src.graph.build_graph() 執行 Multi-Agent 工作流並顯示報告與 PNG 圖卡
    st.info(f"專案骨架已就緒，待實作後端節點後即可分析：{tickers_input}")
