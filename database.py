import aiosqlite
from config import DB_NAME
from datetime import datetime, date


async def init_db():
    """Ma'lumotlar bazasini yaratish va boshlang'ich ma'lumotlarni kiritish."""
    async with aiosqlite.connect(DB_NAME) as db:
        # ─── O'quvchilar jadvali ───
        await db.execute("""
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER UNIQUE NOT NULL,
                full_name TEXT NOT NULL,
                username TEXT,
                phone TEXT,
                course_name TEXT DEFAULT 'Python Backend',
                branch TEXT DEFAULT 'Chilonzor-9',
                teacher TEXT DEFAULT 'Akbar Karimov',
                lesson_days TEXT DEFAULT 'Dushanba,Chorshanba,Juma',
                lesson_time TEXT DEFAULT '15:00-17:00',
                total_fee INTEGER DEFAULT 3600000,
                paid_amount INTEGER DEFAULT 0,
                next_payment_date TEXT,
                coins INTEGER DEFAULT 0,
                is_active INTEGER DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ─── Davomat jadvali ───
        await db.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                date TEXT NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('present', 'absent')),
                FOREIGN KEY (student_id) REFERENCES students(id),
                UNIQUE(student_id, date)
            )
        """)

        # ─── Market mahsulotlar ───
        await db.execute("""
            CREATE TABLE IF NOT EXISTS market_products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                emoji TEXT DEFAULT '📦',
                category TEXT DEFAULT 'sovgalar',
                coin_price INTEGER NOT NULL,
                stock INTEGER DEFAULT 10,
                description TEXT,
                is_active INTEGER DEFAULT 1,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ─── Market buyurtmalar ───
        await db.execute("""
            CREATE TABLE IF NOT EXISTS market_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                coin_amount INTEGER NOT NULL,
                status TEXT DEFAULT 'pending' CHECK(status IN ('pending', 'approved', 'rejected')),
                admin_note TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT,
                FOREIGN KEY (student_id) REFERENCES students(id),
                FOREIGN KEY (product_id) REFERENCES market_products(id)
            )
        """)

        # ─── Coin tranzaksiyalari ───
        await db.execute("""
            CREATE TABLE IF NOT EXISTS coin_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                reason TEXT NOT NULL,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (student_id) REFERENCES students(id)
            )
        """)

        await db.commit()

        # ─── Boshlang'ich market mahsulotlari ───
        cursor = await db.execute("SELECT COUNT(*) FROM market_products")
        count = (await cursor.fetchone())[0]
        if count == 0:
            products = [
                ("AirPods naushnik", "🎧", "gadgets", 200, 5, "Sifatli simsiz naushnik"),
                ("Premium daftar", "📓", "kanselyariya", 50, 20, "A5 formatdagi chiroyli daftar"),
                ("Starbucks choy", "☕", "sovgalar", 30, 15, "Issiq Starbucks ichimlik kuponi"),
                ("Brendli ryukzak", "🎒", "gadgets", 350, 3, "Zamonaviy maktab ryukzagi"),
                ("1 ta bepul dars", "🎫", "bepul_dars", 100, 10, "Istalgan kursga 1 bepul dars"),
                ("Bluetooth kalonka", "🔊", "gadgets", 180, 4, "Portativ musiqa kalonkasi"),
                ("Ruchkalar to'plami", "🖊️", "kanselyariya", 25, 30, "5 ta rangli gel ruchka"),
                ("Pizza kuponi", "🍕", "sovgalar", 60, 8, "Yoqimli pizza uchun kupon"),
            ]
            await db.executemany(
                "INSERT INTO market_products (name, emoji, category, coin_price, stock, description) VALUES (?, ?, ?, ?, ?, ?)",
                products
            )
            await db.commit()


# ═══════════════════════════════════════════════
#  O'QUVCHI FUNKSIYALARI
# ═══════════════════════════════════════════════

async def get_or_create_student(telegram_id: int, full_name: str, username: str = None):
    """O'quvchini topish yoki yangi yaratish."""
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM students WHERE telegram_id = ?", (telegram_id,)
        )
        student = await cursor.fetchone()
        if student:
            return dict(student)

        # Yangi o'quvchi yaratish
        next_pay = date.today().replace(day=15).isoformat()
        await db.execute(
            """INSERT INTO students (telegram_id, full_name, username, next_payment_date, coins)
               VALUES (?, ?, ?, ?, ?)""",
            (telegram_id, full_name, username, next_pay, 100)
        )
        await db.commit()

        # Boshlang'ich coin tranzaksiyasi
        cursor2 = await db.execute(
            "SELECT id FROM students WHERE telegram_id = ?", (telegram_id,)
        )
        new_student = await cursor2.fetchone()
        await db.execute(
            "INSERT INTO coin_transactions (student_id, amount, reason) VALUES (?, ?, ?)",
            (new_student[0], 100, "🎁 Xush kelibsiz bonus")
        )
        await db.commit()

        # Boshlang'ich davomat
        from datetime import timedelta
        today = date.today()
        for i in range(20):
            d = today - timedelta(days=i)
            if d.weekday() < 5:  # Ish kunlari
                status = "present" if i % 5 != 3 else "absent"
                try:
                    await db.execute(
                        "INSERT OR IGNORE INTO attendance (student_id, date, status) VALUES (?, ?, ?)",
                        (new_student[0], d.isoformat(), status)
                    )
                except Exception:
                    pass
        await db.commit()

        db.row_factory = aiosqlite.Row
        cursor3 = await db.execute(
            "SELECT * FROM students WHERE telegram_id = ?", (telegram_id,)
        )
        return dict(await cursor3.fetchone())


