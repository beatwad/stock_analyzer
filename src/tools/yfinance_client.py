import yfinance as yf

from config.logger_config import logger


def get_yfinance_stats(ticker: str) -> dict:
    """
    Возвращает базовые финансовые данные по тикеру.

    Args:
        ticker: Тикер акции (например, "AAPL")

    Returns:
        dict с ключами: info, financials, balance_sheet, cashflow
    """
    logger.info(f"Запрос yfinance данных для {ticker}")
    try:
        stock = yf.Ticker(ticker)
        return {
            "info": stock.info,
            "financials": stock.financials,
            "balance_sheet": stock.balance_sheet,
            "cashflow": stock.cashflow,
        }
    except Exception as e:
        logger.error(f"Ошибка получения yfinance данных для {ticker}: {e}", exc_info=True)
        raise


def get_yfinance_news(ticker: str) -> list[dict]:
    """
    Возвращает последние новости по тикеру из Yahoo Finance.

    Args:
        ticker: Тикер акции

    Returns:
        Список новостей (title, link, publisher, providerPublishTime)
    """
    logger.info(f"Запрос новостей yfinance для {ticker}")
    try:
        stock = yf.Ticker(ticker)
        news = stock.news or []
        logger.debug(f"Получено {len(news)} новостей для {ticker}")
        return news
    except Exception as e:
        logger.warning(f"Не удалось получить новости yfinance для {ticker}: {e}")
        return []
