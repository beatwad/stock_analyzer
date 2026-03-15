import json

from config.app_config import config
from config.logger_config import logger
from src.graph.state import StockState
from src.prompts.express_analyst_prompt import EXPRESS_ANALYST_PROMPT
from src.tools.sws_scraper import scrape_sws
from src.tools.yfinance_client import get_yfinance_stats
from src.utils.llm_utils import call_llm_json


async def express_analyst_node(state: StockState) -> dict:
    """
    Экспресс-анализ акции: парсит Simply Wall St и запрашивает yfinance,
    затем передаёт данные в LLM для получения sws_score и sws_summary.

    Args:
        state: Текущее состояние графа

    Returns:
        dict с ключами sws_score (int) и sws_summary (str)
    """
    ticker = state["ticker"]
    logger.info(f"Экспресс-анализ: {ticker}")

    sws_data = await scrape_sws(ticker)
    scores = sws_data.get("scores", {})

    try:
        yf_data = get_yfinance_stats(ticker)
        yf_info = json.dumps(yf_data.get("info", {}), ensure_ascii=False, indent=2)[:3000]
    except Exception as e:
        logger.warning(f"Не удалось получить yfinance данные для {ticker}: {e}")
        yf_info = "Данные недоступны"

    prompt = EXPRESS_ANALYST_PROMPT.format(
        ticker=ticker,
        sws_value=scores.get("value", 0),
        sws_future=scores.get("future", 0),
        sws_past=scores.get("past", 0),
        sws_health=scores.get("health", 0),
        sws_dividend=scores.get("dividend", 0),
        sws_total=scores.get("total", 0),
        sws_summary=sws_data.get("summary", ""),
        yfinance_info=yf_info,
    )

    try:
        result = await call_llm_json(config.express_analyst_model, prompt, ticker)
        sws_score = int(result.get("sws_score", scores.get("total", 0)))
        sws_summary = result.get("sws_summary", "")
    except Exception as e:
        logger.warning(f"Ошибка LLM в express_analyst для {ticker}: {e}. Используем SWS total.")
        sws_score = scores.get("total", 0)
        sws_summary = sws_data.get("summary", "")

    logger.info(f"Экспресс-анализ завершён: {ticker}, sws_score={sws_score}")
    return {"sws_score": sws_score, "sws_summary": sws_summary}
