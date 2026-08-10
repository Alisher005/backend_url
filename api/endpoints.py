from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from database import async_session_maker
from models import User, Student, Teacher, Course, Group, Payment, Homework, Attendance

api_v1_router = APIRouter()


async def get_db_session() -> AsyncSession:
    async with async_session_maker() as session:
        yield session


# ---------------------------------------------------------------- Schemas
class TeacherCreateSchema(BaseModel):
    full_name: str
    phone: Optional[str] = ""
    subject: Optional[str] = ""


class StudentCreateSchema(BaseModel):
    full_name: str
    phone: Optional[str] = ""
    group_id: Optional[int] = None


class CourseCreateSchema(BaseModel):
    name: str
    description: Optional[str] = ""
    price: float = 0.0


class GroupCreateSchema(BaseModel):
    name: str
    course_id: int
    teacher_id: Optional[int] = None


# ---------------------------------------------------------------- Endpoints
@api_v1_router.get("/health", summary="API Health Check")
async def health_check():
    return {"status": "ok", "message": "Education CRM Backend API is active"}


@api_v1_router.get("/stats", summary="CRM Overall Statistics")
async def get_stats(db: AsyncSession = Depends(get_db_session)):
    students_count = await db.scalar(select(func.count(Student.id))) or 0
    teachers_count = await db.scalar(select(func.count(Teacher.id))) or 0
    courses_count = await db.scalar(select(func.count(Course.id))) or 0
    groups_count = await db.scalar(select(func.count(Group.id))) or 0
    payments_sum = await db.scalar(select(func.coalesce(func.sum(Payment.amount), 0))) or 0.0

    return {
        "students": int(students_count),
        "teachers": int(teachers_count),
        "courses": int(courses_count),
        "groups": int(groups_count),
        "total_payments_sum": float(payments_sum),
    }


@api_v1_router.get("/teachers", summary="Get Teachers List")
async def list_teachers(db: AsyncSession = Depends(get_db_session)):
    stmt = select(Teacher).options(selectinload(Teacher.user), selectinload(Teacher.groups))
    teachers = (await db.execute(stmt)).scalars().all()
    res = []
    for t in teachers:
        res.append({
            "id": t.id,
            "full_name": t.user.full_name if t.user else "Noma'lum",
            "phone": t.phone,
            "subject": t.subject,
            "groups_count": len(t.groups),
        })
    return res


@api_v1_router.post("/teachers", summary="Create Teacher")
async def create_teacher(data: TeacherCreateSchema, db: AsyncSession = Depends(get_db_session)):
    from services import teacher_service
    teacher = await teacher_service.add_teacher(
        db,
        full_name=data.full_name,
        phone=data.phone or "",
        subject=data.subject or "",
    )
    return {
        "id": teacher.id,
        "full_name": teacher.user.full_name if teacher.user else data.full_name,
        "phone": teacher.phone,
        "subject": teacher.subject,
    }


@api_v1_router.get("/students", summary="Get Students List")
async def list_students(db: AsyncSession = Depends(get_db_session)):
    stmt = select(Student).options(selectinload(Student.user), selectinload(Student.group))
    students = (await db.execute(stmt)).scalars().all()
    res = []
    for s in students:
        res.append({
            "id": s.id,
            "full_name": s.user.full_name if s.user else "Noma'lum",
            "phone": s.phone,
            "group": s.group.name if s.group else "Biriktirilmagan",
            "coins": s.coins,
            "payment_status": s.payment_status,
        })
    return res


@api_v1_router.post("/students", summary="Create Student")
async def create_student(data: StudentCreateSchema, db: AsyncSession = Depends(get_db_session)):
    from services import student_service
    student = await student_service.add_student(
        db,
        full_name=data.full_name,
        phone=data.phone or "",
        group_id=data.group_id,
    )
    return {
        "id": student.id,
        "full_name": student.user.full_name if student.user else data.full_name,
        "phone": student.phone,
        "group_id": student.group_id,
    }


@api_v1_router.get("/courses", summary="Get Courses List")
async def list_courses(db: AsyncSession = Depends(get_db_session)):
    stmt = select(Course).order_by(Course.id)
    courses = (await db.execute(stmt)).scalars().all()
    return courses


@api_v1_router.post("/courses", summary="Create Course")
async def create_course(data: CourseCreateSchema, db: AsyncSession = Depends(get_db_session)):
    course = Course(name=data.name, description=data.description, price=data.price)
    db.add(course)
    await db.commit()
    await db.refresh(course)
    return course


@api_v1_router.get("/groups", summary="Get Groups List")
async def list_groups(db: AsyncSession = Depends(get_db_session)):
    stmt = select(Group).options(selectinload(Group.course), selectinload(Group.teacher))
    groups = (await db.execute(stmt)).scalars().all()
    res = []
    for g in groups:
        res.append({
            "id": g.id,
            "name": g.name,
            "course": g.course.name if g.course else "Noma'lum",
            "teacher": g.teacher.user.full_name if (g.teacher and g.teacher.user) else "Biriktirilmagan",
        })
    return res


@api_v1_router.get("/payments", summary="Get Payments History")
async def list_payments(db: AsyncSession = Depends(get_db_session)):
    stmt = select(Payment).options(selectinload(Payment.student)).order_by(Payment.id.desc()).limit(50)
    payments = (await db.execute(stmt)).scalars().all()
    res = []
    for p in payments:
        res.append({
            "id": p.id,
            "student_id": p.student_id,
            "student_name": p.student.user.full_name if (p.student and p.student.user) else f"ID: {p.student_id}",
            "amount": p.amount,
            "payment_type": p.payment_type,
            "status": p.status,
            "created_at": p.created_at.strftime("%Y-%m-%d %H:%M:%S") if p.created_at else None,
        })
    return res
