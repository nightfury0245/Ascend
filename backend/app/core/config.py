"""Runtime settings, read from environment variables (and an optional .env file)."""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: str = Field("development", description="development | test | production")
    database_url: str = "postgresql+psycopg://postgres@localhost:5433/player_dev"
    # Optional: the password on its own, so any character works (an "@" or ":" inside DATABASE_URL breaks the URL).
    database_password: str | None = None

    def sqlalchemy_url(self):
        """The database URL with DATABASE_PASSWORD applied safely (no escaping needed)."""
        from sqlalchemy.engine import make_url
        url = make_url(self.database_url)
        return url.set(password=self.database_password) if self.database_password else url
    jwt_secret: str = Field("dev-insecure-secret-change-me-dev-insecure-secret", min_length=32)
    access_token_minutes: int = 15
    refresh_token_days: int = 30
    allow_registration: bool = False
    invites_enabled: bool = False           # a closed circle: signing up takes a personal invite code, even for the first account
    password_reset_mode: str = "off"        # "code" lets someone use a one-time code from a founder; anything else is off
    public_url: str = ""                    # only used to print whole invite links in the founders' tool
    cookie_secure: bool = False
    cookie_domain: str | None = None
    cookie_name_prefix: str = Field("ps", pattern=r"^[A-Za-z][A-Za-z0-9_]{0,30}$")
    cookie_path_prefix: str = Field("", pattern=r"^(?:/[A-Za-z0-9_-]+)*$")
    default_timezone: str = "Asia/Kolkata"
    expose_docs: bool = True
    cors_origins: list[str] = []
    static_dir: str | None = None          # serve the built website from FastAPI (dev/e2e only; nginx in production)
    login_rate_per_minute: int = 8
    trust_client_ip_headers: bool = True    # off when no proxy of ours sets them, or a visitor could pick their own address
    refresh_reuse_grace_seconds: int = 30   # a rotated refresh token may be replayed this long after (lost response)
    engine_config_path: str | None = None  # optional JSON with ProgressionConfig/PlanningConfig overrides
    uat_tools: bool = False                 # testing builds only: "next day" for a Player's own account. Never on a public server
    # AI (optional, off by default)
    ai_enabled: bool = False
    ai_base_url: str | None = None
    ai_model: str | None = None
    ai_api_key: str | None = None
    ai_timeout_seconds: float = Field(30.0, ge=1, le=120)
    ai_max_tokens: int = Field(600, ge=64, le=4000)
    # thinking models (Strata) spend tokens before answering; cap them and add the cap on top of the answer's room
    ai_reasoning_budget_tokens: int = Field(384, ge=0, le=4000)
    ai_disable_thinking: bool = False  # opt in for Strata/Qwen; not every compatible provider accepts this field
    # Calling pilot: one operator-owned, provider-verified destination; disabled until configured.
    voice_live_enabled: bool = False
    audio_worker_url: str = ""
    audio_worker_key: str = Field("", repr=False)
    voice_test_player_id: str | None = None
    voice_test_account_hash: str = Field("", repr=False)  # private pilot binding survives an authorized fresh signup
    voice_test_number: str = Field("", repr=False)
    voice_number_verified: bool = False
    twilio_account_sid: str = Field("", repr=False)
    twilio_auth_token: str = Field("", repr=False)
    twilio_from_number: str = Field("", repr=False)

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    if s.is_production and s.jwt_secret.startswith("dev-insecure"):
        raise RuntimeError("JWT_SECRET must be set in production.")
    if s.is_production and s.uat_tools:
        raise RuntimeError("UAT_TOOLS must stay off in production.")
    return s
