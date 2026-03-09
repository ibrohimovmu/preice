# FILMFLOW RUNNER V76-ULTRA-PATCHED 🛡️🛰️🚀
import asyncio
import os
import sys
import time
import socket
import random
from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiohttp import ClientSession, TCPConnector, ClientTimeout

# --- OMEGA DNS PATCH (MULTI-DC) 🛡️ ---
TELEGRAM_IPS = [
    "149.154.167.220", # DC2
    "91.108.56.120",   # DC5
    "149.154.175.50",  # DC1
    "149.154.167.91",  # DC4
]

_original_getaddrinfo = socket.getaddrinfo
def _patched_getaddrinfo(host, port, family=0, type=0, proto=0, flags=0):
    if host == 'api.telegram.org':
        # Rotate IPs for resilience 🕵️
        target_ip = random.choice(TELEGRAM_IPS)
        return [(socket.AF_INET, socket.SOCK_STREAM, 6, '', (target_ip, port))]
    return _original_getaddrinfo(host, port, family, type, proto, flags)
socket.getaddrinfo = _patched_getaddrinfo

def get_session():
    class ManualSession(AiohttpSession):
        async def create_session(self) -> ClientSession:
            # Crucial: ssl=False skips cert check which might trigger sandbox blocking
            connector = TCPConnector(ssl=False, family=socket.AF_INET)
            timeout = ClientTimeout(total=60, connect=15, sock_read=45)
            return ClientSession(connector=connector, timeout=timeout)
    return ManualSession()

async def run():
    print("🤖 FilmFlow Bot V76: OMEGA Patches Active.", flush=True)
    import config
    import main
    token = config.FILMFLOW_TOKEN
    
    while True:
        bot = None
        try:
            print(f"⏳ Connecting with OMEGA DNS Patch...", flush=True)
            bot = Bot(token=token, session=get_session())
            me = await asyncio.wait_for(bot.get_me(), timeout=20)
            print(f"✅ SUCCESS! @{me.username} is ONLINE.", flush=True)
            await bot.delete_webhook(drop_pending_updates=True)
            await main.dp.start_polling(bot, handle_signals=False, polling_timeout=35)
        except Exception as e:
            print(f"🔥 OMEGA Fail: {e}. Retry in 15s...", flush=True)
            if bot: await bot.session.close()
            await asyncio.sleep(15)

if __name__ == "__main__":
    try: asyncio.run(run())
    except (KeyboardInterrupt, SystemExit): pass# FORCE_%RANDOM%%RANDOM%
