import asyncio
import json
import re
import urllib.parse

import httpx
from playwright.async_api import BrowserContext, Page

from config.app_config import HEADLESS_MODE, config
from config.logger_config import logger
from src.utils.browser_utils import create_playwright_browser, save_browser_session

SWS_BASE_URL = "https://simplywall.st"

# Поиск страницы акции через DuckDuckGo: встроенный поиск SWS нестабилен,
# а Google в headless-режиме отдаёт капчу
DDG_SEARCH_URL = "https://html.duckduckgo.com/html/"
DDG_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

# Оценки Snowflake лежат в JSON внутри HTML страницы: "score":{"value":1,"income":0,...}
SNOWFLAKE_SCORE_RE = re.compile(r'"score"\s*:\s*(\{[^{}]*\})')
SNOWFLAKE_KEYS = {"value", "future", "past", "health", "income"}


async def _wait_for_auth(page: Page, context: BrowserContext) -> None:
    """
    Ждёт, пока пользователь вручную войдёт на SWS.
    Проверяет статус каждые 30 секунд и сохраняет сессию после входа.
    """
    logger.warning("Сессия SWS не найдена или устарела. Требуется авторизация вручную.")
    logger.warning(f"Пожалуйста, войдите на {SWS_BASE_URL} в открывшемся браузере.")

    while True:
        await asyncio.sleep(config.sws_auth_poll_interval)
        logger.info("Проверяем статус авторизации SWS...")

        cookies = await context.cookies()
        auth_cookies = [
            c for c in cookies if "session" in c["name"].lower() or "auth" in c["name"].lower()
        ]

        if auth_cookies:
            logger.info("Авторизация SWS успешна. Сохраняем сессию.")
            await save_browser_session(context)
            return

        current_url = page.url
        if (
            SWS_BASE_URL in current_url
            and "/login" not in current_url
            and "/signup" not in current_url
        ):
            logger.info("Авторизация SWS успешна (по URL). Сохраняем сессию.")
            await save_browser_session(context)
            return

        logger.warning("Авторизация ещё не выполнена. Ждём ещё 30 секунд...")


async def _is_authenticated(page: Page) -> bool:
    """Проверяет, авторизован ли пользователь на текущей странице SWS."""
    try:
        await page.wait_for_selector(
            "[data-cy-id='user-menu'], [data-cy-id='user-avatar']", timeout=5000
        )
        return True
    except Exception:
        return False


async def _find_stock_url(ticker: str) -> str:
    """
    Ищет URL страницы акции на SWS через DuckDuckGo (запрос "simplywall.st <ticker>").

    Returns:
        URL вида https://simplywall.st/stocks/... или пустая строка
    """
    logger.info(f"Поиск URL страницы SWS для {ticker} через DuckDuckGo")
    try:
        async with httpx.AsyncClient(follow_redirects=True) as client:
            response = await client.get(
                DDG_SEARCH_URL,
                params={"q": f"simplywall.st {ticker}"},
                headers=DDG_HEADERS,
                timeout=config.search_timeout,
            )
            response.raise_for_status()
    except httpx.HTTPError as e:
        logger.warning(f"Ошибка поиска DuckDuckGo для {ticker}: {e}")
        return ""

    # Ссылки в выдаче DDG завёрнуты в редирект: //duckduckgo.com/l/?uddg=<url>
    for raw in re.findall(r'uddg=([^&"]+)', response.text):
        url = urllib.parse.unquote(raw)
        if "simplywall.st/stocks/" in url:
            logger.info(f"Найдена страница SWS для {ticker}: {url}")
            return url

    logger.warning(f"Страница SWS для {ticker} не найдена в выдаче DuckDuckGo")
    return ""


async def _navigate_to_stock(page: Page, context: BrowserContext, ticker: str) -> bool:
    """
    Переходит на страницу акции в SWS по URL, найденному через DuckDuckGo.

    Returns:
        True если удалось найти и перейти на страницу акции
    """
    stock_url = await _find_stock_url(ticker)
    if not stock_url:
        return False

    await page.goto(
        stock_url, wait_until="domcontentloaded", timeout=config.sws_page_timeout * 1000
    )

    if not await _is_authenticated(page):
        if HEADLESS_MODE:
            # Базовые данные (Snowflake, описание) доступны без авторизации,
            # а в headless-браузере войти вручную невозможно
            logger.info("Работаем с SWS без авторизации (headless-режим)")
        else:
            await _wait_for_auth(page, context)
            await page.goto(
                stock_url, wait_until="domcontentloaded", timeout=config.sws_page_timeout * 1000
            )

    logger.info(f"Перешли на страницу акции SWS: {page.url}")
    return True


async def _extract_snowflake_scores(page: Page) -> dict[str, int]:
    """
    Извлекает оценки Snowflake (0–6 по каждой категории) из JSON в исходнике страницы.

    Returns:
        dict с ключами: value, future, past, health, dividend и total (0–30)
    """
    try:
        await page.wait_for_selector("[data-cy-id*='snowflake']", timeout=15000)
    except Exception:
        logger.warning("Snowflake-элементы не найдены на странице SWS")
        return {}

    html = await page.content()

    for match in SNOWFLAKE_SCORE_RE.finditer(html):
        try:
            data = json.loads(match.group(1))
        except json.JSONDecodeError:
            continue
        if not SNOWFLAKE_KEYS <= data.keys():
            continue
        scores = {
            "value": int(data["value"]),
            "future": int(data["future"]),
            "past": int(data["past"]),
            "health": int(data["health"]),
            "dividend": int(data["income"]),
        }
        scores["total"] = sum(scores.values())
        logger.debug(f"Snowflake scores: {scores}")
        return scores

    logger.warning("Snowflake-оценки не найдены в JSON страницы SWS")
    return {}


async def _extract_summary_text(page: Page) -> str:
    """Извлекает текстовое резюме со страницы акции SWS."""
    summary_parts = []

    summary_selectors = [
        "[data-cy-id='company-summary-desc']",
        "[data-cy-id='overview-summary-snowflake']",
        "[data-cy-id='analyst-notes']",
        "[data-cy-id='narrative-summary']",
    ]

    for selector in summary_selectors:
        try:
            locator = page.locator(selector).first
            if await locator.count() > 0:
                text = await locator.text_content()
                if text and text.strip():
                    summary_parts.append(text.strip())
        except Exception:
            continue

    return "\n\n".join(summary_parts)


async def scrape_sws(ticker: str) -> dict:
    """
    Извлекает данные Simply Wall St для тикера: Snowflake-оценки и текстовое резюме.

    Args:
        ticker: Тикер акции (например, "AAPL")

    Returns:
        dict с ключами:
            - scores (dict): value, future, past, health, dividend, total
            - summary (str): текстовое описание со страницы
            - url (str): URL страницы акции
    """
    logger.info(f"Запуск парсинга SWS для {ticker}")
    browser, context, page = await create_playwright_browser()

    try:
        success = await _navigate_to_stock(page, context, ticker)
        if not success:
            return {"scores": {}, "summary": "", "url": ""}

        scores = await _extract_snowflake_scores(page)
        summary = await _extract_summary_text(page)

        await save_browser_session(context)

        result = {
            "scores": scores,
            "summary": summary,
            "url": page.url,
        }
        logger.info(f"SWS парсинг завершён для {ticker}: total_score={scores.get('total', 0)}")
        return result

    except Exception as e:
        logger.error(f"Ошибка парсинга SWS для {ticker}: {e}", exc_info=True)
        return {"scores": {}, "summary": "", "url": ""}
    finally:
        await browser.close()
