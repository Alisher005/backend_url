from aiogram.types import (
    ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton,
)


# ═══════════════════════════════════════════════
#  O'QUVCHI REPLY KLAVIATURALARI
# ═══════════════════════════════════════════════

def main_menu_kb():
    """O'quvchi asosiy menyusi."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="📚 Dars kunlarim"),
                KeyboardButton(text="📊 Davomatim"),
            ],
            [
                KeyboardButton(text="💰 Balansim"),
                KeyboardButton(text="🪙 Coinlarim"),
            ],
            [
                KeyboardButton(text="🛒 Market"),
                KeyboardButton(text="📦 Buyurtmalarim"),
            ],
            [
                KeyboardButton(text="📞 Admin bilan bog'lanish"),
            ],
        ],
        resize_keyboard=True,
        input_field_placeholder="Menyudan tanlang..."
    )


def contact_kb():
    """Telefon raqamni yuborish uchun klaviatura."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Raqamni yuborish", request_contact=True)],
            [KeyboardButton(text="⬅️ Ortga")],
        ],
        resize_keyboard=True
    )


def back_to_menu_kb():
    """Asosiy menyuga qaytish."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="🏠 Asosiy menyu")]],
        resize_keyboard=True
    )


# ═══════════════════════════════════════════════
#  ADMIN REPLY KLAVIATURALARI
# ═══════════════════════════════════════════════

def admin_menu_kb():
    """Admin panel asosiy menyusi."""
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="📊 Statistika"),
                KeyboardButton(text="📋 Kutilayotgan buyurtmalar"),
            ],
            [
                KeyboardButton(text="🛒 Mahsulot qo'shish"),
                KeyboardButton(text="📦 Barcha buyurtmalar"),
            ],
            [
                KeyboardButton(text="👨‍🎓 O'quvchilar ro'yxati"),
                KeyboardButton(text="🪙 Coin berish"),
            ],
            [
                KeyboardButton(text="📢 Xabar yuborish"),
                KeyboardButton(text="🏠 Asosiy menyu"),
            ],
        ],
        resize_keyboard=True,
        input_field_placeholder="Admin panel..."
    )


def cancel_kb():
    """Bekor qilish tugmasi."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="❌ Bekor qilish")]],
        resize_keyboard=True
    )


# ═══════════════════════════════════════════════
#  INLINE KLAVIATURALARI
# ═══════════════════════════════════════════════

def market_categories_kb():
    """Market kategoriyalari."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📱 Gadgets", callback_data="mcat_gadgets"),
            InlineKeyboardButton(text="📝 Kanselyariya", callback_data="mcat_kanselyariya"),
        ],
        [
            InlineKeyboardButton(text="🎁 Sovg'alar", callback_data="mcat_sovgalar"),
            InlineKeyboardButton(text="🎫 Bepul darslar", callback_data="mcat_bepul_dars"),
        ],
        [
            InlineKeyboardButton(text="🏷️ Barchasi", callback_data="mcat_all"),
        ],
    ])


def market_product_kb(product_id: int, coin_price: int):
    """Mahsulot sotib olish tugmasi."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(
                text=f"🛒 Sotib olish ({coin_price} coin)",
                callback_data=f"buy_{product_id}"
            ),
        ],
        [
            InlineKeyboardButton(text="⬅️ Ortga", callback_data="market_back"),
        ],
    ])


def buy_confirm_kb(product_id: int):
    """Sotib olishni tasdiqlash."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Ha, sotib olaman", callback_data=f"confirm_buy_{product_id}"),
            InlineKeyboardButton(text="❌ Yo'q", callback_data="market_back"),
        ],
    ])


def order_action_kb(order_id: int):
    """Admin: buyurtmani tasdiqlash/rad etish."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"approve_{order_id}"),
            InlineKeyboardButton(text="❌ Rad etish", callback_data=f"reject_{order_id}"),
        ],
    ])


def student_coin_kb(student_id: int):
    """Admin: o'quvchiga coin berish."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="+10 🪙", callback_data=f"acoin_{student_id}_10"),
            InlineKeyboardButton(text="+25 🪙", callback_data=f"acoin_{student_id}_25"),
            InlineKeyboardButton(text="+50 🪙", callback_data=f"acoin_{student_id}_50"),
        ],
        [
            InlineKeyboardButton(text="+100 🪙", callback_data=f"acoin_{student_id}_100"),
            InlineKeyboardButton(text="-50 🪙", callback_data=f"acoin_{student_id}_-50"),
        ],
    ])


def product_list_kb(products: list):
    """Market mahsulotlari ro'yxati (inline)."""
    buttons = []
    for p in products:
        buttons.append([
            InlineKeyboardButton(
                text=f"{p['emoji']} {p['name']} — {p['coin_price']} 🪙",
                callback_data=f"mprod_{p['id']}"
            )
        ])
    buttons.append([
        InlineKeyboardButton(text="🏷️ Kategoriyalar", callback_data="market_categories")
    ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def admin_product_list_kb(products: list):
    """Admin: mahsulotni o'chirish."""
    buttons = []
    for p in products:
        buttons.append([
            InlineKeyboardButton(
                text=f"{p['emoji']} {p['name']} ({p['stock']} dona)",
                callback_data=f"admprod_{p['id']}"
            ),
            InlineKeyboardButton(
                text="🗑️",
                callback_data=f"delprod_{p['id']}"
            ),
        ])
    return InlineKeyboardMarkup(inline_keyboard=buttons)


def category_select_kb():
    """Mahsulot qo'shishda kategoriya tanlash."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="📱 Gadgets", callback_data="setcat_gadgets"),
            InlineKeyboardButton(text="📝 Kanselyariya", callback_data="setcat_kanselyariya"),
        ],
        [
            InlineKeyboardButton(text="🎁 Sovg'alar", callback_data="setcat_sovgalar"),
            InlineKeyboardButton(text="🎫 Bepul dars", callback_data="setcat_bepul_dars"),
        ],
    ])


def broadcast_confirm_kb():
    """Xabar yuborishni tasdiqlash."""
    return InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Yuborish", callback_data="broadcast_confirm"),
            InlineKeyboardButton(text="❌ Bekor qilish", callback_data="broadcast_cancel"),
        ],
    ])
