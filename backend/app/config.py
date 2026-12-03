from functools import lru_cache
import ipaddress
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parents[1]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    gemini_api_key: SecretStr | None = None
    waitlist_database_url: SecretStr | None = None
    waitlist_consent_version: str = Field(default="2026-12-01", min_length=1, max_length=50)
    app_env: Literal["development", "production"] = "development"
    limiter_database_url: SecretStr | None = None
    run_metadata_database_url: SecretStr | None = None
    rate_limit_hash_secret: SecretStr | None = None
    cors_allowed_origins: str = "http://localhost:3000"
    allowed_hosts: str = "localhost,127.0.0.1,testserver"
    trusted_proxy_cidrs: str = ""
    investigations_enabled: bool = True
    rate_limit_window_seconds: int = Field(default=3600, ge=60, le=86_400)
    max_question_length: int = Field(default=2000, ge=64, le=2000)
    max_investigations_per_ip_per_window: int = Field(default=10, ge=1, le=10_000)
    max_investigations_per_window: int = Field(default=60, ge=1, le=100_000)
    max_model_calls_per_investigation: int = Field(default=14, ge=1, le=14)
    max_model_calls_per_window: int = Field(default=840, ge=1, le=1_000_000)
    max_waitlist_submissions_per_ip_per_window: int = Field(default=5, ge=1, le=10_000)
    max_waitlist_submissions_per_window: int = Field(default=500, ge=1, le=100_000)
    limiter_connect_timeout_seconds: int = Field(default=3, ge=1, le=15)
    llm_provider: str = Field(default="gemini", min_length=1, max_length=50)
    gemini_model: str = Field(default="gemini-3.6-flash", min_length=1, max_length=100)
    analytics_db_path: Path = BACKEND_DIR / "data" / "analytics.sqlite3"
    run_metadata_db_path: Path = BACKEND_DIR / "data" / "run-metadata.sqlite3"
    query_timeout_seconds: float = Field(default=5.0, gt=0, le=60)
    query_row_limit: int = Field(default=100, ge=1, le=1000)

    @model_validator(mode="after")
    def resolve_database_paths(self) -> "Settings":
        if not self.analytics_db_path.is_absolute():
            self.analytics_db_path = BACKEND_DIR / self.analytics_db_path
        if not self.run_metadata_db_path.is_absolute():
            self.run_metadata_db_path = BACKEND_DIR / self.run_metadata_db_path
        return self

    @property
    def gemini_configured(self) -> bool:
        return (
            self.gemini_api_key is not None
            and bool(self.gemini_api_key.get_secret_value().strip())
        )

    @property
    def waitlist_database_configured(self) -> bool:
        return (
            self.waitlist_database_url is not None
            and bool(self.waitlist_database_url.get_secret_value().strip())
        )

    @property
    def production(self) -> bool:
        return self.app_env == "production"

    @property
    def cors_origins(self) -> list[str]:
        return [value.strip().rstrip("/") for value in self.cors_allowed_origins.split(",") if value.strip()]

    @property
    def allowed_host_list(self) -> list[str]:
        return [value.strip() for value in self.allowed_hosts.split(",") if value.strip()]

    @property
    def trusted_proxy_cidr_list(self) -> list[str]:
        return [value.strip() for value in self.trusted_proxy_cidrs.split(",") if value.strip()]

    def validate_for_startup(self) -> None:
        if not self.production:
            return
        missing = []
        for name, configured in (
            ("LIMITER_DATABASE_URL", self.limiter_database_url is not None and bool(self.limiter_database_url.get_secret_value().strip())),
            ("RUN_METADATA_DATABASE_URL", self.run_metadata_database_url is not None and bool(self.run_metadata_database_url.get_secret_value().strip())),
            ("WAITLIST_DATABASE_URL", self.waitlist_database_configured),
            ("RATE_LIMIT_HASH_SECRET", self.rate_limit_hash_secret is not None),
        ):
            if not configured:
                missing.append(name)
        if missing:
            raise ValueError("Missing required production settings: " + ", ".join(missing))
        if not self.rate_limit_hash_secret or len(self.rate_limit_hash_secret.get_secret_value().strip()) < 32:
            raise ValueError("RATE_LIMIT_HASH_SECRET must contain at least 32 characters.")
        parsed_origins = [urlparse(origin) for origin in self.cors_origins]
        if not parsed_origins or any(
            origin.scheme != "https" or not origin.netloc or "*" in origin.netloc
            or origin.username or origin.password or origin.path or origin.query or origin.fragment
            for origin in parsed_origins
        ):
            raise ValueError("CORS_ALLOWED_ORIGINS must contain explicit HTTPS origins in production.")
        if any("*" in host for host in self.allowed_host_list) or not self.allowed_host_list:
            raise ValueError("ALLOWED_HOSTS must contain explicit hostnames in production.")
        if any(host.casefold() in {"localhost", "127.0.0.1", "testserver"} for host in self.allowed_host_list):
            raise ValueError("Set ALLOWED_HOSTS to the deployed API hostnames in production.")
        if not self.trusted_proxy_cidr_list:
            raise ValueError("TRUSTED_PROXY_CIDRS must list the ingress proxy networks in production.")
        try:
            networks = [ipaddress.ip_network(cidr, strict=False) for cidr in self.trusted_proxy_cidr_list]
        except ValueError as error:
            raise ValueError("TRUSTED_PROXY_CIDRS contains an invalid network.") from error
        if any(network.prefixlen == 0 for network in networks):
            raise ValueError("TRUSTED_PROXY_CIDRS cannot trust every network.")
        if self.max_model_calls_per_window < self.max_model_calls_per_investigation:
            raise ValueError("MAX_MODEL_CALLS_PER_WINDOW must fit at least one investigation budget.")


@lru_cache
def get_settings() -> Settings:
    return Settings()
