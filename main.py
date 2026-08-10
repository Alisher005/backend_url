from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
import asyncio
import logging
import sys

from config import settings
from database import init_db
from middlewares import DbSessionMiddleware, RoleMiddleware
from handlers import start_router, auth_router, student_router


async def main():
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(name)s - %(message)s",
        stream=sys.stdout
    )
    logging.info("Starting Education CRM Bot...")

    # Initialize Database Tables
    await init_db()
    logging.info("Database initialized successfully.")

    # Initialize Bot and Dispatcher
    bot = Bot(token=settings.BOT_TOKEN)
    dp = Dispatcher(storage=MemoryStorage())

    # Register Middlewares (Order: DbSessionMiddleware first, then RoleMiddleware)
    dp.update.outer_middleware(DbSessionMiddleware())
    dp.update.outer_middleware(RoleMiddleware())

    # Register Routers
    dp.include_router(start_router)
    dp.include_router(auth_router)
    dp.include_router(student_router)

    # Start Polling
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("Bot stopped.")
