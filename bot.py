
import os
import sqlite3
import logging
from datetime import datetime

from dotenv import load_dotenv
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from telegram.ext import (
    Application,
    CommandHandler,
    CallbackQueryHandler,
    ConversationHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

# ==========================================
# SOZLAMALAR
# ==========================================

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
ADMIN_ID_VALUE = os.getenv("ADMIN_ID")
CHANNEL_ID_VALUE = os.getenv("CHANNEL_ID")
CHANNEL_LINK = os.getenv("CHANNEL_LINK")

ADMIN_USERNAME = "@UZX_207"
ADMIN_URL = "https://t.me/UZX_207"

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN .env faylida topilmadi!")

if not ADMIN_ID_VALUE:
    raise ValueError("ADMIN_ID .env faylida topilmadi!")

if not CHANNEL_ID_VALUE or not CHANNEL_LINK:
    raise ValueError("CHANNEL_ID yoki CHANNEL_LINK topilmadi!")

try:
    ADMIN_ID = int(ADMIN_ID_VALUE)
    CHANNEL_ID = int(CHANNEL_ID_VALUE)
except ValueError:
    raise ValueError("ADMIN_ID va CHANNEL_ID raqam bo‘lishi kerak!")

DB_NAME = "orders.db"

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)

DESCRIPTION, BUDGET, CONTACT, CONFIRM = range(4)

SERVICES = {
    "website": "🌐 Website yaratish",
    "telegram": "🤖 Telegram bot yaratish",
    "design": "🎨 Logo va dizayn",
    "other": "💻 Boshqa xizmatlar",
}


# ==========================================
# MA'LUMOTLAR BAZASI
# ==========================================

