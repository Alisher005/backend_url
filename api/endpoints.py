from datetime import date, datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from database import async_session_maker
from models import (
    User, Student, Teacher, Course, Group, Schedule, Lesson,
    Attendance, Homework, HomeworkAnswer, Payment, CoinTransaction, Notification
)

api_v1_router = APIRouter()


async def get_db_session() -> AsyncSession:
    async with async_session_maker() as session:
        yield session


# ---------------------------------------------------------------- SCHEMAS
class LoginSchema(BaseModel):
    role: str
    password_or_id: str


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


class ScheduleCreateSchema(BaseModel):
    group_id: int
    day_of_week: str
    start_time: str
    end_time: str


class LessonCreateSchema(BaseModel):
    group_id: int
    teacher_id: int
    name: Optional[str] = None
    lesson_date: Optional[date] = None


class AttendanceMarkSchema(BaseModel):
    lesson_id: int
    student_id: int
    present: bool


class HomeworkCreateSchema(BaseModel):
    group_id: int
    teacher_id: int
    title: str
    description: Optional[str] = None
    deadline: Optional[date] = None


class HomeworkSubmitSchema(BaseModel):
    homework_id: int
    student_id: int
    text: str


class HomeworkCheckSchema(BaseModel):
    answer_id: int
    is_correct: bool


class PaymentCreateSchema(BaseModel):
    student_id: int
    amount: float
    payment_type: Optional[str] = "cash"


class CoinGiveSchema(BaseModel):
    student_id: int
    teacher_id: int
    amount: int
    reason: Optional[str] = "Rag'batlantirish"


class NotificationCreateSchema(BaseModel):
    user_id: Optional[int] = None
    title: str
    message: str


# ---------------------------------------------------------------- 1. HEALTH & SYSTEM
@api_v1_router.get("/health", summary="API Health Check", tags=["System"])
async def health_check():
    return {"status": "ok", "message": "Education CRM Backend API is active"}


# ---------------------------------------------------------------- 2. AUTHENTICATION & USERS
@api_v1_router.post("/auth/login", summary="User Login / Verification", tags=["Auth"])
async def login_user(data: LoginSchema, db: AsyncSession = Depends(get_db_session)):
    from config import settings
    role = data.role.lower()
    val = data.password_or_id.strip()

    if role == "admin":
        if val == settings.ADMIN_PASSWORD:
            return {"status": "success", "role": "admin", "message": "Admin login successful"}
        raise HTTPException(status_code=401, detail="Invalid Admin Password")

    if role == "teacher":
        if val == settings.TEACHER_PASSWORD or val.isdigit():
            return {"status": "success", "role": "teacher", "message": "Teacher authentication successful"}
        raise HTTPException(status_code=401, detail="Invalid Teacher Password or ID")

    if role == "student":
        if val == settings.STUDENT_PASSWORD or val.isdigit():
            return {"status": "success", "role": "student", "message": "Student authentication successful"}
        raise HTTPException(status_code=401, detail="Invalid Student Password or ID")

    raise HTTPException(status_code=400, detail="Invalid role specified")


@api_v1_router.get("/users", summary="List All Users", tags=["Users"])
async def list_users(db: AsyncSession = Depends(get_db_session)):
    stmt = select(User).order_by(User.id)
    users = (await db.execute(stmt)).scalars().all()
    return [
        {
            "id": u.id,
            "telegram_id": u.telegram_id,
            "full_name": u.full_name,
            "username": u.username,
            "role": u.role,
        }
        for u in users
    ]


# ---------------------------------------------------------------- 3. TEACHERS
@api_v1_router.get("/teachers", summary="List Teachers", tags=["Teachers"])
async def list_teachers(db: AsyncSession = Depends(get_db_session)):
    stmt = select(Teacher).options(selectinload(Teacher.user), selectinload(Teacher.groups))
    teachers = (await db.execute(stmt)).scalars().all()
    return [
        {
            "id": t.id,
            "user_id": t.user_id,
            "full_name": t.user.full_name if t.user else "Noma'lum",
            "phone": t.phone,
            "subject": t.subject,
            "groups_count": len(t.groups),
        }
        for t in teachers
    ]


@api_v1_router.post("/teachers", summary="Create Teacher", tags=["Teachers"])
async def create_teacher(data: TeacherCreateSchema, db: AsyncSession = Depends(get_db_session)):
    from services import teacher_service
    teacher = await teacher_service.add_teacher(
        db, full_name=data.full_name, phone=data.phone or "", subject=data.subject or ""
    )
    return {
        "id": teacher.id,
        "full_name": teacher.user.full_name if teacher.user else data.full_name,
        "phone": teacher.phone,
        "subject": teacher.subject,
    }


