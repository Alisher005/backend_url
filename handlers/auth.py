from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from models import User
from states.auth_states import AuthStates
from keyboards.inline import get_cancel_keyboard, get_role_keyboard
from repositories.user_repo import UserRepository
from repositories.student_repo import StudentRepository
from repositories.teacher_repo import TeacherRepository

router = Router()


@router.callback_query(F.data.startswith("select_role:"))
async def process_role_selection(
    callback: types.CallbackQuery,
    state: FSMContext
):
    """Handle role selection callback."""
    role = callback.data.split(":")[1]
    if role not in ["admin", "teacher", "student"]:
        await callback.answer("Noma'lum rol!", show_alert=True)
        return

    await state.update_data(selected_role=role)
    await state.set_state(AuthStates.waiting_for_password)

    role_titles = {
        "admin": "👨‍💼 Admin",
        "teacher": "👨‍🏫 O'qituvchi",
        "student": "👨‍🎓 O'quvchi"
    }

    await callback.message.edit_text(
        f"Siz <b>{role_titles[role]}</b> rolini tanladingiz.\n\n"
        "Iltimos, kirish uchun parolni kiriting 🔑:",
        parse_mode="HTML",
        reply_markup=get_cancel_keyboard()
    )
    await callback.answer()


@router.callback_query(F.data == "cancel_auth")
async def cancel_auth(
    callback: types.CallbackQuery,
    state: FSMContext
):
    """Cancel authentication flow."""
    await state.clear()
    await callback.message.edit_text(
        "❌ Avtorizatsiya bekor qilindi.\n"
        "Qayta urinish uchun /start buyrug'ini yuboring.",
        reply_markup=None
    )
    await callback.answer()


@router.message(AuthStates.waiting_for_password)
async def process_password_input(
    message: types.Message,
    state: FSMContext,
    session: AsyncSession,
    db_user: User
):
    """Verify input password and assign user role."""
    entered_password = message.text.strip() if message.text else ""
    user_data = await state.get_data()
    selected_role = user_data.get("selected_role")

    # Map passwords from settings
    role_passwords = {
        "admin": settings.ADMIN_PASSWORD,
        "teacher": settings.TEACHER_PASSWORD,
        "student": settings.STUDENT_PASSWORD,
    }

    expected_password = role_passwords.get(selected_role)

    if entered_password != expected_password:
        await message.answer(
            "❌ <b>Parol noto'g'ri!</b>\n\n"
            "Iltimos, parolni qaytadan kiriting yoki bekor qilish uchun /start bosing.",
            parse_mode="HTML",
            reply_markup=get_cancel_keyboard()
        )
        return

    # Password is correct -> Save role and create profile
    user_repo = UserRepository(session)
    updated_user = await user_repo.update_role(db_user.id, selected_role)

    if selected_role == "student":
        student_repo = StudentRepository(session)
        await student_repo.create_student(user_id=db_user.id)
    elif selected_role == "teacher":
        teacher_repo = TeacherRepository(session)
        await teacher_repo.create_teacher(user_id=db_user.id)

    await state.clear()

    role_titles = {
        "admin": "👨‍💼 Admin",
        "teacher": "👨‍🏫 O'qituvchi",
        "student": "👨‍🎓 O'quvchi"
    }

    await message.answer(
        f"🎉 <b>Tabriklaymiz!</b>\n\n"
        f"Siz muvaffaqiyatli avtorizatsiyadan o'tdingiz.\n"
        f"Sizning rolingiz: <b>{role_titles.get(selected_role, selected_role)}</b>.",
        parse_mode="HTML"
    )
