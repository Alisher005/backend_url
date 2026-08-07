from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Group
from repositories.base import BaseRepository


class GroupRepository(BaseRepository[Group]):
    def __init__(self, session: AsyncSession):
        super().__init__(Group, session)

    async def create_group(self, name: str, teacher_id: Optional[int] = None) -> Group:
        """Create new study group."""
        group = Group(name=name, teacher_id=teacher_id)
        return await self.add(group)
