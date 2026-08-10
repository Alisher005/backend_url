from datetime import datetime

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy.ext.asyncio import AsyncSession

from keyboards.teacher_kb import (
    answer_actions_kb,
    back_kb,
    homework_kb,
    homeworks_kb,
    homework_view_kb,
)
from services.homework_service import HomeworkService
from services.teacher_service import TeacherService
from states.teacher import TeacherHomework
from utils.texts import HW_DEADLINE, HW_DESC, HW_DONE, HW_TITLE

router = Router()

SKIP_KB = InlineKeyboardMarkup(
    inline_keyboard=[[InlineKeyboardButton(text="⏭ O'tkazib yuborish", callback_data="t:hw:skip")]]
)


@router.callback_query(F.data == "t:homework")
async def homework_menu(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("📝 <b>Homework</b>\n\nBo'limni tanlang:", reply_markup=homework_kb())
    await callback.answer()


@router.callback_query(F.data == "t:hw:new")
async def hw_new(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await state.set_state(TeacherHomework.title)
    await callback.message.edit_text(HW_TITLE, reply_markup=back_kb("t:homework", "⬅️ Bekor qilish"))
    await callback.answer()


@router.message(TeacherHomework.title)
async def hw_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text)
    await state.set_state(TeacherHomework.description)
    await message.answer(HW_DESC, reply_markup=SKIP_KB)


@router.message(TeacherHomework.description)
async def hw_description(message: Message, state: FSMContext):
    await state.update_data(description=message.text)
    await state.set_state(TeacherHomework.deadline)
    await message.answer(HW_DEADLINE, reply_markup=SKIP_KB)


@router.callback_query(F.data == "t:hw:skip")
async def hw_skip(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    if "description" not in data:
        await state.update_data(description=None)
        await state.set_state(TeacherHomework.deadline)
        await callback.message.edit_text(HW_DEADLINE, reply_markup=SKIP_KB)
    else:
        await state.update_data(deadline=None)
        await _save(callback.message, state, session)


@router.message(TeacherHomework.deadline)
async def hw_deadline(message: Message, state: FSMContext, session: AsyncSession):
    raw = message.text.strip()
    deadline = None
    if raw.lower() not in {"-", "skip", "yo'q"}:
        try:
            deadline = datetime.strptime(raw, "%Y-%m-%d").date()
        except ValueError:
            await message.answer("⚠️ Sana noto'g'ri formatda. <b>YYYY-MM-DD</b> shaklida yozing:")
            return
    await state.update_data(deadline=deadline)
    await _save(message, state, session)


async def _save(message: Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    teacher_service = TeacherService(session)
    teacher = await teacher_service.ensure_teacher(message.from_user.id)
    group = await teacher_service.get_group(teacher)
    homework = await HomeworkService(session).create(
        group_id=group.id,
        teacher_id=teacher.id,
        title=data["title"],
        description=data.get("description"),
        deadline=data.get("deadline"),
    )
    await state.clear()
    await message.answer(
        HW_DONE.format(
            title=homework.title,
            desc=homework.description or "—",
            deadline=homework.deadline or "—",
        ),
        reply_markup=back_kb("t:homework"),
    )


@router.callback_query(F.data == "t:hw:list")
async def hw_list(callback: CallbackQuery, session: AsyncSession):
    teacher = await TeacherService(session).ensure_teacher(callback.from_user.id)
    group = await TeacherService(session).get_group(teacher)
    homeworks = await HomeworkService(session).list_for_group(group.id)
    text = "📄 <b>Vazifalar</b>\n\nKo'rish uchun tanlang:" if homeworks else "Hozircha vazifalar yo'q."
    await callback.message.edit_text(text, reply_markup=homeworks_kb(homeworks))
    await callback.answer()


@router.callback_query(F.data == "t:hw:review")
async def hw_review(callback: CallbackQuery, session: AsyncSession):
    teacher = await TeacherService(session).ensure_teacher(callback.from_user.id)
    group = await TeacherService(session).get_group(teacher)
    homeworks = await HomeworkService(session).list_for_group(group.id)
    if not homeworks:
        await callback.message.edit_text("Hozircha vazifalar yo'q.", reply_markup=back_kb("t:homework"))
    else:
        homework = homeworks[0]
        await hw_view(callback, session, homework.id)
    await callback.answer()


@router.callback_query(F.data.startswith("t:hw:view:"))
async def hw_view_cb(callback: CallbackQuery, session: AsyncSession):
    homework_id = int(callback.data.split(":")[2])
    homework = await HomeworkService(session).get(homework_id)
    if homework is None:
        await callback.answer("Vazifa topilmadi", show_alert=True)
        return
    await hw_view(callback, session, homework.id)


async def hw_view(callback: CallbackQuery, session: AsyncSession, homework_id: int):
    service = HomeworkService(session)
    homework = await service.get(homework_id)
    answers = await service.answers(homework_id)
    text = (
        f"📄 <b>{homework.title}</b>\n"
        f"📝 {homework.description or '—'}\n"
        f"⏰ {homework.deadline or '—'}\n"
        f"📥 Javoblar: {len(answers)} ta"
    )
    await callback.message.edit_text(text, reply_markup=homework_view_kb(homework, answers))


@router.callback_query(F.data.startswith("t:hw:ans:"))
async def hw_answer(callback: CallbackQuery, session: AsyncSession):
    parts = callback.data.split(":")
    homework_id, student_id = int(parts[2]), int(parts[3])
    service = HomeworkService(session)
    homework = await service.get(homework_id)
    if homework is None:
        await callback.answer("Vazifa topilmadi", show_alert=True)
        return
    answers = await service.answers(homework_id)
    answer = next((a for a in answers if a.student_id == student_id), None)
    if answer is None:
        await callback.answer("Javob topilmadi", show_alert=True)
        return
    mark = "✅" if answer.is_correct is True else "❌" if answer.is_correct is False else "🟡"
    text = f"{mark} <b>{answer.student.user.full_name}</b>\n\n{answer.text}"
    await callback.message.edit_text(text, reply_markup=answer_actions_kb(homework_id, student_id))
    await callback.answer()


@router.callback_query(F.data.startswith("t:hw:mark:"))
async def hw_mark(callback: CallbackQuery, session: AsyncSession):
    parts = callback.data.split(":")
    homework_id, student_id, val = int(parts[2]), int(parts[3]), parts[4] == "1"
    service = HomeworkService(session)
    answers = await service.answers(homework_id)
    answer = next((a for a in answers if a.student_id == student_id), None)
    if answer is not None:
        await service.check(answer, val)
        submitted = await service.submitted_count(homework_id)
        await callback.answer("✅ To'g'ri deb belgilandi" if val else "❌ Noto'g'ri deb belgilandi")
        await callback.message.edit_text(
            f"Javob tekshirildi ({submitted} ta javob).", reply_markup=homework_kb()
        )
    else:
        await callback.answer("Javob topilmadi", show_alert=True)