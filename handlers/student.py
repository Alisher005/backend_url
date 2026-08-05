from aiogram import Router, F
from aiogram.types import Message
from datetime import date

from database import get_student, get_attendance_stats, get_coin_transactions
from keyboards import main_menu_kb

router = Router()

# ═══════════════════════════════════════════════
#  📚 DARS KUNLARIM
# ═══════════════════════════════════════════════

@router.message(F.text == "📚 Dars kunlarim")
async def show_lesson_days(message: Message):
    """O'quvchining dars kunlari va jadvalini ko'rsatish."""
    student = await get_student(message.from_user.id)
    if not student:
        await message.answer("❌ Avval /start buyrug'ini yuboring.")
        return

    days = student["lesson_days"].split(",")
    time_str = student["lesson_time"]

    # Kunlar uchun emoji va formatlash
    day_emojis = {
        "Dushanba": "📌", "Seshanba": "📌", "Chorshanba": "📌",
        "Payshanba": "📌", "Juma": "📌", "Shanba": "📌",
    }

    days_text = ""
    for d in days:
        d = d.strip()
        emoji = day_emojis.get(d, "📌")
        days_text += f"  {emoji} <b>{d}</b> — {time_str}\n"

    # Bugungi kun darsmi?
    today_name = ["Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba", "Yakshanba"][date.today().weekday()]
    is_today = today_name in [d.strip() for d in days]

    today_status = ""
    if is_today:
        today_status = "\n🟢 <b>Bugun dars kuni!</b> Vaqtida keling! ⏰"
    else:
        today_status = "\n🔴 <b>Bugun dars yo'q.</b> Dam oling! 😴"

    text = (
        f"📅 <b>Sizning dars jadvalingiz:</b>\n\n"
        f"{days_text}\n"
        f"📍 Filial: <b>{student['branch']}</b>\n"
        f"👨‍🏫 O'qituvchi: <b>{student['teacher']}</b>\n"
        f"📚 Kurs: <b>{student['course_name']}</b>"
        f"{today_status}"
    )

    await message.answer(text, parse_mode="HTML")


# ═══════════════════════════════════════════════
#  📊 DAVOMATIM
# ═══════════════════════════════════════════════

@router.message(F.text == "📊 Davomatim")
async def show_attendance(message: Message):
    """O'quvchining davomat statistikasini ko'rsatish."""
    student = await get_student(message.from_user.id)
    if not student:
        await message.answer("❌ Avval /start buyrug'ini yuboring.")
        return

    stats = await get_attendance_stats(student["id"])
    percentage = stats["percentage"]

    # Progress bar yaratish
    filled = int(percentage / 10)
    empty = 10 - filled
    progress_bar = "█" * filled + "░" * empty

    # Davomat darajasi va bonus
    if percentage >= 90:
        grade = "🏆 Ajoyib natija! +5 bonus coin!"
        grade_emoji = "🌟"
    elif percentage >= 75:
        grade = "👍 Yaxshi natija! Davom eting!"
        grade_emoji = "✨"
    elif percentage >= 50:
        grade = "⚠️ Davomatni yaxshilang!"
        grade_emoji = "📉"
    else:
        grade = "🚨 Davomat juda past! Diqqat!"
        grade_emoji = "⛔"

    month_name = [
        "Yanvar", "Fevral", "Mart", "Aprel", "May", "Iyun",
        "Iyul", "Avgust", "Sentabr", "Oktabr", "Noyabr", "Dekabr"
    ][date.today().month - 1]

    text = (
        f"📊 <b>Davomatingiz ({month_name} {date.today().year}):</b>\n\n"
        f"  ✅ Kelgan: <b>{stats['present']} kun</b>\n"
        f"  ❌ Kelmagan: <b>{stats['absent']} kun</b>\n"
        f"  📈 Davomat foizi: <b>{percentage}%</b>\n\n"
        f"  [{progress_bar}] {percentage}%\n\n"
        f"  {grade_emoji} {grade}"
    )

    await message.answer(text, parse_mode="HTML")


