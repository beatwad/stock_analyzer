from ib_insync import IB, Stock

from config.logger_config import logger

IB_HOST = "127.0.0.1"
IB_PORT = 7497  # TWS paper trading; 7496 — live; 4002 — IB Gateway paper
IB_CLIENT_ID = 1


def _connect() -> IB:
    """Создаёт подключение к TWS/IB Gateway."""
    ib = IB()
    ib.connect(IB_HOST, IB_PORT, clientId=IB_CLIENT_ID, readonly=True)
    logger.info(f"Подключено к IBKR TWS на {IB_HOST}:{IB_PORT}")
    return ib


def ibkr_fundamental_data(ticker: str, exchange: str = "SMART", currency: str = "USD") -> dict:
    """
    Получает фундаментальные данные по тикеру через Interactive Brokers TWS API.

    Args:
        ticker: Тикер акции (например, "AAPL")
        exchange: Биржа (по умолчанию "SMART")
        currency: Валюта (по умолчанию "USD")

    Returns:
        dict с ключами:
            - financials_summary (str): XML-строка с финансовыми отчётами
            - ratios (str): XML-строка с ключевыми коэффициентами
            - estimates (str): XML-строка с прогнозами аналитиков
    """
    logger.info(f"Запрос IBKR фундаментальных данных для {ticker}")
    ib = None
    try:
        ib = _connect()
        contract = Stock(ticker, exchange, currency)
        ib.qualifyContracts(contract)

        result = {}

        for report_type, key in [
            ("ReportsFinSummary", "financials_summary"),
            ("ReportRatios", "ratios"),
            ("RESC", "estimates"),
        ]:
            try:
                data = ib.reqFundamentalData(contract, report_type)
                result[key] = data or ""
                logger.debug(f"IBKR {report_type} получен для {ticker}: {len(data or '')} символов")
            except Exception as e:
                logger.warning(f"Не удалось получить IBKR {report_type} для {ticker}: {e}")
                result[key] = ""

        return result

    except ConnectionRefusedError:
        logger.error(
            f"Не удалось подключиться к IBKR TWS на {IB_HOST}:{IB_PORT}. "
            "Убедитесь, что TWS или IB Gateway запущен и API разрешён."
        )
        return {"financials_summary": "", "ratios": "", "estimates": ""}
    except Exception as e:
        logger.error(f"Неожиданная ошибка IBKR для {ticker}: {e}", exc_info=True)
        return {"financials_summary": "", "ratios": "", "estimates": ""}
    finally:
        if ib and ib.isConnected():
            ib.disconnect()
            logger.debug("Отключено от IBKR TWS")
