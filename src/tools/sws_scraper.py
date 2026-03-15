import asyncio

from playwright.async_api import BrowserContext, Page

from config.app_config import config
from config.logger_config import logger
from src.utils.browser_utils import create_playwright_browser, save_browser_session

SWS_SEARCH_URL = "https://simplywall.st/search?q={ticker}"
SWS_BASE_URL = "https://simplywall.st"

# Snowflake-категории и их CSS-селекторы
SNOWFLAKE_SELECTORS = {
    "value": "[data-cy-id='snowflake-value']",
    "future": "[data-cy-id='snowflake-future']",
    "past": "[data-cy-id='snowflake-past']",
    "health": "[data-cy-id='snowflake-health']",
    "dividend": "[data-cy-id='snowflake-dividend']",
}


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


async def _navigate_to_stock(page: Page, context: BrowserContext, ticker: str) -> bool:
    """
    Переходит на страницу акции в SWS через поиск.

    Returns:
        True если удалось найти и перейти на страницу акции
    """
    search_url = SWS_SEARCH_URL.format(ticker=ticker)
    logger.info(f"Переход на страницу поиска SWS: {search_url}")

    await page.goto(
        search_url, wait_until="domcontentloaded", timeout=config.sws_page_timeout * 1000
    )

    if not await _is_authenticated(page):
        await _wait_for_auth(page, context)
        await page.goto(
            search_url, wait_until="domcontentloaded", timeout=config.sws_page_timeout * 1000
        )

    try:
        first_result = page.locator("[data-cy-id='search-result-item']").first
        await first_result.wait_for(state="visible", timeout=10000)
        await first_result.click()
        await page.wait_for_load_state("domcontentloaded", timeout=config.sws_page_timeout * 1000)
        logger.info(f"Перешли на страницу акции SWS: {page.url}")
        return True
    except Exception as e:
        logger.warning(f"Не удалось найти акцию {ticker} в поиске SWS: {e}")
        return False


async def _extract_snowflake_scores(page: Page) -> dict[str, int]:
    """
    Извлекает оценки Snowflake (0–20 по каждой категории).

    Returns:
        dict с ключами: value, future, past, health, dividend и total (0–100)
    """
    scores = {}

    try:
        await page.wait_for_selector("[data-cy-id*='snowflake']", timeout=15000)
    except Exception:
        logger.warning("Snowflake-элементы не найдены на странице SWS")
        return {}

    for key, selector in SNOWFLAKE_SELECTORS.items():
        try:
            locator = page.locator(selector).first
            if await locator.count() > 0:
                text = await locator.text_content() or "0"
                scores[key] = int("".join(filter(str.isdigit, text)) or "0")
            else:
                scores[key] = 0
        except Exception as e:
            logger.debug(f"Не удалось извлечь snowflake[{key}]: {e}")
            scores[key] = 0

    scores["total"] = sum(v for k, v in scores.items() if k != "total")
    logger.debug(f"Snowflake scores: {scores}")
    return scores


async def _extract_summary_text(page: Page) -> str:
    """Извлекает текстовое резюме со страницы акции SWS."""
    summary_parts = []

    summary_selectors = [
        "[data-cy-id='company-description']",
        "[data-cy-id='analyst-notes']",
        "[data-cy-id='narrative-summary']",
        ".narrative-section",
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
