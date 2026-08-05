"""
EduBot — O'quv markazi Telegram boti
=====================================
O'quvchilar uchun: dars kunlari, davomat, balans, coinlar, market.
Adminlar uchun: buyurtmalarni boshqarish, coin berish, statistika.

Ishga tushirish:
    1. .env.example faylini .env ga nusxalang
    2. BOT_TOKEN va ADMIN_IDS ni to'ldiring
    3. pip install -r requirements.txt
    4. python bot.py
"""

import asyncio
import io
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.default import DefaultBotProperties

from config import BOT_TOKEN
from database import init_db
from handlers import start, student, market, admin


async def main():
    # ─── Logging sozlash (Windows encoding fix) ───
    utf8_stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        stream=utf8_stdout
    )
    logger = logging.getLogger(__name__)

    # ─── Token tekshirish ───
    if not BOT_TOKEN:
        logger.error("❌ BOT_TOKEN topilmadi! .env faylini tekshiring.")
        logger.error("   .env.example faylini .env ga nusxalang va to'ldiring.")
        return

    # ─── Ma'lumotlar bazasini yaratish ───
    logger.info("📦 Ma'lumotlar bazasi yaratilmoqda...")
    await init_db()
    logger.info("✅ Ma'lumotlar bazasi tayyor!")

    # ─── Bot va Dispatcher yaratish ───
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML)
    )
    dp = Dispatcher(storage=MemoryStorage())

    # ─── Handlerlarni ro'yxatdan o'tkazish ───
    dp.include_router(start.router)
    dp.include_router(student.router)
    dp.include_router(market.router)
    dp.include_router(admin.router)

    logger.info("🤖 EduBot ishga tushmoqda...")
    logger.info("📚 O'quvchi boti va Market tizimi tayyor!")

    # ─── Botni ishga tushirish ───
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Bot to'xtatildi.")
