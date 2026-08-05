from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from config import ADMIN_IDS
from database import (
    get_stats, get_pending_orders, get_all_orders, get_all_students,
    approve_order, reject_order, get_student_by_id,
    create_market_product, delete_market_product, get_market_products,
    update_student_coins
)
from keyboards import (
    admin_menu_kb, main_menu_kb, order_action_kb,
    cancel_kb, category_select_kb, student_coin_kb,
    admin_product_list_kb, broadcast_confirm_kb
)
from states import AddProductState, BroadcastState

router = Router()


# ═══════════════════════════════════════════════
#  ADMIN TEKSHIRUVCHI FILTER
# ═══════════════════════════════════════════════

def is_admin(message_or_callback) -> bool:
    """Admin ekanligini tekshirish."""
    user_id = (
        message_or_callback.from_user.id
        if hasattr(message_or_callback, "from_user")
        else None
    )
    return user_id in ADMIN_IDS


# ═══════════════════════════════════════════════
#  📊 STATISTIKA
# ═══════════════════════════════════════════════

@router.message(F.text == "📊 Statistika")
async def show_stats(message: Message):
    """Admin: umumiy statistikani ko'rsatish."""
    if not is_admin(message):
        return

    stats = await get_stats()

    text = (
        f"📊 <b>Umumiy statistika:</b>\n\n"
        f"  👨‍🎓 Jami o'quvchilar: <b>{stats['students']}</b>\n"
        f"  🪙 Jami coinlar (barcha o'quvchilar): <b>{stats['total_coins']}</b>\n"
        f"  🛒 Market mahsulotlar: <b>{stats['products']}</b>\n\n"
        f"  📦 <b>Buyurtmalar:</b>\n"
        f"  ⏳ Kutilmoqda: <b>{stats['pending_orders']}</b>\n"
        f"  ✅ Tasdiqlangan: <b>{stats['approved_orders']}</b>\n"
        f"  📋 Jami: <b>{stats['total_orders']}</b>"
    )

    await message.answer(text, parse_mode="HTML")


# ═══════════════════════════════════════════════
#  📋 KUTILAYOTGAN BUYURTMALAR
# ═══════════════════════════════════════════════

@router.message(F.text == "📋 Kutilayotgan buyurtmalar")
async def show_pending_orders(message: Message):
    """Admin: kutilayotgan buyurtmalar ro'yxati."""
    if not is_admin(message):
        return

    orders = await get_pending_orders()

    if not orders:
        await message.answer(
            "📋 <b>Kutilayotgan buyurtmalar</b>\n\n"
            "✅ Hozircha yangi buyurtma yo'q!",
            parse_mode="HTML"
        )
        return

    for order in orders:
        text = (
            f"🆕 <b>Buyurtma #{order['id']}</b>\n\n"
            f"👨‍🎓 O'quvchi: <b>{order['full_name']}</b>\n"
            f"📦 Mahsulot: {order['product_emoji']} <b>{order['product_name']}</b>\n"
            f"🪙 Narx: <b>{order['coin_amount']} coin</b>\n"
            f"📅 Sana: <code>{order['created_at'][:16]}</code>"
        )

        await message.answer(
            text,
            reply_markup=order_action_kb(order["id"]),
            parse_mode="HTML"
        )


# ─── Buyurtmani tasdiqlash ───
@router.callback_query(F.data.startswith("approve_"))
async def approve_order_handler(callback: CallbackQuery):
    """Admin: buyurtmani tasdiqlash."""
    if not is_admin(callback):
        await callback.answer("⛔ Admin emas", show_alert=True)
        return

    order_id = int(callback.data.replace("approve_", ""))
    await approve_order(order_id)

    await callback.message.edit_text(
        callback.message.text + "\n\n✅ <b>TASDIQLANGAN</b>",
        parse_mode="HTML"
    )
    await callback.answer("✅ Buyurtma tasdiqlandi!")

    # O'quvchiga xabarnoma
    orders = await get_all_orders(limit=50)
    for o in orders:
        if o["id"] == order_id:
            try:
                await callback.bot.send_message(
                    o["telegram_id"],
                    f"🎉 <b>Buyurtmangiz tasdiqlandi!</b>\n\n"
                    f"📦 Mahsulot: {o['product_emoji']} <b>{o['product_name']}</b>\n"
                    f"🪙 Narx: <b>{o['coin_amount']} coin</b>\n\n"
                    f"📍 Mahsulotni filialdan olib ketishingiz mumkin.\n"
                    f"Tabriklaymiz! 🎊",
                    parse_mode="HTML"
                )
            except Exception:
                pass
            break


