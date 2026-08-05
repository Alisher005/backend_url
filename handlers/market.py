from aiogram import Router, F
from aiogram.types import Message, CallbackQuery

from database import (
    get_student, get_market_products, get_market_product,
    create_market_order, update_student_coins, get_student_orders
)
from keyboards import (
    market_categories_kb, product_list_kb,
    market_product_kb, buy_confirm_kb
)

router = Router()


# ═══════════════════════════════════════════════
#  🛒 MARKET — ASOSIY MENYU
# ═══════════════════════════════════════════════

@router.message(F.text == "🛒 Market")
async def show_market(message: Message):
    """Market bo'limini ochish."""
    student = await get_student(message.from_user.id)
    if not student:
        await message.answer("❌ Avval /start buyrug'ini yuboring.")
        return

    text = (
        f"🛒 <b>Market — Coinlar bilan xarid qiling!</b>\n\n"
        f"💎 Sizning balansingiz: <b>{student['coins']} coin</b>\n\n"
        f"Kategoriyani tanlang yoki barcha mahsulotlarni ko'ring 👇"
    )

    await message.answer(text, reply_markup=market_categories_kb(), parse_mode="HTML")


# ─── Kategoriya bo'yicha mahsulotlar ───
@router.callback_query(F.data.startswith("mcat_"))
async def show_category_products(callback: CallbackQuery):
    """Tanlangan kategoriya mahsulotlarini ko'rsatish."""
    category = callback.data.replace("mcat_", "")
    products = await get_market_products(category if category != "all" else None)

    if not products:
        await callback.answer("😔 Bu kategoriyada mahsulot yo'q.", show_alert=True)
        return

    cat_names = {
        "gadgets": "📱 Gadgets",
        "kanselyariya": "📝 Kanselyariya",
        "sovgalar": "🎁 Sovg'alar",
        "bepul_dars": "🎫 Bepul darslar",
        "all": "🏷️ Barcha mahsulotlar",
    }
    cat_title = cat_names.get(category, "🛒 Market")

    student = await get_student(callback.from_user.id)
    coins = student["coins"] if student else 0

    text = (
        f"<b>{cat_title}</b>\n\n"
        f"💎 Balansingiz: <b>{coins} coin</b>\n"
        f"Mahsulotni tanlang 👇"
    )

    await callback.message.edit_text(
        text,
        reply_markup=product_list_kb(products),
        parse_mode="HTML"
    )
    await callback.answer()


# ─── Kategoriyalar menyusiga qaytish ───
@router.callback_query(F.data == "market_categories")
async def back_to_categories(callback: CallbackQuery):
    """Kategoriyalar menyusiga qaytish."""
    student = await get_student(callback.from_user.id)
    coins = student["coins"] if student else 0

    text = (
        f"🛒 <b>Market — Coinlar bilan xarid qiling!</b>\n\n"
        f"💎 Sizning balansingiz: <b>{coins} coin</b>\n\n"
        f"Kategoriyani tanlang 👇"
    )
    await callback.message.edit_text(text, reply_markup=market_categories_kb(), parse_mode="HTML")
    await callback.answer()


# ─── Mahsulot tafsilotlari ───
@router.callback_query(F.data.startswith("mprod_"))
async def show_product_detail(callback: CallbackQuery):
    """Tanlangan mahsulot tafsilotlarini ko'rsatish."""
    product_id = int(callback.data.replace("mprod_", ""))
    product = await get_market_product(product_id)

    if not product:
        await callback.answer("❌ Mahsulot topilmadi.", show_alert=True)
        return

    student = await get_student(callback.from_user.id)
    coins = student["coins"] if student else 0

    can_buy = "✅ Sotib olishingiz mumkin!" if coins >= product["coin_price"] else "❌ Coin yetarli emas"

    text = (
        f"{product['emoji']} <b>{product['name']}</b>\n\n"
        f"📝 {product['description']}\n\n"
        f"🪙 Narxi: <b>{product['coin_price']} coin</b>\n"
        f"📦 Stok: <b>{product['stock']} dona</b>\n"
        f"💎 Balansingiz: <b>{coins} coin</b>\n\n"
        f"{can_buy}"
    )

    await callback.message.edit_text(
        text,
        reply_markup=market_product_kb(product_id, product["coin_price"]),
        parse_mode="HTML"
    )
    await callback.answer()


# ─── Market asosiy ro'yxatiga qaytish ───
@router.callback_query(F.data == "market_back")
async def market_back(callback: CallbackQuery):
    """Market asosiy ro'yxatiga qaytish."""
    products = await get_market_products()
    student = await get_student(callback.from_user.id)
    coins = student["coins"] if student else 0

    text = (
        f"🛒 <b>Market — Coinlar bilan xarid qiling!</b>\n\n"
        f"💎 Sizning balansingiz: <b>{coins} coin</b>\n\n"
        f"Kategoriyani tanlang 👇"
    )
    await callback.message.edit_text(text, reply_markup=market_categories_kb(), parse_mode="HTML")
    await callback.answer()


# ═══════════════════════════════════════════════
#  🛒 SOTIB OLISH JARAYONI
# ═══════════════════════════════════════════════

