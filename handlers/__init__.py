from handlers.start import router as start_router
from handlers.auth import router as auth_router
from handlers.student import student_router

__all__ = ["start_router", "auth_router", "student_router"]
