from aiogram import F, Router
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import User
from keyboards.teacher_kb import teacher_menu_kb
from services.teacher_service import TeacherService
from utils.texts import NOT_TEACHER, WELCOME

router = Router()


async def _teacher(session: AsyncSession, telegram_id: int):
    user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
    if user is None or user.role != "teacher":
        return None
    return await TeacherService(session).ensure_teacher(telegram_id)


async def show_teacher_menu(message: Message, session: AsyncSession, welcome: bool = False) -> bool:
    teacher = await _teacher(session, message.from_user.id)
    if teacher is None:
        await message.answer(NOT_TEACHER)
        return False
    if welcome:
        await message.answer(f"👋 Xush kelibsiz, <b>{teacher.user.full_name}</b>!\n\n" + WELCOME, reply_markup=teacher_menu_kb())
    else:
        await message.answer(WELCOME, reply_markup=teacher_menu_kb())
    return True


@router.message(F.text == "👨‍🏫 Menyu")
async def menu_text(message: Message, session: AsyncSession):
    await show_teacher_menu(message, session)


@router.callback_query(F.data == "t:menu")
async def open_menu(callback: CallbackQuery, session: AsyncSession):
    await callback.message.edit_text(WELCOME, reply_markup=teacher_menu_kb())
    await callback.answer()