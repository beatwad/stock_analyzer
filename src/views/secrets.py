import dotenv
from pydantic import Field
from pydantic_settings import BaseSettings


class Secrets(BaseSettings):
    model_config = {"env_file": ".env", "extra": "ignore"}

    open_router_api_key: str = Field(alias="OPEN_ROUTER_API_KEY")


_env = dotenv.dotenv_values(".env")
secrets = Secrets(**{k: v for k, v in _env.items() if v is not None})
