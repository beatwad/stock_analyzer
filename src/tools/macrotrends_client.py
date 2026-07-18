import json
import re

from config.app_config import config
from config.constants import MT_BROWSER_STORAGE_STATE
from config.logger_config import logger
from src.utils.browser_utils import create_playwright_browser, save_browser_session

# Слаг компании в URL необязательно знать заранее: Macrotrends сам
# редиректит /stocks/charts/<TICKER>/x/... на правильный слаг
MT_URL_TEMPLATE = "https://www.macrotrends.net/stocks/charts/{ticker}/x/{statement}"

# Страница → ключ в результате
STATEMENTS = {
    "income-statement": "income_statement",
    "balance-sheet": "balance_sheet",
    "cash-flow-statement": "cash_flow",
    "financial-ratios": "financial_ratios",
}

# Данные таблиц зашиты в JS страницы: var originalData = [{...}, ...];
ORIGINAL_DATA_RE = re.compile(r"var\s+originalData\s*=\s*(\[.*?\]);", re.DOTALL)
HTML_TAG_RE = re.compile(r"<[^>]+>")

MAX_YEARS = 10


def _parse_original_data(html: str) -> dict[str, dict[str, float | None]]:
    """
    Извлекает originalData из HTML страницы Macrotrends.

    Returns:
        dict {метрика: {дата: значение}} за последние MAX_YEARS лет
        (значения отчётов — в млн USD, коэффициенты — как есть)
    """
    match = ORIGINAL_DATA_RE.search(html)
    if not match:
        return {}

    try:
        rows = json.loads(match.group(1))
    except json.JSONDecodeError as e:
        logger.warning(f"Macrotrends: не удалось распарсить originalData: {e}")
        return {}

    result: dict[str, dict[str, float | None]] = {}
    for row in rows:
        # field_name содержит HTML-ссылку: <a href='...'>Revenue</a>
        name = HTML_TAG_RE.sub("", row.get("field_name", "")).strip()
        if not name:
            continue
        values: dict[str, float | None] = {}
        for key, raw in row.items():
            if key in ("field_name", "popup_icon"):
                continue
            if len(values) >= MAX_YEARS:  # колонки идут от новых к старым
                break
            try:
                values[key] = float(raw)
            except (TypeError, ValueError):
                values[key] = None
        result[name] = values
    return result


async def get_macrotrends_history(ticker: str) -> dict[str, dict]:
    """
    Возвращает многолетнюю (до 10 лет) годовую финансовую историю с Macrotrends.

    Args:
        ticker: Тикер акции (например, "AAPL")

    Returns:
        dict с ключами income_statement, balance_sheet, cash_flow, financial_ratios;
        каждый — dict {метрика: {дата: значение}} (пустой, если страница недоступна)
    """
    logger.info(f"Запуск парсинга Macrotrends для {ticker}")
    result: dict[str, dict] = {key: {} for key in STATEMENTS.values()}

    browser, context, page = await create_playwright_browser(
        storage_state_path=MT_BROWSER_STORAGE_STATE
    )
    try:
        base_url = ""  # база URL с уже разрешённым слагом (после первого редиректа)
        for statement, key in STATEMENTS.items():
            url = f"{base_url}/{statement}" if base_url else MT_URL_TEMPLATE.format(
                ticker=ticker.upper(), statement=statement
            )
            try:
                await page.goto(
                    url,
                    wait_until="domcontentloaded",
                    timeout=config.macrotrends_page_timeout * 1000,
                )
                data = _parse_original_data(await page.content())
                if not data:
                    # Cloudflare мог показать промежуточную проверку — ждём и пробуем ещё раз
                    await page.wait_for_timeout(5000)
                    data = _parse_original_data(await page.content())
            except Exception as e:
                logger.warning(f"Macrotrends: ошибка загрузки {statement} для {ticker}: {e}")
                continue

            if not data:
                logger.warning(
                    f"Macrotrends: данные {statement} для {ticker} не найдены ({page.url})"
                )
                continue

            result[key] = data
            if not base_url:
                base_url = page.url.rsplit("/", 1)[0]

        # Сохраняем сессию, чтобы переиспользовать cf_clearance-куки Cloudflare
        await save_browser_session(context, path=MT_BROWSER_STORAGE_STATE)

        filled = sum(1 for v in result.values() if v)
        logger.info(f"Macrotrends парсинг завершён для {ticker}: {filled}/{len(STATEMENTS)} таблиц")
        return result

    except Exception as e:
        logger.error(f"Ошибка парсинга Macrotrends для {ticker}: {e}", exc_info=True)
        return result
    finally:
        await browser.close()
