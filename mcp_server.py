"""MCP-сервер (stdio) с инструментами для анализа акций.

Запуск: uv run python mcp_server.py
Регистрируется в Claude Code через .mcp.json (сервер "stock-research").
"""

import pandas as pd
from mcp.server.fastmcp import FastMCP

from config.logger_config import logger
# from src.tools.ibkr_client import ibkr_fundamental_data  # временно отключён (нет подписки на фундаментал IBKR)
from src.tools.macrotrends_client import get_macrotrends_history as _get_macrotrends_history
from src.tools.search_client import search_seeking_alpha as _search_seeking_alpha
from src.tools.stocktwits_client import get_stocktwits_messages as _get_stocktwits_messages
from src.tools.sws_scraper import scrape_sws
from src.tools.yfinance_client import get_yfinance_news, get_yfinance_stats

mcp = FastMCP("stock-research")


@mcp.tool()
def get_stock_stats(ticker: str) -> dict:
    """Get Yahoo Finance fundamentals for a ticker: company info (valuation, margins,
    dividends, growth), income statement, balance sheet and cash flow statement.
    Use for express analysis of financial health."""
    data = get_yfinance_stats(ticker)
    return {
        "info": data["info"],
        "financials": data["financials"].to_string(),
        "balance_sheet": data["balance_sheet"].to_string(),
        "cashflow": data["cashflow"].to_string(),
    }


@mcp.tool()
def get_stock_news(ticker: str) -> list[dict]:
    """Get latest Yahoo Finance news for a ticker (title, publisher, link, time).
    Use for news background and catalyst detection."""
    return get_yfinance_news(ticker)


@mcp.tool()
async def get_macrotrends_history(ticker: str) -> dict:
    """Get up to 10 years of annual fundamentals from Macrotrends: income statement,
    balance sheet, cash flow statement and financial ratios (statement values in
    millions USD). Use for deep analysis of long-term trends: revenue/EPS growth,
    margin stability, debt dynamics, FCF and dividend history."""
    data = await _get_macrotrends_history(ticker)
    return {
        key: pd.DataFrame.from_dict(table, orient="index").to_string() if table else ""
        for key, table in data.items()
    }


@mcp.tool()
async def scrape_simply_wall_st(ticker: str) -> dict:
    """Scrape Simply Wall St for a ticker: Snowflake scores (value, future, past,
    health, dividend — each 0-6, total 0-30) and a text summary.
    Use for express analysis. Works without login; with HEADLESS_MODE=false and
    no saved session it opens a browser and waits for manual login."""
    return await scrape_sws(ticker)


@mcp.tool()
async def search_seeking_alpha(ticker: str, max_results: int = 10) -> list[dict]:
    """Get recent Seeking Alpha analysis articles for a ticker (title, link, snippet
    with the article's summary bullet points).
    Use for deep analysis: bull/bear arguments, risks, expert opinions.
    NOTE: may require manual browser login on first run."""
    return await _search_seeking_alpha(ticker, max_results)


@mcp.tool()
def get_stocktwits_messages(ticker: str) -> list[dict]:
    """Get latest StockTwits messages for a ticker (body, sentiment, created_at, user).
    Use for retail sentiment analysis: fear/greed, rumors, insider mentions."""
    messages = _get_stocktwits_messages(ticker)
    return [
        {
            "body": m.get("body", ""),
            "sentiment": (m.get("entities") or {}).get("sentiment"),
            "created_at": m.get("created_at", ""),
            "username": (m.get("user") or {}).get("username", ""),
        }
        for m in messages
    ]


# Временно отключён: аккаунт IBKR без подписки на фундаментальные данные (ошибка 10358).
# Для включения раскомментировать вместе с импортом ibkr_fundamental_data и вернуть вызов в SKILL.md.
# @mcp.tool()
# async def get_ibkr_fundamentals(ticker: str, exchange: str = "SMART", currency: str = "USD") -> dict:
#     """Get Interactive Brokers fundamental data for a ticker: financial reports summary,
#     key ratios and analyst estimates (XML strings). Use for deep analysis.
#     Requires TWS/IB Gateway running on port 7497; returns empty strings otherwise."""
#     return await ibkr_fundamental_data(ticker, exchange, currency)


if __name__ == "__main__":
    logger.info("Запуск MCP-сервера stock-research (stdio)")
    mcp.run()
