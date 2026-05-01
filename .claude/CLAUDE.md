# Stock Research Agent — CLAUDE.md

## Running the Application

```bash
uv run python main.py AAPL
uv run python <filename>.py
```

## Architecture

Multi-stage LangGraph pipeline that filters stocks by ticker and writes a Markdown report to `reports/`.

```
[express_analyst] → gate_1 → [deep_analyst] → gate_2 → [sentiment_analyst] → [final_reporter]
                       ↓                          ↓
                    END (reject)              END (reject)
```

| Node | Tools | Output |
|---|---|---|
| `express_analyst` | `scrape_sws()`, `get_yfinance_stats()` | `sws_score` (0–100), `sws_summary` |
| `gate_1` | — | `sws_score >= 50` → continue, else END |
| `deep_analyst` | `search_seeking_alpha()`, `ibkr_fundamental_data()` | `deep_score`, `deep_analysis`, `risk_flag` |
| `gate_2` | — | `risk_flag != FAIL` and `deep_score >= 40` → continue, else END |
| `sentiment_analyst` | `get_stocktwits_messages()`, `get_yfinance_news()` | `sentiment`, `sentiment_score`, `catalysts` |
| `final_reporter` | — | `final_report` (Markdown file in `reports/`) |

## Key Files

- `config/app_config.py` — exports `config` (AppConfig) and `HEADLESS_MODE`
- `config/constants.py` — all path constants (`REPORTS_DIR`, `LOG_DIR`, `BROWSER_STORAGE_STATE`)
- `config/logger_config.py` — loguru logger; import as `from config.logger_config import logger`
- `src/graph/state.py` — `StockState` TypedDict
- `src/graph/pipeline.py` — `build_pipeline()` → compiled LangGraph
- `src/utils/llm_utils.py` — `call_llm_json()` / `call_llm_text()` via litellm + OpenRouter
- `src/views/config.py` — Pydantic `AppConfig` (models, timeouts, gate thresholds)
- `src/views/secrets.py` — Pydantic `Secrets` (API keys from `.env`)

## LLM Calls

LLM access goes through litellm via **OpenRouter** (not direct Gemini API). Always use the helpers:

```python
from src.utils.llm_utils import call_llm_json, call_llm_text

result = await call_llm_json(model=config.express_analyst_model, prompt=prompt, ticker=ticker)
text   = await call_llm_text(model=config.deep_analyst_model, prompt=prompt, ticker=ticker)
```

Model identifiers use the `openrouter/google/...` prefix (e.g. `openrouter/google/gemini-2.5-flash-lite`).

## LangGraph Node Pattern

```python
from src.graph.state import StockState
from config.logger_config import logger

async def my_node(state: StockState) -> dict:
    ticker = state["ticker"]
    logger.info(f"My node: {ticker}")
    # ...
    return {"some_key": value}
```

## Prompts

All prompts live in `src/prompts/` as plain string constants with `{placeholder}` variables.
Format with `.format(...)` in the node before calling the LLM.

## Data Sources

| Source | Client | Notes |
|---|---|---|
| Simply Wall St | `src/tools/sws_scraper.py` | Playwright + session in `browser_session/state.json` |
| Yahoo Finance | `src/tools/yfinance_client.py` | `get_yfinance_stats()`, `get_yfinance_news()` |
| Seeking Alpha | `src/tools/search_client.py` | Via Serper API |
| StockTwits | `src/tools/stocktwits_client.py` | Public JSON API |
| IBKR | `src/tools/ibkr_client.py` | Optional; TWS/Gateway on port 7497 |

## Playwright (Simply Wall St)

```python
from src.utils.browser_utils import create_playwright_browser, save_browser_session

browser, context, page = await create_playwright_browser()
# interact...
await save_browser_session(context)
await browser.close()
```

On first run with no saved session, the browser opens (non-headless) and waits for manual login, polling every 30 s.

## Configuration & Secrets

Secrets go in `.env` (copy from `.env_example`). Never commit them. Access via:

```python
from src.views.secrets import secrets   # secrets.open_router_api_key, etc.
from config.app_config import config    # config.express_analyst_model, etc.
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