def init_db():
    conn = sqlite3.connect(DB_NAME)

    try:
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                username TEXT,
                service TEXT,
                description TEXT,
                budget TEXT,
                contact TEXT,
                status TEXT DEFAULT 'Yangi',
                created_at TEXT
            )
        """)

        cursor.execute("PRAGMA table_info(orders)")

        existing_columns = {
            row[1] for row in cursor.fetchall()
        }

        required_columns = {
            "user_id": "INTEGER",
            "username": "TEXT",
            "service": "TEXT",
            "description": "TEXT",
            "budget": "TEXT",
            "contact": "TEXT",
            "status": "TEXT DEFAULT 'Yangi'",
            "created_at": "TEXT",
        }

        for column, data_type in required_columns.items():
            if column not in existing_columns:
                cursor.execute(
                    f"ALTER TABLE orders ADD COLUMN {column} {data_type}"
                )

        conn.commit()

    finally:
        conn.close()


def save_order(user_id, username, service, description, budget, contact):
    conn = sqlite3.connect(DB_NAME)

    try:
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO orders (
                user_id,
                username,
                service,
                description,
                budget,
                contact,
                status,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            user_id,
            username,
            service,
            description,
            budget,
            contact,
            "Yangi",
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        ))

        order_id = cursor.lastrowid
        conn.commit()

        return order_id

    finally:
        conn.close()


# ==========================================
# OBUNANI TEKSHIRISH
# ==========================================

async def is_subscribed(user_id, context):
    try:
        member = await context.bot.get_chat_member(
            chat_id=CHANNEL_ID,
            user_id=user_id,
        )

        if member.status in (
            "creator",
            "administrator",
            "member",
        ):
            return True

        if member.status == "restricted" and member.is_member:
            return True

        return False

    except Exception:
        logger.exception("Obunani tekshirishda xatolik")
        return False


def subscription_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "📢 Kanalga obuna bo‘lish",
                url=CHANNEL_LINK,
            )
        ],
        [
            InlineKeyboardButton(
                "✅ Obunani tekshirish",
                callback_data="check_sub",
            )
        ],
    ])


async def show_subscription(update, context):
    text = (
        "🔒 BOTDAN FOYDALANISH UCHUN\n"
        "KANALGA OBUNA BO‘LING!\n\n"
        "1. Kanalga obuna bo‘ling.\n"
        "2. «Obunani tekshirish» tugmasini bosing.\n\n"
        "Shundan so‘ng botning barcha xizmatlari ochiladi."
    )

    if update.callback_query:
        await update.callback_query.edit_message_text(
            text,
            reply_markup=subscription_keyboard(),
        )
    else:
        await update.effective_message.reply_text(
            text,
            reply_markup=subscription_keyboard(),
        )


async def check_sub(update, context):
    query = update.callback_query

    if await is_subscribed(query.from_user.id, context):
        await query.answer()

        await query.edit_message_text(
            "✅ Obuna tasdiqlandi!\n\n"
            "OrderProBot xizmatlaridan foydalanishingiz mumkin.",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "🏠 Asosiy menyu",
                        callback_data="back_menu",
                    )
                ]
            ]),
        )

    else:
        await query.answer(
            "❌ Siz hali kanalga obuna bo‘lmagansiz!",
            show_alert=True,
        )


# ==========================================
# ASOSIY MENYU
# ==========================================

def main_menu_keyboard():
    return InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "🌐 Website yaratish",
                callback_data="service:website",
            )
        ],
        [
            InlineKeyboardButton(
                "🤖 Telegram bot yaratish",
                callback_data="service:telegram",
            )
        ],
        [
            InlineKeyboardButton(
                "🎨 Logo va dizayn",
                callback_data="service:design",
            )
        ],
        [
            InlineKeyboardButton(
                "💻 Boshqa xizmatlar",
                callback_data="service:other",
            )
        ],
        [
            InlineKeyboardButton(
                "📦 Mening buyurtmalarim",
                callback_data="my_orders",
            )
        ],
        [
            InlineKeyboardButton(
                "👨‍💻 Admin bilan bog‘lanish",
                callback_data="contact_admin",
            )
        ],
    ])


async def show_menu(update, context):
    text = (
        "🏢 ORDERPRO BOT\n\n"
        "Xush kelibsiz!\n\n"
        "Kerakli xizmatni tanlang:"
    )

    if update.callback_query:
        await update.callback_query.edit_message_text(
            text,
            reply_markup=main_menu_keyboard(),
        )
    else:
        await update.effective_message.reply_text(
            text,
            reply_markup=main_menu_keyboard(),
        )


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()

    if not await is_subscribed(update.effective_user.id, context):
        await show_subscription(update, context)
        return

    await show_menu(update, context)


async def show_main_menu(update, context):
    query = update.callback_query

    if not await is_subscribed(query.from_user.id, context):
        await query.answer(
            "❌ Avval kanalga obuna bo‘ling!",
            show_alert=True,
        )
        await show_subscription(update, context)
        return

    await query.answer()
    context.user_data.clear()

    await show_menu(update, context)


# ==========================================
# BUYURTMA BOSHLASH
# ==========================================

async def choose_service(update, context):
    query = update.callback_query

    if not await is_subscribed(query.from_user.id, context):
        await query.answer(
            "❌ Avval kanalga obuna bo‘ling!",
            show_alert=True,
        )
        await show_subscription(update, context)
        return ConversationHandler.END

    await query.answer()

    service_key = query.data.split(":", 1)[1]
    service_name = SERVICES.get(service_key)

    if not service_name:
        await query.edit_message_text("Xizmat topilmadi.")
        return ConversationHandler.END

    context.user_data.clear()
    context.user_data["service"] = service_name

    await query.edit_message_text(
        f"📦 Tanlangan xizmat: {service_name}\n\n"
        "Buyurtmangiz haqida batafsil yozing.\n\n"
        "Masalan: qanday sayt yoki dizayn kerak?\n\n"
        "Bekor qilish uchun /cancel yuboring."
    )

    return DESCRIPTION


async def get_description(update, context):
    description = update.message.text.strip()

    if not description:
        await update.message.reply_text("Iltimos, tavsif yozing.")
        return DESCRIPTION

    context.user_data["description"] = description

    await update.message.reply_text(
        "💰 Buyurtmangiz uchun budjetni kiriting.\n\n"
        "Masalan: 300 000 so‘m\n"
        "Yoki: Kelishiladi"
    )

    return BUDGET


async def get_budget(update, context):
    budget = update.message.text.strip()

    if not budget:
        await update.message.reply_text("Iltimos, budjetni kiriting.")
        return BUDGET

    context.user_data["budget"] = budget

    await update.message.reply_text(
        "📱 Siz bilan bog‘lanish uchun Telegram username "
        "yoki telefon raqamingizni yuboring.\n\n"
        "Masalan: @username"
    )

    return CONTACT


async def get_contact(update, context):
    contact = update.message.text.strip()

    if not contact:
        await update.message.reply_text("Iltimos, aloqa ma'lumotini kiriting.")
        return CONTACT

    context.user_data["contact"] = contact

    keyboard = InlineKeyboardMarkup([
        [
            InlineKeyboardButton(
                "✅ Buyurtmani tasdiqlash",
                callback_data="confirm",
            )
        ],
        [
            InlineKeyboardButton(
                "❌ Bekor qilish",
                callback_data="cancel",
            )
        ],
    ])

    await update.message.reply_text(
        "📋 BUYURTMA MA'LUMOTLARI\n\n"
        f"🛠 Xizmat: {context.user_data['service']}\n"
        f"📝 Tavsif: {context.user_data['description']}\n"
        f"💰 Budjet: {context.user_data['budget']}\n"
        f"📱 Aloqa: {context.user_data['contact']}\n\n"
        "Ma'lumotlar to‘g‘rimi?",
        reply_markup=keyboard,
    )

    return CONFIRM


# ==========================================
# BUYURTMANI TASDIQLASH
# ==========================================

async def confirm_order(update, context):
    query = update.callback_query

    if not await is_subscribed(query.from_user.id, context):
        await query.answer(
            "❌ Avval kanalga obuna bo‘ling!",
            show_alert=True,
        )
        await show_subscription(update, context)
        return ConversationHandler.END

    data = context.user_data

    required = (
        "service",
        "description",
        "budget",
        "contact",
    )

    if not all(key in data for key in required):
        await query.answer(
            "Buyurtma ma'lumotlari topilmadi. Qaytadan boshlang.",
            show_alert=True,
        )
        context.user_data.clear()
        await show_menu(update, context)
        return ConversationHandler.END

    await query.answer()

    user = query.from_user
    username = f"@{user.username}" if user.username else "Username yo‘q"

    try:
        order_id = save_order(
            user_id=user.id,
            username=username,
            service=data["service"],
            description=data["description"],
            budget=data["budget"],
            contact=data["contact"],
        )

    except Exception:
        logger.exception("Buyurtmani bazaga saqlashda xatolik")

        await query.edit_message_text(
            "❌ Buyurtmani saqlashda xatolik yuz berdi.\n"
            "Iltimos, birozdan keyin qayta urinib ko‘ring."
        )

        return ConversationHandler.END

    admin_message = (
        f"🔔 YANGI BUYURTMA!\n\n"
        f"🆔 Buyurtma: #{order_id}\n"
        f"👤 Mijoz: {user.full_name}\n"
        f"📱 Username: {username}\n"
        f"🆔 User ID: {user.id}\n\n"
        f"🛠 Xizmat: {data['service']}\n"
        f"📝 Tavsif: {data['description']}\n"
        f"💰 Budjet: {data['budget']}\n"
        f"📞 Aloqa: {data['contact']}\n"
    )

    admin_notified = True

    try:
        await context.bot.send_message(
            chat_id=ADMIN_ID,
            text=admin_message,
        )

    except Exception:
        admin_notified = False
        logger.exception("Adminga xabar yuborilmadi")

    context.user_data.clear()

    result_text = (
        "✅ BUYURTMANGIZ QABUL QILINDI!\n\n"
        f"📦 Buyurtma raqami: #{order_id}\n\n"
        "Tez orada admin siz bilan bog‘lanadi."
    )

    if not admin_notified:
        result_text += (
            "\n\n⚠️ Buyurtma saqlandi, lekin adminga xabar "
            "yuborilmadi. Admin bilan bog‘lanishingiz mumkin."
        )

    await query.edit_message_text(
        result_text,
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "🏠 Asosiy menyu",
                    callback_data="back_menu",
                )
            ],
            [
                InlineKeyboardButton(
                    "👨‍💻 Admin bilan bog‘lanish",
                    callback_data="contact_admin",
                )
            ],
        ]),
    )

    return ConversationHandler.END


# ==========================================
# BUYURTMANI BEKOR QILISH
# ==========================================

async def cancel_order(update, context):
    context.user_data.clear()

    if update.callback_query:
        await update.callback_query.answer()

        await update.callback_query.edit_message_text(
            "❌ Buyurtma bekor qilindi.",
            reply_markup=InlineKeyboardMarkup([
                [
                    InlineKeyboardButton(
                        "🏠 Asosiy menyu",
                        callback_data="back_menu",
                    )
                ]
            ]),
        )

    else:
        await update.message.reply_text(
            "❌ Buyurtma bekor qilindi."
        )

    return ConversationHandler.END


# ==========================================
# ADMIN BILAN BOG'LANISH
# ==========================================

async def contact_admin(update, context):
    query = update.callback_query

    if not await is_subscribed(query.from_user.id, context):
        await query.answer(
            "❌ Avval kanalga obuna bo‘ling!",
            show_alert=True,
        )
        await show_subscription(update, context)
        return

    await query.answer()

    await query.edit_message_text(
        "👨‍💻 ADMIN BILAN BOG‘LANISH\n\n"
        "Savollaringiz yoki takliflaringiz bo‘lsa, "
        "adminimizga murojaat qiling.\n\n"
        f"📱 Admin: {ADMIN_USERNAME}\n\n"
        "👇 Quyidagi tugmani bosib yozishingiz mumkin.",
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "✉️ Adminga yozish",
                    url=ADMIN_URL,
                )
            ],
            [
                InlineKeyboardButton(
                    "🔙 Asosiy menyu",
                    callback_data="back_menu",
                )
            ],
        ]),
    )


# ==========================================
# MENING BUYURTMALARIM
# ==========================================

async def my_orders(update, context):
    query = update.callback_query

    if not await is_subscribed(query.from_user.id, context):
        await query.answer(
            "❌ Avval kanalga obuna bo‘ling!",
            show_alert=True,
        )
        await show_subscription(update, context)
        return

    await query.answer()

    conn = sqlite3.connect(DB_NAME)

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, service, budget, status, created_at
            FROM orders
            WHERE user_id = ?
            ORDER BY id DESC
            LIMIT 10
        """, (query.from_user.id,))

        orders = cursor.fetchall()

    finally:
        conn.close()

    if not orders:
        text = "📦 Sizda hali buyurtmalar mavjud emas."

    else:
        text = "📦 SIZNING BUYURTMALARINGIZ\n\n"

        for order in orders:
            text += (
                f"🆔 Buyurtma: #{order[0]}\n"
                f"🛠 Xizmat: {order[1] or 'Ko‘rsatilmagan'}\n"
                f"💰 Budjet: {order[2] or 'Ko‘rsatilmagan'}\n"
                f"📌 Holat: {order[3] or 'Yangi'}\n"
                f"📅 Sana: {order[4] or 'Ko‘rsatilmagan'}\n"
                "━━━━━━━━━━━━━━\n"
            )

    await query.edit_message_text(
        text,
        reply_markup=InlineKeyboardMarkup([
            [
                InlineKeyboardButton(
                    "🔙 Asosiy menyu",
                    callback_data="back_menu",
                )
            ]
        ]),
    )


