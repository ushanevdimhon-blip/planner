from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parent.parent.parent.parent
ENV_FILES = (BASE_DIR / ".env")


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILES, extra="ignore")

    DATABASE_URL: str
    TEST_DATABASE_URL: str

    # JWT
    SECRET_KEY: str
    ALGORITHM: str
    ACCESS_TOKEN_EXP_MINUTES: int

    # первый администратор (scripts/bootstrap_admin.py)
    ADMIN_LOGIN: str | None = None
    ADMIN_PASSWORD: str | None = None
    ADMIN_EMAIL: str | None = None
    ADMIN_LAST_NAME: str = "Администратор"
    ADMIN_FIRST_NAME: str = "Системный"
    ADMIN_ORGANIZATION: str | None = None


settings = Settings()