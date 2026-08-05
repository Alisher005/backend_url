from aiogram import Router, F
from aiogram.filters import CommandStart
from aiogram.types import Message

from config import ADMIN_IDS
from database import get_or_create_student
from keyboards import main_menu_kb, admin_menu_kb

router = Router()


@router.message(CommandStart())
async def cmd_start(message: Message):
    """
    /start buyrug'i — O'quvchini ro'yxatdan o'tkazish va asosiy menyuni ko'rsatish.
    """
    user = message.from_user
    student = await get_or_create_student(
        telegram_id=user.id,
        full_name=user.full_name,
        username=user.username
    )

    first_name = user.first_name or student["full_name"].split()[0]

    welcome_text = (
        f"👋 <b>Assalomu alaykum, {first_name}!</b>\n\n"
        f"🎓 <b>EduBot</b> — o'quv markazi botiga xush kelibsiz!\n\n"
        f"📚 Kurs: <b>{student['course_name']}</b>\n"
        f"📍 Filial: <b>{student['branch']}</b>\n"
        f"🪙 Coinlar: <b>{student['coins']} coin</b>\n\n"
        f"Quyidagi menyudan foydalaning 👇"
    )

    await message.answer(welcome_text, reply_markup=main_menu_kb(), parse_mode="HTML")


@router.message(F.text == "🏠 Asosiy menyu")
async def back_to_menu(message: Message):
    """Asosiy menyuga qaytish."""
    await message.answer(
        "🏠 <b>Asosiy menyu</b>\n\nQuyidagi tugmalardan birini tanlang:",
        reply_markup=main_menu_kb(),
        parse_mode="HTML"
    )


@router.message(F.text == "📞 Admin bilan bog'lanish")
async def contact_admin(message: Message):
    """Admin bilan bog'lanish."""
    await message.answer(
        "📞 <b>Admin bilan bog'lanish</b>\n\n"
        "Savolingiz bo'lsa, quyidagi usullar orqali murojaat qiling:\n\n"
        "📱 Telefon: <code>+998 93 972 32 30</code>\n"
        "📧 Telegram: @economist_0011\n"
        "🏢 Manzil: CODEVENT O'QUV MARKAZI\n\n"
        "⏰ Ish vaqti: 08:30 - 18:30 (Dush-Shan)",
        parse_mode="HTML"
    )


# ─── Admin panel ochish ───
@router.message(F.text == "/admin")
async def cmd_admin(message: Message):
    """Admin panelni ochish (faqat admin uchun)."""
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("⛔ Sizda admin huquqi yo'q.")
        return

    await message.answer(
        "🔐 <b>Admin Panel</b>\n\n"
        "Quyidagi bo'limlardan birini tanlang:",
        reply_markup=admin_menu_kb(),
        parse_mode="HTML"
    )
