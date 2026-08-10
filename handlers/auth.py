from aiogram import Router, F, types
from aiogram.fsm.context import FSMContext
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from config import settings
from models import User, Teacher, Student
from states.auth_states import AuthStates
from keyboards.inline import get_cancel_keyboard, get_role_keyboard, admin_panel_kb
from keyboards.student import get_student_main_menu
try:
    from keyboards.teacher_kb import teacher_menu_kb
except ImportError:
    teacher_menu_kb = None

from repositories.user_repo import UserRepository
from repositories.student_repo import StudentRepository
from repositories.teacher_repo import TeacherRepository

router = Router(name="auth_router")


@router.callback_query(F.data.startswith("select_role:"))
async def process_role_selection(
    callback: types.CallbackQuery,
    session: AsyncSession,
    db_user: User | None,
    state: FSMContext
):
    """Handle role selection callback."""
    role = callback.data.split(":")[1]
    if role not in ["admin", "teacher", "student"]:
        await callback.answer("Noma'lum rol!", show_alert=True)
        return

    await state.update_data(selected_role=role)

    # 1. Admin Role
    if role == "admin":
        await state.set_state(AuthStates.waiting_for_password)
        await callback.message.edit_text(
            "Siz <b>👨‍💼 Admin</b> rolini tanladingiz.\n\n"
            "Iltimos, Admin parolini kiriting 🔑:",
            parse_mode="HTML",
            reply_markup=get_cancel_keyboard()
        )
        await callback.answer()
        return

    # 2. Teacher Role
    if role == "teacher":
        # Fetch all teachers created by Admin
        teachers = list(await session.scalars(select(Teacher).options(selectinload(Teacher.user)).order_by(Teacher.id)))
        if teachers:
            buttons = []
            for t in teachers:
                t_name = t.user.full_name if (t.user and t.user.full_name) else f"ID: {t.id}"
                buttons.append([InlineKeyboardButton(text=f"👨‍🏫 {t_name} (ID: {t.id})", callback_data=f"link_teacher:{t.id}")])
            buttons.append([InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_auth")])
            kb = InlineKeyboardMarkup(inline_keyboard=buttons)
            await callback.message.edit_text(
                "👨‍🏫 <b>O'qituvchi profilini tanlash</b>\n\n"
                "Admin tomonidan qo'shilgan o'qituvchilar ro'yxati.\n"
                "O'zingizning ismingizni tanlang yoki Admin bergan ID kodini kiritish uchun parolni yozing 👇:",
                parse_mode="HTML",
                reply_markup=kb
            )
            await state.set_state(AuthStates.waiting_for_password)
            await callback.answer()
            return
        else:
            await state.set_state(AuthStates.waiting_for_password)
            await callback.message.edit_text(
                "Siz <b>👨‍🏫 O'qituvchi</b> rolini tanladingiz.\n\n"
                "Iltimos, Admin bergan <b>O'qituvchi ID kodi</b>ni (masalan: <code>1</code>) "
                "yoki parolni (<code>teacher123</code>) kiriting 🔑:",
                parse_mode="HTML",
                reply_markup=get_cancel_keyboard()
            )
            await callback.answer()
            return

    # 3. Student Role
    if role == "student":
        students = list(await session.scalars(select(Student).options(selectinload(Student.user)).order_by(Student.id)))
        if students:
            buttons = []
            for s in students:
                s_name = s.user.full_name if (s.user and s.user.full_name) else f"ID: {s.id}"
                buttons.append([InlineKeyboardButton(text=f"👨‍🎓 {s_name} (ID: {s.id})", callback_data=f"link_student:{s.id}")])
            buttons.append([InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_auth")])
            kb = InlineKeyboardMarkup(inline_keyboard=buttons)
            await callback.message.edit_text(
                "👨‍🎓 <b>O'quvchi profilini tanlash</b>\n\n"
                "Admin tomonidan qo'shilgan o'quvchilar ro'yxati.\n"
                "O'zingizning ismingizni tanlang 👇:",
                parse_mode="HTML",
                reply_markup=kb
            )
            await state.set_state(AuthStates.waiting_for_password)
            await callback.answer()
            return
        else:
            await state.set_state(AuthStates.waiting_for_password)
            await callback.message.edit_text(
                "Siz <b>👨‍🎓 O'quvchi</b> rolini tanladingiz.\n\n"
                "Iltimos, Admin bergan <b>O'quvchi ID kodi</b>ni (masalan: <code>1</code>) "
                "yoki parolni (<code>student123</code>) kiriting 🔑:",
                parse_mode="HTML",
                reply_markup=get_cancel_keyboard()
            )
            await callback.answer()
            return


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


@router.callback_query(F.data.startswith("link_teacher:"))
async def link_teacher_callback(
    callback: types.CallbackQuery,
    session: AsyncSession,
    db_user: User | None,
    state: FSMContext,
):
    """Link teacher by clicking inline list item."""
    teacher_id = int(callback.data.split(":")[1])
    teacher = await session.scalar(
        select(Teacher).options(selectinload(Teacher.user)).where(Teacher.id == teacher_id)
    )
    if not teacher:
        await callback.answer("❌ O'qituvchi topilmadi!", show_alert=True)
        return

    tg_user = callback.from_user
    user_repo = UserRepository(session)

    if not db_user:
        db_user = await user_repo.create_user(
            telegram_id=tg_user.id,
            full_name=tg_user.full_name or "O'qituvchi",
            username=tg_user.username,
            role="teacher"
        )

    old_user_id = teacher.user_id
    teacher.user_id = db_user.id
    db_user.role = "teacher"

    if old_user_id and old_user_id != db_user.id:
        old_user = await session.get(User, old_user_id)
        if old_user and old_user.role == "teacher" and old_user.telegram_id != tg_user.id:
            await session.delete(old_user)

    await session.commit()
    await state.clear()

    await callback.message.edit_text(
        f"✅ O'qituvchi sifatida muvaffaqiyatli bog'landingiz!",
        parse_mode="HTML",
    )
    kb = teacher_menu_kb() if teacher_menu_kb else None
    await callback.message.answer("👨‍🏫 <b>O'qituvchi Paneli</b>", reply_markup=kb, parse_mode="HTML")
    await callback.answer()


@router.callback_query(F.data.startswith("link_student:"))
async def link_student_callback(
    callback: types.CallbackQuery,
    session: AsyncSession,
    db_user: User | None,
    state: FSMContext,
):
    """Link student by clicking inline list item."""
    student_id = int(callback.data.split(":")[1])
    student = await session.scalar(
        select(Student).options(selectinload(Student.user)).where(Student.id == student_id)
    )
    if not student:
        await callback.answer("❌ O'quvchi topilmadi!", show_alert=True)
        return

    tg_user = callback.from_user
    user_repo = UserRepository(session)

    if not db_user:
        db_user = await user_repo.create_user(
            telegram_id=tg_user.id,
            full_name=tg_user.full_name or "O'quvchi",
            username=tg_user.username,
            role="student"
        )

    old_user_id = student.user_id
    student.user_id = db_user.id
    db_user.role = "student"

    if old_user_id and old_user_id != db_user.id:
        old_user = await session.get(User, old_user_id)
        if old_user and old_user.role == "student" and old_user.telegram_id != tg_user.id:
            await session.delete(old_user)

    await session.commit()
    await state.clear()

    await callback.message.edit_text(
        f"✅ O'quvchi sifatida muvaffaqiyatli bog'landingiz!",
        parse_mode="HTML",
    )
    await callback.message.answer("👨‍🎓 <b>O'quvchi Paneli</b>", reply_markup=get_student_main_menu(), parse_mode="HTML")
    await callback.answer()


@router.message(AuthStates.waiting_for_password)
async def process_password_input(
    message: types.Message,
    state: FSMContext,
    session: AsyncSession,
    db_user: User | None
):
    """Verify input password / ID code, link user profile, and open panel."""
    entered_text = message.text.strip() if message.text else ""
    user_data = await state.get_data()
    selected_role = user_data.get("selected_role")

    tg_user = message.from_user
    user_repo = UserRepository(session)

    # ------------------------------------------------------------- 1. ADMIN
    if selected_role == "admin":
        if entered_text != settings.ADMIN_PASSWORD:
            await message.answer(
                "❌ <b>Admin paroli noto'g'ri!</b>\n\n"
                "Iltimos, parolni qaytadan kiriting:",
                parse_mode="HTML",
                reply_markup=get_cancel_keyboard()
            )
            return

        if not db_user:
            db_user = await user_repo.create_user(
                telegram_id=tg_user.id,
                full_name=tg_user.full_name or "Admin",
                username=tg_user.username,
                role="admin"
            )
        else:
            db_user = await user_repo.update_role(db_user.id, "admin")

        settings.add_admin_id(db_user.telegram_id)
        await state.clear()
        await message.answer("🎉 <b>Admin paneli ochildi!</b>", parse_mode="HTML")
        await message.answer("🎛️ <b>Admin Panel</b>", reply_markup=admin_panel_kb(), parse_mode="HTML")
        return

    # ------------------------------------------------------------- 2. TEACHER
    if selected_role == "teacher":
        if entered_text.isdigit():
            teacher_id = int(entered_text)
            teacher = await session.scalar(
                select(Teacher).options(selectinload(Teacher.user)).where(Teacher.id == teacher_id)
            )
            if teacher:
                if not db_user:
                    db_user = await user_repo.create_user(
                        telegram_id=tg_user.id,
                        full_name=tg_user.full_name or "O'qituvchi",
                        username=tg_user.username,
                        role="teacher"
                    )
                old_user_id = teacher.user_id
                teacher.user_id = db_user.id
                db_user.role = "teacher"
                if old_user_id and old_user_id != db_user.id:
                    old_u = await session.get(User, old_user_id)
                    if old_u and old_u.role == "teacher" and old_u.telegram_id != tg_user.id:
                        await session.delete(old_u)
                await session.commit()
                await state.clear()
                name = db_user.full_name
                await message.answer(f"🎉 <b>Muvaffaqiyatli bog'landi!</b>\nSiz <b>{name}</b> hisobiga bog'landingiz.", parse_mode="HTML")
                kb = teacher_menu_kb() if teacher_menu_kb else None
                await message.answer("👨‍🏫 <b>O'qituvchi Paneli</b>", reply_markup=kb, parse_mode="HTML")
                return

        if entered_text == settings.TEACHER_PASSWORD:
            teachers = list(await session.scalars(select(Teacher).options(selectinload(Teacher.user)).order_by(Teacher.id)))
            if teachers:
                buttons = []
                for t in teachers:
                    t_name = t.user.full_name if (t.user and t.user.full_name) else f"ID: {t.id}"
                    buttons.append([InlineKeyboardButton(text=f"👨‍🏫 {t_name} (ID: {t.id})", callback_data=f"link_teacher:{t.id}")])
                buttons.append([InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_auth")])
                kb = InlineKeyboardMarkup(inline_keyboard=buttons)
                await message.answer(
                    "👨‍🏫 <b>O'qituvchi profilini tanlash</b>\n\n"
                    "Admin tomonidan qo'shilgan o'qituvchilar ro'yxati.\n"
                    "O'zingizning ismingizni tanlang 👇:",
                    parse_mode="HTML",
                    reply_markup=kb
                )
                return
            else:
                if not db_user:
                    db_user = await user_repo.create_user(
                        telegram_id=tg_user.id,
                        full_name=tg_user.full_name or "O'qituvchi",
                        username=tg_user.username,
                        role="teacher"
                    )
                else:
                    db_user = await user_repo.update_role(db_user.id, "teacher")
                teacher_repo = TeacherRepository(session)
                await teacher_repo.create_teacher(user_id=db_user.id)
                await state.clear()
                kb = teacher_menu_kb() if teacher_menu_kb else None
                await message.answer("👨‍🏫 <b>O'qituvchi Paneli</b>", reply_markup=kb, parse_mode="HTML")
                return

        await message.answer(
            "❌ <b>ID kod yoki parol noto'g'ri!</b>\n\n"
            "Admin bergan ID kodni (masalan: <code>1</code>) yoki parolni (<code>teacher123</code>) qaytadan kiriting:",
            parse_mode="HTML",
            reply_markup=get_cancel_keyboard()
        )
        return

    # ------------------------------------------------------------- 3. STUDENT
    if selected_role == "student":
        if entered_text.isdigit():
            student_id = int(entered_text)
            student = await session.scalar(
                select(Student).options(selectinload(Student.user)).where(Student.id == student_id)
            )
            if student:
                if not db_user:
                    db_user = await user_repo.create_user(
                        telegram_id=tg_user.id,
                        full_name=tg_user.full_name or "O'quvchi",
                        username=tg_user.username,
                        role="student"
                    )
                old_user_id = student.user_id
                student.user_id = db_user.id
                db_user.role = "student"
                if old_user_id and old_user_id != db_user.id:
                    old_u = await session.get(User, old_user_id)
                    if old_u and old_u.role == "student" and old_u.telegram_id != tg_user.id:
                        await session.delete(old_u)
                await session.commit()
                await state.clear()
                name = db_user.full_name
                await message.answer(f"🎉 <b>Muvaffaqiyatli bog'landi!</b>\nSiz <b>{name}</b> hisobiga bog'landingiz.", parse_mode="HTML")
                await message.answer("👨‍ghost <b>O'quvchi Paneli</b>", reply_markup=get_student_main_menu(), parse_mode="HTML")
                return

        if entered_text == settings.STUDENT_PASSWORD:
            students = list(await session.scalars(select(Student).options(selectinload(Student.user)).order_by(Student.id)))
            if students:
                buttons = []
                for s in students:
                    s_name = s.user.full_name if (s.user and s.user.full_name) else f"ID: {s.id}"
                    buttons.append([InlineKeyboardButton(text=f"👨‍🎓 {s_name} (ID: {s.id})", callback_data=f"link_student:{s.id}")])
                buttons.append([InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_auth")])
                kb = InlineKeyboardMarkup(inline_keyboard=buttons)
                await message.answer(
                    "👨‍🎓 <b>O'quvchi profilini tanlash</b>\n\n"
                    "Admin tomonidan qo'shilgan o'quvchilar ro'yxati.\n"
                    "O'zingizning ismingizni tanlang 👇:",
                    parse_mode="HTML",
                    reply_markup=kb
                )
                return
            else:
                if not db_user:
                    db_user = await user_repo.create_user(
                        telegram_id=tg_user.id,
                        full_name=tg_user.full_name or "O'quvchi",
                        username=tg_user.username,
                        role="student"
                    )
                else:
                    db_user = await user_repo.update_role(db_user.id, "student")
                student_repo = StudentRepository(session)
                await student_repo.create_student(user_id=db_user.id)
                await state.clear()
                await message.answer("👨‍🎓 <b>O'quvchi Paneli</b>", reply_markup=get_student_main_menu(), parse_mode="HTML")
                return

        await message.answer(
            "❌ <b>ID kod yoki parol noto'g'ri!</b>\n\n"
            "Admin bergan ID kodni (masalan: <code>1</code>) yoki parolni (<code>student123</code>) qaytadan kiriting:",
            parse_mode="HTML",
            reply_markup=get_cancel_keyboard()
        )
        return
