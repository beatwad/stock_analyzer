import argparse
import asyncio
import sys

from config.logger_config import logger
from src.graph.pipeline import build_pipeline


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Анализ акции по тикеру")
    parser.add_argument("ticker", type=str, help="Тикер акции (например, AAPL)")
    return parser.parse_args()


async def run(ticker: str) -> None:
    ticker = ticker.upper().strip()
    logger.info(f"Запуск анализа: {ticker}")

    pipeline = build_pipeline()
    final_state = await pipeline.ainvoke({"ticker": ticker})

    final_report = final_state.get("final_report", "")

    if final_report:
        logger.info(f"Анализ завершён: {ticker}")
        print("\n" + "=" * 60)
        print(final_report)
    else:
        sws_score = final_state.get("sws_score", 0)
        deep_score = final_state.get("deep_score", 0)
        risk_flag = final_state.get("risk_flag", "")

        logger.info(f"Акция {ticker} отклонена воронкой")
        print(f"\nАкция {ticker} не прошла отбор.")
        if sws_score:
            print(f"  SWS Score:  {sws_score}/100")
        if deep_score:
            print(f"  Deep Score: {deep_score}/100")
        if risk_flag:
            print(f"  Risk Flag:  {risk_flag}")


if __name__ == "__main__":
    args = parse_args()
    try:
        asyncio.run(run(args.ticker))
    except KeyboardInterrupt:
        logger.info("Прервано пользователем")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Критическая ошибка: {e}", exc_info=True)
        sys.exit(1)
