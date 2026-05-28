import sqlite3
from datetime import datetime

from telegram import (
    Update,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

from openpyxl import Workbook

# ==================================================
# TOKEN
# ==================================================

TOKEN = "8947983672:AAHJRrgMwtNX3fbF366j1BeslpVmtJltcRk"

# ==================================================
# DATABASE
# ==================================================

conn = sqlite3.connect(
    "deliveries.db",
    check_same_thread=False
)

cursor = conn.cursor()

# --------------------------------------------------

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

# --------------------------------------------------

cursor.execute("""
CREATE TABLE IF NOT EXISTS stock (
    product TEXT PRIMARY KEY,
    qty INTEGER
)
""")

conn.commit()

# ==================================================
# PRODUCTS
# ==================================================

PRODUCTS = [
    "Лаванда",
    "Кокос",
    "Колд",
    "Клубника",
]

# ==================================================
# PLACES
# ==================================================

PLACES = [
    "Зои",
    "Розе",
    "Невинный",
]

# ==================================================
# STATES
# ==================================================

PLACE, PRODUCT, QTY = range(3)

# ==================================================
# MENU
# ==================================================

main_menu = ReplyKeyboardMarkup(
    [
        ["📦 Поставка"],
        ["📊 Статистика", "📅 Сегодня"],
        ["📄 Excel отчет", "📦 Остатки"],
        ["❌ Отменить поставку"],
        ["ℹ️ Помощь"],
    ],
    resize_keyboard=True
)

# ==================================================
# START
# ==================================================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    text = (
        "━━━━━━━━━━━━━━\n"
        "🥤 LEMON CRM PRO\n"
        "━━━━━━━━━━━━━━\n\n"
        "Добро пожаловать 👋\n\n"
        "Выберите действие:"
    )

    await update.message.reply_text(
        text,
        reply_markup=main_menu
    )

# ==================================================
# HELP
# ==================================================

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):

    text = (
        "ℹ️ ПОМОЩЬ\n\n"
        "📦 Поставка — добавить поставку\n"
        "📊 Статистика — общая статистика\n"
        "📅 Сегодня — статистика за сегодня\n"
        "📄 Excel отчет — выгрузка Excel\n"
        "📦 Остатки — остатки склада\n"
        "❌ Отменить поставку — удалить последнюю"
    )

    await update.message.reply_text(text)

# ==================================================
# DELIVERY START
# ==================================================

async def delivery_start(update: Update, context: ContextTypes.DEFAULT_TYPE):

    keyboard = []

    for place in PLACES:
        keyboard.append([f"🏪 {place}"])

    markup = ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True
    )

    await update.message.reply_text(
        "Выберите заведение:",
        reply_markup=markup
    )

    return PLACE

# ==================================================
# SELECT PLACE
# ==================================================

async def select_place(update: Update, context: ContextTypes.DEFAULT_TYPE):

    place = update.message.text.replace("🏪 ", "")

    context.user_data["place"] = place

    keyboard = []

    for product in PRODUCTS:
        keyboard.append([f"🥤 {product}"])

    markup = ReplyKeyboardMarkup(
        keyboard,
        resize_keyboard=True
    )

    await update.message.reply_text(
        "Выберите напиток:",
        reply_markup=markup
    )

    return PRODUCT

# ==================================================
# SELECT PRODUCT
# ==================================================

async def select_product(update: Update, context: ContextTypes.DEFAULT_TYPE):

    product = update.message.text.replace("🥤 ", "")

    context.user_data["product"] = product

    await update.message.reply_text(
        "Введите количество:",
        reply_markup=ReplyKeyboardRemove()
    )

    return QTY

# ==================================================
# SAVE DELIVERY
# ==================================================

async def save_delivery(update: Update, context: ContextTypes.DEFAULT_TYPE):

    qty_text = update.message.text

    if not qty_text.isdigit():

        await update.message.reply_text(
            "Введите число"
        )

        return QTY

    qty = int(qty_text)

    place = context.user_data["place"]
    product = context.user_data["product"]

    current_time = datetime.now()

    # --------------------------------------------------

    cursor.execute("""
    INSERT INTO deliveries
    (date, place, product, qty, user_name)
    VALUES (?, ?, ?, ?, ?)
    """, (
        current_time.strftime("%Y-%m-%d %H:%M"),
        place,
        product,
        qty,
        update.message.from_user.full_name
    ))

    # --------------------------------------------------

    cursor.execute("""
    SELECT qty
    FROM stock
    WHERE product=?
    """, (product,))

    row = cursor.fetchone()

    if row:

        new_qty = row[0] - qty

        cursor.execute("""
        UPDATE stock
        SET qty=?
        WHERE product=?
        """, (
            new_qty,
            product
        ))

    else:

        cursor.execute("""
        INSERT INTO stock
        (product, qty)
        VALUES (?, ?)
        """, (
            product,
            -qty
        ))

    conn.commit()

    # --------------------------------------------------

    cursor.execute("""
    SELECT qty
    FROM stock
    WHERE product=?
    """, (product,))

    stock_qty = cursor.fetchone()[0]

    if stock_qty <= 5:

        await update.message.reply_text(
            f"⚠️ {product} заканчивается\n"
            f"Остаток: {stock_qty}"
        )

    # --------------------------------------------------

    text = (
        "━━━━━━━━━━━━━━\n"
        "📦 ПОСТАВКА СОХРАНЕНА\n"
        "━━━━━━━━━━━━━━\n\n"
        f"🏪 Заведение: {place}\n"
        f"🥤 Напиток: {product}\n"
        f"📦 Количество: {qty}\n"
        f"📅 {current_time.strftime('%d.%m.%Y')}\n"
        f"🕒 {current_time.strftime('%H:%M')}"
    )

    await update.message.reply_text(
        text,
        reply_markup=main_menu
    )

    return ConversationHandler.END

