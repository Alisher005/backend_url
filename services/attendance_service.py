from __future__ import annotations

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Attendance, Group, Lesson, Teacher


class AttendanceService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_or_create_today_lesson(self, group: Group, teacher: Teacher, name: str | None = None) -> Lesson:
        d = date.today()
        lesson = await self.session.scalar(
            select(Lesson).where(Lesson.group_id == group.id, Lesson.date == d)
        )
        if lesson is None:
            lesson = Lesson(group_id=group.id, teacher_id=teacher.id, date=d, name=name)
            self.session.add(lesson)
            await self.session.flush()
        return lesson

    async def get_lesson(self, lesson_id: int) -> Lesson | None:
        return await self.session.get(Lesson, lesson_id)

    async def status_map(self, lesson: Lesson) -> dict[int, bool]:
        rows = await self.session.execute(
            select(Attendance.student_id, Attendance.present).where(Attendance.lesson_id == lesson.id)
        )
        return {student_id: present for student_id, present in rows.all()}

    async def set_attendance(self, lesson_id: int, student_id: int, present: bool) -> None:
        row = await self.session.scalar(
            select(Attendance).where(
                Attendance.lesson_id == lesson_id,
                Attendance.student_id == student_id,
            )
        )
        if row is None:
            row = Attendance(lesson_id=lesson_id, student_id=student_id, present=present)
            self.session.add(row)
        else:
            row.present = present
        await self.session.flush()

    async def lesson_counts(self, lesson_id: int) -> tuple[int, int]:
        on_time = await self.session.scalar(
            select(func.count(Attendance.id)).where(
                Attendance.lesson_id == lesson_id,
                Attendance.present.is_(True),
            )
        )
        total = await self.session.scalar(
            select(func.count(Attendance.id)).where(Attendance.lesson_id == lesson_id)
        )
        return int(on_time or 0), int(total or 0)

    async def group_overall_stats(self, group_id: int) -> dict:
        lesson_ids = select(Lesson.id).where(Lesson.group_id == group_id)
        total = await self.session.scalar(
            select(func.count(Attendance.id)).where(Attendance.lesson_id.in_(lesson_ids))
        )
        present = await self.session.scalar(
            select(func.count(Attendance.id)).where(
                Attendance.lesson_id.in_(lesson_ids),
                Attendance.present.is_(True),
            )
        )
        total = int(total or 0)
        present = int(present or 0)
        percent = round(present * 100 / total, 1) if total else 0.0
        return {"total": total, "present": present, "percent": percent}