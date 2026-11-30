"""Data collection tools wrapping yfinance and Tavily Search API."""

from typing import Any


def fetch_stock_data(symbol: str) -> dict[str, Any]:
    """Fetch latest price, change percentage, and valuation metrics via yfinance."""
    # TODO: 實作 yfinance 股價與基本面抓取邏輯
    raise NotImplementedError("fetch_stock_data is not implemented yet.")


def fetch_stock_news(symbol: str, max_results: int = 5) -> list[dict[str, Any]]:
    """Fetch today's key financial news via Tavily Search API."""
    # TODO: 實作 Tavily Search 新聞抓取邏輯
    raise NotImplementedError("fetch_stock_news is not implemented yet.")


if __name__ == "__main__":
    print("src/tools.py skeleton ready. Implement fetch_stock_data & fetch_stock_news next.")
