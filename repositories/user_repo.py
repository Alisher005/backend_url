from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import User
from repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, session: AsyncSession):
        super().__init__(User, session)

    async def get_by_telegram_id(self, telegram_id: int) -> Optional[User]:
        """Find user by telegram ID with eager-loaded teacher and student relationships."""
        from sqlalchemy.orm import selectinload
        stmt = (
            select(User)
            .options(selectinload(User.teacher), selectinload(User.student))
            .where(User.telegram_id == telegram_id)
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_user(
        self,
        telegram_id: int,
        full_name: str,
        username: Optional[str] = None,
        role: Optional[str] = None
    ) -> User:
        """Create and persist a new user."""
        user = User(
            telegram_id=telegram_id,
            username=username,
            full_name=full_name,
            role=role
        )
        return await self.add(user)

    async def update_role(self, user_id: int, role: str) -> Optional[User]:
        """Update user role."""
        user = await self.get_by_id(user_id)
        if user:
            user.role = role
            await self.session.commit()
            await self.session.refresh(user)
        return user
