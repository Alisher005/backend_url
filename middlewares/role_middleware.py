from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User as TelegramUser
from sqlalchemy.ext.asyncio import AsyncSession

from repositories.user_repo import UserRepository


class RoleMiddleware(BaseMiddleware):
    """
    RoleMiddleware attaches db_user and user_role to handler data context.
    If user doesn't exist in DB, db_user and user_role will be None.
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        event_user: TelegramUser = data.get("event_from_user") or getattr(event, "from_user", None)
        session: AsyncSession = data.get("session")

        if event_user and session:
            user_repo = UserRepository(session)
            db_user = await user_repo.get_by_telegram_id(event_user.id)
            data["db_user"] = db_user
            data["user_role"] = db_user.role if db_user else None
        else:
            data["db_user"] = None
            data["user_role"] = None

        return await handler(event, data)