async def get_student(telegram_id: int):
    """O'quvchini telegram_id bo'yicha topish."""
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM students WHERE telegram_id = ?", (telegram_id,)
        )
        row = await cursor.fetchone()
        return dict(row) if row else None


async def get_student_by_id(student_id: int):
    """O'quvchini id bo'yicha topish."""
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM students WHERE id = ?", (student_id,)
        )
        row = await cursor.fetchone()
        return dict(row) if row else None


async def get_all_students():
    """Barcha o'quvchilarni olish."""
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("SELECT * FROM students WHERE is_active = 1 ORDER BY created_at DESC")
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def update_student_coins(student_id: int, amount: int, reason: str):
    """O'quvchi coinlarini yangilash va tranzaksiya yozish."""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "UPDATE students SET coins = coins + ? WHERE id = ?",
            (amount, student_id)
        )
        await db.execute(
            "INSERT INTO coin_transactions (student_id, amount, reason) VALUES (?, ?, ?)",
            (student_id, amount, reason)
        )
        await db.commit()

        # Yangilangan coinni qaytarish
        cursor = await db.execute("SELECT coins FROM students WHERE id = ?", (student_id,))
        row = await cursor.fetchone()
        return row[0] if row else 0


# ═══════════════════════════════════════════════
#  DAVOMAT FUNKSIYALARI
# ═══════════════════════════════════════════════

async def get_attendance_stats(student_id: int):
    """Joriy oy uchun davomat statistikasini olish."""
    async with aiosqlite.connect(DB_NAME) as db:
        today = date.today()
        month_start = today.replace(day=1).isoformat()

        cursor_present = await db.execute(
            "SELECT COUNT(*) FROM attendance WHERE student_id = ? AND date >= ? AND status = 'present'",
            (student_id, month_start)
        )
        present = (await cursor_present.fetchone())[0]

        cursor_absent = await db.execute(
            "SELECT COUNT(*) FROM attendance WHERE student_id = ? AND date >= ? AND status = 'absent'",
            (student_id, month_start)
        )
        absent = (await cursor_absent.fetchone())[0]

        total = present + absent
        percentage = round((present / total * 100), 1) if total > 0 else 0

        return {
            "present": present,
            "absent": absent,
            "total": total,
            "percentage": percentage
        }


# ═══════════════════════════════════════════════
#  COIN TRANZAKSIYALARI
# ═══════════════════════════════════════════════

async def get_coin_transactions(student_id: int, limit: int = 5):
    """So'nggi coin tranzaksiyalarini olish."""
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM coin_transactions WHERE student_id = ? ORDER BY created_at DESC LIMIT ?",
            (student_id, limit)
        )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


# ═══════════════════════════════════════════════
#  MARKET FUNKSIYALARI
# ═══════════════════════════════════════════════

async def get_market_products(category: str = None):
    """Market mahsulotlarini olish (ixtiyoriy kategoriya filter)."""
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        if category and category != "all":
            cursor = await db.execute(
                "SELECT * FROM market_products WHERE is_active = 1 AND category = ? AND stock > 0 ORDER BY coin_price",
                (category,)
            )
        else:
            cursor = await db.execute(
                "SELECT * FROM market_products WHERE is_active = 1 AND stock > 0 ORDER BY coin_price"
            )
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_market_product(product_id: int):
    """Bitta market mahsulotini olish."""
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM market_products WHERE id = ?", (product_id,)
        )
        row = await cursor.fetchone()
        return dict(row) if row else None


async def create_market_product(name, emoji, category, coin_price, stock, description):
    """Yangi market mahsulotini qo'shish."""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            """INSERT INTO market_products (name, emoji, category, coin_price, stock, description)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (name, emoji, category, coin_price, stock, description)
        )
        await db.commit()


async def delete_market_product(product_id: int):
    """Market mahsulotini o'chirish (soft delete)."""
    async with aiosqlite.connect(DB_NAME) as db:
        await db.execute(
            "UPDATE market_products SET is_active = 0 WHERE id = ?", (product_id,)
        )
        await db.commit()


