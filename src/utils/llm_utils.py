import json
from typing import cast

import litellm
from litellm import ModelResponse

from config.logger_config import logger
from src.views.secrets import secrets

litellm.openrouter_key = secrets.open_router_api_key


async def call_llm_json(model: str, prompt: str, ticker: str = "") -> dict:
    """
    Вызывает LLM и парсит JSON-ответ.

    Args:
        model: Идентификатор модели в формате litellm
        prompt: Готовый промпт
        ticker: Тикер для логирования

    Returns:
        Распарсенный dict из JSON-ответа LLM

    Raises:
        ValueError: Если ответ не является валидным JSON
    """
    context = f" [{ticker}]" if ticker else ""
    logger.info(f"Вызов LLM{context}: {model}")

    response = cast(ModelResponse, await litellm.acompletion(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    ))

    raw = response.choices[0].message.content or ""
    logger.debug(f"LLM{context} ответ ({len(raw)} символов)")

    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("```")[1]
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
    cleaned = cleaned.strip()

    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        logger.error(f"Не удалось распарсить JSON от LLM{context}: {e}\nОтвет: {raw[:500]}")
        raise ValueError(f"LLM вернул невалидный JSON: {e}") from e


async def call_llm_text(model: str, prompt: str, ticker: str = "") -> str:
    """
    Вызывает LLM и возвращает текстовый ответ.

    Args:
        model: Идентификатор модели
        prompt: Готовый промпт
        ticker: Тикер для логирования

    Returns:
        Текстовый ответ LLM
    """
    context = f" [{ticker}]" if ticker else ""
    logger.info(f"Вызов LLM{context}: {model}")

    response = cast(ModelResponse, await litellm.acompletion(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
    ))

    raw = response.choices[0].message.content or ""
    logger.debug(f"LLM{context} ответ ({len(raw)} символов)")
    return raw
