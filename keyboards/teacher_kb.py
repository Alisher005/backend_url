from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from models import Homework, Lesson, Student

MENU = "t:menu"


def teacher_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="👨‍🎓 Studentlarim", callback_data="t:students")],
            [InlineKeyboardButton(text="📅 Dars jadvali", callback_data="t:schedule")],
            [InlineKeyboardButton(text="📝 Homework", callback_data="t:homework")],
            [InlineKeyboardButton(text="⭐️ Coin", callback_data="t:coin")],
            [InlineKeyboardButton(text="📊 Statistika", callback_data="t:stats")],
        ]
    )


def back_kb(data: str = MENU, text: str = "⬅️ Orqaga") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=text, callback_data=data)]]
    )


def students_kb(students: list[Student]) -> InlineKeyboardMarkup:
    buttons = [
        [InlineKeyboardButton(text=f"👤 {s.user.full_name if s.user else s.id}", callback_data=f"t:student:{s.id}")]
        for s in students
    ]
    buttons.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data=MENU)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def schedule_kb(has_today: bool = False) -> InlineKeyboardMarkup:
    buttons = []
    if has_today:
        buttons.append([InlineKeyboardButton(text="📍 Bugungi dars", callback_data="t:today")])
    buttons.append([InlineKeyboardButton(text="📆 Jadval", callback_data="t:week")])
    buttons.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data=MENU)])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def attendance_kb(lesson: Lesson, status_map: dict[int, bool], students: list[Student]) -> InlineKeyboardMarkup:
    rows = []
    for s in students:
        status = status_map.get(s.id, False)
        mark = "✅" if status else "❌"
        val = 0 if status else 1
        name = s.user.full_name if s.user else f"Student {s.id}"
        rows.append(
            [
                InlineKeyboardButton(
                    text=f"{mark} {name}",
                    callback_data=f"t:att:{lesson.id}:{s.id}:{val}",
                )
            ]
        )
    rows.append([InlineKeyboardButton(text="✅ Yakunlash", callback_data=f"t:att:done:{lesson.id}")])
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="t:schedule")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def week_kb() -> InlineKeyboardMarkup:
    return back_kb("t:schedule")


def homework_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="➕ Vazifa berish", callback_data="t:hw:new")],
            [InlineKeyboardButton(text="📄 Vazifalar ro'yxati", callback_data="t:hw:list")],
            [InlineKeyboardButton(text="✅ Tekshirish", callback_data="t:hw:review")],
            [InlineKeyboardButton(text="⬅️ Orqaga", callback_data=MENU)],
        ]
    )


def homeworks_kb(homeworks: list[Homework]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"📄 {h.title} | ⏰ {h.deadline or '—'}", callback_data=f"t:hw:view:{h.id}")]
        for h in homeworks
    ]
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="t:homework")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def homework_view_kb(homework: Homework, answers: list) -> InlineKeyboardMarkup:
    rows = []
    for a in answers:
        state = "✅" if a.is_correct is True else "❌" if a.is_correct is False else "🟡"
        name = a.student.user.full_name if (a.student and a.student.user) else f"Student {a.student_id}"
        rows.append(
            [InlineKeyboardButton(text=f"{state} {name}", callback_data=f"t:hw:ans:{homework.id}:{a.student_id}")]
        )
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="t:hw:list")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def answer_actions_kb(homework_id: int, student_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ To'g'ri", callback_data=f"t:hw:mark:{homework_id}:{student_id}:1"),
                InlineKeyboardButton(text="❌ Noto'g'ri", callback_data=f"t:hw:mark:{homework_id}:{student_id}:0"),
            ],
            [InlineKeyboardButton(text="⬅️ Orqaga", callback_data=f"t:hw:view:{homework_id}")],
        ]
    )


def coin_students_kb(students: list[Student]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"⭐️ {s.user.full_name if s.user else s.id}", callback_data=f"t:coin:pick:{s.id}")]
        for s in students
    ]
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data=MENU)])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def coin_student_kb(student_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="+5", callback_data=f"t:coin:val:{student_id}:5"),
                InlineKeyboardButton(text="+10", callback_data=f"t:coin:val:{student_id}:10"),
                InlineKeyboardButton(text="-5", callback_data=f"t:coin:val:{student_id}:-5"),
                InlineKeyboardButton(text="-10", callback_data=f"t:coin:val:{student_id}:-10"),
            ]
        ]
    )


def stats_students_kb(students: list[Student]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=f"📈 {s.user.full_name if s.user else s.id}", callback_data=f"t:stats:student:{s.id}")]
        for s in students
    ]
    rows.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data=MENU)])
    return InlineKeyboardMarkup(inline_keyboard=rows)