# ─── Buyurtmani rad etish ───
@router.callback_query(F.data.startswith("reject_"))
async def reject_order_handler(callback: CallbackQuery):
    """Admin: buyurtmani rad etish va coinlarni qaytarish."""
    if not is_admin(callback):
        await callback.answer("⛔ Admin emas", show_alert=True)
        return

    order_id = int(callback.data.replace("reject_", ""))
    order = await reject_order(order_id)

    if not order:
        await callback.answer("❌ Buyurtma topilmadi", show_alert=True)
        return

    await callback.message.edit_text(
        callback.message.text + "\n\n❌ <b>RAD ETILGAN</b> (coinlar qaytarildi)",
        parse_mode="HTML"
    )
    await callback.answer("❌ Buyurtma rad etildi, coin qaytarildi.")

    # O'quvchiga xabarnoma
    student = await get_student_by_id(order["student_id"])
    if student:
        try:
            await callback.bot.send_message(
                student["telegram_id"],
                f"😔 <b>Buyurtmangiz rad etildi</b>\n\n"
                f"📦 Buyurtma: <code>#{order_id}</code>\n"
                f"🪙 <b>{order['coin_amount']} coin</b> hisobingizga qaytarildi.\n\n"
                f"Boshqa mahsulotlarni ko'rish uchun 🛒 Market tugmasini bosing.",
                parse_mode="HTML"
            )
        except Exception:
            pass


# ═══════════════════════════════════════════════
#  📦 BARCHA BUYURTMALAR
# ═══════════════════════════════════════════════

@router.message(F.text == "📦 Barcha buyurtmalar")
async def show_all_orders(message: Message):
    """Admin: barcha buyurtmalar tarixi."""
    if not is_admin(message):
        return

    orders = await get_all_orders()
    if not orders:
        await message.answer("📦 Buyurtmalar yo'q.", parse_mode="HTML")
        return

    status_map = {
        "pending": "⏳",
        "approved": "✅",
        "rejected": "❌",
    }

    text = "📦 <b>Barcha buyurtmalar:</b>\n\n"
    for o in orders:
        st = status_map.get(o["status"], "❓")
        text += (
            f"  {st} <b>#{o['id']}</b> | {o['full_name']}\n"
            f"     {o['product_emoji']} {o['product_name']} — {o['coin_amount']} 🪙\n\n"
        )

    await message.answer(text, parse_mode="HTML")


# ═══════════════════════════════════════════════
#  👨‍🎓 O'QUVCHILAR RO'YXATI
# ═══════════════════════════════════════════════

@router.message(F.text == "👨‍🎓 O'quvchilar ro'yxati")
async def show_students_list(message: Message):
    """Admin: barcha o'quvchilar ro'yxati."""
    if not is_admin(message):
        return

    students = await get_all_students()

    if not students:
        await message.answer("👨‍🎓 Hali o'quvchi yo'q.")
        return

    text = "👨‍🎓 <b>O'quvchilar ro'yxati:</b>\n\n"
    for i, s in enumerate(students, 1):
        username = f"@{s['username']}" if s["username"] else "—"
        text += (
            f"  {i}. <b>{s['full_name']}</b>\n"
            f"     🪙 {s['coins']} coin | {username}\n\n"
        )

    # Har bir o'quvchi uchun coin berish tugmalari
    if students:
        text += "\n<i>Coin berish uchun o'quvchini tanlang:</i>"

    await message.answer(text, parse_mode="HTML")

    # Har bir o'quvchi uchun inline tugma
    for s in students[:10]:  # max 10 ta
        await message.answer(
            f"👨‍🎓 <b>{s['full_name']}</b> — {s['coins']} 🪙",
            reply_markup=student_coin_kb(s["id"]),
            parse_mode="HTML"
        )


