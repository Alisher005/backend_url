from aiogram.fsm.state import State, StatesGroup


class AddProductState(StatesGroup):
    """Market mahsulot qo'shish uchun FSM."""
    name = State()
    emoji = State()
    category = State()
    coin_price = State()
    stock = State()
    description = State()


class EditCoinState(StatesGroup):
    """Admin: o'quvchiga coin berish/olish."""
    student_id = State()
    amount = State()
    reason = State()


class BroadcastState(StatesGroup):
    """Admin: barcha o'quvchilarga xabar yuborish."""
    message = State()
