import dotenv
from pydantic import Field
from pydantic_settings import BaseSettings


class Secrets(BaseSettings):
    model_config = {"env_file": ".env", "extra": "ignore"}

    gemini_api_key: str = Field(alias="GEMINI_API_KEY")
    serper_api_key: str = Field(alias="SERPER_API_KEY")


_env = dotenv.dotenv_values(".env")
secrets = Secrets(**{k: v for k, v in _env.items() if v is not None})
