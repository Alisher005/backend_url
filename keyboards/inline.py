from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_role_keyboard() -> InlineKeyboardMarkup:
    """Generate role selection inline keyboard."""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="👨‍💼 Admin", callback_data="select_role:admin"),
            ],
            [
                InlineKeyboardButton(text="👨‍🏫 O'qituvchi (Teacher)", callback_data="select_role:teacher"),
            ],
            [
                InlineKeyboardButton(text="👨‍🎓 O'quvchi (Student)", callback_data="select_role:student"),
            ],
        ]
    )
    return keyboard


def get_cancel_keyboard() -> InlineKeyboardMarkup:
    """Generate cancellation inline keyboard."""
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_auth")
            ]
        ]
    )
    return keyboard
