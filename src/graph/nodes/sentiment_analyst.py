from config.app_config import config
from config.logger_config import logger
from src.graph.state import StockState
from src.prompts.sentiment_analyst_prompt import SENTIMENT_ANALYST_PROMPT
from src.tools.stocktwits_client import get_stocktwits_messages
from src.tools.yfinance_client import get_yfinance_news
from src.utils.llm_utils import call_llm_json


def _format_stocktwits(messages: list[dict]) -> str:
    """Форматирует сообщения StockTwits в читаемый текст."""
    if not messages:
        return "Сообщения отсутствуют"
    parts = []
    for m in messages[:30]:
        body = m.get("body", "")
        sentiment = m.get("entities", {}).get("sentiment", {})
        label = sentiment.get("basic", "Neutral") if sentiment else "Neutral"
        parts.append(f"[{label}] {body}")
    return "\n".join(parts)


def _format_news(news: list[dict]) -> str:
    """Форматирует новости yfinance в читаемый текст."""
    if not news:
        return "Новости отсутствуют"
    parts = []
    for item in news[:10]:
        title = item.get("title", "")
        publisher = item.get("publisher", "")
        parts.append(f"- {title} ({publisher})")
    return "\n".join(parts)


async def sentiment_analyst_node(state: StockState) -> dict:
    """
    Анализ настроений: StockTwits + новости Yahoo Finance → sentiment и sentiment_score.

    Args:
        state: Текущее состояние графа

    Returns:
        dict с ключами sentiment (str), sentiment_score (int), catalysts (list[str])
    """
    ticker = state["ticker"]
    logger.info(f"Анализ настроений: {ticker}")

    messages = get_stocktwits_messages(ticker)
    news = get_yfinance_news(ticker)

    prompt = SENTIMENT_ANALYST_PROMPT.format(
        ticker=ticker,
        stocktwits_count=len(messages),
        stocktwits_messages=_format_stocktwits(messages),
        yfinance_news=_format_news(news),
    )

    try:
        result = await call_llm_json(config.sentiment_model, prompt, ticker)
        sentiment = result.get("sentiment", "")
        sentiment_score = int(result.get("sentiment_score", 0))
        catalysts = result.get("catalysts", [])
    except Exception as e:
        logger.error(f"Ошибка LLM в sentiment_analyst для {ticker}: {e}", exc_info=True)
        sentiment = f"Ошибка анализа: {e}"
        sentiment_score = 0
        catalysts = []

    logger.info(f"Анализ настроений завершён: {ticker}, sentiment_score={sentiment_score}")
    return {"sentiment": sentiment, "sentiment_score": sentiment_score, "catalysts": catalysts}
