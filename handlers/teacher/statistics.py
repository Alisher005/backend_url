from aiogram import F, Router
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup
from sqlalchemy.ext.asyncio import AsyncSession

from keyboards.teacher_kb import back_kb, stats_students_kb
from services.statistics_service import StatisticsService
from services.student_service import StudentService
from services.teacher_service import TeacherService

router = Router()


@router.callback_query(F.data == "t:stats")
async def stats_menu(callback: CallbackQuery, session: AsyncSession):
    teacher = await TeacherService(session).ensure_teacher(callback.from_user.id)
    if teacher is None:
        await callback.answer("Faqat o'qituvchilar uchun", show_alert=True)
        return
    group = await TeacherService(session).get_group(teacher)
    students = await StudentService(session).get_students_by_group(group.id)
    kb = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📈 Guruh statistikasi", callback_data="t:stats:group")],
            [InlineKeyboardButton(text="👤 Student faolligi", callback_data="t:stats:students")],
            [InlineKeyboardButton(text="⬅️ Orqaga", callback_data="t:menu")],
        ]
    )
    await callback.message.edit_text("📊 <b>Statistika</b>\n\nBo'limni tanlang:", reply_markup=kb)
    await callback.answer()


@router.callback_query(F.data == "t:stats:group")
async def stats_group(callback: CallbackQuery, session: AsyncSession):
    teacher = await TeacherService(session).ensure_teacher(callback.from_user.id)
    group = await TeacherService(session).get_group(teacher)
    stats = await StatisticsService(session).group_stats(teacher, group)
    text = (
        f"📊 <b>Guruh statistikasi</b>\n"
        f"👥 Guruh: {stats['group'].name}\n\n"
        f"👨‍🎓 Studentlar: {stats['students_count']}\n"
        f"📅 Darslar: {stats['lessons_count']}\n"
        f"✅ Davomat: {stats['att_present']}/{stats['att_total']} ({stats['att_percent']}%)\n"
        f"📝 Vazifalar: {stats['homeworks_count']} (javoblar: {stats['answers_count']})\n"
        f"⭐️ Jami coinlar: {stats['coins_issued']}\n\n"
        f"🏆 <b>Top studentlar (coin):</b>\n"
    )
    if stats["leaderboard"]:
        for i, (student, balance) in enumerate(stats["leaderboard"], 1):
            medal = ["🥇", "🥈", "🥉"][i - 1] if i <= 3 else f"{i}."
            text += f"{medal} {student.user.full_name} — ⭐{balance}\n"
    else:
        text += "Ma'lumot yo'q."
    await callback.message.edit_text(text, reply_markup=back_kb("t:stats"))
    await callback.answer()


@router.callback_query(F.data == "t:stats:students")
async def stats_students(callback: CallbackQuery, session: AsyncSession):
    teacher = await TeacherService(session).ensure_teacher(callback.from_user.id)
    group = await TeacherService(session).get_group(teacher)
    students = await StudentService(session).get_students_by_group(group.id)
    await callback.message.edit_text(
        "👤 <b>Student faolligi</b>\n\nStudent tanlang:",
        reply_markup=stats_students_kb(students),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("t:stats:student:"))
async def stats_student(callback: CallbackQuery, session: AsyncSession):
    student_id = int(callback.data.split(":")[3])
    student = await StudentService(session).get_student(student_id)
    if student is None:
        await callback.answer("Student topilmadi", show_alert=True)
        return
    stats = await StatisticsService(session).student_activity(student_id)
    text = (
        f"📊 <b>{student.user.full_name}</b>\n"
        f"👥 {student.group.name}\n\n"
        f"✅ Davomat: {stats['att_present']}/{stats['att_total']} ({stats['att_percent']}%)\n"
        f"📝 Vazifalar: {stats['answered']} ta topshirildi, {stats['correct']} ta to'g'ri\n"
        f"⭐️ Balans: {stats['balance']} coin\n\n"
        f"🕒 <b>So'nggi operatsiyalar:</b>\n"
    )
    if stats["recent_coins"]:
        for tx in stats["recent_coins"]:
            text += f"• {tx.created_at.date()} — {tx.amount:+d} ⭐ ({tx.reason or '—'})\n"
    else:
        text += "Hozircha operatsiyalar yo'q."
    await callback.message.edit_text(text, reply_markup=back_kb("t:stats:students", "⬅️ Studentlar"))
    await callback.answer()