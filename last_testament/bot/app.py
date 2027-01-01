"""Bot entry point:  python -m last_testament.bot.app

Modes:
- Polling (default): simplest for local/small deployment.
- Webhook: if WEBHOOK_URL is set, serves an aiohttp webhook (works
  behind any reverse proxy that forwards the path to APP_PORT).

Database: SQLite by default; set DATABASE_URL=postgresql://... (with
``pip install .[postgres]``) for production. Progress is persistent
across restarts because combat sessions + players live in the DB.
"""
from __future__ import annotations

import asyncio
import logging
import sys

from ..config import load_settings
from ..database.repository import Repository
from ..game.engine import GameService
from ..multiplayer.group import GroupBossService


def build_dispatcher():
    try:
        from aiogram import Bot, Dispatcher
    except ImportError as exc:  # pragma: no cover - exercised only without aiogram
        raise SystemExit(
            "aiogram is not installed. Install bot deps:  pip install -r requirements.txt"
        ) from exc
    from .handlers import build_router

    settings = load_settings()
    if not settings.bot_token or "replace-with-token-from-BotFather" in settings.bot_token:
        raise SystemExit(
            "BOT_TOKEN تنظیم نشده. در پوشهٔ اصلی پروژه فایل .env بساز (کپی .env.example) "
            "و خط BOT_TOKEN=توکن-واقعی-از-BotFather را بگذار."
        )
    repo = Repository(settings.database_url)
    game = GameService(repo)
    groups = GroupBossService(repo, game)
    bot = Bot(token=settings.bot_token)
    dp = Dispatcher()
    dp.include_router(build_router(game, groups))
    return bot, dp, settings


async def main_async() -> None:
    bot, dp, settings = build_dispatcher()
    logging.basicConfig(level=getattr(logging, settings.log_level, logging.INFO))
    if settings.webhook_url:
        from aiohttp import web
        from aiogram.webhook.aiohttp_server import SimpleRequestHandler

        app = web.Application()
        webhook_path = settings.webhook_path if settings.webhook_path.startswith("/") else "/" + settings.webhook_path
        SimpleRequestHandler(dispatcher=dp, bot=bot).register(app, path=webhook_path)
        await bot.set_webhook(settings.webhook_url.rstrip("/") + webhook_path, drop_pending_updates=True)
        runner = web.AppRunner(app)
        await runner.setup()
        site = web.TCPSite(runner, settings.app_host, settings.app_port)
        await site.start()
        logging.info("webhook listening on %s:%s%s", settings.app_host, settings.app_port, webhook_path)
        try:
            await asyncio.Event().wait()
        finally:
            await runner.cleanup()
    else:
        await bot.delete_webhook(drop_pending_updates=True)
        logging.info("long-polling started (database=%s)", "postgres" if settings.is_postgres else "sqlite")
        await dp.start_polling(bot)


def main() -> None:
    try:
        asyncio.run(main_async())
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()
