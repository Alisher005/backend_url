from datetime import date

from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy.ext.asyncio import AsyncSession

from keyboards.teacher_kb import (
    attendance_kb,
    back_kb,
    schedule_kb,
    week_kb,
)
from services.attendance_service import AttendanceService
from services.student_service import StudentService
from services.teacher_service import TeacherService

router = Router()


@router.callback_query(F.data == "t:schedule")
async def schedule_menu(callback: CallbackQuery, session: AsyncSession):
    teacher = await TeacherService(session).ensure_teacher(callback.from_user.id)
    if teacher is None:
        await callback.answer("Faqat o'qituvchilar uchun", show_alert=True)
        return
    lessons = await TeacherService(session).lessons(teacher)
    has_today = any(l.date == date.today() for l in lessons)
    subject = teacher.subject or "Fan noma'lum"
    text = (
        "📅 <b>Dars jadvali</b>\n\n"
        f"👥 {teacher.user.full_name}\n"
        f"📚 {subject}\n\n"
        "Bugungi darsni boshlash uchun quyidagidan foydalaning:"
    )
    await callback.message.edit_text(text, reply_markup=schedule_kb(has_today))
    await callback.answer()


@router.callback_query(F.data == "t:today")
async def open_today(callback: CallbackQuery, session: AsyncSession):
    teacher = await TeacherService(session).ensure_teacher(callback.from_user.id)
    if teacher is None:
        await callback.answer("Faqat o'qituvchilar uchun", show_alert=True)
        return
    groups = await TeacherService(session).get_groups(teacher)
    if not groups:
        await callback.message.answer("⚠️ Guruh topilmadi.", reply_markup=back_kb("t:schedule"))
        await callback.answer()
        return
    if len(groups) > 1:
        rows = [
            [InlineKeyboardButton(text=f"👥 {g.name}", callback_data=f"t:today:{g.id}")]
            for g in groups
        ]
        rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="t:schedule")])
        await callback.message.edit_text("Qaysi guruh?", reply_markup=InlineKeyboardMarkup(inline_keyboard=rows))
    else:
        await _render_attendance(callback, groups[0].id)
    await callback.answer()


@router.callback_query(F.data.startswith("t:today:"))
async def open_group_today(callback: CallbackQuery, session: AsyncSession):
    group_id = int(callback.data.split(":")[2])
    await _render_attendance(callback, group_id)
    await callback.answer()


async def _render_attendance(callback: CallbackQuery, group_id: int, session: AsyncSession):
    teacher = await TeacherService(session).ensure_teacher(callback.from_user.id)
    group = None
    for g in await TeacherService(session).get_groups(teacher):
        if g.id == group_id:
            group = g
    if group is None:
        await callback.message.answer("⚠️ Guruh topilmadi.")
        return
    lesson = await AttendanceService(session).get_or_create_today_lesson(group, teacher)
    students = await StudentService(session).get_students_by_group(group_id)
    statuses = await AttendanceService(session).status_map(lesson)
    text = (
        "📍 <b>Bugungi dars</b>\n"
        f"👥 Guruh: {group.name}\n"
        f"📅 Sana: {lesson.date}\n\n"
        "Studentlarni belgilang:"
    )
    kb = attendance_kb(lesson, statuses, students)
    await callback.message.edit_text(text, reply_markup=kb)


@router.callback_query(F.data.startswith("t:att:"))
async def toggle_attendance(callback: CallbackQuery, session: AsyncSession):
    parts = callback.data.split(":")
    lesson_id, student_id, val = int(parts[2]), int(parts[3]), parts[4] == "1"
    await AttendanceService(session).set_attendance(lesson_id, student_id, val)
    lesson = await AttendanceService(session).get_lesson(lesson_id)
    students = await StudentService(session).get_students_by_group(lesson.group_id)
    statuses = await AttendanceService(session).status_map(lesson)
    await callback.message.edit_reply_markup(reply_markup=attendance_kb(lesson, statuses, students))
    await callback.answer()


@router.callback_query(F.data.startswith("t:att:done:"))
async def finish_attendance(callback: CallbackQuery, session: AsyncSession):
    lesson_id = int(callback.data.split(":")[3])
    lesson = await AttendanceService(session).get_lesson(lesson_id)
    present, total = await AttendanceService(session).lesson_counts(lesson_id)
    text = (
        f"✅ <b>Davomat yakunlandi</b>\n\n"
        f"📅 Sana: {lesson.date}\n"
        f"👥 Guruh: {lesson.group.name}\n"
        f"✅ Kelgan: {present}\n"
        f"❌ Kelmagan: {total - present}\n"
        f"📊 Davomat: {present}/{total}"
    )
    await callback.message.edit_text(text, reply_markup=back_kb("t:schedule"))
    await callback.answer()


@router.callback_query(F.data == "t:week")
async def week_schedule(callback: CallbackQuery, session: AsyncSession):
    teacher = await TeacherService(session).ensure_teacher(callback.from_user.id)
    lessons = await TeacherService(session).lessons(teacher)
    if not lessons:
        text = "📆 Hozircha jadval bo'sh."
    else:
        lines = ["📆 <b>Jadval</b>\n"]
        for l in lessons:
            lines.append(f"• {l.date} — {l.name or 'Dars'} ({l.group.name})")
        text = "\n".join(lines)
    kb = week_kb()
    await callback.message.edit_text(text, reply_markup=kb)
    await callback.answer()