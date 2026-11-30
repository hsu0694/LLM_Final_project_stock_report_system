# AGENTS.md - 專案開發規範

本文件定義「個人化 AI 投資早報與視覺圖卡生成系統」的架構原則與開發規範，所有後端與前端開發皆須遵守。

## 1. 架構分離原則
- **後端引擎 (`src/`) 與前端展示層 (`app.py`, 未來的 `line_bot.py`) 完全解耦**：
  - `src/` 不得依賴 `streamlit` 或任何前端套件。
  - 前端僅負責接收使用者輸入（股票代號清單）、呼叫 `src/graph.py` 編譯好的 LangGraph，並展示結果與 PNG 圖卡。
- **模組獨立可測**：`src/tools.py` 與 `src/graph.py` 應保留 `if __name__ == "__main__":` 測試入口，方便單獨除錯。

## 2. LLM 與 Structured Outputs 規範 (Groq + OpenAI GPT-OSS)
- **LLM 供應商**：統一使用 `langchain_groq.ChatGroq`，不得使用 `langchain-google-genai`。
- **模型分工**：
  - `financial_analyst` 節點：必須使用 `model="openai/gpt-oss-120b"`，負責深度風險機會與短/中/長期分析。
  - `chief_editor` 節點：必須使用 `model="openai/gpt-oss-20b"`，負責高速提煉重點與輸出圖卡精簡文案。
- **JSON 輸出防呆（強制要求）**：
  - 所有結構化輸出必須在 `src/state.py` 使用 `pydantic.BaseModel` 明確定義欄位與型別。
  - 初始化 `ChatGroq` 時**必須**加上 `reasoning_format="parsed"`，並搭配 `.with_structured_output(Schema)`，避免模型的 `<think>` 推理標籤干擾 JSON 解析。

## 3. Multi-Agent 工作流節點 (`src/nodes.py`)
1. `data_collector`：平行呼叫 `yfinance` 與 `Tavily` 取得各股最新股價數據與今日新聞。
2. `financial_analyst`：綜合數據與新聞，產出各股「今日核心風險與機會」及「短/中/長期趨勢分析」。
3. `chief_editor`：去除冗言贅字，提煉「一句話市場總結」與「早報圖卡精簡文案」（嚴格 Pydantic JSON）。
4. `card_generator`：將 JSON 數據注入 `templates/daily_card.html` (Jinja2)，透過 `Playwright` 無頭瀏覽器渲染輸出高解析度 PNG 至 `output/`。

## 4. 安全性與版控
- API Keys (`GROQ_API_KEY`, `TAVILY_API_KEY`) 僅存放於 `.env`（透過 `python-dotenv` 載入），嚴禁寫死於程式碼或提交至 Git。
