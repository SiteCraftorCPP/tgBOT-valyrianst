"""Точка входа бота-диагноста русской речи для туркменоязычных студентов."""
from __future__ import annotations

import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.storage.memory import MemoryStorage

from config import get_settings
from database import init_db
from handlers import admin_router, diagnostic_router
from single_instance import acquire_single_instance, release_single_instance

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("diagnostic_bot")


def build_bot(settings) -> Bot:
    """Создать Bot с учётом прокси (SOCKS5/HTTP)."""
    proxy_url = settings.telegram_proxy_url
    session = None
    if proxy_url:
        logger.info("Используется прокси: %s", proxy_url.split("@")[-1])
        session = AiohttpSession(proxy=proxy_url)
    else:
        logger.info("Прокси не задан — прямое подключение.")

    return Bot(
        token=settings.TELEGRAM_BOT_TOKEN,
        session=session,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


async def _verify_report_channel(bot: Bot, settings) -> None:
    """Проверить доступ бота к каналу отчётов при старте."""
    target = settings.report_channel_target
    if not target:
        logger.warning("REPORT_CHANNEL_ID не задан — отчёты в канал отключены")
        return

    me = await bot.get_me()
    try:
        chat = await bot.get_chat(target)
        logger.info(
            "Канал отчётов OK: «%s» (id=%s). Бот @%s",
            chat.title or chat.username or target,
            chat.id,
            me.username,
        )
    except TelegramBadRequest as exc:
        logger.error(
            "Канал %s недоступен: %s. "
            "Добавьте @%s (id=%s) в канал как администратора "
            "с правом «Публиковать сообщения». "
            "Либо укажите @username канала в REPORT_CHANNEL_ID.",
            target,
            exc.message,
            me.username,
            me.id,
        )


async def main() -> None:
    acquire_single_instance()
    settings = get_settings()

    if not settings.TELEGRAM_BOT_TOKEN:
        raise RuntimeError("TELEGRAM_BOT_TOKEN не задан в .env")

    await init_db()
    logger.info("База данных инициализирована: %s", settings.DATABASE_PATH)
    logger.info("Администраторы: %s", settings.admin_ids_list)

    bot = build_bot(settings)
    dp = Dispatcher(storage=MemoryStorage())

    @dp.errors()
    async def on_error(event):
        logger.exception("Handler error: %s", event.exception)

    dp.include_router(admin_router)
    dp.include_router(diagnostic_router)

    me = await bot.get_me()
    logger.info("Бот запущен: @%s (id=%s)", me.username, me.id)
    await _verify_report_channel(bot, settings)

    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        release_single_instance()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("Бот остановлен.")
