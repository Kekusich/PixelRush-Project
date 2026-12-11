from pathlib import Path
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    POSTGRES_HOST: str
    POSTGRES_PORT: int
    POSTGRES_DB: str
    POSTGRES_USER: str
    POSTGRES_PASSWORD: str

    DB_ENGINE_POOL_PRE_PING: bool
    DB_ENGINE_POOL_RECYCLE: int
    DB_ENGINE_POOL_SIZE: int
    DB_ENGINE_MAX_OVERFLOW: int
    DB_ENGINE_POOL_TIMEOUT: int

    REDIS_HOST: str
    REDIS_PORT: int
    REDIS_PASSWORD: str = ""
    REDIS_DB: int = 0

    API_SERVICE_PORT: int = 8000
    DEBUG: bool = False

    SESSION_TTL_DAYS: int = 7
    LOBBY_TTL_SECONDS: int = 15 * 60
    WS_CONN_TTL_SECONDS: int = 60

    @property
    def db_url(self) -> str:
        return (
            f"postgresql+asyncpg://{quote_plus(self.POSTGRES_USER)}:"
            f"{quote_plus(self.POSTGRES_PASSWORD)}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def redis_url(self) -> str:
        auth = f":{quote_plus(self.REDIS_PASSWORD)}@" if self.REDIS_PASSWORD else ""
        return f"redis://{auth}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR.parent.parent / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()