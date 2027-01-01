"""Runtime configuration, read from environment variables only.

Secrets (bot token, DB password) are never hardcoded. See ``.env.example``.
"""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    bot_token: str | None
    database_url: str
    redis_url: str | None
    environment: str = "development"
    log_level: str = "INFO"
    webhook_url: str | None = None
    webhook_path: str = "/webhook"
    app_host: str = "0.0.0.0"
    app_port: int = 8080

    @property
    def is_postgres(self) -> bool:
        return self.database_url.startswith(("postgres://", "postgresql://"))


def load_settings() -> Settings:
    return Settings(
        bot_token=os.getenv("BOT_TOKEN") or None,
        database_url=os.getenv("DATABASE_URL", "sqlite:///data/last_testament.db"),
        redis_url=os.getenv("REDIS_URL") or None,
        environment=os.getenv("ENVIRONMENT", "development"),
        log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
        webhook_url=os.getenv("WEBHOOK_URL") or None,
        webhook_path=os.getenv("WEBHOOK_PATH", "/webhook"),
        app_host=os.getenv("APP_HOST", "0.0.0.0"),
        app_port=int(os.getenv("APP_PORT", "8080")),
    )
