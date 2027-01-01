"""Runtime configuration, read from environment variables / a ``.env`` file.

Secrets (bot token, DB password) are never hardcoded. See ``.env.example``:
copy it to ``.env`` in the project root and put your BotFather token there.
A tiny stdlib ``.env`` loader is included so no extra dependency is needed;
real environment variables always win over values from the file.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


def parse_dotenv_text(text: str) -> dict[str, str]:
    """Parse KEY=VALUE lines (comments and blank lines ignored)."""
    values: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export "):].lstrip()
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        if key:
            values[key] = value
    return values


def load_dotenv_file() -> Path | None:
    """Load ``.env`` from the current directory, else the project root.

    Existing environment variables are NOT overwritten.
    Returns the path that was loaded, or None.
    """
    candidates = [Path.cwd() / ".env", Path(__file__).resolve().parent.parent / ".env"]
    seen: set[Path] = set()
    for candidate in candidates:
        try:
            resolved = candidate.resolve()
        except OSError:
            continue
        if resolved in seen:
            continue
        seen.add(resolved)
        if candidate.is_file():
            values = parse_dotenv_text(candidate.read_text(encoding="utf-8"))
            for key, value in values.items():
                os.environ.setdefault(key, value)
            return candidate
    return None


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
    load_dotenv_file()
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
