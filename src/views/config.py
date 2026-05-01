from pydantic import Field
from pydantic_settings import BaseSettings


class AppConfig(BaseSettings):
    model_config = {"env_file": ".env", "extra": "ignore"}

    # Браузер
    headless_mode: bool = Field(default=True, alias="HEADLESS_MODE")

    # LLM-модели
    express_analyst_model: str = Field(
        default="openrouter/google/gemini-2.5-flash-lite", alias="EXPRESS_ANALYST_MODEL"
    )
    deep_analyst_model: str = Field(
        default="openrouter/google/gemini-3-flash-preview", alias="DEEP_ANALYST_MODEL"
    )
    sentiment_model: str = Field(
        default="openrouter/google/gemini-2.5-flash-lite", alias="SENTIMENT_MODEL"
    )
    final_reporter_model: str = Field(
        default="openrouter/google/gemini-3-flash-preview", alias="FINAL_REPORTER_MODEL"
    )

    # Пороги шлюзов
    gate_1_min_score: int = Field(default=50, alias="GATE_1_MIN_SCORE")

    # Таймауты (секунды)
    sws_page_timeout: int = Field(default=30, alias="SWS_PAGE_TIMEOUT")
    sws_auth_poll_interval: int = Field(default=30, alias="SWS_AUTH_POLL_INTERVAL")
    stocktwits_timeout: int = Field(default=10, alias="STOCKTWITS_TIMEOUT")
    search_timeout: int = Field(default=15, alias="SEARCH_TIMEOUT")
