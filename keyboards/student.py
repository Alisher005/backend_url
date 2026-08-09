from aiogram.types import ReplyKeyboardMarkup, KeyboardButton
from aiogram.utils.keyboard import ReplyKeyboardBuilder

def get_student_main_menu() -> ReplyKeyboardMarkup:
    builder = ReplyKeyboardBuilder()
    
    # 📚 Kursim, 📅 Dars jadvali, 📝 Homework, ⭐️ Coinlarim, 💳 To'lovlar, 👨‍🏫 O'qituvchim
    builder.button(text="📚 Kursim")
    builder.button(text="📅 Dars jadvali")
    builder.button(text="📝 Homework")
    builder.button(text="⭐️ Coinlarim")
    builder.button(text="💳 To'lovlar")
    builder.button(text="👨‍🏫 O'qituvchim")
    
    # Adjust layout
    builder.adjust(2, 2, 2)
    return builder.as_markup(resize_keyboard=True)
