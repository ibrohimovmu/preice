import os
import json
import asyncio
from aiohttp import web
import aiogram.types as types
from aiogram import Bot
import config
from services.ai_service import ai_assistant

async def handle_root(request):
    return web.Response(text="<h1>FilmFlow Bot Engine</h1><p>Status: Running ✅</p><p>Telegram interface active.</p>", content_type="text/html")

async def handle_ai_chat(request):
    try:
        data = await request.json()
        messages = data.get("messages", [])
        
        response = web.StreamResponse(
            status=200,
            headers={
                'Content-Type': 'text/event-stream',
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive',
            }
        )
        await response.prepare(request)
        
        async for chunk in ai_assistant.get_streaming_response(messages):
            if chunk:
                payload = json.dumps({"content": chunk})
                await response.write(f"data: {payload}\n\n".encode('utf-8'))
                
        await response.write(b"data: [DONE]\n\n")
        return response
    except Exception as e:
        return web.json_response({"error": str(e)}, status=500)

async def handle_debug_logs(request):
    if request.query.get("key") != "flow_debug_777":
        return web.Response(text="Access Denied", status=403)
    try:
        log_file = "bot_output.log"
        if os.path.exists(log_file):
            with open(log_file, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()[-30000:]
        else:
            content = "(no log file)"
        return web.Response(text=content, content_type="text/plain")
    except Exception as ex:
        return web.Response(text=f"Error: {ex}")

async def handle_webhook(request):
    token = request.match_info.get("token")
    dp = request.app.get('dp')
    from utils.hf_storage import WebhookResponseSession
    
    try:
        data = await request.json()
        print(f"📥 [WH] Update received for token {token[:10]}... | Data: {str(data)[:200]}", flush=True)
        update = types.Update.model_validate(data)
        wh_session = WebhookResponseSession()
        target_bot = Bot(token=token, session=wh_session)
        # Identify bot role
        if token == config.TOKEN: target_bot.role = "admin"
        elif token == config.FILMFLOW_TOKEN: target_bot.role = "film"
        else: target_bot.role = "unknown"
        
        try:
            await asyncio.wait_for(dp.feed_update(target_bot, update), timeout=10.0)
        except Exception as e:
            print(f"⚠️ [WH] Process error: {e}", flush=True)

        captured = wh_session.get_webhook_response()
        if captured:
            return web.json_response(captured)
            
        return web.Response(text="ok")
    except Exception as ex:
        print(f"❌ [WH] Error: {ex}", flush=True)
        return web.Response(text="error", status=500)

def setup_routes(app):
    app.router.add_get("/", handle_root)
    app.router.add_get("/api/debug_logs", handle_debug_logs)
    app.router.add_post("/api/ai/chat", handle_ai_chat)
    app.router.add_post("/webhook/{token}", handle_webhook)
