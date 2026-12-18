from functools import lru_cache
from typing import Annotated, Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Secret Santa, Sorted API"
    app_version: str = "0.1.0"
    environment: Literal["local", "dev", "prod"] = "local"
    log_level: str = "INFO"
    aws_region: str | None = None
    cors_allowed_origins: Annotated[list[str], NoDecode] = ["http://localhost:5173"]
    api_root_path: str = ""
    allow_dev_auth: bool = False

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("cors_allowed_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
