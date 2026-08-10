from aiogram.fsm.state import State, StatesGroup


class TeacherHomework(StatesGroup):
    title = State()
    description = State()
    deadline = State()


class TeacherCoin(StatesGroup):
    amount = State()
    reason = State()