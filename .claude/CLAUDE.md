# Stock Research Agent — CLAUDE.md

## Что это

MCP-сервер с инструментами получения данных об акциях + skill `/analyze-stock <TICKER>`, по которому Claude сам проводит многоэтапный анализ акции в чате и сохраняет Markdown-отчёт в `reports/`.

```
[Экспресс-анализ] → гейт 1 → [Глубокий анализ] → гейт 2 → [Сентимент] → [Отчёт]
                      ↓                            ↓
                    отказ                        отказ
```

Методология анализа: `.claude/skills/analyze-stock/SKILL.md` (воронка, оценки, гейты, формат отчёта). Критерии отбора акций: `.claude/rules/`.

## Запуск

```bash
uv run python mcp_server.py    # ручной запуск MCP-сервера (отладка)
uv run python <filename>.py
```

В Claude Code сервер `stock-research` подключается автоматически через `.mcp.json`.

## MCP-инструменты (mcp_server.py)

| Инструмент | Обёртка над | Источник |
|---|---|---|
| `get_stock_stats` | `get_yfinance_stats()` | Yahoo Finance |
| `get_stock_news` | `get_yfinance_news()` | Yahoo Finance |
| `scrape_simply_wall_st` | `scrape_sws()` | Simply Wall St (Playwright) |
| `search_seeking_alpha` | `search_seeking_alpha()` | Seeking Alpha (Playwright) |
| `get_stocktwits_messages` | `get_stocktwits_messages()` | StockTwits JSON API |
| `get_macrotrends_history` | `get_macrotrends_history()` | Macrotrends (Playwright), 10 лет годовой отчётности |
| `get_ibkr_fundamentals` | `ibkr_fundamental_data()` | IBKR TWS/Gateway, порт 7497 — **временно отключён** (закомментирован в mcp_server.py, нет подписки на фундаментал) |

`mcp_server.py` — тонкие обёртки: сериализация (DataFrame → строка, обрезка сообщений StockTwits) и docstring-описания. Логика — в `src/tools/`.

**Важно:** stdout зарезервирован под stdio-протокол MCP — логи только в stderr/файлы (см. `config/logger_config.py`). Ничего не печатать в stdout в коде, импортируемом сервером.

## Key Files

- `mcp_server.py` — MCP-сервер (FastMCP, stdio)
- `.mcp.json` — регистрация сервера в Claude Code
- `.claude/skills/analyze-stock/SKILL.md` — воронка анализа
- `config/app_config.py` — exports `config` (AppConfig) and `HEADLESS_MODE`
- `config/constants.py` — all path constants (`REPORTS_DIR`, `LOG_DIR`, `BROWSER_STORAGE_STATE`)
- `config/logger_config.py` — loguru logger; import as `from config.logger_config import logger`
- `src/views/config.py` — Pydantic `AppConfig` (headless mode, timeouts)

## Data Sources

| Source | Client | Notes |
|---|---|---|
| Simply Wall St | `src/tools/sws_scraper.py` | Playwright + session in `browser_session/state.json` |
| Yahoo Finance | `src/tools/yfinance_client.py` | `get_yfinance_stats()`, `get_yfinance_news()` |
| Seeking Alpha | `src/tools/search_client.py` | Playwright + session in `browser_session/sa_state.json` |
| StockTwits | `src/tools/stocktwits_client.py` | Public JSON API |
| Macrotrends | `src/tools/macrotrends_client.py` | Playwright (Cloudflare) + session in `browser_session/mt_state.json`; логин не нужен |
| IBKR | `src/tools/ibkr_client.py` | Optional; TWS/Gateway on port 7497 |

## Playwright (Simply Wall St / Seeking Alpha)

```python
from src.utils.browser_utils import create_playwright_browser, save_browser_session

browser, context, page = await create_playwright_browser()
# interact...
await save_browser_session(context)
await browser.close()
```

On first run with no saved session, the browser opens (non-headless) and waits for manual login, polling every 30 s. Поэтому первый вызов `scrape_simply_wall_st` / `search_seeking_alpha` может занять минуты.

## Configuration

Настройки в `.env` (copy from `.env_example`). Access via:

```python
from config.app_config import config    # config.sws_page_timeout, etc.
```

## Error Handling Rules

- Never use bare `except:`
- Always include ticker/URL/stage in log messages
- Graceful degradation: if one source fails, continue with the rest

## Logging

```python
logger.info(f"Starting analysis for {ticker}")
logger.warning(f"SWS unavailable for {ticker}, skipping")
logger.error(f"Unexpected error for {ticker}: {e}", exc_info=True)
```

Never log API keys or tokens.