# ─── Admin coin berish (inline) ───
@router.callback_query(F.data.startswith("acoin_"))
async def admin_give_coins(callback: CallbackQuery):
    """Admin: o'quvchiga coin berish/olish."""
    if not is_admin(callback):
        await callback.answer("⛔ Admin emas", show_alert=True)
        return

    parts = callback.data.split("_")
    student_id = int(parts[1])
    amount = int(parts[2])

    reason = "📚 Admin tomonidan berildi" if amount > 0 else "🔻 Admin tomonidan olingan"
    new_balance = await update_student_coins(student_id, amount, reason)

    student = await get_student_by_id(student_id)
    await callback.message.edit_text(
        f"✅ <b>{student['full_name']}</b> ga <b>{amount:+d} coin</b> berildi.\n"
        f"Yangi balans: <b>{new_balance} 🪙</b>",
        parse_mode="HTML"
    )
    await callback.answer(f"{amount:+d} coin berildi!")

    # O'quvchiga xabarnoma
    if student:
        emoji = "🎉" if amount > 0 else "📉"
        try:
            await callback.bot.send_message(
                student["telegram_id"],
                f"{emoji} <b>Coin hisobingiz yangilandi!</b>\n\n"
                f"🪙 {amount:+d} coin | {reason}\n"
                f"💎 Yangi balans: <b>{new_balance} coin</b>",
                parse_mode="HTML"
            )
        except Exception:
            pass


# ═══════════════════════════════════════════════
#  🛒 MAHSULOT QO'SHISH (FSM)
# ═══════════════════════════════════════════════

@router.message(F.text == "🛒 Mahsulot qo'shish")
async def start_add_product(message: Message, state: FSMContext):
    """Admin: yangi market mahsulotini qo'shishni boshlash."""
    if not is_admin(message):
        return

    await state.set_state(AddProductState.name)
    await message.answer(
        "🛒 <b>Yangi mahsulot qo'shish</b>\n\n"
        "📝 Mahsulot nomini kiriting:",
        reply_markup=cancel_kb(),
        parse_mode="HTML"
    )


@router.message(AddProductState.name)
async def ap_get_name(message: Message, state: FSMContext):
    """Mahsulot nomi."""
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_menu_kb())
        return

    await state.update_data(name=message.text)
    await state.set_state(AddProductState.emoji)
    await message.answer("😀 Mahsulot uchun emoji yuboring (masalan: 🎧):")


@router.message(AddProductState.emoji)
async def ap_get_emoji(message: Message, state: FSMContext):
    """Mahsulot emoji."""
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_menu_kb())
        return

    await state.update_data(emoji=message.text)
    await state.set_state(AddProductState.category)
    await message.answer(
        "📂 Kategoriyani tanlang:",
        reply_markup=category_select_kb()
    )


@router.callback_query(F.data.startswith("setcat_"), AddProductState.category)
async def ap_set_category(callback: CallbackQuery, state: FSMContext):
    """Kategoriya tanlash."""
    category = callback.data.replace("setcat_", "")
    await state.update_data(category=category)
    await state.set_state(AddProductState.coin_price)
    await callback.message.answer("🪙 Coin narxini kiriting (raqam):")
    await callback.answer()


@router.message(AddProductState.coin_price)
async def ap_get_price(message: Message, state: FSMContext):
    """Coin narxi."""
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_menu_kb())
        return

    try:
        price = int(message.text)
        if price <= 0:
            raise ValueError
    except ValueError:
        await message.answer("❌ Iltimos, musbat raqam kiriting:")
        return

    await state.update_data(coin_price=price)
    await state.set_state(AddProductState.stock)
    await message.answer("📦 Stok miqdorini kiriting (raqam):")


@router.message(AddProductState.stock)
async def ap_get_stock(message: Message, state: FSMContext):
    """Stok miqdori."""
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_menu_kb())
        return

    try:
        stock = int(message.text)
        if stock <= 0:
            raise ValueError
    except ValueError:
        await message.answer("❌ Iltimos, musbat raqam kiriting:")
        return

    await state.update_data(stock=stock)
    await state.set_state(AddProductState.description)
    await message.answer("📝 Qisqa tavsif yozing:")


