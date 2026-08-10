from handlers.start import router as start_router
from handlers.auth import router as auth_router
from handlers.admin import admin_router
from handlers.teacher import teacher_router
from handlers.student import student_router

__all__ = [
    "start_router",
    "auth_router",
    "admin_router",
    "teacher_router",
    "student_router",
]
