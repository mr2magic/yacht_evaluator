from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

_SECRETS_FILE = Path(__file__).resolve().parent.parent.parent / "secrets" / "secrets.env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(_SECRETS_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    anthropic_api_key: str = ""
    database_url: str = "postgresql://postgres:postgres@localhost:5432/yacht_advisor"
    chroma_persist_path: str = "./data/chroma"


settings = Settings()