# ==========================================
# ADMIN PANELI
# ==========================================

async def admin_panel(update, context):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text(
            "⛔ Siz admin emassiz."
        )
        return

    conn = sqlite3.connect(DB_NAME)

    try:
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM orders")
        total = cursor.fetchone()[0]

        cursor.execute(
            "SELECT COUNT(*) FROM orders WHERE status = 'Yangi'"
        )
        new_orders = cursor.fetchone()[0]

    finally:
        conn.close()

    await update.message.reply_text(
        "👨‍💻 ADMIN PANELI\n\n"
        f"📦 Jami buyurtmalar: {total}\n"
        f"🆕 Yangi buyurtmalar: {new_orders}\n\n"
        "Buyurtmalar ro‘yxati uchun /orders buyrug‘ini yuboring.\n"
        "Kanalni tekshirish uchun /checkchannel buyrug‘ini yuboring."
    )


async def admin_orders(update, context):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text(
            "⛔ Siz admin emassiz."
        )
        return

    conn = sqlite3.connect(DB_NAME)

    try:
        cursor = conn.cursor()

        cursor.execute("""
            SELECT id, username, service, budget, status, created_at
            FROM orders
            ORDER BY id DESC
            LIMIT 10
        """)

        orders = cursor.fetchall()

    finally:
        conn.close()

    if not orders:
        await update.message.reply_text(
            "Hozircha buyurtmalar yo‘q."
        )
        return

    text = "📦 OXIRGI BUYURTMALAR\n\n"

    for order in orders:
        text += (
            f"🆔 #{order[0]}\n"
            f"👤 {order[1] or 'Username yo‘q'}\n"
            f"🛠 {order[2] or 'Ko‘rsatilmagan'}\n"
            f"💰 {order[3] or 'Ko‘rsatilmagan'}\n"
            f"📌 {order[4] or 'Yangi'}\n"
            f"📅 {order[5] or 'Ko‘rsatilmagan'}\n"
            "━━━━━━━━━━━━━━\n"
        )

    await update.message.reply_text(text)


