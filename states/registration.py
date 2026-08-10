from aiogram.fsm.state import State, StatesGroup


class Registration(StatesGroup):
    role = State()
    name = State()
    subject = State()
    group = State()