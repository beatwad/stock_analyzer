from datetime import date

from config.app_config import config
from config.constants import REPORTS_DIR
from config.logger_config import logger
from src.graph.state import StockState
from src.prompts.final_reporter_prompt import FINAL_REPORTER_PROMPT
from src.utils.llm_utils import call_llm_text


async def final_reporter_node(state: StockState) -> dict:
    """
    Собирает итоговый Markdown-отчёт из всех данных состояния графа и сохраняет его в файл.

    Args:
        state: Текущее состояние графа

    Returns:
        dict с ключом final_report (str)
    """
    ticker = state["ticker"]
    logger.info(f"Формирование итогового отчёта: {ticker}")

    catalysts_str = ", ".join(state.get("catalysts", [])) or "не выявлены"

    prompt = FINAL_REPORTER_PROMPT.format(
        ticker=ticker,
        sws_score=state.get("sws_score", 0),
        sws_summary=state.get("sws_summary", ""),
        deep_score=state.get("deep_score", 0),
        deep_analysis=state.get("deep_analysis", ""),
        sentiment_score=state.get("sentiment_score", 0),
        sentiment=state.get("sentiment", ""),
        catalysts=catalysts_str,
    )

    try:
        report = await call_llm_text(config.final_reporter_model, prompt, ticker)
    except Exception as e:
        logger.error(f"Ошибка LLM в final_reporter для {ticker}: {e}", exc_info=True)
        report = f"# {ticker} — Ошибка формирования отчёта\n\n{e}"

    report_path = REPORTS_DIR / f"{ticker}_{date.today().isoformat()}.md"
    try:
        report_path.write_text(report, encoding="utf-8")
        logger.info(f"Отчёт сохранён: {report_path}")
    except Exception as e:
        logger.error(f"Не удалось сохранить отчёт для {ticker}: {e}")

    return {"final_report": report}
