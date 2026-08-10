from __future__ import annotations

from datetime import datetime
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models import Group, Lesson, Teacher, User


class TeacherService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def ensure_teacher(self, telegram_id: int) -> Teacher | None:
        user = await self.session.scalar(select(User).where(User.telegram_id == telegram_id))
        if user is None:
            return None
        teacher = await self.session.scalar(
            select(Teacher).options(selectinload(Teacher.user)).where(Teacher.user_id == user.id)
        )
        if teacher is None:
            teacher = Teacher(user_id=user.id)
            self.session.add(teacher)
            await self.session.commit()
            await self.session.refresh(teacher)
        return teacher

    async def get_groups(self, teacher: Teacher) -> list[Group]:
        result = await self.session.scalars(
            select(Group).where(Group.teacher_id == teacher.id).order_by(Group.name)
        )
        return list(result.all())

    async def get_group(self, teacher: Teacher) -> Group | None:
        groups = await self.get_groups(teacher)
        return groups[0] if groups else None

    async def list_groups(self, teacher_id: int) -> list[Group]:
        result = await self.session.scalars(
            select(Group).where(Group.teacher_id == teacher_id).order_by(Group.name)
        )
        return list(result.all())

    async def lessons(self, teacher: Teacher, limit: int = 10) -> list[Lesson]:
        result = await self.session.scalars(
            select(Lesson)
            .options(selectinload(Lesson.group))
            .where(Lesson.teacher_id == teacher.id)
            .order_by(Lesson.date.desc())
            .limit(limit)
        )
        return list(result.all())

    async def active_lessons(self, teacher_id: int, limit: int = 5) -> list[Lesson]:
        result = await self.session.scalars(
            select(Lesson)
            .where(Lesson.teacher_id == teacher_id)
            .order_by(Lesson.date.desc())
            .limit(limit)
        )
        return list(result.all())


async def add_teacher(
    session: AsyncSession,
    full_name: str,
    phone: str = "",
    subject: str = "",
    tg_user_id: int | None = None,
) -> Teacher:
    telegram_id = tg_user_id or (int(datetime.now().timestamp()) * 1000)
    user = User(
        telegram_id=telegram_id,
        full_name=full_name,
        phone=phone,
        role="teacher"
    )
    session.add(user)
    await session.flush()

    teacher = Teacher(user_id=user.id, subject=subject, phone=phone)
    session.add(teacher)
    await session.commit()
    await session.refresh(teacher)
    return teacher


async def get_teacher(session: AsyncSession, teacher_id: int) -> Teacher | None:
    stmt = (
        select(Teacher)
        .options(selectinload(Teacher.user), selectinload(Teacher.groups))
        .where(Teacher.id == teacher_id)
    )
    result = await session.execute(stmt)
    return result.scalar_one_or_none()


async def list_teachers(
    session: AsyncSession, offset: int = 0, limit: int | None = None
) -> list[Teacher]:
    stmt = select(Teacher).options(selectinload(Teacher.user)).order_by(Teacher.id.desc()).offset(offset)
    if limit is not None:
        stmt = stmt.limit(limit)
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def count_teachers(session: AsyncSession) -> int:
    result = await session.execute(select(func.count(Teacher.id)))
    return int(result.scalar_one() or 0)


async def delete_teacher(session: AsyncSession, teacher_id: int) -> bool:
    teacher = await session.get(Teacher, teacher_id)
    if not teacher:
        return False
    await session.delete(teacher)
    await session.commit()
    return True