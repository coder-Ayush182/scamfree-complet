from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, SecretStr, field_validator, model_validator
from urllib.parse import urlsplit
from typing import List, Literal


class Settings(BaseSettings):
    APP_NAME: str = "FraDec"
    DEBUG: bool = False
    RENDER: bool = False

    DATABASE_URL: str = "sqlite:///./fradec.db"

    SECRET_KEY: SecretStr = Field(min_length=32)
    APP_ORIGIN: str = "http://localhost:5173"
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: SecretStr = SecretStr("")
    SMTP_HOST: str = ""
    SMTP_FROM: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: SecretStr = SecretStr("")
    SMTP_STARTTLS: bool = True


    ASSISTANT_PROVIDER: Literal["ollama", "gemini"] = "ollama"
    OLLAMA_HOST: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2:3b"
    GEMINI_API_KEY: SecretStr = SecretStr("")
    GEMINI_MODEL: str = Field(default="gemini-3.5-flash-lite", pattern=r"^[a-zA-Z0-9][a-zA-Z0-9._-]*$")

    ALLOWED_ORIGINS: List[str] = ["http://localhost:5173", "http://localhost:3000"]

    MODEL_DIR: str = "./app/ml/saved_models"
    @field_validator("APP_ORIGIN")
    @classmethod
    def validate_origin(cls, value):
        origin = value.strip().rstrip("/")
        url = urlsplit(origin)
        local = url.hostname in {"localhost", "127.0.0.1", "::1"}
        if (not url.hostname or url.path or url.query or url.fragment or url.username is not None
                or (url.scheme != "https" and not (local and url.scheme == "http"))):
            raise ValueError("APP_ORIGIN must be the public HTTPS origin or a local development origin")
        return origin

    @field_validator("DATABASE_URL")
    @classmethod
    def normalize_database_url(cls, value):
        return "postgresql://" + value[11:] if value.startswith("postgres://") else value

    @model_validator(mode="after")
    def require_persistent_database(self):
        if self.RENDER and self.DATABASE_URL.startswith("sqlite"):
            raise ValueError("Configure a persistent PostgreSQL DATABASE_URL for the hosted app")
        return self

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")


settings = Settings()
