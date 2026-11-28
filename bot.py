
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

# Render Web Service webhook sozlamalari
PORT = int(os.getenv("PORT", "10000"))
RENDER_EXTERNAL_HOSTNAME = os.getenv("RENDER_EXTERNAL_HOSTNAME")
WEBHOOK_PATH = os.getenv("WEBHOOK_PATH", "orderprobot-webhook").strip("/")
WEBHOOK_SECRET = os.getenv("WEBHOOK_SECRET")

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
