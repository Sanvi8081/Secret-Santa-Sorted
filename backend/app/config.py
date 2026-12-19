from functools import lru_cache
from typing import Annotated, ClassVar, Literal

from pydantic import field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    local_pagination_secret: ClassVar[str] = "local-development-pagination-secret-change-me"

    app_name: str = "Secret Santa, Sorted API"
    app_version: str = "0.1.0"
    environment: Literal["local", "dev", "prod"] = "local"
    log_level: str = "INFO"
    aws_region: str = "ap-south-1"
    app_table_name: str = "SecretSantaData"
    users_table_name: str = "Users"
    pagination_secret: str | None = None
    pagination_token_ttl_seconds: int = 900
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

    @field_validator("aws_region", mode="before")
    @classmethod
    def default_aws_region(cls, value: object) -> str:
        if value is None or (isinstance(value, str) and not value.strip()):
            return "ap-south-1"
        if isinstance(value, str):
            return value.strip()
        raise ValueError("aws_region must be a string")

    @field_validator("pagination_token_ttl_seconds")
    @classmethod
    def validate_pagination_ttl(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("pagination_token_ttl_seconds must be greater than zero")
        return value

    @model_validator(mode="after")
    def validate_pagination_secret(self) -> "Settings":
        secret = self.pagination_secret
        if self.environment == "local":
            if secret is None:
                secret = self.local_pagination_secret
            self.pagination_secret = secret
        else:
            if secret is None or not secret.strip():
                raise ValueError(
                    "pagination_secret must be explicitly configured outside local mode"
                )

        if secret == self.local_pagination_secret and self.environment != "local":
            raise ValueError(
                "The default development pagination secret is not allowed outside local mode"
            )

        if len(secret.strip()) < 32:
            raise ValueError(
                "pagination_secret must contain at least 32 characters"
            )
        self.pagination_secret = secret
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()
