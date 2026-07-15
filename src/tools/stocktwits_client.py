import httpx

from config.app_config import config
from config.logger_config import logger

STOCKTWITS_API_URL = "https://api.stocktwits.com/api/2/streams/symbol/{ticker}.json"

# Без браузерного User-Agent API отвечает 403
STOCKTWITS_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


def get_stocktwits_messages(ticker: str) -> list[dict]:
    """
    Возвращает последние сообщения StockTwits по тикеру.

    Args:
        ticker: Тикер акции (например, "AAPL")

    Returns:
        Список сообщений с полями: body, sentiment, created_at, user
    """
    logger.info(f"Запрос StockTwits сообщений для {ticker}")
    url = STOCKTWITS_API_URL.format(ticker=ticker)
    try:
        response = httpx.get(url, headers=STOCKTWITS_HEADERS, timeout=config.stocktwits_timeout)
        response.raise_for_status()
        messages = response.json().get("messages", [])
        logger.debug(f"Получено {len(messages)} сообщений StockTwits для {ticker}")
        return messages
    except httpx.HTTPStatusError as e:
        logger.warning(f"StockTwits вернул ошибку для {ticker}: {e.response.status_code}")
        return []
    except httpx.RequestError as e:
        logger.warning(f"Ошибка сети при запросе StockTwits для {ticker}: {e}")
        return []
    except Exception as e:
        logger.error(f"Неожиданная ошибка StockTwits для {ticker}: {e}", exc_info=True)
        return []
