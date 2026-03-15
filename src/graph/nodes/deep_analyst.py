from config.app_config import config
from config.logger_config import logger
from src.graph.state import StockState
from src.prompts.deep_analyst_prompt import DEEP_ANALYST_PROMPT
from src.tools.ibkr_client import ibkr_fundamental_data
from src.tools.search_client import search_seeking_alpha
from src.utils.llm_utils import call_llm_json


async def deep_analyst_node(state: StockState) -> dict:
    """
    Глубокий анализ: статьи Seeking Alpha + фундаментальные данные IBKR,
    оценка рисков и выставление deep_score.

    Args:
        state: Текущее состояние графа

    Returns:
        dict с ключами deep_score (int), deep_analysis (str), risk_flag (str)
    """
    ticker = state["ticker"]
    logger.info(f"Глубокий анализ: {ticker}")

    articles = await search_seeking_alpha(ticker)
    articles_text = "\n\n".join(
        f"**{a['title']}**\n{a['snippet']}\n{a['link']}" for a in articles
    ) or "Статьи не найдены"

    try:
        ibkr_data = ibkr_fundamental_data(ticker)
    except Exception as e:
        logger.warning(f"IBKR недоступен для {ticker}: {e}")
        ibkr_data = {"financials_summary": "", "ratios": "", "estimates": ""}

    prompt = DEEP_ANALYST_PROMPT.format(
        ticker=ticker,
        seeking_alpha_articles=articles_text,
        ibkr_financials=ibkr_data.get("financials_summary", "") or "Недоступно",
        ibkr_ratios=ibkr_data.get("ratios", "") or "Недоступно",
        ibkr_estimates=ibkr_data.get("estimates", "") or "Недоступно",
        sws_summary=state.get("sws_summary", ""),
    )

    try:
        result = await call_llm_json(config.deep_analyst_model, prompt, ticker)
        deep_score = int(result.get("deep_score", 0))
        deep_analysis = result.get("deep_analysis", "")
        risk_flag = result.get("risk_flag", "WARN")
    except Exception as e:
        logger.error(f"Ошибка LLM в deep_analyst для {ticker}: {e}", exc_info=True)
        deep_score = 0
        deep_analysis = f"Ошибка анализа: {e}"
        risk_flag = "FAIL"

    logger.info(f"Глубокий анализ завершён: {ticker}, deep_score={deep_score}, risk_flag={risk_flag}")
    return {"deep_score": deep_score, "deep_analysis": deep_analysis, "risk_flag": risk_flag}