# ═══════════════════════════════════════════════
#  💰 BALANSIM
# ═══════════════════════════════════════════════

@router.message(F.text == "💰 Balansim")
async def show_balance(message: Message):
    """O'quvchining to'lov balansini ko'rsatish."""
    student = await get_student(message.from_user.id)
    if not student:
        await message.answer("❌ Avval /start buyrug'ini yuboring.")
        return

    total = student["total_fee"]
    paid = student["paid_amount"]
    remaining = total - paid
    pay_percent = round((paid / total * 100), 1) if total > 0 else 0

    # Progress bar
    filled = int(pay_percent / 10)
    empty = 10 - filled
    progress_bar = "█" * filled + "░" * empty

    # Formatlash
    def fmt(amount):
        return f"{amount:,.0f}".replace(",", " ")

    # Status
    if remaining <= 0:
        status = "✅ To'lov to'liq amalga oshirilgan!"
    elif remaining <= total * 0.3:
        status = "📊 Ozgina qoldi! Juda yaxshi!"
    else:
        status = f"📅 Keyingi to'lov: <b>{student['next_payment_date']}</b>"

    text = (
        f"💰 <b>Sizning balans ma'lumotlaringiz:</b>\n\n"
        f"  📋 Kurs: <b>{student['course_name']}</b>\n"
        f"  💵 Umumiy narx: <b>{fmt(total)} UZS</b>\n"
        f"  ✅ To'langan: <b>{fmt(paid)} UZS</b>\n"
        f"  ⏳ Qoldiq: <b>{fmt(remaining)} UZS</b>\n\n"
        f"  [{progress_bar}] {pay_percent}%\n\n"
        f"  {status}\n\n"
        f"  💳 To'lov usullari: Click / Payme / Naqd"
    )

    await message.answer(text, parse_mode="HTML")


# ═══════════════════════════════════════════════
#  🪙 COINLARIM
# ═══════════════════════════════════════════════

@router.message(F.text == "🪙 Coinlarim")
async def show_coins(message: Message):
    """O'quvchining coin hisobini va tranzaksiyalarini ko'rsatish."""
    student = await get_student(message.from_user.id)
    if not student:
        await message.answer("❌ Avval /start buyrug'ini yuboring.")
        return

    transactions = await get_coin_transactions(student["id"], limit=6)

    # Tranzaksiya tarixi
    tx_text = ""
    if transactions:
        for tx in transactions:
            amount = tx["amount"]
            if amount > 0:
                tx_text += f"  +{amount} 🟢 {tx['reason']}\n"
            else:
                tx_text += f"  {amount} 🔴 {tx['reason']}\n"
    else:
        tx_text = "  Hali tranzaksiya yo'q\n"

    # Coin darajasi
    coins = student["coins"]
    if coins >= 300:
        rank = "💎 Diamond"
    elif coins >= 200:
        rank = "🥇 Gold"
    elif coins >= 100:
        rank = "🥈 Silver"
    else:
        rank = "🥉 Bronze"

    text = (
        f"🪙 <b>Sizning coin hisobingiz:</b>\n\n"
        f"  💎 Joriy balans: <b>{coins} coin</b>\n"
        f"  🏅 Daraja: <b>{rank}</b>\n\n"
        f"  📜 <b>So'nggi tranzaksiyalar:</b>\n"
        f"{tx_text}\n"
        f"  💡 <i>Coinlarni Marketda sarflashingiz mumkin!</i>\n\n"
        f"  📌 <b>Coin qanday yig'iladi?</b>\n"
        f"  • Darsga kelganlik: +10 coin\n"
        f"  • Uy vazifa topshirish: +5 coin\n"
        f"  • Imtihon bonusi: +20 coin"
    )

    await message.answer(text, parse_mode="HTML")
