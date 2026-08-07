from aiogram import Router, types
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from models import User
from repositories.user_repo import UserRepository
from keyboards.inline import get_role_keyboard

router = Router()


@router.message(CommandStart())
async def start_handler(
    message: types.Message,
    session: AsyncSession,
    db_user: User,
    user_role: str,
    state: FSMContext
):
    """Handle /start command."""
    await state.clear()
    user_repo = UserRepository(session)

    tg_user = message.from_user
    full_name = tg_user.full_name or "Foydalanuvchi"
    username = tg_user.username

    # Create user in DB if does not exist
    if not db_user:
        db_user = await user_repo.create_user(
            telegram_id=tg_user.id,
            full_name=full_name,
            username=username,
            role=None
        )

    # If user has no role yet
    if not db_user.role:
        await message.answer(
            f"Assalomu alaykum, <b>{full_name}</b>! 👋\n\n"
            "Education CRM botiga xush kelibsiz.\n"
            "Tizimdan foydalanish uchun rolingizni tanlang va parolni kiriting:",
            parse_mode="HTML",
            reply_markup=get_role_keyboard()
        )
        return

    # If user already authenticated with a role
    role_titles = {
        "admin": "👨‍💼 Administrator",
        "teacher": "👨‍🏫 O'qituvchi",
        "student": "👨‍🎓 O'quvchi"
    }

    title = role_titles.get(db_user.role, db_user.role)
    await message.answer(
        f"Xush kelibsiz, <b>{full_name}</b>!\n"
        f"Sizning rolingiz: <b>{title}</b>\n\n"
        "CRM tizimi faol holatda.",
        parse_mode="HTML"
    )
