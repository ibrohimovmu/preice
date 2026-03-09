# SMM MODULE V85-WEBHOOK-PROXY 🛡️🛰️🚀
import os
from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiohttp import ClientSession, TCPConnector, ClientTimeout
from database.sqlite_db import db
from utils.hf_storage import storage
import config

def get_smm_session():
    """Get session with proxy support for SMM bots 🛰️"""
    TG_PROXY_URL = os.getenv("TG_PROXY_URL", "")
    if TG_PROXY_URL:
        from aiogram.client.telegram import TelegramAPIServer
        api = TelegramAPIServer(
            base=f"{TG_PROXY_URL}/bot{{token}}/{{method}}",
            file=f"{TG_PROXY_URL}/file/bot{{token}}/{{path}}"
        )
        return AiohttpSession(api=api)
    else:
        return AiohttpSession()

async def get_smm_dispatcher():
    from handlers import start, smm, numbers, bot_creator, games, payments, ai_chat, admin
    dp = Dispatcher()
    dp.include_router(admin.router)
    dp.include_router(start.router)
    dp.include_router(smm.router)
    dp.include_router(numbers.router)
    dp.include_router(bot_creator.router)
    dp.include_router(games.router)
    dp.include_router(payments.router)
    dp.include_router(ai_chat.router)
    return dp
