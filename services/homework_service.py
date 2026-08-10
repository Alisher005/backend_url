from __future__ import annotations

from datetime import date, datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from models import Homework, HomeworkAnswer, Student


class HomeworkService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def list_for_group(self, group_id: int) -> list[Homework]:
        result = await self.session.scalars(
            select(Homework)
            .where(Homework.group_id == group_id)
            .order_by(Homework.created_at.desc())
        )
        return list(result.all())

    async def get(self, homework_id: int) -> Homework | None:
        return await self.session.get(Homework, homework_id)

    async def create(
        self,
        group_id: int,
        teacher_id: int,
        title: str,
        description: str | None,
        deadline: date | None,
    ) -> Homework:
        homework = Homework(
            group_id=group_id,
            teacher_id=teacher_id,
            title=title.strip(),
            description=description.strip() if description else None,
            deadline=deadline,
        )
        self.session.add(homework)
        await self.session.flush()
        return homework

    async def submit(self, homework_id: int, student_id: int, text: str) -> HomeworkAnswer:
        answer = await self.session.scalar(
            select(HomeworkAnswer).where(
                HomeworkAnswer.homework_id == homework_id,
                HomeworkAnswer.student_id == student_id,
            )
        )
        if answer is None:
            answer = HomeworkAnswer(homework_id=homework_id, student_id=student_id, text=text.strip())
            self.session.add(answer)
        else:
            answer.text = text.strip()
            answer.is_correct = None
        await self.session.flush()
        return answer

    async def answers(self, homework_id: int) -> list[HomeworkAnswer]:
        result = await self.session.scalars(
            select(HomeworkAnswer)
            .where(HomeworkAnswer.homework_id == homework_id)
            .order_by(HomeworkAnswer.created_at.asc())
        )
        return list(result.all())

    async def submitted_count(self, homework_id: int) -> int:
        count = await self.session.scalar(
            select(func.count(HomeworkAnswer.id)).where(HomeworkAnswer.homework_id == homework_id)
        )
        return int(count or 0)

    async def get_answer(self, answer_id: int) -> HomeworkAnswer | None:
        return await self.session.get(HomeworkAnswer, answer_id)

    async def check(self, answer: HomeworkAnswer, is_correct: bool) -> None:
        answer.is_correct = is_correct
        await self.session.flush()