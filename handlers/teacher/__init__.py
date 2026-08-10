from aiogram import Router

from handlers.teacher.main import router as main_router
from handlers.teacher.attendance import router as attendance_router
from handlers.teacher.coin import router as coin_router
from handlers.teacher.homework import router as homework_router
from handlers.teacher.statistics import router as statistics_router
from handlers.teacher.students import router as students_router

teacher_router = Router(name="teacher")
teacher_router.include_routers(
    main_router,
    attendance_router,
    coin_router,
    homework_router,
    statistics_router,
    students_router,
)