@router.callback_query(F.data.startswith("buy_"))
async def buy_product_ask(callback: CallbackQuery):
    """Sotib olish — tasdiqlash so'rash."""
    product_id = int(callback.data.replace("buy_", ""))
    product = await get_market_product(product_id)

    if not product:
        await callback.answer("❌ Mahsulot topilmadi.", show_alert=True)
        return

    student = await get_student(callback.from_user.id)
    if not student:
        await callback.answer("❌ Avval /start buyrug'ini yuboring.", show_alert=True)
        return

    if student["coins"] < product["coin_price"]:
        await callback.answer(
            f"❌ Coin yetarli emas! Sizda: {student['coins']}, kerak: {product['coin_price']}",
            show_alert=True
        )
        return

    if product["stock"] <= 0:
        await callback.answer("❌ Mahsulot stokda yo'q!", show_alert=True)
        return

    text = (
        f"🛒 <b>Buyurtmani tasdiqlang:</b>\n\n"
        f"{product['emoji']} <b>{product['name']}</b>\n"
        f"🪙 Narx: <b>{product['coin_price']} coin</b>\n"
        f"💎 Balansingiz: <b>{student['coins']} coin</b>\n"
        f"💎 Qoladi: <b>{student['coins'] - product['coin_price']} coin</b>\n\n"
        f"Tasdiqlaysizmi?"
    )

    await callback.message.edit_text(
        text,
        reply_markup=buy_confirm_kb(product_id),
        parse_mode="HTML"
    )
    await callback.answer()


@router.callback_query(F.data.startswith("confirm_buy_"))
async def confirm_buy_product(callback: CallbackQuery):
    """Sotib olishni tasdiqlash — coin yechish va buyurtma yaratish."""
    product_id = int(callback.data.replace("confirm_buy_", ""))
    product = await get_market_product(product_id)

    if not product:
        await callback.answer("❌ Mahsulot topilmadi.", show_alert=True)
        return

    student = await get_student(callback.from_user.id)
    if not student:
        await callback.answer("❌ Xatolik yuz berdi.", show_alert=True)
        return

    if student["coins"] < product["coin_price"]:
        await callback.answer("❌ Coin yetarli emas!", show_alert=True)
        return

    if product["stock"] <= 0:
        await callback.answer("❌ Mahsulot stokda yo'q!", show_alert=True)
        return

    # Coinlarni yechish
    new_balance = await update_student_coins(
        student["id"],
        -product["coin_price"],
        f"🛒 Market xarid: {product['name']}"
    )

    # Buyurtma yaratish
    order_id = await create_market_order(
        student["id"],
        product_id,
        product["coin_price"]
    )

    text = (
        f"✅ <b>Buyurtmangiz qabul qilindi!</b>\n\n"
        f"📦 Mahsulot: <b>{product['emoji']} {product['name']}</b>\n"
        f"🪙 Narx: <b>{product['coin_price']} coin</b>\n"
        f"💎 Qolgan coin: <b>{new_balance}</b>\n"
        f"🔢 Buyurtma raqami: <code>#{order_id}</code>\n\n"
        f"⏳ <b>Admin tasdiqlashi kutilmoqda...</b>\n"
        f"Tasdiqlanganidan so'ng xabar olasiz! 🔔"
    )

    await callback.message.edit_text(text, parse_mode="HTML")
    await callback.answer("✅ Buyurtma yuborildi!")

    # Admin(lar)ga xabarnoma yuborish
    from config import ADMIN_IDS
    admin_text = (
        f"🆕 <b>Yangi buyurtma!</b>\n\n"
        f"👨‍🎓 O'quvchi: <b>{student['full_name']}</b>\n"
        f"📦 Mahsulot: {product['emoji']} <b>{product['name']}</b>\n"
        f"🪙 Narx: <b>{product['coin_price']} coin</b>\n"
        f"🔢 Buyurtma: <code>#{order_id}</code>\n\n"
        f"📋 Tasdiqlash uchun: /admin → Kutilayotgan buyurtmalar"
    )
    for admin_id in ADMIN_IDS:
        try:
            await callback.bot.send_message(admin_id, admin_text, parse_mode="HTML")
        except Exception:
            pass


# ═══════════════════════════════════════════════
#  📦 MENING BUYURTMALARIM
# ═══════════════════════════════════════════════

@router.message(F.text == "📦 Buyurtmalarim")
async def show_my_orders(message: Message):
    """O'quvchining buyurtmalar tarixini ko'rsatish."""
    student = await get_student(message.from_user.id)
    if not student:
        await message.answer("❌ Avval /start buyrug'ini yuboring.")
        return

    orders = await get_student_orders(student["id"])

    if not orders:
        await message.answer(
            "📦 <b>Buyurtmalar tarixi</b>\n\n"
            "Sizda hali buyurtma yo'q.\n"
            "🛒 Marketdan xarid qilishni boshlang!",
            parse_mode="HTML"
        )
        return

    status_map = {
        "pending": "⏳ Kutilmoqda",
        "approved": "✅ Tasdiqlangan",
        "rejected": "❌ Rad etilgan",
    }

    text = "📦 <b>Buyurtmalaringiz:</b>\n\n"
    for i, o in enumerate(orders, 1):
        status = status_map.get(o["status"], o["status"])
        text += (
            f"  {i}. {o['product_emoji']} <b>{o['product_name']}</b>\n"
            f"     🪙 {o['coin_amount']} coin | {status}\n\n"
        )

    await message.answer(text, parse_mode="HTML")
