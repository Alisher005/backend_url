from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Attendance, CoinTransaction, Group, Homework, HomeworkAnswer, Lesson, Student, Teacher


class StatisticsService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def group_stats(self, teacher: Teacher, group: Group) -> dict:
        students = await self.session.scalars(
            select(Student).where(Student.group_id == group.id)
        )
        students = list(students.all())

        lessons_count = await self.session.scalar(
            select(func.count(Lesson.id)).where(Lesson.group_id == group.id)
        )
        homeworks_count = await self.session.scalar(
            select(func.count(Homework.id)).where(Homework.group_id == group.id)
        )
        answers_count = await self.session.scalar(
            select(func.count(HomeworkAnswer.id))
            .where(HomeworkAnswer.homework_id.in_(select(Homework.id).where(Homework.group_id == group.id)))
        )
        coins_issued = await self.session.scalar(
            select(func.coalesce(func.sum(CoinTransaction.amount), 0)).where(
                CoinTransaction.student_id.in_(select(Student.id).where(Student.group_id == group.id))
            )
        )

        leaderboard = []
        for student in students:
            balance = await self.session.scalar(
                select(func.coalesce(func.sum(CoinTransaction.amount), 0)).where(
                    CoinTransaction.student_id == student.id
                )
            )
            leaderboard.append((student, int(balance or 0)))
        leaderboard.sort(key=lambda item: item[1], reverse=True)

        lesson_ids = select(Lesson.id).where(Lesson.group_id == group.id)
        att_total = await self.session.scalar(
            select(func.count(Attendance.id)).where(Attendance.lesson_id.in_(lesson_ids))
        )
        att_present = await self.session.scalar(
            select(func.count(Attendance.id)).where(
                Attendance.lesson_id.in_(lesson_ids),
                Attendance.present.is_(True),
            )
        )
        att_total = int(att_total or 0)
        att_present = int(att_present or 0)

        return {
            "group": group,
            "students_count": len(students),
            "lessons_count": int(lessons_count or 0),
            "homeworks_count": int(homeworks_count or 0),
            "answers_count": int(answers_count or 0),
            "coins_issued": int(coins_issued or 0),
            "att_total": att_total,
            "att_present": att_present,
            "att_percent": round(att_present * 100 / att_total, 1) if att_total else 0.0,
            "leaderboard": leaderboard[:5],
        }

    async def student_activity(self, student_id: int) -> dict:
        att_total = await self.session.scalar(
            select(func.count(Attendance.id)).where(Attendance.student_id == student_id)
        )
        att_present = await self.session.scalar(
            select(func.count(Attendance.id)).where(
                Attendance.student_id == student_id,
                Attendance.present.is_(True),
            )
        )
        att_total = int(att_total or 0)
        att_present = int(att_present or 0)

        answered = await self.session.scalar(
            select(func.count(HomeworkAnswer.id)).where(HomeworkAnswer.student_id == student_id)
        )
        correct = await self.session.scalar(
            select(func.count(HomeworkAnswer.id)).where(
                HomeworkAnswer.student_id == student_id,
                HomeworkAnswer.is_correct.is_(True),
            )
        )
        balance = await self.session.scalar(
            select(func.coalesce(func.sum(CoinTransaction.amount), 0)).where(
                CoinTransaction.student_id == student_id
            )
        )
        recent_coins = await self.session.scalars(
            select(CoinTransaction)
            .where(CoinTransaction.student_id == student_id)
            .order_by(CoinTransaction.created_at.desc())
            .limit(5)
        )

        return {
            "att_total": att_total,
            "att_present": att_present,
            "att_percent": round(att_present * 100 / att_total, 1) if att_total else 0.0,
            "answered": int(answered or 0),
            "correct": int(correct or 0),
            "balance": int(balance or 0),
            "recent_coins": list(recent_coins.all()),
        }