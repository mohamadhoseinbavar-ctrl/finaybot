import telebot
import sqlite3
from telebot import types
from flask import Flask
import threading

# ======================
# TOKEN
# ======================
TOKEN = "8719720635:AAFqc91VNdFtOszkWE_E4Ztkinvv5DfNHds"
bot = telebot.TeleBot(TOKEN)

# ======================
# ADMIN ID
# ======================
ADMIN_IDS = [1652743707]

# ======================
# DATABASE
# ======================
conn = sqlite3.connect("bot.db", check_same_thread=False)
cursor = conn.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    has_received INTEGER DEFAULT 0
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS configs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    config TEXT,
    used INTEGER DEFAULT 0
)
""")

conn.commit()

# ======================
# FLASK (KEEP ALIVE)
# ======================
app = Flask(__name__)

@app.route('/')
def home():
    return "Bot is alive"

def run_flask():
    app.run(host="0.0.0.0", port=10000)

threading.Thread(target=run_flask).start()

# ======================
# START
# ======================
@bot.message_handler(commands=['start'])
def start(message):
    user_id = message.chat.id

    cursor.execute("INSERT OR IGNORE INTO users (user_id) VALUES (?)", (user_id,))
    conn.commit()

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("📦 دریافت کانفیگ")

    if user_id in ADMIN_IDS:
        markup.add("⚙️ پنل ادمین")

    bot.send_message(user_id, "خوش آمدی 👇", reply_markup=markup)


# ======================
# GET CONFIG
# ======================
@bot.message_handler(func=lambda m: m.text == "📦 دریافت کانفیگ")
def get_config(message):
    user_id = message.chat.id

    cursor.execute("SELECT has_received FROM users WHERE user_id=?", (user_id,))
    res = cursor.fetchone()

    if res and res[0] == 1:
        bot.send_message(user_id, "❌ شما قبلاً کانفیگ گرفتی")
        return

    cursor.execute("SELECT id, config FROM configs WHERE used=0 LIMIT 1")
    cfg = cursor.fetchone()

    if not cfg:
        bot.send_message(user_id, "❌ کانفیگ موجود نیست")
        return

    cfg_id, cfg_text = cfg

    bot.send_message(user_id, f"✅ کانفیگ شما:\n\n{cfg_text}")

    cursor.execute("UPDATE configs SET used=1 WHERE id=?", (cfg_id,))
    cursor.execute("UPDATE users SET has_received=1 WHERE user_id=?", (user_id,))

    with open("old_configs.txt", "a", encoding="utf-8") as f:
        f.write(cfg_text + "\n")

    conn.commit()


# ======================
# ADMIN PANEL
# ======================
@bot.message_handler(func=lambda m: m.text == "⚙️ پنل ادمین")
def admin_panel(message):
    if message.chat.id not in ADMIN_IDS:
        return

    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add("➕ افزودن کانفیگ")
    markup.add("🔓 آزادسازی همه", "🔓 آزادسازی کاربر")
    markup.add("📢 ارسال همگانی")

    bot.send_message(message.chat.id, "پنل ادمین 👇", reply_markup=markup)


# ======================
# ADD CONFIG
# ======================
@bot.message_handler(func=lambda m: m.text == "➕ افزودن کانفیگ")
def add_config(message):
    if message.chat.id not in ADMIN_IDS:
        return

    msg = bot.send_message(message.chat.id, "کانفیگ رو بفرست 👇")
    bot.register_next_step_handler(msg, save_config)


def save_config(message):
    cursor.execute("INSERT INTO configs (config, used) VALUES (?, ?)",
                   (message.text, 0))
    conn.commit()
    bot.send_message(message.chat.id, "✅ اضافه شد")


# ======================
# UNLOCK ALL
# ======================
@bot.message_handler(func=lambda m: m.text == "🔓 آزادسازی همه")
def unlock_all(message):
    if message.chat.id not in ADMIN_IDS:
        return

    cursor.execute("UPDATE users SET has_received=0")
    conn.commit()

    bot.send_message(message.chat.id, "✅ همه کاربران آزاد شدند")


# ======================
# UNLOCK USER
# ======================
@bot.message_handler(func=lambda m: m.text == "🔓 آزادسازی کاربر")
def unlock_user(message):
    if message.chat.id not in ADMIN_IDS:
        return

    msg = bot.send_message(message.chat.id, "آیدی کاربر رو بفرست 👇")
    bot.register_next_step_handler(msg, do_unlock)


def do_unlock(message):
    try:
        uid = int(message.text)
        cursor.execute("UPDATE users SET has_received=0 WHERE user_id=?", (uid,))
        conn.commit()
        bot.send_message(message.chat.id, "✅ آزاد شد")
    except:
        bot.send_message(message.chat.id, "❌ آیدی اشتباه")


# ======================
# BROADCAST
# ======================
@bot.message_handler(func=lambda m: m.text == "📢 ارسال همگانی")
def broadcast(message):
    if message.chat.id not in ADMIN_IDS:
        return

    msg = bot.send_message(message.chat.id, "پیام رو بفرست 👇")
    bot.register_next_step_handler(msg, send_all)


def send_all(message):
    cursor.execute("SELECT user_id FROM users")
    users = cursor.fetchall()

    for u in users:
        try:
            bot.send_message(u[0], message.text)
        except:
            pass

    bot.send_message(message.chat.id, "✅ ارسال شد")


# ======================
# RUN BOT
# ======================
print("Bot is running...")
bot.infinity_polling(skip_pending=True)