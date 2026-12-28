import os
import logging
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message
from openai import AsyncOpenAI

logging.basicConfig(level=logging.INFO)

BOT_TOKEN = os.getenv("BOT_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

if not BOT_TOKEN or not OPENAI_API_KEY:
    raise RuntimeError("Missing API credentials")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
ai = AsyncOpenAI(api_key=OPENAI_API_KEY)

memory = {}

@dp.message(Command("start"))
async def start(message: Message):
    await message.answer(
        "স্বাগতম! আমি NILL AI 🤖\n"
        "আমার সঙ্গে বাংলায় বা অন্য ভাষায় কথা বলো।"
    )

@dp.message(Command("help"))
async def help_command(message: Message):
    await message.answer(
        "/start - শুরু\n"
        "/clear - কথোপকথন মুছুন\n"
        "/help - সাহায্য"
    )

@dp.message(Command("clear"))
async def clear(message: Message):
    memory[message.from_user.id] = []
    await message.answer("নতুন কথোপকথন শুরু হয়েছে!")

@dp.message(F.text)
async def chat(message: Message):
    user_id = message.from_user.id
    history = memory.setdefault(user_id, [])

    await bot.send_chat_action(
        message.chat.id, "typing"
    )

    try:
        history.append({
            "role": "user",
            "content": message.text
        })

        response = await ai.responses.create(
            model="gpt-4.1-mini",
            instructions=(
                "You are NILL AI, a helpful multilingual "
                "assistant. Reply naturally and clearly. "
                "Use Bengali when the user speaks Bengali."
            ),
            input=history[-20:]
        )

        answer = response.output_text
        history.append({
            "role": "assistant",
            "content": answer
        })

        await message.answer(answer[:4000])

    except Exception:
        logging.exception("AI error")
        await message.answer(
            "দুঃখিত, একটু সমস্যা হয়েছে। আবার চেষ্টা করো।"
        )

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
