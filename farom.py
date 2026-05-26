import asyncio
import sqlite3
from datetime import datetime

from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from aiogram.enums import ParseMode
from aiogram.client.default import DefaultBotProperties

TOKEN = "8670194406:AAFdPLuCVHm3uq0XdE1K_EovBTTZ7OAAVlg"

ADMINS = [6010451992]  # сюда свой Telegram ID
STICKER_ID = "CAACAgIAAxkBAAFKtQABahWwhmarIzAI4KvQrrNxCcDkY-QAAlxjAAIsLQABSFl3iiVgma4-OwQ"

bot = Bot(
    token=TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML)
)

dp = Dispatcher()

db = sqlite3.connect("rep.db")
cursor = db.cursor()

cursor.execute("""
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY,
    username TEXT,
    points INTEGER DEFAULT 0
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS limits (
    user_id INTEGER,
    date TEXT,
    count INTEGER,
    PRIMARY KEY (user_id, date)
)
""")

db.commit()


def add_points(user_id, username, amount):
    cursor.execute("INSERT OR IGNORE INTO users VALUES (?, ?, 0)", (user_id, username))
    cursor.execute("UPDATE users SET points = points + ?, username = ? WHERE user_id = ?",
                   (amount, username, user_id))
    db.commit()


@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer("Привет 👋\nПиши 'респект' или '+р' в ответ на сообщение")


@dp.message(Command("list"))
async def top(message: types.Message):
    cursor.execute("SELECT username, points FROM users ORDER BY points DESC LIMIT 10")
    data = cursor.fetchall()

    text = "🏆 Топ 10:\n\n"

    for i, (username, points) in enumerate(data, 1):
        text += f"{i}. @{username} — {points}\n"

    await message.answer(text)


@dp.message(Command("resp"))
async def admin_add(message: types.Message):
    if message.from_user.id not in ADMINS:
        return

    args = message.text.split()
    if len(args) != 3:
        await message.answer("Используй: /resp 100 @user")
        return

    amount = int(args[1])
    username = args[2].replace("@", "")

    cursor.execute("SELECT user_id FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()

    if not user:
        await message.answer("Пользователь не найден")
        return

    add_points(user[0], username, amount)

    await message.answer(f"Добавлено {amount} баллов @{username}")


@dp.message()
async def respect(message: types.Message):
    text = (message.text or "").lower()

    if text not in ["респект", "+р"]:
        return

    if not message.reply_to_message:
        return

    giver = message.from_user
    receiver = message.reply_to_message.from_user

    if giver.id == receiver.id:
        return

    today = datetime.now().strftime("%Y-%m-%d")

    cursor.execute("SELECT count FROM limits WHERE user_id=? AND date=?",
                   (giver.id, today))
    row = cursor.fetchone()

    if row and row[0] >= 20:
        await message.answer("Лимит 20 респектов в день")
        return

    if row:
        cursor.execute("UPDATE limits SET count=count+1 WHERE user_id=? AND date=?",
                       (giver.id, today))
    else:
        cursor.execute("INSERT INTO limits VALUES (?, ?, 1)",
                       (giver.id, today))

    add_points(receiver.id,
               receiver.username or receiver.first_name,
               100)

    await message.reply(f"🔥 @{receiver.username} получил +100 репутации")

    await bot.send_sticker(message.chat.id, STICKER_ID)

    db.commit()


async def main():
    print("Бот запущен")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())