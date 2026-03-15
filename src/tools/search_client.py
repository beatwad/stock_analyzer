import httpx

from config.app_config import config
from config.logger_config import logger
from src.views.secrets import secrets

SERPER_API_URL = "https://google.serper.dev/search"


def search_seeking_alpha(ticker: str, max_results: int = 5) -> list[dict]:
    """
    Ищет статьи Seeking Alpha по тикеру через Serper (Google Search API).

    Args:
        ticker: Тикер акции (например, "AAPL")
        max_results: Максимальное количество результатов

    Returns:
        Список статей с полями: title, link, snippet
    """
    logger.info(f"Поиск статей Seeking Alpha для {ticker}")
    query = f"site:seekingalpha.com {ticker} stock analysis"

    try:
        response = httpx.post(
            SERPER_API_URL,
            headers={"X-API-KEY": secrets.serper_api_key, "Content-Type": "application/json"},
            json={"q": query, "num": max_results},
            timeout=config.search_timeout,
        )
        response.raise_for_status()
        results = response.json().get("organic", [])
        logger.debug(f"Найдено {len(results)} статей Seeking Alpha для {ticker}")
        return [
            {"title": r.get("title", ""), "link": r.get("link", ""), "snippet": r.get("snippet", "")}
            for r in results
        ]
    except httpx.HTTPStatusError as e:
        logger.warning(f"Serper API вернул ошибку для {ticker}: {e.response.status_code}")
        return []
    except httpx.RequestError as e:
        logger.warning(f"Ошибка сети при запросе Serper для {ticker}: {e}")
        return []
    except Exception as e:
        logger.error(f"Неожиданная ошибка поиска для {ticker}: {e}", exc_info=True)
        return []


def search_general(query: str, max_results: int = 5) -> list[dict]:
    """
    Выполняет произвольный поиск через Serper.

    Args:
        query: Поисковый запрос
        max_results: Максимальное количество результатов

    Returns:
        Список результатов с полями: title, link, snippet
    """
    logger.info(f"Поиск: {query}")
    try:
        response = httpx.post(
            SERPER_API_URL,
            headers={"X-API-KEY": secrets.serper_api_key, "Content-Type": "application/json"},
            json={"q": query, "num": max_results},
            timeout=config.search_timeout,
        )
        response.raise_for_status()
        results = response.json().get("organic", [])
        return [
            {"title": r.get("title", ""), "link": r.get("link", ""), "snippet": r.get("snippet", "")}
            for r in results
        ]
    except httpx.HTTPStatusError as e:
        logger.warning(f"Serper API вернул ошибку: {e.response.status_code}")
        return []
    except httpx.RequestError as e:
        logger.warning(f"Ошибка сети при запросе Serper: {e}")
        return []
    except Exception as e:
        logger.error(f"Неожиданная ошибка поиска: {e}", exc_info=True)
        return []