# ═══════════════════════════════════════════════
#  BUYURTMA FUNKSIYALARI
# ═══════════════════════════════════════════════

async def create_market_order(student_id: int, product_id: int, coin_amount: int):
    """Yangi market buyurtmasini yaratish."""
    async with aiosqlite.connect(DB_NAME) as db:
        cursor = await db.execute(
            """INSERT INTO market_orders (student_id, product_id, coin_amount, status)
               VALUES (?, ?, ?, 'pending')""",
            (student_id, product_id, coin_amount)
        )
        await db.commit()
        return cursor.lastrowid


async def get_pending_orders():
    """Kutilayotgan buyurtmalarni olish."""
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("""
            SELECT mo.*, s.full_name, s.telegram_id, mp.name as product_name, mp.emoji as product_emoji
            FROM market_orders mo
            JOIN students s ON mo.student_id = s.id
            JOIN market_products mp ON mo.product_id = mp.id
            WHERE mo.status = 'pending'
            ORDER BY mo.created_at DESC
        """)
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_all_orders(limit: int = 20):
    """Barcha buyurtmalarni olish."""
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("""
            SELECT mo.*, s.full_name, s.telegram_id, mp.name as product_name, mp.emoji as product_emoji
            FROM market_orders mo
            JOIN students s ON mo.student_id = s.id
            JOIN market_products mp ON mo.product_id = mp.id
            ORDER BY mo.created_at DESC
            LIMIT ?
        """, (limit,))
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def get_student_orders(student_id: int):
    """O'quvchining buyurtmalarini olish."""
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute("""
            SELECT mo.*, mp.name as product_name, mp.emoji as product_emoji
            FROM market_orders mo
            JOIN market_products mp ON mo.product_id = mp.id
            WHERE mo.student_id = ?
            ORDER BY mo.created_at DESC
            LIMIT 10
        """, (student_id,))
        rows = await cursor.fetchall()
        return [dict(r) for r in rows]


async def approve_order(order_id: int):
    """Buyurtmani tasdiqlash."""
    async with aiosqlite.connect(DB_NAME) as db:
        now = datetime.now().isoformat()
        await db.execute(
            "UPDATE market_orders SET status = 'approved', updated_at = ? WHERE id = ?",
            (now, order_id)
        )
        # Stokni kamaytirish
        cursor = await db.execute(
            "SELECT product_id FROM market_orders WHERE id = ?", (order_id,)
        )
        row = await cursor.fetchone()
        if row:
            await db.execute(
                "UPDATE market_products SET stock = stock - 1 WHERE id = ? AND stock > 0",
                (row[0],)
            )
        await db.commit()


async def reject_order(order_id: int):
    """Buyurtmani rad etish va coinlarni qaytarish."""
    async with aiosqlite.connect(DB_NAME) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM market_orders WHERE id = ?", (order_id,)
        )
        order = await cursor.fetchone()
        if not order:
            return None
        order = dict(order)

        now = datetime.now().isoformat()
        await db.execute(
            "UPDATE market_orders SET status = 'rejected', updated_at = ? WHERE id = ?",
            (now, order_id)
        )
        # Coinlarni qaytarish
        await db.execute(
            "UPDATE students SET coins = coins + ? WHERE id = ?",
            (order["coin_amount"], order["student_id"])
        )
        await db.execute(
            "INSERT INTO coin_transactions (student_id, amount, reason) VALUES (?, ?, ?)",
            (order["student_id"], order["coin_amount"], "🔄 Buyurtma rad etildi — coin qaytarildi")
        )
        await db.commit()
        return order


# ═══════════════════════════════════════════════
#  STATISTIKA (ADMIN)
# ═══════════════════════════════════════════════

async def get_stats():
    """Umumiy statistikani olish."""
    async with aiosqlite.connect(DB_NAME) as db:
        c1 = await db.execute("SELECT COUNT(*) FROM students WHERE is_active = 1")
        students_count = (await c1.fetchone())[0]

        c2 = await db.execute("SELECT COALESCE(SUM(coins), 0) FROM students")
        total_coins = (await c2.fetchone())[0]

        c3 = await db.execute("SELECT COUNT(*) FROM market_products WHERE is_active = 1")
        products_count = (await c3.fetchone())[0]

        c4 = await db.execute("SELECT COUNT(*) FROM market_orders WHERE status = 'pending'")
        pending_orders = (await c4.fetchone())[0]

        c5 = await db.execute("SELECT COUNT(*) FROM market_orders WHERE status = 'approved'")
        approved_orders = (await c5.fetchone())[0]

        c6 = await db.execute("SELECT COUNT(*) FROM market_orders")
        total_orders = (await c6.fetchone())[0]

        return {
            "students": students_count,
            "total_coins": total_coins,
            "products": products_count,
            "pending_orders": pending_orders,
            "approved_orders": approved_orders,
            "total_orders": total_orders,
        }