@api_v1_router.delete("/teachers/{teacher_id}", summary="Delete Teacher", tags=["Teachers"])
async def delete_teacher(teacher_id: int, db: AsyncSession = Depends(get_db_session)):
    from services import teacher_service
    ok = await teacher_service.delete_teacher(db, teacher_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Teacher not found")
    return {"status": "success", "message": f"Teacher {teacher_id} deleted"}


# ---------------------------------------------------------------- 4. STUDENTS
@api_v1_router.get("/students", summary="List Students", tags=["Students"])
async def list_students(db: AsyncSession = Depends(get_db_session)):
    stmt = select(Student).options(selectinload(Student.user), selectinload(Student.group))
    students = (await db.execute(stmt)).scalars().all()
    return [
        {
            "id": s.id,
            "user_id": s.user_id,
            "full_name": s.user.full_name if s.user else "Noma'lum",
            "phone": s.phone,
            "group_id": s.group_id,
            "group_name": s.group.name if s.group else "Biriktirilmagan",
            "coins": s.coins,
            "payment_status": s.payment_status,
        }
        for s in students
    ]


@api_v1_router.post("/students", summary="Create Student", tags=["Students"])
async def create_student(data: StudentCreateSchema, db: AsyncSession = Depends(get_db_session)):
    from services import student_service
    student = await student_service.add_student(
        db, full_name=data.full_name, phone=data.phone or "", group_id=data.group_id
    )
    return {
        "id": student.id,
        "full_name": student.user.full_name if student.user else data.full_name,
        "phone": student.phone,
        "group_id": student.group_id,
    }


@api_v1_router.put("/students/{student_id}/assign-group", summary="Assign Student to Group", tags=["Students"])
async def assign_group_to_student(student_id: int, group_id: Optional[int] = None, db: AsyncSession = Depends(get_db_session)):
    from services import student_service
    student = await student_service.assign_group(db, student_id, group_id)
    if not student:
        raise HTTPException(status_code=404, detail="Student not found")
    return {"status": "success", "student_id": student.id, "group_id": student.group_id}


@api_v1_router.delete("/students/{student_id}", summary="Delete Student", tags=["Students"])
async def delete_student(student_id: int, db: AsyncSession = Depends(get_db_session)):
    from services import student_service
    ok = await student_service.delete_student(db, student_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Student not found")
    return {"status": "success", "message": f"Student {student_id} deleted"}


# ---------------------------------------------------------------- 5. COURSES
@api_v1_router.get("/courses", summary="List Courses", tags=["Courses"])
async def list_courses(db: AsyncSession = Depends(get_db_session)):
    stmt = select(Course).order_by(Course.id)
    courses = (await db.execute(stmt)).scalars().all()
    return courses


@api_v1_router.post("/courses", summary="Create Course", tags=["Courses"])
async def create_course(data: CourseCreateSchema, db: AsyncSession = Depends(get_db_session)):
    course = Course(name=data.name, description=data.description, price=data.price)
    db.add(course)
    await db.commit()
    await db.refresh(course)
    return course


# ---------------------------------------------------------------- 6. GROUPS
@api_v1_router.get("/groups", summary="List Groups", tags=["Groups"])
async def list_groups(db: AsyncSession = Depends(get_db_session)):
    stmt = select(Group).options(selectinload(Group.course), selectinload(Group.teacher))
    groups = (await db.execute(stmt)).scalars().all()
    return [
        {
            "id": g.id,
            "name": g.name,
            "course_id": g.course_id,
            "course_name": g.course.name if g.course else "Noma'lum",
            "teacher_id": g.teacher_id,
            "teacher_name": g.teacher.user.full_name if (g.teacher and g.teacher.user) else "Biriktirilmagan",
        }
        for g in groups
    ]


@api_v1_router.post("/groups", summary="Create Group", tags=["Groups"])
async def create_group(data: GroupCreateSchema, db: AsyncSession = Depends(get_db_session)):
    group = Group(name=data.name, course_id=data.course_id, teacher_id=data.teacher_id)
    db.add(group)
    await db.commit()
    await db.refresh(group)
    return group


# ---------------------------------------------------------------- 7. SCHEDULES
@api_v1_router.get("/schedules", summary="List Schedules", tags=["Schedules"])
async def list_schedules(db: AsyncSession = Depends(get_db_session)):
    stmt = select(Schedule).options(selectinload(Schedule.group))
    schedules = (await db.execute(stmt)).scalars().all()
    return [
        {
            "id": s.id,
            "group_id": s.group_id,
            "group_name": s.group.name if s.group else "Noma'lum",
            "day_of_week": s.day_of_week,
            "start_time": s.start_time,
            "end_time": s.end_time,
        }
        for s in schedules
    ]


@api_v1_router.post("/schedules", summary="Create Schedule Entry", tags=["Schedules"])
async def create_schedule(data: ScheduleCreateSchema, db: AsyncSession = Depends(get_db_session)):
    sch = Schedule(group_id=data.group_id, day_of_week=data.day_of_week, start_time=data.start_time, end_time=data.end_time)
    db.add(sch)
    await db.commit()
    await db.refresh(sch)
    return sch


# ---------------------------------------------------------------- 8. LESSONS
@api_v1_router.get("/lessons", summary="List Lessons", tags=["Lessons"])
async def list_lessons(db: AsyncSession = Depends(get_db_session)):
    stmt = select(Lesson).options(selectinload(Lesson.group), selectinload(Lesson.teacher)).order_by(Lesson.date.desc())
    lessons = (await db.execute(stmt)).scalars().all()
    return [
        {
            "id": l.id,
            "name": l.name or "Dars",
            "group_id": l.group_id,
            "group_name": l.group.name if l.group else "Noma'lum",
            "teacher_id": l.teacher_id,
            "date": l.date.strftime("%Y-%m-%d") if l.date else None,
        }
        for l in lessons
    ]


@api_v1_router.post("/lessons", summary="Create Today/New Lesson", tags=["Lessons"])
async def create_lesson(data: LessonCreateSchema, db: AsyncSession = Depends(get_db_session)):
    d = data.lesson_date or date.today()
    lesson = Lesson(group_id=data.group_id, teacher_id=data.teacher_id, name=data.name, date=d)
    db.add(lesson)
    await db.commit()
    await db.refresh(lesson)
    return lesson


# ---------------------------------------------------------------- 9. ATTENDANCE
@api_v1_router.get("/attendance/lesson/{lesson_id}", summary="Get Lesson Attendance Status", tags=["Attendance"])
async def get_lesson_attendance(lesson_id: int, db: AsyncSession = Depends(get_db_session)):
    from services.attendance_service import AttendanceService
    service = AttendanceService(db)
    lesson = await service.get_lesson(lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found")
    status_map = await service.status_map(lesson)
    present_cnt, total_cnt = await service.lesson_counts(lesson_id)
    return {
        "lesson_id": lesson_id,
        "present_count": present_cnt,
        "total_count": total_cnt,
        "attendance_details": status_map,
    }


@api_v1_router.post("/attendance/mark", summary="Mark Student Attendance", tags=["Attendance"])
async def mark_attendance(data: AttendanceMarkSchema, db: AsyncSession = Depends(get_db_session)):
    from services.attendance_service import AttendanceService
    service = AttendanceService(db)
    await service.set_attendance(data.lesson_id, data.student_id, data.present)
    await db.commit()
    return {"status": "success", "lesson_id": data.lesson_id, "student_id": data.student_id, "present": data.present}


# ---------------------------------------------------------------- 10. HOMEWORK & ANSWERS
@api_v1_router.get("/homework", summary="List Homeworks", tags=["Homework"])
async def list_homeworks(db: AsyncSession = Depends(get_db_session)):
    stmt = select(Homework).options(selectinload(Homework.group)).order_by(Homework.id.desc())
    homeworks = (await db.execute(stmt)).scalars().all()
    return [
        {
            "id": hw.id,
            "title": hw.title,
            "description": hw.description,
            "group_id": hw.group_id,
            "group_name": hw.group.name if hw.group else "Noma'lum",
            "deadline": hw.deadline.strftime("%Y-%m-%d") if hw.deadline else None,
        }
        for hw in homeworks
    ]


@api_v1_router.post("/homework", summary="Create Homework", tags=["Homework"])
async def create_homework(data: HomeworkCreateSchema, db: AsyncSession = Depends(get_db_session)):
    from services.homework_service import HomeworkService
    service = HomeworkService(db)
    hw = await service.create(
        group_id=data.group_id,
        teacher_id=data.teacher_id,
        title=data.title,
        description=data.description,
        deadline=data.deadline,
    )
    await db.commit()
    return hw


@api_v1_router.get("/homework/{homework_id}/answers", summary="Get Homework Answers", tags=["Homework"])
async def get_homework_answers(homework_id: int, db: AsyncSession = Depends(get_db_session)):
    from services.homework_service import HomeworkService
    service = HomeworkService(db)
    answers = await service.answers(homework_id)
    return [
        {
            "id": a.id,
            "homework_id": a.homework_id,
            "student_id": a.student_id,
            "text": a.text,
            "is_correct": a.is_correct,
            "created_at": a.created_at.strftime("%Y-%m-%d %H:%M:%S") if a.created_at else None,
        }
        for a in answers
    ]


@api_v1_router.post("/homework/submit", summary="Submit Homework Answer", tags=["Homework"])
async def submit_homework(data: HomeworkSubmitSchema, db: AsyncSession = Depends(get_db_session)):
    from services.homework_service import HomeworkService
    service = HomeworkService(db)
    ans = await service.submit(data.homework_id, data.student_id, data.text)
    await db.commit()
    return {"status": "success", "answer_id": ans.id}


@api_v1_router.post("/homework/check", summary="Check Homework Answer", tags=["Homework"])
async def check_homework(data: HomeworkCheckSchema, db: AsyncSession = Depends(get_db_session)):
    from services.homework_service import HomeworkService
    service = HomeworkService(db)
    ans = await service.get_answer(data.answer_id)
    if not ans:
        raise HTTPException(status_code=404, detail="Answer not found")
    await service.check(ans, data.is_correct)
    await db.commit()
    return {"status": "success", "answer_id": data.answer_id, "is_correct": data.is_correct}


# ---------------------------------------------------------------- 11. PAYMENTS
@api_v1_router.get("/payments", summary="List Payments History", tags=["Payments"])
async def list_payments(db: AsyncSession = Depends(get_db_session)):
    stmt = select(Payment).options(selectinload(Payment.student)).order_by(Payment.id.desc()).limit(50)
    payments = (await db.execute(stmt)).scalars().all()
    return [
        {
            "id": p.id,
            "student_id": p.student_id,
            "student_name": p.student.user.full_name if (p.student and p.student.user) else f"ID: {p.student_id}",
            "amount": p.amount,
            "payment_type": p.payment_type,
            "status": p.status,
            "created_at": p.created_at.strftime("%Y-%m-%d %H:%M:%S") if p.created_at else None,
        }
        for p in payments
    ]


@api_v1_router.post("/payments", summary="Add Payment", tags=["Payments"])
async def create_payment(data: PaymentCreateSchema, db: AsyncSession = Depends(get_db_session)):
    payment = Payment(student_id=data.student_id, amount=data.amount, payment_type=data.payment_type or "cash", status="paid")
    db.add(payment)
    # update student payment_status
    student = await db.get(Student, data.student_id)
    if student:
        student.payment_status = "paid"
    await db.commit()
    await db.refresh(payment)
    return payment


# ---------------------------------------------------------------- 12. COINS
@api_v1_router.get("/coins/student/{student_id}", summary="Get Student Coins Balance & History", tags=["Coins"])
async def get_student_coins(student_id: int, db: AsyncSession = Depends(get_db_session)):
    from services.coin_service import CoinService
    service = CoinService(db)
    bal = await service.get_balance(student_id)
    txs = await service.get_history(student_id)
    return {
        "student_id": student_id,
        "coin_balance": bal,
        "history": [
            {
                "id": t.id,
                "amount": t.amount,
                "reason": t.reason,
                "created_at": t.created_at.strftime("%Y-%m-%d %H:%M:%S") if t.created_at else None,
            }
            for t in txs
        ],
    }


@api_v1_router.post("/coins/give", summary="Give Coins to Student", tags=["Coins"])
async def give_coins(data: CoinGiveSchema, db: AsyncSession = Depends(get_db_session)):
    from services.coin_service import CoinService
    service = CoinService(db)
    tx = await service.add_coins(data.student_id, data.teacher_id, data.amount, data.reason or "Rag'batlantirish")
    await db.commit()
    return {"status": "success", "transaction_id": tx.id, "amount": data.amount}


# ---------------------------------------------------------------- 13. NOTIFICATIONS
@api_v1_router.get("/notifications", summary="List Notifications", tags=["Notifications"])
async def list_notifications(db: AsyncSession = Depends(get_db_session)):
    stmt = select(Notification).order_by(Notification.id.desc()).limit(50)
    notifs = (await db.execute(stmt)).scalars().all()
    return notifs


@api_v1_router.post("/notifications", summary="Create Notification", tags=["Notifications"])
async def create_notification(data: NotificationCreateSchema, db: AsyncSession = Depends(get_db_session)):
    notif = Notification(user_id=data.user_id, title=data.title, message=data.message)
    db.add(notif)
    await db.commit()
    await db.refresh(notif)
    return notif


# ---------------------------------------------------------------- 14. STATISTICAL SUMMARY
@api_v1_router.get("/stats/summary", summary="Overall CRM Stats Summary", tags=["Statistics"])
async def get_summary_stats(db: AsyncSession = Depends(get_db_session)):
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
