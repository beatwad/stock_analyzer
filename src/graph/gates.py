from config.app_config import config
from config.logger_config import logger
from src.graph.state import StockState


def gate_1(state: StockState) -> str:
    """
    Проверяет результат экспресс-анализа.

    Returns:
        "continue" если sws_score >= порога, иначе "reject"
    """
    ticker = state["ticker"]
    sws_score = state.get("sws_score", 0)
    threshold = config.gate_1_min_score

    if sws_score >= threshold:
        logger.info(f"Gate 1 пройден: {ticker}, sws_score={sws_score} >= {threshold}")
        return "continue"

    logger.info(f"Gate 1 отклонён: {ticker}, sws_score={sws_score} < {threshold}")
    return "reject"


def gate_2(state: StockState) -> str:
    """
    Проверяет результат глубокого анализа на наличие критических рисков.

    Returns:
        "continue" если risk_flag != "FAIL", иначе "reject"
    """
    ticker = state["ticker"]
    risk_flag = state.get("risk_flag", "WARN")
    deep_score = state.get("deep_score", 0)

    if risk_flag == "FAIL":
        logger.info(f"Gate 2 отклонён: {ticker}, risk_flag=FAIL")
        return "reject"

    if deep_score < 40:
        logger.info(f"Gate 2 отклонён: {ticker}, deep_score={deep_score} < 40")
        return "reject"

    logger.info(f"Gate 2 пройден: {ticker}, risk_flag={risk_flag}, deep_score={deep_score}")
    return "continue"