@router.message(AddProductState.description)
async def ap_get_description(message: Message, state: FSMContext):
    """Tavsif va saqlash."""
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_menu_kb())
        return

    data = await state.get_data()
    await state.clear()

    await create_market_product(
        name=data["name"],
        emoji=data["emoji"],
        category=data["category"],
        coin_price=data["coin_price"],
        stock=data["stock"],
        description=message.text
    )

    cat_names = {
        "gadgets": "📱 Gadgets", "kanselyariya": "📝 Kanselyariya",
        "sovgalar": "🎁 Sovg'alar", "bepul_dars": "🎫 Bepul dars"
    }

    await message.answer(
        f"✅ <b>Mahsulot qo'shildi!</b>\n\n"
        f"{data['emoji']} <b>{data['name']}</b>\n"
        f"📂 Kategoriya: {cat_names.get(data['category'], data['category'])}\n"
        f"🪙 Narx: <b>{data['coin_price']} coin</b>\n"
        f"📦 Stok: <b>{data['stock']} dona</b>\n"
        f"📝 Tavsif: {message.text}",
        reply_markup=admin_menu_kb(),
        parse_mode="HTML"
    )


# ═══════════════════════════════════════════════
#  🪙 COIN BERISH (FSM)
# ═══════════════════════════════════════════════

@router.message(F.text == "🪙 Coin berish")
async def admin_coin_menu(message: Message):
    """Admin: o'quvchiga coin berish menyusi."""
    if not is_admin(message):
        return

    students = await get_all_students()
    if not students:
        await message.answer("👨‍🎓 Hali o'quvchi yo'q.")
        return

    text = "🪙 <b>Coin berish</b>\n\nO'quvchini tanlang:\n"
    await message.answer(text, parse_mode="HTML")

    for s in students[:10]:
        await message.answer(
            f"👨‍🎓 <b>{s['full_name']}</b> — {s['coins']} 🪙",
            reply_markup=student_coin_kb(s["id"]),
            parse_mode="HTML"
        )


# ═══════════════════════════════════════════════
#  📢 XABAR YUBORISH (BROADCAST)
# ═══════════════════════════════════════════════

@router.message(F.text == "📢 Xabar yuborish")
async def start_broadcast(message: Message, state: FSMContext):
    """Admin: barcha o'quvchilarga xabar yuborish."""
    if not is_admin(message):
        return

    await state.set_state(BroadcastState.message)
    await message.answer(
        "📢 <b>Ommaviy xabar yuborish</b>\n\n"
        "Barcha o'quvchilarga yuboriladigan xabarni yozing:",
        reply_markup=cancel_kb(),
        parse_mode="HTML"
    )


@router.message(BroadcastState.message)
async def broadcast_preview(message: Message, state: FSMContext):
    """Xabarni ko'rish va tasdiqlash."""
    if message.text == "❌ Bekor qilish":
        await state.clear()
        await message.answer("❌ Bekor qilindi.", reply_markup=admin_menu_kb())
        return

    await state.update_data(message=message.text)

    await message.answer(
        f"📢 <b>Xabar ko'rinishi:</b>\n\n"
        f"📣 <b>EduBot xabarnomasi:</b>\n{message.text}\n\n"
        f"Yuborishni tasdiqlaysizmi?",
        reply_markup=broadcast_confirm_kb(),
        parse_mode="HTML"
    )


@router.callback_query(F.data == "broadcast_confirm")
async def broadcast_confirm_handler(callback: CallbackQuery, state: FSMContext):
    """Xabarni yuborishni tasdiqlash."""
    data = await state.get_data()
    await state.clear()

    students = await get_all_students()
    sent = 0
    failed = 0

    for s in students:
        try:
            await callback.bot.send_message(
                s["telegram_id"],
                f"📣 <b>EduBot xabarnomasi:</b>\n\n{data['message']}",
                parse_mode="HTML"
            )
            sent += 1
        except Exception:
            failed += 1

    await callback.message.edit_text(
        f"✅ <b>Xabar yuborildi!</b>\n\n"
        f"📨 Yuborildi: <b>{sent}</b>\n"
        f"❌ Xatolik: <b>{failed}</b>",
        parse_mode="HTML"
    )
    await callback.answer("✅ Yuborildi!")


@router.callback_query(F.data == "broadcast_cancel")
async def broadcast_cancel_handler(callback: CallbackQuery, state: FSMContext):
    """Broadcast bekor qilish."""
    await state.clear()
    await callback.message.edit_text("❌ Xabar yuborish bekor qilindi.")
    await callback.answer()


# ─── Bekor qilish (umumiy) ───
@router.message(F.text == "❌ Bekor qilish")
async def cancel_any(message: Message, state: FSMContext):
    """Har qanday FSM jarayonini bekor qilish."""
    if not is_admin(message):
        return

    await state.clear()
    await message.answer(
        "❌ Bekor qilindi.",
        reply_markup=admin_menu_kb()
    )
