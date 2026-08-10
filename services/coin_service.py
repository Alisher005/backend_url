from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from models import CoinTransaction, Student


class CoinService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add(self, student_id: int, teacher_id: int, amount: int, reason: str | None = None) -> CoinTransaction:
        tx = CoinTransaction(student_id=student_id, teacher_id=teacher_id, amount=amount, reason=reason or "")
        student = await self.session.get(Student, student_id)
        if student:
            student.coins += amount
        self.session.add(tx)
        await self.session.commit()
        return tx

    async def balance(self, student_id: int) -> int:
        student = await self.session.get(Student, student_id)
        if student:
            return student.coins
        value = await self.session.scalar(
            select(func.coalesce(func.sum(CoinTransaction.amount), 0)).where(
                CoinTransaction.student_id == student_id
            )
        )
        return int(value or 0)

    async def history(self, student_id: int, limit: int = 10) -> list[CoinTransaction]:
        result = await self.session.scalars(
            select(CoinTransaction)
            .where(CoinTransaction.student_id == student_id)
            .order_by(CoinTransaction.created_at.desc())
            .limit(limit)
        )
        return list(result.all())


async def change_balance(
    session: AsyncSession,
    student_id: int,
    amount: int,
    reason: str = "",
) -> Student | None:
    """amount musbat -> balansga qo'shish, manfiy -> ayirish."""
    student = await session.get(Student, student_id)
    if not student:
        return None
    student.coins += amount
    session.add(
        CoinTransaction(
            student_id=student_id,
            amount=amount,
            reason=reason,
        )
    )
    await session.commit()
    await session.refresh(student)
    return student


async def list_transactions(session: AsyncSession, student_id: int) -> list[CoinTransaction]:
    stmt = (
        select(CoinTransaction)
        .where(CoinTransaction.student_id == student_id)
        .order_by(CoinTransaction.id.desc())
    )
    result = await session.execute(stmt)
    return list(result.scalars().all())


async def delete_transaction(session: AsyncSession, transaction_id: int) -> bool:
    """Tranzaksiyani o'chiradi va balansni teskari qaytaradi."""
    tx = await session.get(CoinTransaction, transaction_id)
    if not tx:
        return False
    student = await session.get(Student, tx.student_id)
    if student:
        student.coins -= tx.amount
    await session.delete(tx)
    await session.commit()
    return True


async def total_coins_given(session: AsyncSession) -> int:
    result = await session.execute(
        select(func.coalesce(func.sum(CoinTransaction.amount), 0))
    )
    return int(result.scalar_one())