# ==================================================
# STATS
# ==================================================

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

    text = "📊 СТАТИСТИКА\n\n"

    current_place = ""

    total = 0

    for row in rows:

        place = row[0]
        product = row[1]
        qty = row[2]

        total += qty

        if current_place != place:

            current_place = place

            text += f"\n🏪 {place}\n"

        text += f"   🥤 {product} — {qty}\n"

    text += f"\n📦 ОБЩИЙ ИТОГ: {total}"

    await update.message.reply_text(text)

# ==================================================
# TODAY
# ==================================================

async def today_stats(update: Update, context: ContextTypes.DEFAULT_TYPE):

    today = datetime.now().strftime("%Y-%m-%d")

    cursor.execute("""
    SELECT place, product, SUM(qty)
    FROM deliveries
    WHERE date LIKE ?
    GROUP BY place, product
    """, (f"{today}%",))

    rows = cursor.fetchall()

    if not rows:

        await update.message.reply_text(
            "Сегодня поставок нет"
        )

        return

    text = "📅 СЕГОДНЯ\n\n"

    for row in rows:

        text += (
            f"🏪 {row[0]}\n"
            f"🥤 {row[1]} — {row[2]}\n\n"
        )

    await update.message.reply_text(text)

# ==================================================
# STOCK
# ==================================================

async def stock(update: Update, context: ContextTypes.DEFAULT_TYPE):

    cursor.execute("""
    SELECT product, qty
    FROM stock
    """)

    rows = cursor.fetchall()

    if not rows:

        await update.message.reply_text(
            "Склад пуст"
        )

        return

    text = "📦 ОСТАТКИ СКЛАДА\n\n"

    for row in rows:

        product = row[0]
        qty = row[1]

        icon = "🟢"

        if qty <= 20:
            icon = "🟡"

        if qty <= 5:
            icon = "🔴"

        text += f"{icon} {product} — {qty}\n"

    await update.message.reply_text(text)

# ==================================================
# DELETE LAST
# ==================================================

async def delete_last(update: Update, context: ContextTypes.DEFAULT_TYPE):

    cursor.execute("""
    SELECT id
    FROM deliveries
    ORDER BY id DESC
    LIMIT 1
    """)

    row = cursor.fetchone()

    if not row:

        await update.message.reply_text(
            "Нет поставок"
        )

        return

    cursor.execute("""
    DELETE FROM deliveries
    WHERE id=?
    """, (row[0],))

    conn.commit()

    await update.message.reply_text(
        "❌ Последняя поставка удалена"
    )

# ==================================================
# EXCEL REPORT
# ==================================================

async def excel_report(update: Update, context: ContextTypes.DEFAULT_TYPE):

    cursor.execute("""
    SELECT date, place, product, qty, user_name
    FROM deliveries
    ORDER BY id DESC
    """)

    rows = cursor.fetchall()

    if not rows:

        await update.message.reply_text(
            "Нет данных"
        )

        return

    wb = Workbook()

    ws = wb.active

    ws.title = "Поставки"

    ws.append([
        "Дата",
        "Заведение",
        "Напиток",
        "Количество",
        "Сотрудник"
    ])

    for row in rows:
        ws.append(row)

    filename = "report.xlsx"

    wb.save(filename)

    await update.message.reply_document(
        document=open(filename, "rb")
    )

# ==================================================
# APP
# ==================================================

app = ApplicationBuilder().token(TOKEN).build()

# ==================================================
# DELIVERY HANDLER
# ==================================================

delivery_handler = ConversationHandler(

    entry_points=[
        MessageHandler(
            filters.Regex("^📦 Поставка$"),
            delivery_start
        )
    ],

    states={

        PLACE: [
            MessageHandler(
                filters.Regex("^🏪"),
                select_place
            )
        ],

        PRODUCT: [
            MessageHandler(
                filters.Regex("^🥤"),
                select_product
            )
        ],

        QTY: [
            MessageHandler(
                filters.TEXT & ~filters.COMMAND,
                save_delivery
            )
        ],
    },

    fallbacks=[],
)

app.add_handler(delivery_handler)

# ==================================================
# BUTTONS
# ==================================================

app.add_handler(
    MessageHandler(
        filters.Regex("^📊 Статистика$"),
        stats
    )
)

app.add_handler(
    MessageHandler(
        filters.Regex("^📅 Сегодня$"),
        today_stats
    )
)

app.add_handler(
    MessageHandler(
        filters.Regex("^📦 Остатки$"),
        stock
    )
)

app.add_handler(
    MessageHandler(
        filters.Regex("^📄 Excel отчет$"),
        excel_report
    )
)

app.add_handler(
    MessageHandler(
        filters.Regex("^❌ Отменить поставку$"),
        delete_last
    )
)

app.add_handler(
    MessageHandler(
        filters.Regex("^ℹ️ Помощь$"),
        help_command
    )
)

# ==================================================
# COMMANDS
# ==================================================

app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("help", help_command))

# ==================================================
# RUN
# ==================================================

print("LEMON CRM PRO запущен")

app.run_polling()
