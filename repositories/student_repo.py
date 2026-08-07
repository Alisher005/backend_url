from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Student
from repositories.base import BaseRepository


class StudentRepository(BaseRepository[Student]):
    def __init__(self, session: AsyncSession):
        super().__init__(Student, session)

    async def get_by_user_id(self, user_id: int) -> Optional[Student]:
        """Get student profile by user_id."""
        stmt = select(Student).where(Student.user_id == user_id)
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_student(
        self,
        user_id: int,
        group_id: Optional[int] = None,
        coins: int = 0,
        payment_status: str = "unpaid"
    ) -> Student:
        """Create student profile."""
        existing = await self.get_by_user_id(user_id)
        if existing:
            return existing

        student = Student(
            user_id=user_id,
            group_id=group_id,
            coins=coins,
            payment_status=payment_status
        )
        return await self.add(student)
