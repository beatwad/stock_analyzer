from typing import TypedDict


class StockState(TypedDict):
    ticker: str

    # Экспресс-анализ (express_analyst)
    sws_score: int
    sws_summary: str

    # Глубокий анализ (deep_analyst)
    deep_score: int
    deep_analysis: str
    risk_flag: str  # "OK" | "WARN" | "FAIL"

    # Анализ настроений (sentiment_analyst)
    sentiment: str
    sentiment_score: int
    catalysts: list[str]

    # Итоговый отчёт (final_reporter)
    final_report: str