# ==========================================
# KANALNI TEKSHIRISH
# ==========================================

async def check_channel(update, context):
    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text(
            "⛔ Siz admin emassiz."
        )
        return

    try:
        chat = await context.bot.get_chat(CHANNEL_ID)

        member = await context.bot.get_chat_member(
            chat_id=CHANNEL_ID,
            user_id=context.bot.id,
        )

        await update.message.reply_text(
            "✅ KANAL SOZLAMALARI\n\n"
            f"📢 Kanal: {chat.title}\n"
            f"🆔 ID: {CHANNEL_ID}\n"
            f"🤖 Bot holati: {member.status}\n\n"
            "Kanal bilan aloqa muvaffaqiyatli."
        )

    except Exception:
        logger.exception("Kanalni tekshirishda xatolik")

        await update.message.reply_text(
            "❌ Kanalni tekshirishda xatolik yuz berdi.\n\n"
            "Bot kanalga administrator qilib qo‘shilganini va "
            "CHANNEL_ID to‘g‘riligini tekshiring."
        )


# ==========================================
# XATOLIKLARNI QAYD ETISH
# ==========================================

async def error_handler(update, context):
    error = context.error

    logger.error(
        "Botda xatolik yuz berdi: %s",
        error,
        exc_info=(
            type(error),
            error,
            error.__traceback__,
        ) if error else None,
    )


