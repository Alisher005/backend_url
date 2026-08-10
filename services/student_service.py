from __future__ import annotations

from datetime import datetime
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models import Attendance, CoinTransaction, HomeworkAnswer, Student, User, Group


class StudentService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_telegram_id(self, telegram_id: int) -> Student | None:
        return await self.session.scalar(
            select(Student).options(selectinload(Student.user), selectinload(Student.group)).join(User).where(User.telegram_id == telegram_id)
        )

    async def list_by_teacher(self, teacher_id: int) -> list[Student]:
        result = await self.session.scalars(
            select(Student)
            .options(selectinload(Student.user), selectinload(Student.group))
            .join(Group, Student.group_id == Group.id)
            .where(Group.teacher_id == teacher_id)
            .order_by(Student.id)
        )
        return list(result.all())

    async def get_students_by_group(self, group_id: int) -> list[Student]:
        result = await self.session.scalars(
            select(Student)
            .options(selectinload(Student.user), selectinload(Student.group))
            .where(Student.group_id == group_id)
            .order_by(Student.id)
        )
        return list(result.all())

    async def my_stats(self, student_id: int) -> dict:
        total_att = await self.session.scalar(
            select(func.count(Attendance.id)).where(Student.id == student_id)
        ) or 0
        present_att = await self.session.scalar(
            select(func.count(Attendance.id)).where(Attendance.student_id == student_id, Attendance.present == True)
        ) or 0
        coins = await self.session.scalar(
            select(func.coalesce(func.sum(CoinTransaction.amount), 0)).where(CoinTransaction.student_id == student_id)
        ) or 0
        answers = await self.session.scalar(
            select(func.count(HomeworkAnswer.id)).where(HomeworkAnswer.student_id == student_id)
        ) or 0
        return {
            "total_attendance": total_att,
            "present_attendance": present_att,
            "coins": coins,
            "answers_count": answers,
        }


async def add_student(
    session: AsyncSession,
    full_name: str,
    phone: str = "",
    group_id: int | None = None,
    tg_user_id: int | None = None,
) -> Student:
    telegram_id = tg_user_id or (int(datetime.now().timestamp()) * 1000)
    user = User(
        telegram_id=telegram_id,
        full_name=full_name,
        phone=phone,
        role="student"
    )
    session.add(user)
    await session.flush()

    student = Student(user_id=user.id, group_id=group_id)
    session.add(student)
    await session.commit()
    await session.refresh(student)
    return student


async def get_student(session: AsyncSession, student_id: int) -> Student | None:
    stmt = (
        select(Student)
        .options(
            selectinload(Student.user),
            selectinload(Student.group),
            selectinload(Student.payments),
            selectinload(Student.coin_transactions),
        )
        .where(Student.id == student_id)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_students(session: AsyncSession, offset: int = 0, limit: int = 10) -> list[Student]:
    stmt = (
        select(Student)
        .options(selectinload(Student.user), selectinload(Student.group))
        .order_by(Student.id.desc())
        .offset(offset)
        .limit(limit)
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def count_students(session: AsyncSession) -> int:
    result = await session.execute(select(func.count(Student.id)))
    return int(result.scalar_one() or 0)


async def delete_student(session: AsyncSession, student_id: int) -> bool:
    student = await session.get(Student, student_id)
    if not student:
        return False
    await session.delete(student)
    await session.commit()
    return True


async def assign_group(session: AsyncSession, student_id: int, group_id: int | None) -> Student | None:
    student = await session.get(Student, student_id)
    if not student:
        return None
    student.group_id = group_id
    await session.commit()
    await session.refresh(student)
    return student