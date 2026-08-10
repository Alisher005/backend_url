from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import (
    Attendance,
    CoinTransaction,
    Group,
    Homework,
    HomeworkAnswer,
    Lesson,
    Student,
    Teacher,
    User,
)

STUDENT_NAMES = [
    "Ali Karimov",
    "Vali Rahimov",
    "Sardor Bekov",
    "Jasur To'rayev",
    "Muxlisa Nazarova",
    "Dilnoza Ergasheva",
]


async def seed(session: AsyncSession, telegram_id: int) -> str:
    user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
    if user is None:
        user = User(telegram_id=telegram_id, full_name="Admin Teacher", role="teacher")
        session.add(user)
        await session.flush()
    elif user.role != "teacher":
        user.role = "teacher"
        await session.flush()

    teacher = await session.scalar(select(Teacher).where(Teacher.user_id == user.id))
    if teacher is None:
        teacher = Teacher(user_id=user.id, subject="Programmalash", user=user)
        session.add(teacher)
        await session.flush()

    group = await session.scalar(select(Group).where(Group.teacher_id == teacher.id))
    if group is None:
        group = Group(name="Python-9", teacher_id=teacher.id, teacher=teacher)
        session.add(group)
        await session.flush()

    students = []
    for name in STUDENT_NAMES:
        existing = await session.scalar(
            select(Student).join(User).where(User.full_name == name)
        )
        if existing:
            students.append(existing)
            continue
        su = User(telegram_id=200000 + len(students), full_name=name, username=name.split()[0].lower(), role="student")
        session.add(su)
        await session.flush()
        st = Student(user_id=su.id, group_id=group.id, user=su, group=group)
        session.add(st)
        await session.flush()
        students.append(st)
        await session.refresh(st)

    lessons_done = 0
    for offset in range(3, 1, -1):
        day = date.today() - timedelta(days=offset)
        lesson = await session.scalar(select(Lesson).where(Lesson.group_id == group.id, Lesson.date == day))
        if lesson is None:
            lesson = Lesson(group_id=group.id, teacher_id=teacher.id, date=day, name="Python darsi")
            session.add(lesson)
            await session.flush()
        for st in students:
            cur = await session.scalar(
                select(Attendance).where(Attendance.lesson_id == lesson.id, Attendance.student_id == st.id)
            )
            if cur is None:
                session.add(
                    Attendance(
                        lesson_id=lesson.id,
                        student_id=st.id,
                        present=st.id % 4 != 0,
                    )
                )
        lessons_done += 1

    hw = await session.scalar(select(Homework).where(Homework.group_id == group.id))
    if hw is None:
        hw = Homework(
            group_id=group.id,
            teacher_id=teacher.id,
            title="Dars 3: List va Loop",
            description="1 dan 100 gacha juft sonlarni chiqaring.",
            deadline=date.today() + timedelta(days=3),
        )
        session.add(hw)
        await session.flush()
        for st in students[:4]:
            session.add(
                HomeworkAnswer(
                    homework_id=hw.id,
                    student_id=st.id,
                    text=f"{st.user.full_name} javobi: for i in range(2, 101, 2): print(i)",
                )
            )

    for i, st in enumerate(students):
        has_coin = await session.scalar(
            select(CoinTransaction).where(CoinTransaction.student_id == st.id)
        )
        if has_coin is None:
            session.add(
                CoinTransaction(student_id=st.id, teacher_id=teacher.id, amount=10, reason="Yaxshi javoblar")
            )
            if i % 2 == 0:
                session.add(
                    CoinTransaction(student_id=st.id, teacher_id=teacher.id, amount=5, reason="Faollik uchun")
                )
        if i == 1:
            session.add(
                CoinTransaction(student_id=st.id, teacher_id=teacher.id, amount=-5, reason="Uy vazifa bajarilmadi")
            )

    await session.commit()
    return f"Seed yaratildi: guruh <b>{group.name}</b>, {len(students)} student, {lessons_done} dars."