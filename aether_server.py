import os
import asyncio
import logging
import json
import sqlite3
from datetime import datetime
from aiohttp import web
import aiohttp
import google.generativeai as genai
from supabase import create_client, Client

# --- CONFIG ---
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
FLOWSAFE_DB = "flowsafe.db"

# --- AI CONFIGURATION ---
GEMINI_KEYS = [
    "AIzaSyAHQd2aD2QSYgwTrent650uq5B2WK1Mgh4", # Key 1 (Working!)
    "AIzaSyDiUGrSJkwxO_6C45tX9jTO3p7YU0hSXpM",
    "AIzaSyAh5PxoPNLcoyl9-dBRpQMkARgYyKlZ4kA",
    "AIzaSyCjbq4xBEy6wEDcdsi5MJsGH7oLfzGFuH4",
    "AIzaSyBrmydK6kSvbnakO69vHpRhcsK0njZQx-U",
    "AIzaSyA0YdWFVU4NVwOz8R4JfVSs0WJPmdP2dws",
    "AIzaSyAIE5l7zm8nsQNBdY2lc3xiPEkfMmj6J40",
    "AIzaSyAa8hO3pvsOiwW0fXzlOY30qY2Ji9hr24A",
    "AIzaSyCBgINy_eU-MAeWxHamzbndOboe4-DYZtM",
    "AIzaSyBsFJrouHBfZ3o5sHJvnJ7oTk30y4G1_Rs",
    "AIzaSyAa1PT-EpVe4OYt2JyWAwZlndRyReLGkVM",
    "AIzaSyCzn9KjAMvBUCZ-RchTXLHU2_WqaOAZdW8",
    "AIzaSyDb9arhdca7-q7atelk59yR9Q0Ttz5Lwd4" 
]
current_key_idx = 0

# --- LOGGING ---
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("AetherOS")

# --- INITIALIZE ---
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

async def call_ai_robust_simple(prompt):
    global current_key_idx
    for _ in range(len(GEMINI_KEYS)):
        try:
            k = GEMINI_KEYS[current_key_idx]
            genai.configure(api_key=k, transport='rest')
            
            for model_name in ["gemini-2.5-flash", "gemini-2.0-flash", "gemini-flash-latest", "gemini-1.5-flash", "gemini-pro"]:
                try:
                    model = genai.GenerativeModel(model_name)
                    response = await asyncio.wait_for(model.generate_content_async(prompt), timeout=12.0)
                    if response and response.text:
                        return response.text
                except Exception:
                    continue
            
            current_key_idx = (current_key_idx + 1) % len(GEMINI_KEYS)
        except Exception:
            current_key_idx = (current_key_idx + 1) % len(GEMINI_KEYS)
            continue
    return None

async def handle_index(request):
    return web.FileResponse('aether.html')

async def get_stats(request):
    """Fetch live data from both ecosystems 🌐"""
    try:
        # 1. FlowSafe Stats
        conn = sqlite3.connect(FLOWSAFE_DB)
        c = conn.cursor()
        month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0).isoformat()
        c.execute("SELECT SUM(amount) FROM expenses WHERE created_at > ?", (month_start,))
        monthly_total = c.fetchone()[0] or 0
        
        c.execute("SELECT category, amount, description FROM expenses ORDER BY created_at DESC LIMIT 5")
        rows = c.fetchall()
        recent_expenses = [{"cat": r[0], "amt": r[1], "desc": r[2]} for r in rows]
        conn.close()

        # 2. FilmFlow Stats
        res = supabase.table('movies').select('caption, genre').limit(5).execute()
        recent_movies = [{"title": m['caption'].split('\n')[0], "genre": m['genre']} for m in res.data]

        return web.json_response({
            "status": "online",
            "finance": {
                "total": monthly_total,
                "recent": recent_expenses
            },
            "content": {
                "recent": recent_movies
            }
        })
    except Exception as e:
        logger.error(f"Stat Error: {e}")
        return web.json_response({"status": "error", "message": str(e)}, status=500)

async def handle_ai(request):
    """Aether OS Voice Assistant 🧠"""
    try:
        data = await request.json()
        user_msg = data.get("prompt", "")
        
        prompt = f"""Siz 'Aether OS' - foydalanuvchining butun hayoti va raqamli loyihalarini boshqaruvchi markaziy sun'iy intellektisiz.
        Ohangingiz: Futuristik, hamma narsani nazorat qiluvchi, o'ta aqlli va qat'iyatli (J.A.R.V.I.S kabi).
        Foydalanuvchi buyrug'i: {user_msg}
        
        Javob o'ta qisqa, lekin mazmunli va premium tilda (O'zbekcha) bo'lsin."""
        
        ai_text = await call_ai_robust_simple(prompt)
        if ai_text:
            return web.json_response({"response": ai_text})
        
        return web.json_response({"response": "Tizimda kichik uzilish. Qayta urinib ko'ring, Brodar."}, status=500)
    except Exception as e:
        return web.json_response({"response": f"Xatolik: {str(e)}"}, status=500)

app = web.Application()
app.router.add_get('/', handle_index)
app.router.add_get('/api/stats', get_stats)
app.router.add_post('/api/ai', handle_ai)
app.router.add_static('/static', '.')

if __name__ == '__main__':
    print("🌐 AETHER OS BOOTING ON PORT 8080...")
    web.run_app(app, port=8080)
