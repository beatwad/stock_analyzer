import dotenv

from src.views.config import AppConfig

_env = dotenv.dotenv_values(".env")
config = AppConfig(**{k: v for k, v in _env.items() if v is not None})

HEADLESS_MODE = config.headless_mode
