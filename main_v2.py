# FILMFLOW MASTER V82-ULTRA 🛡️🛰️🚀
# Modular Orchestrator & Entry Point

import os
import asyncio
import logging
from aiohttp import web
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
from sqlite_storage import SQLiteStorage

import config
from database.sqlite_db import db
from database.supabase_client import supabase
from utils.hf_storage import storage, get_hf_session, WebhookResponseSession
from services import web_server

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def get_dispatcher():
    """Assembles all routers into a single dispatcher."""
    from handlers import start, admin, movies
    
    # Use Persistent SQLite storage for FSM states
    dp = Dispatcher(storage=SQLiteStorage("data/bot_state.db"))
    
    # Include only content and admin routers
    dp.include_router(admin.router)
    dp.include_router(start.router)
    dp.include_router(movies.router)
    
    return dp

async def test_outbound():
    import socket
    import os
    print("🔍 [TEST] Starting connectivity check...", flush=True)
    # Check for environment proxies
    for env in ["HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy"]:
        val = os.getenv(env)
        if val:
            print(f"📡 [ENV] {env} is set: {val[:15]}...", flush=True)

    targets = [
        ("api.telegram.org", 443),
        ("149.154.167.220", 443), # DC5
        ("149.154.167.198", 443), # DC4
        ("8.8.8.8", 53),
        ("google.com", 443)
    ]
    for host, port in targets:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(3)
            s.connect((host, port))
            print(f"✅ [TEST] Reachable: {host}:{port}", flush=True)
            s.close()
        except Exception as e:
            print(f"❌ [TEST] Blocked: {host}:{port} | {e}", flush=True)

async def main():
    print("[BOOT] Starting FilmFlow Multi-Bot Server...", flush=True)
    await test_outbound()
    
    # 1. Restore Database
    await storage.download_latest()
    
    # 2. Initialize Database
    await db.init_db()
    
    # 3. Setup Bots & Dispatcher
    # Main Admin Bot
    bot1 = Bot(token=config.TOKEN, session=get_hf_session())
    bot1.role = "admin"
    
    # FilmFlow Bot
    bot2 = Bot(token=config.FILMFLOW_TOKEN, session=get_hf_session())
    bot2.role = "film"
    
    dp = await get_dispatcher()
    # 4. SMM Session
    print("[BOOT] Connecting SMM API...", flush=True)
    try:
        from main_modular import get_smm_session
        smm_session = get_smm_session()
    except Exception as e:
        print(f"⚠️ [BOOT] SMM Session ignored: {e}", flush=True)
        smm_session = None
    
    # 5. Background Sync
    print("[BOOT] Starting Shadow-Sync scheduler...", flush=True)
    asyncio.create_task(storage.run_scheduler())
    
    # 6. Web Server
    app = web.Application()
    app['bot'] = bot1
    app['bot_film'] = bot2
    app['dp'] = dp
    app['smm_session'] = smm_session
    web_server.setup_routes(app)
    
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.getenv("PORT", 7860))
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()
    print(f"WEB Server running on port {port}", flush=True)
    
    # 7. Decide delivery mode
    is_hf = os.getenv("SPACE_ID") is not None
    
    if is_hf:
        space_host = os.getenv("SPACE_HOST", f"{os.getenv('SPACE_ID').replace('/', '-')}.hf.space")
        print(f"🌍 [SERVER] Webhook mode ACTIVE for https://{space_host}", flush=True)
        
        for b in [bot1, bot2]:
            wh_url = f"https://{space_host}/webhook/{b.token}"
            print(f"🔗 [WH] Registering: {wh_url[:40]}...", flush=True)
            try:
                await b.delete_webhook(drop_pending_updates=True)
                await b.set_webhook(wh_url)
                info = await b.get_webhook_info()
                print(f"✅ [WH] Status for @{(await b.get_me()).username}: {info.url}", flush=True)
            except Exception as e:
                print(f"❌ [WH] Setup failed for bot: {e}", flush=True)
        
        while True:
            await asyncio.sleep(3600)
    else:
        # 🚀 Local Polling
        print("[POLLING] Listening for events (Admin & Film)...", flush=True)
        while True:
            try:
                await dp.start_polling(bot1, bot2, skip_updates=True)
                break
            except Exception as e:
                logger.error(f"Polling error: {e}")
                await asyncio.sleep(10)
    
    await runner.cleanup()

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except Exception as e:
        logger.fatal(f"FATAL CRASH: {e}", exc_info=True)
