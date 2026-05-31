import os
import asyncio
import logging
from aiogram import Bot, Dispatcher, types
from aiogram.filters import Command
from openai import AsyncOpenAI

# Настройка логирования в stdout контейнера
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

BOT_TOKEN = os.getenv("BOT_TOKEN")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()
ai_client = AsyncOpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY
)
user_context = {}

@dp.message(Command("start"))
async def cmd_start(message: types.Message):
    user_context[message.from_user.id] = []
    await message.reply("Привет! Я Telegram-бот, запущенный в Docker через системный VPN!")

@dp.message()
async def handle_text_messages(message: types.Message):
    user_id = message.from_user.id
    if user_id not in user_context:
        user_context[user_id] = []
        
    user_context[user_id].append({"role": "user", "content": message.text})
    if len(user_context[user_id]) > 10:
        user_context[user_id] = user_context[user_id][-10:]

    try:
        logging.info(f"Получено сообщение от {user_id}, отправка запроса в OpenRouter...")
        response = await ai_client.chat.completions.create(
            model="openai/gpt-oss-120b:free",
            messages=user_context[user_id]
        )
        bot_answer = response.choices[0].message.content
        user_context[user_id].append({"role": "assistant", "content": bot_answer})
        await message.reply(bot_answer, parse_mode="Markdown")
        logging.info(f"Ответ успешно отправлен пользователю {user_id}")
    except Exception as e:
        logging.error(f"Ошибка при обработке сообщения: {e}")
        await message.reply(f"Ошибка: {str(e)}")

async def main():
    logging.info("Инициализация и запуск бот-сессии...")
    try:
        await dp.start_polling(bot)
    finally:
        logging.info("Закрытие сессии бота...")
        await bot.session.close()

if __name__ == "__main__":
    asyncio.run(main())