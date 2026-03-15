# Stock Research Agent

Автономный Python-агент для многоэтапного анализа акций. По тикеру проводит воронку отбора и генерирует итоговый Markdown-отчёт.

## Архитектура

```
[express_analyst] → gate_1 → [deep_analyst] → gate_2 → [sentiment_analyst] → [final_reporter]
                      ↓                          ↓
                     END                        END
```

| Узел | Источники | Результат |
|---|---|---|
| `express_analyst` | Simply Wall St (Playwright), yfinance | `sws_score` (0–100), `sws_summary` |
| `deep_analyst` | Seeking Alpha (Serper), IBKR TWS | `deep_score`, `deep_analysis`, `risk_flag` |
| `sentiment_analyst` | StockTwits, yfinance news | `sentiment`, `sentiment_score`, `catalysts` |
| `final_reporter` | Весь State | `final_report` (Markdown-файл) |

**Gate 1:** `sws_score >= 50` → продолжить, иначе отклонить  
**Gate 2:** `risk_flag != FAIL` и `deep_score >= 40` → продолжить, иначе отклонить

## Требования

- Python 3.11+
- [uv](https://docs.astral.sh/uv/)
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
# Заполнить .env: GEMINI_API_KEY, SERPER_API_KEY
```

## Запуск

```bash
uv run python main.py AAPL
```

Отчёт сохраняется в `reports/AAPL_YYYY-MM-DD.md`.

## Конфигурация

Все настройки через `.env`. Обязательные переменные:

| Переменная | Описание |
|---|---|
| `GEMINI_API_KEY` | API-ключ Google Gemini |
| `SERPER_API_KEY` | API-ключ [Serper](https://serper.dev) для поиска Seeking Alpha |

Опциональные переменные с дефолтными значениями см. в `.env_example`.

## Simply Wall St — авторизация

Сайт требует авторизации. При первом запуске:
1. Браузер откроется в режиме `HEADLESS_MODE=false`
2. В консоли появится сообщение с просьбой войти на `simplywall.st`
3. После входа сессия автоматически сохранится в `browser_session/state.json`
4. При последующих запусках авторизация не требуется

## Interactive Brokers (опционально)

Для работы `deep_analyst` необходим запущенный TWS или IB Gateway с включённым API:

- TWS: `File → Global Configuration → API → Settings → Enable ActiveX and Socket Clients`
- Порт по умолчанию: `7497` (paper trading), `7496` (live)

При недоступном IBKR глубокий анализ выполняется только на данных Seeking Alpha.

## Структура проекта

```
stock_research/
├── main.py                        # Точка входа
├── config/
│   ├── app_config.py              # Загрузка конфигурации
│   ├── constants.py               # Пути к директориям
│   └── logger_config.py           # Настройка loguru
├── src/
│   ├── graph/
│   │   ├── state.py               # StockState (TypedDict)
│   │   ├── gates.py               # gate_1, gate_2
│   │   ├── pipeline.py            # Сборка LangGraph-графа
│   │   └── nodes/                 # Узлы графа
│   │       ├── express_analyst.py      # Экспресс-аналитик
│   │       ├── deep_analyst.py         # Глубокий аналитик
│   │       ├── sentiment_analyst.py    # Анализ настроений
│   │       └── final_reporter.py       # Итоговый отчёт
│   ├── tools/                    # Утилиты
│   │   ├── sws_scraper.py              # Парсинг Simply Wall St (Playwright)
│   │   ├── yfinance_client.py          # Yahoo Finance
│   │   ├── stocktwits_client.py        # StockTwits API
│   │   ├── search_client.py            # Serper / Seeking Alpha
│   │   └── ibkr_client.py              # Interactive Brokers (опционально)
│   ├── prompts/                   # Промпты
│   │   ├── express_analyst_prompt.py
│   │   ├── deep_analyst_prompt.py
│   │   ├── sentiment_analyst_prompt.py
│   │   └── final_reporter_prompt.py
│   ├── utils/
│   │   ├── browser_utils.py       # Playwright утилиты
│   │   └── llm_utils.py           # LLM-вызовы через litellm
│   └── views/
│       ├── config.py              # Pydantic-модель AppConfig
│       └── secrets.py             # Pydantic-модель Secrets
├── reports/                       # Сгенерированные отчёты
├── logs/                          # Логи приложения
├── browser_session/               # Сохранённая сессия браузера
└── pyproject.toml
```
