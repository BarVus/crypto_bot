import asyncio
import os
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.session.middlewares.base import BaseRequestMiddleware, NextRequestMiddlewareType
from aiogram.client.telegram import TelegramAPIServer
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramNetworkError
from aiogram.methods.base import TelegramType, TelegramMethod
from dotenv import load_dotenv

from handlers import router

from pyfiglet import Figlet
font = Figlet(font="slant")

load_dotenv()

BOT_TOKEN = os.getenv("TOKEN")
API_URL = os.getenv("API_SERVER", "https://telegram.org")
session = AiohttpSession(api=TelegramAPIServer.from_base(API_URL), proxy="http://127.0.0.1:10809", timeout=60.0)

bot = Bot(token=BOT_TOKEN, session=session, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
dp = Dispatcher()

class RetryRequestMiddleware(BaseRequestMiddleware):
    async def __call__(
        self,
        make_request: NextRequestMiddlewareType[TelegramType],
        bot: Bot,
        method: TelegramMethod[TelegramType],
    ) -> TelegramType:
        for attempt in range(3):
            try:
                return await make_request(bot, method)
            except TelegramNetworkError as e:
                if attempt == 2:
                    raise
                print(f"[Сеть] Ошибка отправки ({e}). Повтор через 1 сек... (попытка {attempt + 1}/3)")
                await asyncio.sleep(1)

async def main():
    dp.include_router(router)
    bot.session.middleware(RetryRequestMiddleware())
    await bot.delete_webhook(drop_pending_updates=True)
    print(font.renderText("BOT STARTED"))
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())