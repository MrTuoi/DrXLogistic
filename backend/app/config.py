from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./drx_logistic.db"
    REDIS_URL: str = "redis://localhost:6379/0"
    SECRET_KEY: str = "drx-logistic-secret-key-2024"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours
    DEBUG: bool = True
    APP_NAME: str = "DrX Logistic System"
    VERSION: str = "1.0.0"

    class Config:
        env_file = ".env"


settings = Settings()
