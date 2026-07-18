from pydantic import Field
from pydantic_settings import BaseSettings


class AppConfig(BaseSettings):
    model_config = {"env_file": ".env", "extra": "ignore"}

    # Браузер
    headless_mode: bool = Field(default=True, alias="HEADLESS_MODE")

    # Таймауты (секунды)
    sws_page_timeout: int = Field(default=30, alias="SWS_PAGE_TIMEOUT")
    sws_auth_poll_interval: int = Field(default=30, alias="SWS_AUTH_POLL_INTERVAL")
    stocktwits_timeout: int = Field(default=10, alias="STOCKTWITS_TIMEOUT")
    search_timeout: int = Field(default=15, alias="SEARCH_TIMEOUT")
    macrotrends_page_timeout: int = Field(default=30, alias="MACROTRENDS_PAGE_TIMEOUT")
