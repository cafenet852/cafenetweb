"""Application settings loaded from environment / .env file."""

from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    supabase_url: str = Field(default="")
    supabase_anon_key: str = Field(default="")
    jwt_secret: str = Field(default="")
    jwt_issuer: str = Field(default="cafenet-desktop")
    jwt_audience: str = Field(default="cafenet-api")
    local_storage_base: str = Field(default=r"D:\CafeNet\Customers")
    max_concurrent_downloads: int = Field(default=3, ge=1, le=10)
    download_retry_attempts: int = Field(default=3, ge=1, le=10)
    reconnect_base_delay: int = Field(default=1, ge=1)
    reconnect_max_delay: int = Field(default=60, ge=1)
    log_level: str = Field(default="INFO")
    log_retention_days: int = Field(default=30, ge=1)
    enable_notifications: bool = Field(default=True)
    auto_start: bool = Field(default=True)
    minimize_to_tray: bool = Field(default=True)
    theme: str = Field(default="system")
