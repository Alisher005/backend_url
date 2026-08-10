from aiogram import Router, types
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from models import User
from repositories.user_repo import UserRepository
from keyboards.inline import get_role_keyboard, admin_panel_kb
from keyboards.student import get_student_main_menu

try:
    from keyboards.teacher_kb import teacher_menu_kb
except ImportError:
    teacher_menu_kb = None

router = Router(name="start_router")


@router.message(CommandStart())
@router.message(Command("role"))
async def start_handler(
    message: types.Message,
    session: AsyncSession,
    db_user: User | None,
    user_role: str | None,
    state: FSMContext,
):
    """Universal /start command handler - Always prompts for role selection & password."""
    await state.clear()
    user_repo = UserRepository(session)

    tg_user = message.from_user
    if not tg_user:
        return

    full_name = tg_user.full_name or "Foydalanuvchi"
    username = tg_user.username

    # Create user record if missing
    if not db_user:
        db_user = await user_repo.create_user(
            telegram_id=tg_user.id,
            full_name=full_name,
            username=username,
            role=None
        )

    # Show Role Selection Menu to prompt for password/role
    await message.answer(
        f"Assalomu alaykum, <b>{full_name}</b>! 👋\n\n"
        f"Sizning Telegram ID: <code>{tg_user.id}</code>\n\n"
        "🏛 <b>Education CRM</b> tizimiga xush kelibsiz.\n"
        "Kirish uchun o'zingizga tegishli rolni tanlang va parolni kiriting 👇",
        parse_mode="HTML",
        reply_markup=get_role_keyboard(),
    )
