import os
import asyncio
import aiosqlite

from collections import defaultdict, deque
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message
from openai import AsyncOpenAI

BOT_TOKEN = os.environ["BOT_TOKEN"]
OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
OWNER_ID = int(os.environ["OWNER_ID"])

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
ai = AsyncOpenAI(api_key=OPENAI_API_KEY)

memory = defaultdict(lambda: deque(maxlen=16))
DB = "nill_ai.db"

SYSTEM = """
তোমার নাম NILL AI।
তুমি একটি উন্নত, বন্ধুত্বপূর্ণ AI assistant।
বাংলাসহ বিভিন্ন ভাষায় কথা বলবে।
প্রশ্ন বুঝে সুন্দর ও নির্ভুল উত্তর দেবে।
"""

async def init_db():
    async with aiosqlite.connect(DB) as db:
        await db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            name TEXT,
            banned INTEGER DEFAULT 0
        )
        """)
        await db.execute("""
        CREATE TABLE IF NOT EXISTS admins (
            user_id INTEGER PRIMARY KEY
        )
        """)
        await db.commit()

async def is_admin(uid):
    if uid == OWNER_ID:
        return True
    async with aiosqlite.connect(DB) as db:
        cur = await db.execute(
            "SELECT user_id FROM admins WHERE user_id=?", (uid,)
        )
        return await cur.fetchone() is not None

async def is_banned(uid):
    async with aiosqlite.connect(DB) as db:
        cur = await db.execute(
            "SELECT banned FROM users WHERE user_id=?", (uid,)
        )
        row = await cur.fetchone()
        return bool(row and row[0])

async def save_user(message):
    uid = message.from_user.id
    name = message.from_user.full_name
    async with aiosqlite.connect(DB) as db:
        await db.execute("""
        INSERT INTO users(user_id,name) VALUES(?,?)
        ON CONFLICT(user_id) DO UPDATE SET name=excluded.name
        """, (uid, name))
        await db.commit()

@dp.message(Command("start"))
async def start(message: Message):
    await save_user(message)
    await message.answer(
        "👑 স্বাগতম NILL AI Ultimate!\n\n"
        "আমি তোমার AI Assistant।\n"
        "যেকোনো প্রশ্ন করো।\n\n"
        "/clear - Chat Memory মুছুন\n"
        "/help - সাহায্য\n"
        "/admin - Admin Dashboard"
    )

@dp.message(Command("help"))
async def help_command(message: Message):
    await message.answer(
        "🤖 NILL AI Help\n"
        "/start - Start\n"
        "/clear - Clear Memory\n"
        "/admin - Admin Panel"
    )

@dp.message(Command("clear"))
async def clear(message: Message):
    memory[message.from_user.id].clear()
    await message.answer("✅ Memory cleared!")

@dp.message(Command("admin"))
async def admin(message: Message):
    uid = message.from_user.id
    if not await is_admin(uid):
        await message.answer("⛔ Admin access নেই।")
        return

    async with aiosqlite.connect(DB) as db:
        cur = await db.execute("SELECT COUNT(*) FROM users")
        users = (await cur.fetchone())[0]
        cur = await db.execute(
            "SELECT COUNT(*) FROM users WHERE banned=1"
        )
        banned = (await cur.fetchone())[0]
        cur = await db.execute("SELECT COUNT(*) FROM admins")
        admins = (await cur.fetchone())[0]

    await message.answer(
        "👑 NILL AI ADMIN DASHBOARD\n\n"
        f"👥 Total Users: {users}\n"
        f"🚫 Banned Users: {banned}\n"
        f"🛡️ Extra Admins: {admins}\n\n"
        "Commands:\n"
        "/addadmin ID\n"
        "/removeadmin ID\n"
        "/ban ID\n"
        "/unban ID\n"
        "/broadcast MESSAGE"
    )

@dp.message(Command("addadmin"))
async def add_admin(message: Message):
    if message.from_user.id != OWNER_ID:
        return await message.answer("⛔ Owner only!")

    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        return await message.answer("ব্যবহার: /addadmin ID")

    uid = int(parts[1])
    async with aiosqlite.connect(DB) as db:
        await db.execute(
            "INSERT OR IGNORE INTO admins VALUES(?)", (uid,)
        )
        await db.commit()
    await message.answer("✅ Admin যোগ হয়েছে।")

@dp.message(Command("removeadmin"))
async def remove_admin(message: Message):
    if message.from_user.id != OWNER_ID:
        return await message.answer("⛔ Owner only!")

    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        return await message.answer("ব্যবহার: /removeadmin ID")

    async with aiosqlite.connect(DB) as db:
        await db.execute(
            "DELETE FROM admins WHERE user_id=?", (int(parts[1]),)
        )
        await db.commit()
    await message.answer("✅ Admin সরানো হয়েছে।")

@dp.message(Command("ban"))
async def ban(message: Message):
    if not await is_admin(message.from_user.id):
        return await message.answer("⛔ Admin only!")

    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        return await message.answer("ব্যবহার: /ban ID")

    uid = int(parts[1])
    if uid == OWNER_ID:
        return await message.answer("Owner-কে Ban করা যাবে না।")

    async with aiosqlite.connect(DB) as db:
        await db.execute(
            "UPDATE users SET banned=1 WHERE user_id=?", (uid,)
        )
        await db.commit()
    await message.answer("🚫 Ban সম্পন্ন।")

@dp.message(Command("unban"))
async def unban(message: Message):
    if not await is_admin(message.from_user.id):
        return await message.answer("⛔ Admin only!")

    parts = message.text.split()
    if len(parts) != 2 or not parts[1].isdigit():
        return await message.answer("ব্যবহার: /unban ID")

    async with aiosqlite.connect(DB) as db:
        await db.execute(
            "UPDATE users SET banned=0 WHERE user_id=?",
            (int(parts[1]),)
        )
        await db.commit()
    await message.answer("✅ Unban সম্পন্ন।")

@dp.message(Command("broadcast"))
async def broadcast(message: Message):
    if not await is_admin(message.from_user.id):
        return await message.answer("⛔ Admin only!")

    parts = message.text.split(maxsplit=1)
    if len(parts) < 2:
        return await message.answer(
            "ব্যবহার: /broadcast তোমার ঘোষণা"
        )

    async with aiosqlite.connect(DB) as db:
        cur = await db.execute(
            "SELECT user_id FROM users WHERE banned=0"
        )
        users = await cur.fetchall()

    sent = 0
    for (uid,) in users:
        try:
            await bot.send_message(uid, parts[1])
            sent += 1
        except Exception:
            pass

    await message.answer(f"📢 পাঠানো হয়েছে: {sent} জনকে।")

@dp.message(F.text)
async def chat(message: Message):
    uid = message.from_user.id
    await save_user(message)

    if await is_banned(uid):
        return await message.answer("⛔ তোমার অ্যাকাউন্ট বন্ধ করা হয়েছে।")

    question = message.text.strip()
    if question.startswith("/"):
        return

    wait = await message.answer("🧠 NILL AI ভাবছে...")

    try:
        history = memory[uid]
        history.append({"role": "user", "content": question})

        result = await ai.chat.completions.create(
            model="gpt-4.1-mini",
            messages=[
                {"role": "system", "content": SYSTEM},
                *list(history)
            ],
            temperature=0.7
        )

        answer = result.choices[0].message.content or "উত্তর পাওয়া যায়নি।"
        history.append({"role": "assistant", "content": answer})

        await wait.edit_text(answer[:4000])

    except Exception:
        await wait.edit_text(
            "⚠️ AI সার্ভারে সমস্যা হয়েছে। পরে আবার চেষ্টা করো।"
        )

async def main():
    await init_db()
    await bot.delete_webhook(drop_pending_updates=True)
    print("NILL AI Ultimate Running!")
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
