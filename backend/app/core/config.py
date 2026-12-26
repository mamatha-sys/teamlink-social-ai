import base64
from decimal import Decimal
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    """All configuration comes from environment variables. See .env.example."""

    model_config = SettingsConfigDict(extra="ignore")

    app_env: Literal["local", "staging", "production"] = "local"
    web_origin: str = "http://localhost:3100"

    db_host: str = "postgres"
    db_port: int = 5432
    db_name: str = "teamlink"
    db_admin_user: str = "teamlink_admin"
    db_admin_password: SecretStr = SecretStr("")
    db_app_password: SecretStr
    # Only the publisher and the database setup have this one.
    db_publisher_password: SecretStr = SecretStr("")

    redis_url: str = "redis://redis:6379/0"

    temporal_address: str = "temporal:7233"
    temporal_namespace: str = "default"
    temporal_task_queue: str = "teamlink-main"

    jwt_secret: SecretStr = Field(min_length=32)
    access_token_minutes: int = 15
    session_days: int = 14

    llm_provider: str = "mock"
    review_llm_provider: str = "mock"
    image_provider: str = "mock"
    tts_provider: str = "mock"
    stock_provider: str = "mock"
    storage_provider: str = "local"
    bfl_api_key: SecretStr = SecretStr("")
    sarvam_api_key: SecretStr = SecretStr("")
    tts_voice_female: str = "kavya"
    tts_voice_male: str = "shubh"
    pexels_api_key: SecretStr = SecretStr("")

    # Files on this computer, or a private bucket (Cloudflare R2) that Instagram can read from.
    media_dir: str = "/data/media"
    s3_endpoint_url: str = ""
    s3_bucket: str = ""
    s3_access_key_id: SecretStr = SecretStr("")
    s3_secret_access_key: SecretStr = SecretStr("")
    renderer_url: str = "http://renderer:4100"

    anthropic_api_key: SecretStr = SecretStr("")
    gemini_api_key: SecretStr = SecretStr("")
    review_llm_model: str = "gemini-3.8-flash"
    llm_model_strong: str = "claude-sonnet-5-6"
    llm_model_escalation: str = "claude-opus-5-6"
    # Used to turn dollar prices into rupees. Kept a little above the market rate, so the
    # caps are reached early rather than late.
    usd_inr: Decimal = Field(default=Decimal(95), gt=0)

    youtube_adapter: str = "mock"
    instagram_adapter: str = "mock"
    facebook_adapter: str = "mock"
    google_client_id: str = ""
    google_client_secret: SecretStr = SecretStr("")
    meta_app_id: str = ""
    meta_app_secret: SecretStr = SecretStr("")
    meta_graph_version: str = "v26.0"
    # 32 random bytes in base64. Account tokens are encrypted with it. If it is lost, every
    # account has to be connected again.
    token_key: SecretStr

    @field_validator("token_key")
    @classmethod
    def token_key_is_a_key(cls, value: SecretStr) -> SecretStr:
        try:
            usable = len(base64.b64decode(value.get_secret_value(), validate=True)) == 32
        except ValueError:
            usable = False
        if not usable:
            raise ValueError("TOKEN_KEY must be 32 random bytes in base64")
        return value

    @model_validator(mode="after")
    def https_outside_local(self) -> "Settings":
        if self.app_env != "local" and not self.web_origin.startswith("https://"):
            raise ValueError("WEB_ORIGIN must use https outside local development")
        return self

    @property
    def cookie_secure(self) -> bool:
        return self.app_env != "local"

    def _url(self, user: str, password: SecretStr) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=user,
            password=password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )

    @property
    def admin_database_url(self) -> URL:
        return self._url(self.db_admin_user, self.db_admin_password)

    @property
    def app_database_url(self) -> URL:
        return self._url("teamlink_app", self.db_app_password)

    @property
    def publisher_database_url(self) -> URL:
        return self._url("teamlink_publisher", self.db_publisher_password)


@lru_cache
def get_settings() -> Settings:
    return Settings()
