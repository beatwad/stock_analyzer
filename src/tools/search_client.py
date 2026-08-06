import asyncio

from patchright.async_api import BrowserContext, Page

from config.app_config import config
from config.constants import SA_BROWSER_STORAGE_STATE
from config.logger_config import logger
from src.utils.browser_utils import create_playwright_browser, save_browser_session

SA_BASE_URL = "https://seekingalpha.com"
SA_ANALYSIS_URL = "https://seekingalpha.com/symbol/{ticker}/analysis"


async def _is_authenticated(page: Page) -> bool:
    """Check if user is logged into Seeking Alpha."""
    current_url = page.url
    if "/login" in current_url or "/register" in current_url:
        return False
    try:
        await page.wait_for_selector(
            "[data-test-id='sign-in-form'], [data-test-id='registration-form']",
            timeout=3000,
        )
        return False
    except Exception:
        pass
    return True


async def _wait_for_auth(page: Page, context: BrowserContext) -> None:
    """Poll until the user manually logs into Seeking Alpha, then save the session."""
    logger.warning("SA session not found or expired. Manual login required.")
    logger.warning(f"Please log into {SA_BASE_URL} in the opened browser.")

    while True:
        await asyncio.sleep(config.sws_auth_poll_interval)
        logger.info("Checking SA auth status...")

        current_url = page.url
        if (
            SA_BASE_URL in current_url
            and "/login" not in current_url
            and "/register" not in current_url
        ):
            try:
                login_form_count = await page.locator("[data-test-id='sign-in-form']").count()
                if login_form_count == 0:
                    logger.info("SA auth successful. Saving session.")
                    await save_browser_session(context, path=SA_BROWSER_STORAGE_STATE)
                    return
            except Exception:
                pass

        logger.warning("SA auth not yet completed. Waiting 30 more seconds...")


async def _navigate_to_analysis(page: Page, context: BrowserContext, ticker: str) -> bool:
    """Navigate to the Seeking Alpha analysis listing page for a ticker."""
    url = SA_ANALYSIS_URL.format(ticker=ticker)
    logger.info(f"Navigating to SA analysis page: {url}")

    await page.goto(url, wait_until="domcontentloaded", timeout=config.sws_page_timeout * 1000)

    if not await _is_authenticated(page):
        await _wait_for_auth(page, context)
        await page.goto(url, wait_until="domcontentloaded", timeout=config.sws_page_timeout * 1000)

    try:
        # Долгий таймаут: SA может показать антибот-проверку (до ~30 с),
        # после которой страница со статьями догружается сама
        await page.wait_for_selector(
            "article, [data-test-id='post-list-item']", timeout=60000
        )
        return True
    except Exception as e:
        logger.warning(f"No articles found on SA page for {ticker}: {e}")
        return False


async def _extract_articles(page: Page, max_results: int) -> list[dict]:
    """Extract article title, link, and snippet from the SA analysis page."""
    try:
        raw: list[dict] = await page.evaluate(
            """
            () => {
                const results = [];
                let items = document.querySelectorAll('[data-test-id="post-list-item"]');
                if (items.length === 0) {
                    items = document.querySelectorAll('article');
                }
                for (const item of items) {
                    const anchor = item.querySelector(
                        'h3 a, [data-test-id="post-list-item-title"] a, a[href*="/article/"]'
                    );
                    if (!anchor) continue;
                    const title = anchor.textContent.trim();
                    const href = anchor.getAttribute('href') || '';
                    const link = href.startsWith('http')
                        ? href
                        : 'https://seekingalpha.com' + href;
                    const snippetEl = item.querySelector(
                        'p, [data-test-id="post-list-item-description"]'
                    );
                    const snippet = snippetEl ? snippetEl.textContent.trim() : '';
                    if (title) results.push({ title, link, snippet });
                }
                return results;
            }
            """
        )
        articles = raw or []
    except Exception as e:
        logger.warning(f"JS extraction failed for SA articles: {e}")
        articles = []

    logger.debug(f"Extracted {len(articles)} SA articles")
    return articles[:max_results]


async def _extract_article_summary(context: BrowserContext, link: str) -> str:
    """Open an article page in its own tab and return its summary bullets as a single string."""
    page = await context.new_page()
    try:
        await page.goto(link, wait_until="domcontentloaded", timeout=config.sws_page_timeout * 1000)
        # Долгий таймаут: на странице статьи тоже бывает антибот-проверка
        await page.wait_for_selector('[data-test-id="article-summary-item"]', timeout=30000)
        bullets: list[str] = await page.evaluate(
            """
            () => [...document.querySelectorAll('[data-test-id="article-summary-item"]')]
                .map(el => el.textContent.trim())
                .filter(Boolean)
            """
        )
        return " ".join(bullets)
    finally:
        await page.close()


async def search_seeking_alpha(ticker: str, max_results: int = 10) -> list[dict]:
    """
    Scrapes Seeking Alpha analysis articles for a ticker using Playwright.

    Args:
        ticker: Stock ticker (e.g. "AAPL")
        max_results: Max number of articles to return

    Returns:
        List of dicts with keys: title, link, snippet
        (snippet — Summary-буллеты со страницы статьи)
    """
    logger.info(f"Scraping Seeking Alpha for {ticker}")
    browser, context, page = await create_playwright_browser(
        storage_state_path=SA_BROWSER_STORAGE_STATE
    )

    try:
        success = await _navigate_to_analysis(page, context, ticker)
        if not success:
            return []

        articles = await _extract_articles(page, max_results)

        # Список анализа SA не содержит текстов — сниппет забираем со страницы
        # каждой статьи (Summary-буллеты видны даже на премиум-статьях).
        # Страницы грузим параллельно в отдельных вкладках общего контекста
        summaries = await asyncio.gather(
            *(_extract_article_summary(context, a["link"]) for a in articles),
            return_exceptions=True,
        )
        for article, summary in zip(articles, summaries):
            if isinstance(summary, BaseException):
                logger.warning(
                    f"Failed to extract SA article summary for {ticker} "
                    f"({article['link']}): {summary}"
                )
                continue
            article["snippet"] = summary

        await save_browser_session(context, path=SA_BROWSER_STORAGE_STATE)

        logger.info(f"SA scraping done for {ticker}: {len(articles)} articles found")
        return articles

    except Exception as e:
        logger.error(f"Error scraping SA for {ticker}: {e}", exc_info=True)
        return []
    finally:
        await browser.close()
