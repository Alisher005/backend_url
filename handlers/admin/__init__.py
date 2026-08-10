from aiogram import Router
from aiogram.filters import BaseFilter
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from config import settings
from models import User


class IsAdmin(BaseFilter):
    async def __call__(
        self,
        event: Message | CallbackQuery,
        session: AsyncSession | None = None,
        db_user: User | None = None,
    ) -> bool:
        user = getattr(event, "from_user", None)
        if user is None:
            return False
        if user.id in settings.admin_ids:
            return True
        if db_user and db_user.role == "admin":
            return True
        if session:
            db_u = await session.scalar(select(User).where(User.telegram_id == user.id))
            if db_u and db_u.role == "admin":
                return True
        return False


from .menu import router as menu_router  # noqa: E402
from .teachers import router as teachers_router  # noqa: E402
from .students import router as students_router  # noqa: E402
from .groups import router as groups_router  # noqa: E402
from .payments import router as payments_router  # noqa: E402
from .coins import router as coins_router  # noqa: E402
from .stats import router as stats_router  # noqa: E402


admin_router = Router(name="admin")
admin_router.include_routers(
    menu_router,
    teachers_router,
    students_router,
    groups_router,
    payments_router,
    coins_router,
    stats_router,
)