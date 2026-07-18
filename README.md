# Stock Research Agent

Набор MCP-инструментов и skill для Claude Code для многоэтапного анализа акций. Анализ запускается прямо в чате Claude Code командой `/analyze-stock <TICKER>`: Claude проводит воронку отбора и генерирует итоговый Markdown-отчёт.

## Архитектура

```
/analyze-stock TICKER
        │
[Экспресс-анализ] → гейт 1 → [Глубокий анализ] → гейт 2 → [Сентимент] → [Отчёт]
                      ↓                            ↓
                    отказ                        отказ
```

| Этап | MCP-инструменты | Результат |
|---|---|---|
| Экспресс-анализ | `scrape_simply_wall_st`, `get_stock_stats` | `express_score` (0–100) |
| Глубокий анализ | `search_seeking_alpha`, `get_ibkr_fundamentals` | `deep_score`, `risk_flag`, профиль (растущая/доходная) |
| Сентимент | `get_stocktwits_messages`, `get_stock_news` | `sentiment_score` (−100…+100), катализаторы |
| Отчёт | — | Markdown-отчёт в чате и в `reports/` |

**Гейт 1:** `express_score >= 50` → продолжить, иначе отклонить
**Гейт 2:** `risk_flag != FAIL` и `deep_score >= 40` → продолжить, иначе отклонить

Роль LLM выполняет сам Claude: методология анализа описана в `.claude/skills/analyze-stock/SKILL.md`, критерии отбора — в `.claude/rules/`.

## Требования

- Python 3.11+
- [uv](https://docs.astral.sh/uv/)
- Claude Code
- Interactive Brokers TWS или IB Gateway (опционально, для глубокого анализа)

## Установка

```bash
# Клонировать репозиторий
git clone <repo-url>
cd stock_research

# Установить зависимости
uv sync

# Установить браузер для Playwright
uv run playwright install chromium

# Настроить переменные окружения
cp .env_example .env
```

MCP-сервер описан в `.mcp.json` и подключается автоматически при открытии проекта в Claude Code (проверить: команда `/mcp`).

## Запуск

В чате Claude Code:

```
/analyze-stock <TICKER>
```

Отчёт выводится в чат и сохраняется в `reports/<TICKER>_YYYY-MM-DD.md`.

Ручной запуск MCP-сервера для отладки:

```bash
uv run python mcp_server.py
```

## Simply Wall St / Seeking Alpha — авторизация

Сайты требуют авторизации. При первом запуске соответствующего инструмента:
1. Браузер откроется в режиме `HEADLESS_MODE=false`
2. В консоли появится сообщение с просьбой войти на сайт
3. После входа сессия автоматически сохранится в `browser_session/`
4. При последующих запусках авторизация не требуется

## Interactive Brokers (опционально)

Для `get_ibkr_fundamentals` необходим запущенный TWS или IB Gateway с включённым API:

- TWS: `File → Global Configuration → API → Settings → Enable ActiveX and Socket Clients`
- Порт по умолчанию: `7497` (paper trading), `7496` (live)

При недоступном IBKR глубокий анализ выполняется только на данных Seeking Alpha.

## Структура проекта

```
stock_research/
├── mcp_server.py                  # MCP-сервер (stdio) с инструментами
├── .mcp.json                      # Регистрация сервера в Claude Code
├── .claude/
│   ├── skills/analyze-stock/      # Skill: воронка анализа /analyze-stock
│   └── rules/                     # Методология: метрики и критерии отбора
├── config/
│   ├── app_config.py              # Загрузка конфигурации
│   ├── constants.py               # Пути к директориям
│   └── logger_config.py           # Настройка loguru
├── src/
│   ├── tools/
│   │   ├── sws_scraper.py              # Парсинг Simply Wall St (Playwright)
│   │   ├── yfinance_client.py          # Yahoo Finance
│   │   ├── stocktwits_client.py        # StockTwits API
│   │   ├── search_client.py            # Seeking Alpha (Playwright)
│   │   └── ibkr_client.py              # Interactive Brokers (опционально)
│   ├── utils/
│   │   └── browser_utils.py       # Playwright утилиты
│   └── views/
│       └── config.py              # Pydantic-модель AppConfig
├── reports/                       # Сгенерированные отчёты
├── logs/                          # Логи приложения
├── browser_session/               # Сохранённые сессии браузера
└── pyproject.toml
```