# ==========================================
# BOTNI ISHGA TUSHIRISH
# ==========================================

def main():
    init_db()

    app = Application.builder().token(BOT_TOKEN).build()

    order_conversation = ConversationHandler(
        entry_points=[
            CallbackQueryHandler(
                choose_service,
                pattern=r"^service:(website|telegram|design|other)$",
            )
        ],

        states={
            DESCRIPTION: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    get_description,
                )
            ],

            BUDGET: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    get_budget,
                )
            ],

            CONTACT: [
                MessageHandler(
                    filters.TEXT & ~filters.COMMAND,
                    get_contact,
                )
            ],

            CONFIRM: [
                CallbackQueryHandler(
                    confirm_order,
                    pattern=r"^confirm$",
                )
            ],
        },

        fallbacks=[
            CommandHandler("cancel", cancel_order),

            CallbackQueryHandler(
                cancel_order,
                pattern=r"^cancel$",
            ),
        ],

        per_message=False,
    )

    # Start
    app.add_handler(
        CommandHandler("start", start)
    )

    # Buyurtma jarayoni
    app.add_handler(order_conversation)

    # Obuna tekshirish
    app.add_handler(
        CallbackQueryHandler(
            check_sub,
            pattern=r"^check_sub$",
        )
    )

    # Admin bilan bog'lanish
    app.add_handler(
        CallbackQueryHandler(
            contact_admin,
            pattern=r"^contact_admin$",
        )
    )

    # Buyurtmalar tarixi
    app.add_handler(
        CallbackQueryHandler(
            my_orders,
            pattern=r"^my_orders$",
        )
    )

    # Asosiy menyu
    app.add_handler(
        CallbackQueryHandler(
            show_main_menu,
            pattern=r"^back_menu$",
        )
    )

    # Admin buyruqlari
    app.add_handler(
        CommandHandler("admin", admin_panel)
    )

    app.add_handler(
        CommandHandler("orders", admin_orders)
    )

    app.add_handler(
        CommandHandler("checkchannel", check_channel)
    )

    # Xatoliklarni qayd etish
    app.add_error_handler(error_handler)

    print("✅ OrderProBot ishga tushdi!")

    app.run_polling()


if __name__ == "__main__":
    main()
