from aiogram import Router, F
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from models import Student, User, Group, Course, Schedule, Homework, Notification
from keyboards.student import get_student_main_menu

student_router = Router()

@student_router.message(F.text == "📚 Kursim")
async def show_course(message: Message, db: AsyncSession, current_user: User):
    if current_user.role != "student" or not current_user.student:
        return
    
    # In a real scenario, we would use the repository pattern, but for now we query here or assume repo is used.
    # We will build the repository later.
    student = current_user.student
    if student.group and student.group.course:
        course = student.group.course
        text = f"📚 Kursingiz: {course.name}\n\n📖 Ta'rif: {course.description or 'Yoq'}\n💰 Narxi: {course.price} so'm"
    else:
        text = "Siz hali biror kursga/guruhga biriktirilmagansiz."
    
    await message.answer(text, reply_markup=get_student_main_menu())


@student_router.message(F.text == "📅 Dars jadvali")
async def show_schedule(message: Message, db: AsyncSession, current_user: User):
    if current_user.role != "student" or not current_user.student:
        return
    
    student = current_user.student
    if not student.group:
        await message.answer("Sizning guruhingiz yo'q.")
        return
        
    result = await db.execute(select(Schedule).where(Schedule.group_id == student.group.id))
    schedules = result.scalars().all()
    
    if not schedules:
        text = "Dars jadvali topilmadi."
    else:
        text = "📅 Dars jadvalingiz:\n\n"
        for s in schedules:
            text += f"- {s.day_of_week}: {s.start_time} - {s.end_time}\n"
            
    await message.answer(text, reply_markup=get_student_main_menu())


@student_router.message(F.text == "📝 Homework")
async def show_homework(message: Message, db: AsyncSession, current_user: User):
    if current_user.role != "student" or not current_user.student:
        return
    
    student = current_user.student
    if not student.group:
        await message.answer("Sizning guruhingiz yo'q.")
        return
        
    result = await db.execute(
        select(Homework).where(Homework.group_id == student.group.id).order_by(Homework.created_at.desc())
    )
    homeworks = result.scalars().all()
    
    if not homeworks:
        text = "Yangi vazifalar yo'q."
    else:
        text = "📝 Vazifalar:\n\n"
        for hw in homeworks[:5]: # Show top 5
            deadline = hw.deadline.strftime("%Y-%m-%d") if hw.deadline else "Muddatsiz"
            text += f"📌 {hw.title} (Muddat: {deadline})\n{hw.description}\n\n"
            
    await message.answer(text, reply_markup=get_student_main_menu())


@student_router.message(F.text == "⭐️ Coinlarim")
async def show_coins(message: Message, current_user: User):
    if current_user.role != "student" or not current_user.student:
        return
    
    student = current_user.student
    await message.answer(f"⭐️ Sizning jami coinlaringiz: {student.coins}", reply_markup=get_student_main_menu())


@student_router.message(F.text == "💳 To'lovlar")
async def show_payments(message: Message, current_user: User):
    if current_user.role != "student" or not current_user.student:
        return
    
    student = current_user.student
    status_emoji = "✅" if student.payment_status.lower() == "paid" else "❌"
    
    text = f"💳 To'lov holati: {student.payment_status} {status_emoji}"
    await message.answer(text, reply_markup=get_student_main_menu())


@student_router.message(F.text == "👨‍🏫 O'qituvchim")
async def show_teacher(message: Message, current_user: User):
    if current_user.role != "student" or not current_user.student:
        return
    
    student = current_user.student
    if student.group and student.group.teacher:
        teacher_user = student.group.teacher.user
        text = f"👨‍🏫 O'qituvchingiz: {teacher_user.full_name}"
    else:
        text = "Sizga o'qituvchi biriktirilmagan."
        
    await message.answer(text, reply_markup=get_student_main_menu())
