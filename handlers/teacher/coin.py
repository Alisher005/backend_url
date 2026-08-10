from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from keyboards.teacher_kb import back_kb, coin_student_kb, coin_students_kb
from services.coin_service import CoinService
from services.student_service import StudentService
from services.teacher_service import TeacherService
from states.teacher import TeacherCoin
from utils.texts import COIN_AMOUNT, COIN_DONE, COIN_REASON

router = Router()


async def _select_student(callback: CallbackQuery, session: AsyncSession):
    teacher = await TeacherService(session).ensure_teacher(callback.from_user.id)
    group = await TeacherService(session).get_group(teacher)
    students = await StudentService(session).get_students_by_group(group.id)
    if not students:
        await callback.message.edit_text("Guruhda studentlar yo'q.", reply_markup=back_kb("t:menu"))
        await callback.answer()
        return None
    await callback.message.edit_text("⭐️ <b>Coin</b>\n\nStudent tanlang:", reply_markup=coin_students_kb(students))
    await callback.answer()
    return students


@router.callback_query(F.data == "t:coin")
async def coin_menu(callback: CallbackQuery, session: AsyncSession):
    await _select_student(callback, session)


@router.callback_query(F.data.startswith("t:coin:pick:"))
async def coin_pick(callback: CallbackQuery, state: FSMContext, session: AsyncSession):
    student_id = int(callback.data.split(":")[2])
    student = await StudentService(session).get_student(student_id)
    if student is None:
        await callback.answer("Student topilmadi", show_alert=True)
        return
    balance = await CoinService(session).balance(student_id)
    await state.clear()
    await state.update_data(student_id=student_id)
    await state.set_state(TeacherCoin.amount)
    await callback.message.answer(
        f"👤 <b>{student.user.full_name}</b>\n⭐️ Balans: {balance}\n\n"
        + COIN_AMOUNT,
        reply_markup=coin_student_kb(student_id),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("t:coin:val:"))
async def coin_quick(callback: CallbackQuery, state: FSMContext):
    parts = callback.data.split(":")
    amount = int(parts[3])
    await state.update_data(amount=amount)
    await _ask_reason(callback, state)
    await callback.answer()


@router.message(TeacherCoin.amount)
async def coin_amount(message: Message, state: FSMContext):
    try:
        amount = int(message.text)
    except ValueError:
        await message.answer("⚠️ Iltimos, butun son kiriting (masalan: 5 yoki -3):")
        return
    await state.update_data(amount=amount)
    await state.set_state(TeacherCoin.reason)
    await message.answer(COIN_REASON)


async def _ask_reason(callback, state: FSMContext):
    amount = int(callback.data.split(":")[3])
    await state.set_state(TeacherCoin.reason)
    await callback.message.edit_text(f"⭐️ Miqdor: <b>{amount:+d}</b>\n\n{COIN_REASON}")


@router.message(TeacherCoin.reason)
async def coin_reason(message: Message, state: FSMContext, session: AsyncSession):
    data = await state.get_data()
    teacher = await TeacherService(session).ensure_teacher(message.from_user.id)
    student = await StudentService(session).get_student(data["student_id"])
    tx = await CoinService(session).add(
        student_id=student.id,
        teacher_id=teacher.id,
        amount=data["amount"],
        reason=message.text,
    )
    balance = await CoinService(session).balance(student.id)
    await state.clear()
    await message.answer(
        COIN_DONE.format(name=student.user.full_name, amount=tx.amount, reason=tx.reason)
        + f"\n⭐️ Yangi balans: {balance}",
        reply_markup=back_kb("t:coin"),
    )