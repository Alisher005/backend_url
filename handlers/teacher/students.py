from aiogram import F, Router
from aiogram.types import CallbackQuery
from sqlalchemy.ext.asyncio import AsyncSession

from keyboards.teacher_kb import back_kb, students_kb
from services.student_service import StudentService
from services.teacher_service import TeacherService

router = Router()


@router.callback_query(F.data == "t:students")
async def list_students(callback: CallbackQuery, session: AsyncSession):
    teacher = await TeacherService(session).ensure_teacher(callback.from_user.id)
    if teacher is None:
        await callback.answer("Faqat o'qituvchilar uchun", show_alert=True)
        return
    group = await TeacherService(session).get_group(teacher)
    if group is None:
        await callback.message.answer("⚠️ Guruh topilmadi.", reply_markup=back_kb())
        await callback.answer()
        return
    students = await StudentService(session).get_students_by_group(group.id)
    if not students:
        text = "👨‍🎓 Guruhda hali studentlar yo'q."
    else:
        text = f"👨‍🎓 <b>{group.name}</b> — {len(students)} ta student:\n"
        for s in students:
            text += f"\n👤 {s.user.full_name}"
    await callback.message.edit_text(text, reply_markup=students_kb(students))
    await callback.answer()


@router.callback_query(F.data.startswith("t:student:"))
async def student_profile(callback: CallbackQuery, session: AsyncSession):
    student_id = int(callback.data.split(":")[2])
    student = await StudentService(session).get_student(student_id)
    if student is None:
        await callback.answer("Student topilmadi", show_alert=True)
        return
    svc = StudentService(session)
    att = await svc.attendance_percent(student_id)
    coins = await svc.coins_balance(student_id)
    done = await svc.homework_done_count(student_id)
    att_text = f"{att}%" if att is not None else "—"
    text = (
        f"👤 <b>{student.user.full_name}</b>\n"
        f"📱 @{student.user.username or '—'}\n"
        f"👥 Guruh: {student.group.name}\n\n"
        f"✅ Davomat: {att_text}\n"
        f"⭐️ Coin: {coins}\n"
        f"📝 Vazifalar: {done} ta bajarilgan"
    )
    await callback.message.edit_text(text, reply_markup=back_kb("t:students", "⬅️ Studentlarim"))
    await callback.answer()