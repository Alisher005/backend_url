import asyncio
import logging
import sys
import os
import uvicorn

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from config import settings
from database import init_db
from middlewares import DbSessionMiddleware, RoleMiddleware
from handlers import (
    start_router,
    auth_router,
    admin_router,
    teacher_router,
    student_router,
)
from api.router import app as fastapi_app


async def start_fastapi_server():
    """Run FastAPI REST API server asynchronously."""
    port = int(os.getenv("PORT", 8000))
    config = uvicorn.Config(
        app=fastapi_app,
        host="0.0.0.0",
        port=port,
        log_level="info",
    )
    server = uvicorn.Server(config)
    logging.info(f"FastAPI REST API server running on port {port} (Swagger: /docs)")
    await server.serve()


async def start_telegram_bot():
    """Run Aiogram Telegram bot polling loop."""
    if not settings.BOT_TOKEN:
        logging.error("BOT_TOKEN ko'rsatilmadi! .env faylini tekshiring.")
        return

    bot = Bot(
        token=settings.BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())

    # Register Middlewares
    dp.update.outer_middleware(DbSessionMiddleware())
    dp.update.outer_middleware(RoleMiddleware())

    # Register Routers
    dp.include_router(start_router)
    dp.include_router(auth_router)
    dp.include_router(admin_router)
    dp.include_router(teacher_router)
    dp.include_router(student_router)

    logging.info("Bot ishga tushdi. Adminlar: %s", settings.admin_ids)

    while True:
        try:
            logging.info("Connecting to Telegram API...")
            await bot.delete_webhook(drop_pending_updates=True)
            await dp.start_polling(bot)
            break
        except Exception as e:
            logging.warning("Telegram API ulanishda xato: %s. 5 soniyadan so'ng qayta uriniladi...", e)
            await asyncio.sleep(5)
    await bot.session.close()


async def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
        stream=sys.stdout,
    )
    logging.info("Starting Education CRM Bot & FastAPI Server...")

    # Initialize Database Tables
    await init_db()
    logging.info("Database initialized successfully.")

    # Concurrently run both FastAPI REST API and Telegram Bot
    await asyncio.gather(
        start_fastapi_server(),
        start_telegram_bot(),
    )


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Application stopped.")
