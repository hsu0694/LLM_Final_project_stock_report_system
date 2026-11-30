# 個人化 AI 投資早報與視覺圖卡生成系統 (AI Stock Briefing)

《文字與圖像生成的原理與實務》期末專案。使用者輸入持股或觀察中的股票代號清單（例如 `2330.TW`, `NVDA`, `AAPL`），系統透過 LangGraph Multi-Agent 自動抓取即時股價與今日新聞，產出精簡的「今日風險與機會報告」及「各股短/中/長期趨勢分析」，並進一步將核心摘要渲染成高解析度的「每日投資快報視覺圖卡（PNG）」。

## 技術棧 (Tech Stack)

- **Agent 編排核心**：LangGraph (`StateGraph`) + LangChain
- **大型語言模型**：Groq API (`langchain-groq`) 託管 OpenAI GPT-OSS 系列模型
  - `financial_analyst` 節點：`openai/gpt-oss-120b`（深度風險機會與短/中/長期分析）
  - `chief_editor` 節點：`openai/gpt-oss-20b`（高速提煉重點與輸出圖卡 JSON）
- **金融與新聞資料源**：`yfinance`（股價、漲跌幅、估值數據）+ `tavily-python`（今日關鍵財經新聞）
- **視覺圖卡生成**：HTML/CSS (`Jinja2`) + `Playwright`（無頭瀏覽器截圖轉高解析度 PNG）
- **前端介面**：Phase 1 使用 `Streamlit` 打造互動網頁；Phase 2 預留模組化接口給 Line Bot 推播

## 專案架構

```text
.
├── .env                  # 存放 GROQ_API_KEY 與 TAVILY_API_KEY（不納入版控）
├── .env.example          # 環境變數範本檔
├── .gitignore            # Git 忽略清單
├── requirements.txt      # Python 套件清單
├── README.md             # 專案說明文件
├── AGENTS.md             # 開發與 Agent 規範
├── src/                  # 【核心後端引擎】與前端完全解耦
│   ├── __init__.py
│   ├── state.py          # LangGraph Shared State 與 Pydantic 輸出格式
│   ├── tools.py          # yfinance 與 Tavily Search 資料抓取函式
│   ├── nodes.py          # 4 個 Agent 節點 (Collector, Analyst, Editor, CardGen)
│   └── graph.py          # 組裝並編譯 LangGraph StateGraph
├── templates/            # 【視覺圖卡樣板】
│   └── daily_card.html   # 早報圖卡 HTML/CSS 設計稿（預留 Jinja2 變數槽位）
├── output/               # 存放自動生成的每日早報 PNG 圖卡
└── app.py                # 【Phase 1 前端】Streamlit 互動式網頁入口
```

## 快速開始 (Setup)

1. **建立虛擬環境並安裝套件**
   ```bash
   python -m venv .venv
   # Windows PowerShell
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **安裝 Playwright 瀏覽器核心**
   ```bash
   playwright install chromium
   ```

3. **設定環境變數**
   ```bash
   cp .env.example .env
   # 編輯 .env 填入你的 GROQ_API_KEY 與 TAVILY_API_KEY
   ```

4. **獨立測試與啟動（開發完成後）**
   ```bash
   python -m src.tools     # 測試台美股與新聞資料抓取
   python -m src.graph     # 測試 LangGraph 工作流
   streamlit run app.py    # 啟動 Phase 1 Streamlit 網頁
   ```
