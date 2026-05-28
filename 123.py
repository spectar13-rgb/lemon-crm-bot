import re
import sqlite3
from datetime import datetime

from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    MessageHandler,
    CommandHandler,
    ContextTypes,
    filters,
)

# =========================================
# TOKEN
# =========================================

TOKEN = "8947983672:AAERZac4vqmZtOOQBCtErlxHNNtGiquoK0k"

# =========================================
# DATABASE
# =========================================

conn = sqlite3.connect("deliveries.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS deliveries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT,
    place TEXT,
    product TEXT,
    qty INTEGER,
    user_name TEXT
)
""")

conn.commit()

# =========================================
# PRODUCTS
# =========================================

PRODUCTS = [
    "колд",
    "лаванда",
    "клубника",
    "кокос",
]

# =========================================
# PLACES
# =========================================

PLACES = [
    "зои",
    "розе",
    "невинный",
]

# =========================================
# MENU
# =========================================

menu = ReplyKeyboardMarkup(
    [
        ["📊 Статистика", "📅 Месяц"],
        ["ℹ️ Помощь"],
    ],
    resize_keyboard=True
)

# =========================================
# PARSER
# =========================================

def parse_message(text):

    text_lower = text.lower()

    qty_match = re.search(r"(\d+)", text_lower)

    if not qty_match:
        return None

    qty = int(qty_match.group(1))

    product = "Неизвестно"

    for p in PRODUCTS:

        if p in text_lower:
            product = p
            break

    place = "Не указано"

    words = text_lower.split()

    for word in words:

        if word in PLACES:
            place = word
            break

    return {
        "qty": qty,
        "product": product,
        "place": place
    }

# =========================================
# START
# =========================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    text = (
        "━━━━━━━━━━━━━━\n"
        "🥤 LEMON CRM\n"
        "━━━━━━━━━━━━━━\n\n"
        "Добро пожаловать.\n\n"
        "Пример поставки:\n"
        "Зои Лаванда 18\n\n"
        "Используйте кнопки ниже 👇"
    )

    await update.message.reply_text(
        text,
        reply_markup=menu
    )

# =========================================
# HELP
# =========================================

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):

    text = (
        "━━━━━━━━━━━━━━\n"
        "ℹ️ ПОМОЩЬ\n"
        "━━━━━━━━━━━━━━\n\n"
        "Пример:\n"
        "Зои Лаванда 18\n\n"
        "Команды:\n"
        "/stats\n"
        "/month"
    )

    await update.message.reply_text(text)

# =========================================
# SAVE DELIVERY
# =========================================

async def save_delivery(update: Update, data):

    cursor.execute("""
    INSERT INTO deliveries
    (date, place, product, qty, user_name)
    VALUES (?, ?, ?, ?, ?)
    """, (
        datetime.now().strftime("%Y-%m-%d %H:%M"),
        data["place"],
        data["product"],
        data["qty"],
        update.message.from_user.full_name
    ))

    conn.commit()

# =========================================
# STATS
# =========================================

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):

    cursor.execute("""
    SELECT place, product, SUM(qty)
    FROM deliveries
    GROUP BY place, product
    ORDER BY place
    """)

    rows = cursor.fetchall()

    if not rows:

        await update.message.reply_text(
            "Нет данных"
        )

        return

    text = (
        "━━━━━━━━━━━━━━\n"
        "📊 СТАТИСТИКА\n"
        "━━━━━━━━━━━━━━"
    )

    current_place = ""
    total = 0

    for row in rows:

        place = row[0]
        product = row[1]
        qty = row[2]

        total += qty

        if current_place != place:

            current_place = place

            text += f"\n\n🏪 {place.upper()}\n"

        text += f"   🥤 {product.title()} — {qty}\n"

    text += (
        "\n━━━━━━━━━━━━━━\n"
        f"📦 ОБЩИЙ ИТОГ: {total}\n"
        "━━━━━━━━━━━━━━"
    )

    await update.message.reply_text(text)

# =========================================
# MONTH STATS
# =========================================

async def month_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):

    current_month = datetime.now().strftime("%Y-%m")

    cursor.execute("""
    SELECT place, product, SUM(qty)
    FROM deliveries
    WHERE date LIKE ?
    GROUP BY place, product
    ORDER BY place
    """, (f"{current_month}%",))

    rows = cursor.fetchall()

    if not rows:

        await update.message.reply_text(
            "За месяц поставок нет"
        )

        return

    text = (
        "━━━━━━━━━━━━━━\n"
        "📅 СТАТИСТИКА ЗА МЕСЯЦ\n"
        "━━━━━━━━━━━━━━"
    )

    current_place = ""
    total = 0

    for row in rows:

        place = row[0]
        product = row[1]
        qty = row[2]

        total += qty

        if current_place != place:

            current_place = place

            text += f"\n\n🏪 {place.upper()}\n"

        text += f"   🥤 {product.title()} — {qty}\n"

    text += (
        "\n━━━━━━━━━━━━━━\n"
        f"📦 ИТОГ ЗА МЕСЯЦ: {total}\n"
        "━━━━━━━━━━━━━━"
    )

    await update.message.reply_text(text)

# =========================================
# HANDLE MESSAGE
# =========================================

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):

    if not update.message:
        return

    text = update.message.text

    # -----------------------------
    # BUTTONS
    # -----------------------------

    if text == "📊 Статистика":

        await stats(update, context)
        return

    if text == "📅 Месяц":

        await month_stats(update, context)
        return

    if text == "ℹ️ Помощь":

        await help_command(update, context)
        return

    # -----------------------------
    # DELIVERY
    # -----------------------------

    data = parse_message(text)

    if not data:
        return

    await save_delivery(update, data)

    beautiful_text = (
        "━━━━━━━━━━━━━━\n"
        "📦 НОВАЯ ПОСТАВКА\n"
        "━━━━━━━━━━━━━━\n\n"
        f"🏪 Заведение: {data['place'].title()}\n"
        f"🥤 Напиток: {data['product'].title()}\n"
        f"📦 Количество: {data['qty']}\n"
        f"🕒 Время: {datetime.now().strftime('%d.%m %H:%M')}\n\n"
        "━━━━━━━━━━━━━━"
    )

    await update.message.reply_text(
        beautiful_text
    )

# =========================================
# RUN
# =========================================

app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("stats", stats))
app.add_handler(CommandHandler("month", month_stats))
app.add_handler(CommandHandler("help", help_command))

app.add_handler(
    MessageHandler(filters.TEXT, handle_message)
)

print("Бот запущен")

app.run_polling()
