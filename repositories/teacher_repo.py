from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Teacher
from repositories.base import BaseRepository


class TeacherRepository(BaseRepository[Teacher]):
    def __init__(self, session: AsyncSession):
        super().__init__(Teacher, session)

    async def get_by_user_id(self, user_id: int) -> Optional[Teacher]:
        """Get teacher profile by user_id."""
        stmt = select(Teacher).where(Teacher.user_id == user_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_teacher(self, user_id: int) -> Teacher:
        """Create teacher profile."""
        existing = await self.get_by_user_id(user_id)
        if existing:
            return existing

        teacher = Teacher(user_id=user_id)
        return await self.add(teacher)
