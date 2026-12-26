import os
import threading

import requests
import telebot
from flask import Flask
from telebot.types import (ReplyKeyboardMarkup, ReplyKeyboardRemove,
                           InlineKeyboardMarkup, InlineKeyboardButton)

bot = telebot.TeleBot(os.environ["BOT_TOKEN"])
CHANNEL = os.environ["CHANNEL"]  # masalan: @kanalim
SITE = "https://modderff.netlify.app"
KEY_URL = SITE + "/.netlify/functions/generate-key"


def is_subscribed(user_id):
    try:
        member = bot.get_chat_member(CHANNEL, user_id)
        return member.status in ("creator", "administrator", "member")
    except Exception as e:
        print("Obunani tekshirishda xato:", e)
        return False


def main_keyboard():
    kb = ReplyKeyboardMarkup(resize_keyboard=True)
    kb.add("🌐 Saytga o'tish", "🔑 Kalit olish")
    return kb


def subscribe_keyboard():
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("📢 Kanalga obuna bo'lish",
                                url="https://t.me/" + CHANNEL.lstrip("@")))
    kb.add(InlineKeyboardButton("✅ Tekshirish", callback_data="check"))
    return kb


def ask_subscribe(chat_id):
    bot.send_message(chat_id, "Botdan foydalanish uchun kanalimizga obuna bo'ling:",
                     reply_markup=subscribe_keyboard())


def welcome(chat_id):
    bot.send_message(chat_id, "🔐 Kalit botiga xush kelibsiz!\nTugmani tanlang:",
                     reply_markup=main_keyboard())


@bot.callback_query_handler(func=lambda c: c.data == "check")
def check(call):
    if is_subscribed(call.from_user.id):
        bot.answer_callback_query(call.id, "✅ Rahmat!")
        welcome(call.message.chat.id)
    else:
        bot.answer_callback_query(call.id, "❌ Siz hali obuna bo'lmagansiz",
                                  show_alert=True)


def send_site(chat_id):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🌐 Saytni ochish", url=SITE))
    bot.send_message(chat_id, "Saytni ochish uchun bosing:", reply_markup=kb)


def send_key(chat_id):
    bot.send_chat_action(chat_id, "typing")
    try:
        r = requests.get(KEY_URL, timeout=10)
        r.raise_for_status()
        d = r.json()
        bot.send_message(
            chat_id,
            f"🔑 Kalitingiz:\n\n<code>{d['key']}</code>\n\n"
            f"Yaratilgan: {d['generatedAt']}\n"
            f"Amal qilish muddati: {d['expiresAt']}",
            parse_mode="HTML")
    except Exception as e:
        print("Kalit olishda xato:", e)
        bot.send_message(chat_id, "❌ Kalitni olib bo'lmadi. Keyinroq urinib ko'ring.")


@bot.message_handler(func=lambda m: True)
def handle(m):
    if m.chat.type != "private":
        return
    if not is_subscribed(m.from_user.id):
        bot.send_message(m.chat.id, "🔒", reply_markup=ReplyKeyboardRemove())
        ask_subscribe(m.chat.id)
    elif m.text == "🌐 Saytga o'tish":
        send_site(m.chat.id)
    elif m.text == "🔑 Kalit olish":
        send_key(m.chat.id)
    else:
        welcome(m.chat.id)


app = Flask(__name__)


@app.route("/")
def home():
    return "OK"


def run_web():
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))


if __name__ == "__main__":
    threading.Thread(target=run_web, daemon=True).start()
    bot.infinity_polling()
