# -*- coding: utf-8 -*-
# ULTRA_FORCE_V85_6_SUPER_CLEAN: Tue Mar  3 03:15:00 2026 \U0001f6e1\ufe0f\U0001f48e\U0001f680
# VERSION: 2026-02-25_17:50_INSTANT_PLAYER_V12
import os
import sys
from datetime import datetime

# \U0001f680 [1] SCRIPT BOOTED: Importing Standard Libs...
import json
import random
import logging
import asyncio
import socket
import aiohttp
import uuid
import sqlite3
import html
import re
from typing import Union
from PIL import Image, ImageEnhance, ImageOps
import io

print("\U0001f680 STANDARD LIBRARIES IMPORTED. Initializing Bot...", flush=True)


try:
    from aiogram import Bot, Dispatcher, F, types
    from aiogram.types import (
        Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, 
        ReplyKeyboardMarkup, KeyboardButton, ReplyKeyboardRemove, PhotoSize,
        InlineQuery, InlineQueryResultArticle, InlineQueryResultCachedPhoto, 
        InlineQueryResultPhoto, InputTextMessageContent
    )
    from aiogram.filters import Command, CommandObject, StateFilter
    from aiogram.fsm.context import FSMContext
    from aiogram.fsm.state import State, StatesGroup
    from aiogram.fsm.storage.memory import MemoryStorage
    from aiogram.client.session.aiohttp import AiohttpSession
    from aiohttp import ClientSession, TCPConnector, web
    from aiohttp.resolver import AsyncResolver
    from supabase import create_client, Client
    # Custom SQLite Storage for Persistence \U0001f4be
    from sqlite_storage import SQLiteStorage
    import main_modular
    import config
    print("\U0001f680 [4] ALL LIBRARIES IMPORTED SUCCESSFULLY!", flush=True)
except Exception as e:
    print(f"\U0001f525 FATAL IMPORT ERROR: {e}", flush=True)
    import traceback
    traceback.print_exc()

import config
import main_modular

from quiz_data import QUIZ_DB, ENGLISH_LESSONS, DAILY_FACTS
from services.ai_service import ai_assistant
# from services.smm_api import SMMPanelAPI
# from services.g2bulk_api import G2BulkAPI
import services_config

# --- CONFIG (Secured with Environment Variables) ---
TOKEN = os.getenv("BOT_TOKEN") or "8148824039:AAHdttbXnPO6FIN1eGXHzZt9pEQ1E1Ut2V4"
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
ADMIN_ID = 7021334895
ADMIN_IDS = [ADMIN_ID, 8388521138, 7662293294] # Global Super Admins
PRIMARY_CHANNEL = "@filmflowuz"
PROMO_CONFIG_ID = 999999

# API Config
SMM_URL = "https://yoyomedia.in/api/v2"
SMM_API_KEY = "ee9f298851ad67a5904adabf552b570f71a7148838c8c3432da714f4896302f5"
G2BULK_API_KEY = "30a57234bd0b57dc955f79dbd5a851c3dcb88001f4729e127d4b83b88ecde08c"

# SMMPanelAPI and G2BulkAPI removed for manual system
smm_api = None
games_api = None

# Mapping: Which admin owns which channel (for auto-posting)
ADMIN_CHANNEL_MAP = {
    7662293294: "Multfilmlar \U0001f984", # Multfilm Admin
    8388521138: "Marvel \U0001f9b8\u200d\u2642\ufe0f",      # Marvel Admin
    7021334895: "Asosiy \U0001f3ac",     # Super Admin (You)
}

CHANNELS = {
    "Asosiy \U0001f3ac": "@filmflowuz",
    "Marvel \U0001f9b8\u200d\u2642\ufe0f": "@flowmarvel",
    "Seriallar \U0001f4fa": "@flowserial",
    "Multfilmlar \U0001f984": "@flowmultik"
}

# --- LOGGING ---
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# --- TELEGRAM SESSION SYSTEM \U0001f6e1\ufe0f\U0001f6f0\ufe0f ---
# HF blocks direct connections to api.telegram.org
# SOLUTION A (BEST): Set TG_PROXY_URL in HF Secrets \u2192 Full polling, all features work!
# SOLUTION B (FALLBACK): WebhookResponseSession \u2192 Webhook only, limited to 1 response/update

TG_PROXY_URL = os.getenv("TG_PROXY_URL", "").rstrip("/")
import time as _time

def get_hf_session():
    """Returns the best available session based on environment."""
    from aiogram.client.session.aiohttp import AiohttpSession
    
    if TG_PROXY_URL:
        # \U0001f680 PROXY MODE: Route through external proxy (Cloudflare Worker etc.)
        # Full functionality: polling, multiple messages, media - everything works!
        print(f"\U0001f680 [SESSION] PROXY MODE: {TG_PROXY_URL}", flush=True)
        from aiogram.client.telegram import TelegramAPIServer
        api = TelegramAPIServer(
            base=f"{TG_PROXY_URL}/bot{{token}}/{{method}}",
            file=f"{TG_PROXY_URL}/file/bot{{token}}/{{path}}"
        )
        return AiohttpSession(api=api)
    else:
        # \U0001f6f0\ufe0f WEBHOOK RESPONSE MODE (No outbound needed, limited features)
        print("\U0001f6f0\ufe0f [SESSION] WEBHOOK RESPONSE MODE (set TG_PROXY_URL for full features)", flush=True)
        return WebhookResponseSession()


class WebhookResponseSession(AiohttpSession):
    """\U0001f6f0\ufe0f Webhook Response Mode - no outbound calls needed.
    Works by intercepting bot API calls and returning the LAST response
    as HTTP webhook response body. Telegram reads it and sends to the user.
    LIMITATION: Only 1 message per update can be delivered."""

    def __init__(self):
        super().__init__()
        self.captured = None

    async def make_request(self, bot, method, timeout=None):
        method_name = method.__api_method__

        # Methods that produce user-visible output
        CAPTURE_METHODS = {
            'sendMessage', 'editMessageText', 'editMessageReplyMarkup',
            'editMessageCaption', 'editMessageMedia',
            'sendPhoto', 'sendVideo', 'sendDocument', 'sendAnimation',
            'sendAudio', 'sendVoice', 'sendSticker', 'sendContact',
            'sendLocation', 'sendVenue', 'sendDice', 'sendPoll',
            'sendVideoNote', 'copyMessage', 'forwardMessage',
        }

        if method_name in CAPTURE_METHODS:
            try:
                raw = method.model_dump(exclude_none=True, warnings=False)

                def clean(obj):
                    if obj is None: return None
                    if "Default" in str(type(obj)): return None
                    if isinstance(obj, (int, float, str, bool)): return obj
                    if isinstance(obj, dict):
                        out = {}
                        for k, v in obj.items():
                            c = clean(v)
                            if c is not None:
                                out[k] = c
                        return out if out else None
                    if isinstance(obj, (list, tuple)):
                        out = [c for i in obj if (c := clean(i)) is not None]
                        return out if out else None
                    if hasattr(obj, 'model_dump'):
                        return clean(obj.model_dump(exclude_none=True))
                    return str(obj)

                cleaned = clean(raw) or {}
                # IMPORTANT: Some sources say chat_id is OPTIONAL in webhook response, 
                # but adding it explicitly is safer and often required for multiple bots.
                if not cleaned.get("chat_id") and chat_id:
                    cleaned["chat_id"] = chat_id
                
                cleaned["method"] = method_name

                # Final JSON safety check
                payload_str = json.dumps(cleaned, default=str)
                self.captured = json.loads(payload_str)
                print(f"\U0001f6f0\ufe0f [WH-CAPTURE] {method_name} DONE", flush=True)
            except Exception as ex:
                print(f"\u26a0\ufe0f [WH-CAPTURE] Error: {ex}", flush=True)

        # Build fake OK response so handlers don't crash
        chat_id = int(getattr(method, 'chat_id', 0) or 0)
        now = int(_time.time())
        BOOL_METHODS = {
            'answerCallbackQuery', 'deleteMessage', 'setMyCommands',
            'deleteMyCommands', 'leaveChat', 'banChatMember', 'unbanChatMember',
            'pinChatMessage', 'unpinChatMessage', 'setChatTitle', 'deleteWebhook',
            'answerInlineQuery', 'answerPreCheckoutQuery', 'answerShippingQuery',
            'setChatDescription', 'setChatPhoto', 'deleteChatPhoto',
            'restrictChatMember', 'promoteChatMember', 'setWebhook',
        }
        if method_name in BOOL_METHODS:
            result = True
        elif method_name == 'getMe':
            bot_id = int(bot.token.split(":")[0])
            result = {"id": bot_id, "is_bot": True, "first_name": "Bot", "username": "filmflowuz_bot"}
        elif method_name == 'getChatMember':
            uid = int(getattr(method, 'user_id', 0) or 0)
            result = {"status": "member", "user": {"id": uid, "is_bot": False, "first_name": "User"}}
        elif method_name == 'getChat':
            result = {"id": chat_id, "type": "private", "title": "Chat"}
        elif method_name == 'getFile':
            result = {"file_id": "fake", "file_unique_id": "fake", "file_size": 0}
        elif method_name == 'getChatMemberCount':
            result = 1
        else:
            result = {
                "message_id": now % 1000000, "date": now,
                "chat": {"id": chat_id, "type": "private"},
                "from": {"id": 0, "is_bot": True, "first_name": "Bot"},
            }

        fake = json.dumps({"ok": True, "result": result})
        from typing import cast
        from aiogram.types import TelegramObject
        resp = self.check_response(bot=bot, method=method, status_code=200, content=fake)
        return cast(TelegramObject, resp.result)

    def get_captured(self):
        return self.captured

# --- INITIALIZATION ---
import sqlite3
DB_PATH = "chat_history.db"

def init_history_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS history 
                 (user_id TEXT, role TEXT, content TEXT, timestamp DATETIME DEFAULT CURRENT_TIMESTAMP)''')
    conn.commit()
    conn.close()

# --- CONCURRENCY LOCKS ---
USER_AI_LOCKS = set()

try:
    init_history_db()
    print("\u2705 History DB initialized", flush=True)
except Exception as e:
    print(f"\u274c DB INITIALIZATION ERROR: {e}", flush=True)

# --- INITIALIZATION (Delayed inside main for safety) ---
bot = None
# USE PERSISTENT STORAGE! \U0001f4be
dp = Dispatcher(storage=SQLiteStorage("bot_state.db"))
# --- DATABASE INIT (GLOBAL) ---
supabase = None

class SupabaseFallback:
    """Mock-like object to prevent crashes if credentials are missing"""
    def table(self, *args, **kwargs): return self
    def select(self, *args, **kwargs): return self
    def insert(self, *args, **kwargs): return self
    def update(self, *args, **kwargs): return self
    def delete(self, *args, **kwargs): return self
    def upsert(self, *args, **kwargs): return self
    def eq(self, *args, **kwargs): return self
    def ilike(self, *args, **kwargs): return self
    def order(self, *args, **kwargs): return self
    def limit(self, *args, **kwargs): return self
    def offset(self, *args, **kwargs): return self
    def in_(self, *args, **kwargs): return self
    def gt(self, *args, **kwargs): return self
    def execute(self, *args, **kwargs):
        class Res: data = []; count = 0
        return Res()

try:
    if SUPABASE_URL and SUPABASE_KEY:
        from supabase import create_client
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        print("\u2705 SUPABASE READY (fbot): Connection established.", flush=True)
    else:
        supabase = SupabaseFallback()
        print("\u26a0\ufe0f SUPABASE WARNING (fbot): No credentials, using mock.", flush=True)
except Exception as e:
    print(f"\u274c SUPABASE INIT ERROR (fbot): {e}")
    supabase = SupabaseFallback()

def get_supabase():
    return supabase


# --- DB HELPERS ---
def md_to_html(text: str) -> str:
    """Converts simple Markdown to HTML for Telegram"""
    if not text: return ""
    import re
    # Bold **text** -> <b>text</b>
    text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
    # Italic *text* -> <i>\1</i>
    text = re.sub(r'\*(.*?)\*', r'<i>\1</i>', text)
    # Handle single * for bullet points if they are at start of line
    text = re.sub(r'^[\s]*\*[\s]+', '\u2022 ', text, flags=re.MULTILINE)
    return text

def add_user(uid, username, full_name, referrer_id=None):
    if not supabase: return False
    try:
        res = supabase.table('users').select('user_id').eq('user_id', uid).execute()
        if not res.data:
            data = {
                'user_id': uid,
                'username': username,
                'full_name': full_name,
                'referrer_id': referrer_id if referrer_id and referrer_id != uid else None
            }
            supabase.table('users').insert(data).execute()
            # Init empty score in JSON if not exists
            if str(uid) not in _quiz_scores:
                _quiz_scores[str(uid)] = {"correct": 0, "total": 0, "streak": 0}
                save_quiz_scores()
            if referrer_id and referrer_id != uid:
                try:
                    ref_res = supabase.table('users').select('referrals').eq('user_id', referrer_id).execute()
                    if ref_res.data:
                        curr = ref_res.data[0].get('referrals', 0)
                        supabase.table('users').update({'referrals': curr + 1}).eq('user_id', referrer_id).execute()
                except: pass
            return True
        return False
    except Exception as e:
        logger.error(f"Error adding user: {e}")
        return False

def get_movie(mid):
    if not supabase: return None
    try:
        # Try as is
        res = supabase.table('movies').select('*').eq('id', mid).execute()
        if res.data: return res.data[0]
        
        # Try as int if it's a string digit
        if isinstance(mid, str) and mid.isdigit():
            res = supabase.table('movies').select('*').eq('id', int(mid)).execute()
            if res.data: return res.data[0]
            
        # Try as string if it's an int
        if isinstance(mid, int):
            res = supabase.table('movies').select('*').eq('id', str(mid)).execute()
            if res.data: return res.data[0]
            
        return None
    except Exception as e:
        logger.error(f"get_movie error for {mid}: {e}")
        return None

def search_movies(query):
    if not supabase: return []
    try:
        # 0. Clean query (Remove emojis/special chars for better matching)
        import re
        clean_query = re.sub(r'[^\w\s]', '', query).strip()
        if not clean_query and query: # If only emojis like \U0001f3ac, use original
            clean_query = query.strip()
            
        # 1. Search by ID (Exact)
        if clean_query.isdigit():
            res = supabase.table('movies').select('*').eq('id', clean_query).execute()
            if res.data: return res.data
            
        # 2. Pro Search: Multi-word matching
        words = clean_query.lower().split()
        if not words: return []
        
        # Get candidates matching the first word (pool)
        # Select first 100 to increase chances
        res = supabase.table('movies').select('id, caption, poster_url, genre').ilike('caption', f'%{words[0]}%').order('id', desc=True).limit(100).execute()
        
        candidates = res.data or []
        filtered = []
        for m in candidates:
            caption = (m.get('caption') or "").lower()
            genre = (m.get('genre') or "").lower()
            full_text = f"{caption} {genre} {m.get('id', '')}"
            if all(word in full_text for word in words):
                filtered.append(m)
        
        if filtered: return filtered[:20]
        
        # Fallback: Just return candidates if no strict word match found
        return candidates[:20]
    except Exception as e:
        logger.error(f"Search error: {e}")
        return []

def get_random_movie_db():
    if not supabase: return None
    try:
        # \u26a1 OPTIMIZED: Don't fetch all rows!
        # 1. Get count first (lightweight)
        count_res = supabase.table('movies').select('id', count='exact').execute()
        count = count_res.count
        
        if not count: return None
        
        # 2. Pick a random offset
        rand_offset = random.randint(0, count - 1)
        
        # 3. Fetch ONLY that one row
        res = supabase.table('movies').select('*').limit(1).offset(rand_offset).execute()
        
        if res.data: return res.data[0]
        return None
    except: return None

# --- GLOBAL CACHE ---
SUB_CACHE = {} # {uid: (status, expiry)}

async def check_sub(uid, bypass_cache=False):
    if uid in ADMIN_IDS: return True
    
    now = asyncio.get_event_loop().time()
    
    # Check cache unless bypassed
    if not bypass_cache and uid in SUB_CACHE:
        status, expiry = SUB_CACHE[uid]
        if now < expiry:
            return status

    try:
        member = await bot.get_chat_member(PRIMARY_CHANNEL, uid)
        is_sub = member.status in ['creator', 'administrator', 'member']
        
        # Only cache if they are SUBSCRIBED. 
        # If they aren't, we want to check again next time they try.
        if is_sub:
            SUB_CACHE[uid] = (True, now + 300) # Cache for 5 mins
        else:
            SUB_CACHE.pop(uid, None)
        return is_sub
    except Exception as e:
        print(f"\u26a0\ufe0f [SUB-CHECK] Error for {uid}: {e}", flush=True)
        return False

def get_user_referrals(uid):
    try:
        res = supabase.table('users').select('referrals').eq('user_id', uid).execute()
        return res.data[0].get('referrals', 0) if res.data else 0
    except: return 0

async def increase_movie_views_async(mid):
    if not supabase: return
    try:
        # One-shot update for speed \u26a1
        # We don't really need a select first if we just want to increment.
        # But Supabase Python doesn't support increment without RPC yet.
        # So we do it as fast as possible in one thread.
        def _inc():
            curr = supabase.table('movies').select('views').eq('id', mid).execute()
            if curr.data:
                supabase.table('movies').update({'views': curr.data[0]['views'] + 1}).eq('id', mid).execute()
        await asyncio.to_thread(_inc)
    except: pass

def increase_movie_views(mid):
    asyncio.create_task(increase_movie_views_async(mid))

# Helper: Upload Bytes to Cloud (Pure Logic)
async def upload_bytes_to_cloud(file_data):
    # Specialized network config to bypass local blocks (DNS/SSL/IPv6) \U0001f6e1\ufe0f
    resolver = AsyncResolver(nameservers=["8.8.8.8", "1.1.1.1"])
    connector = TCPConnector(family=socket.AF_INET, ssl=False, resolver=resolver)
    
    # List of services to try in order
    async def _attempt_upload(session):
        # 1. Telegraph
        try:
            data = aiohttp.FormData(); data.add_field('file', file_data, filename='img.jpg', content_type='image/jpeg')
            async with session.post('https://telegra.ph/upload', data=data, timeout=4) as r:
                if r.status == 200:
                    res = await r.json()
                    if res: return "https://telegra.ph" + res[0]['src']
        except: pass

        # 2. ImgBB (Reliable)
        try:
            data = aiohttp.FormData(); data.add_field('image', file_data)
            async with session.post('https://api.imgbb.com/1/upload?key=6d207e02198a847aa98d0a2a901485a5', data=data, timeout=4) as r:
                if r.status == 200:
                    res = await r.json()
                    return res['data']['url']
        except: pass

        # 3. Catbox
        try:
            data = aiohttp.FormData(); data.add_field('reqtype', 'fileupload'); data.add_field('fileToUpload', file_data, filename='img.jpg')
            async with session.post('https://catbox.moe/user/api.php', data=data, timeout=4) as r:
                if r.status == 200:
                    url = await r.text()
                    if url.startswith('http'): return url.strip()
        except: pass

        # 4. Graph.org
        try:
            data = aiohttp.FormData(); data.add_field('file', file_data, filename='img.jpg', content_type='image/jpeg')
            async with session.post('https://graph.org/upload', data=data, timeout=12) as r:
                if r.status == 200:
                    res = await r.json()
                    if res: return "https://graph.org" + res[0]['src']
        except: pass
        return None

    try:
        async with aiohttp.ClientSession(connector=connector) as session:
            # Try up to 2 times with a small delay if first fail
            for i in range(2):
                result = await _attempt_upload(session)
                if result: return result
                if i == 0: await asyncio.sleep(1)
    except: pass
    return None

# Helper: Proxy Upload for Tricky URLs
async def upload_image_from_url(target_url):
    # Specialized network config
    resolver = AsyncResolver(nameservers=["8.8.8.8", "1.1.1.1"])
    connector = TCPConnector(family=socket.AF_INET, ssl=False, resolver=resolver)
    
    try:
        async with aiohttp.ClientSession(connector=connector, trust_env=True) as session:
            # 1. Download the image bytes first
            async with session.get(target_url, timeout=10) as resp:
                if resp.status != 200: return None
                file_data = await resp.read()
            
            # 2. Upload using shared logic
            return await upload_bytes_to_cloud(file_data)
            
    except Exception as e:
        logger.error(f"Proxy upload error: {e}")
        return None
    
    return None

# --- STATES ---
class BotAdminStates(StatesGroup):
    waiting_for_type = State()
    waiting_for_video = State()
    waiting_for_quality = State()
    waiting_for_title = State()       
    waiting_for_description = State() 
    waiting_for_poster = State()
    waiting_for_genre = State()
    waiting_for_video_url = State() # NEW: Added for online watching \U0001f37f
    waiting_for_channel = State()
    waiting_for_vip = State()
    waiting_for_more_videos = State()
    waiting_for_broadcast = State()
    are_you_sure = State()
    waiting_for_serial_ep_num = State()
    waiting_for_serial_more = State()
    waiting_for_movie_request = State()
    # NEW BULK UPLOAD STATES \U0001f4fa\U0001f680
    waiting_for_total_seasons = State()
    waiting_for_episode_count = State()
    waiting_for_bulk_videos = State()
    waiting_for_link_update = State() 
    waiting_for_poster_update = State() 
    waiting_for_serial_final_post = State()
    waiting_for_promo = State() # NEW: Promo Image \U0001f5bc\ufe0f
    waiting_for_draw_query = State() # NEW: AI Artist State \U0001f3a8

# NEW: filmflow States \U0001f319
class filmflowStates(StatesGroup):
    chat = State()
    waiting_for_suhoor = State()

# NEW: Registration States \U0001f464
class RegistrationStates(StatesGroup):
    waiting_for_name = State()
    waiting_for_phone = State()

class OrderStates(StatesGroup):
    waiting_for_details = State()
    waiting_for_payment = State()
    

# --- KEYBOARDS ---

def get_cancel_kb():
    return ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="\U0001f519 Menyuga qaytish"), KeyboardButton(text="\u274c Bekor qilish")]], resize_keyboard=True, is_persistent=True)

def get_info_kb():
    return InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="\U0001f3e0 Bosh menyu", callback_data="quiz_home")]])

def get_genres_kb():
    genres = ["Jangari", "Komediya", "Melodrama", "Fantastika", "Qo'rqinchli", "Multfilm", "Tarixiy", "Drama", "Sarguzasht", "Detektiv"]
    rows = [genres[i:i+2] for i in range(0, len(genres), 2)]
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=g) for g in row] for row in rows] + [[KeyboardButton(text="\u274c Bekor qilish")]], 
        resize_keyboard=True,
        is_persistent=True
    )

def get_channels_kb():
    buttons = []
    row = []
    for name in CHANNELS.keys():
        row.append(KeyboardButton(text=name))
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row: buttons.append(row)
    buttons.append([KeyboardButton(text="\u274c Bekor qilish")])
    return ReplyKeyboardMarkup(
        keyboard=buttons, 
        resize_keyboard=True,
        is_persistent=True
    )

def get_main_kb(uid):
    from aiogram.types import WebAppInfo
    kb_list = [
        [KeyboardButton(text="\U0001f680 Mini Appni ochish", web_app=WebAppInfo(url="https://ibrohmwvgmai-filmflowbot.hf.space"))],
        [KeyboardButton(text="\U0001f50e Kino izlash"), KeyboardButton(text="\U0001f680 Xizmatlar (SMM/Nomer)")],
        [KeyboardButton(text="\U0001f4ca Hisobim"), KeyboardButton(text="\U0001f4c2 Kanallarimiz")],
        [KeyboardButton(text="\U0001f4ca Statistika")]
    ]
    if uid in ADMIN_IDS:
        kb_list.append([KeyboardButton(text="\U0001f6e0 Admin Panel")])
    return ReplyKeyboardMarkup(
        keyboard=kb_list, 
        resize_keyboard=True, 
        is_persistent=True,
        input_field_placeholder="\U0001f37f Nima qidiramiz?"
    )

def get_region_kb():
    regions = ["Toshkent", "Andijon", "Namangan", "Farg'ona", "Samarqand", "Buxoro", "Xiva", "Nukus", "Qarshi", "Termiz"]
    btns = []
    row = []
    for r in regions:
        row.append(InlineKeyboardButton(text=r, callback_data=f"ram_region_{r}"))
        if len(row) == 2:
            btns.append(row)
            row = []
    return InlineKeyboardMarkup(inline_keyboard=btns)

# filmflow DATA REMOVED

def get_sub_kb():
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="\U0001f4e2 Kanalga obuna bo'lish", url=f"https://t.me/{PRIMARY_CHANNEL[1:]}")],
        [InlineKeyboardButton(text="\u2705 Tekshirish", callback_data="check_sub")]
    ])
    return kb

# filmflow Handlers Removed

# filmflow Handlers Removed

# process_filmflow_ai_query removed.


@dp.message(F.text == "\U0001f519 Asosiy Menyu")
async def back_to_main(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("\U0001f3e0 <b>Asosiy menyuga qaytdingiz.</b>", parse_mode="HTML", reply_markup=get_main_kb(message.from_user.id))

# --- END PRIORITY HANDLERS ---

# Obsolete interactive SMM/Games handlers removed. \U0001f6e1\ufe0f

@dp.callback_query(F.data.startswith("buy_svc_"))
async def cb_buy_svc(callback: CallbackQuery, state: FSMContext):
    sid = callback.data.replace("buy_svc_", "")
    # Find service name and price in config
    svc_data = None
    # Check SMM
    for plat in services_config.SMM_SERVICES.values():
        for cat in plat['categories']:
            for s in cat['services']:
                if s['id'] == sid: svc_data = s; break
    # Check Games
    if not svc_data:
        for game in services_config.GAME_SERVICES:
            for item in game['items']:
                if item['id'] == sid: svc_data = item; break
                
    if not svc_data: return await callback.answer("Xatolik!")
    
    await state.update_data(buy_svc_id=sid, buy_svc_name=svc_data['name'], buy_svc_price=svc_data['price'])
    await callback.message.answer(f"\u2705 <b>Tanlandi:</b> {svc_data['name']}\n\U0001f4b8 <b>Narxi:</b> {svc_data['price']} so'm\n\nIltimos, buyurtma uchun kerakli ma'lumotlarni yozing (masalan, kadr uchun link, yoki o'yin ID-si):", parse_mode="HTML", reply_markup=get_cancel_kb())
    await state.set_state(OrderStates.waiting_for_details)
    await callback.answer()

@dp.message(OrderStates.waiting_for_details)
async def process_order_details(message: Message, state: FSMContext):
    details = message.text.strip()
    if len(details) < 3:
        return await message.answer("\u26a0\ufe0f Iltimos, ma'lumotlarni to'liqroq yozing:")
    
    await state.update_data(order_details=details)
    data = await state.get_data()
    
    pay_text = (
        f"\U0001f4b3 <b>To'lov ma'lumotlari:</b>\n\n"
        f"\U0001f4b0 To'lanishi kerak: <b>{data['buy_svc_price']} so'm</b>\n"
        f"\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\n"
        f"\U0001f539 UzCard: <code>{services_config.PAYMENT_METHODS['uzcard']}</code>\n"
        f"\U0001f539 Humo: <code>{services_config.PAYMENT_METHODS['humo']}</code>\n"
        f"\U0001f464 Ega: <b>{services_config.PAYMENT_METHODS['owner']}</b>\n"
        f"\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\n\n"
        f"To'lovni amalga oshirgach, chekni (skrinshotni) shu yerga yuboring. Admin 1-2 soat ichida ko'rib chiqadi."
    )
    await message.answer(pay_text, parse_mode="HTML")
    await state.set_state(OrderStates.waiting_for_payment)

@dp.message(OrderStates.waiting_for_payment, F.photo)
async def process_order_payment(message: Message, state: FSMContext):
    data = await state.get_data()
    uid = message.from_user.id
    username = message.from_user.username or "Noma'lum"
    
    # Notify Admin
    admin_text = (
        f"\U0001f195 <b>YANGI BUYURTMA!</b>\n\n"
        f"\U0001f464 Foydalanuvchi: <a href='tg://user?id={uid}'>{message.from_user.full_name}</a> (@{username})\n"
        f"\U0001f48e Xizmat: <b>{data['buy_svc_name']}</b>\n"
        f"\U0001f4b8 Narxi: <b>{data['buy_svc_price']} so'm</b>\n"
        f"\U0001f4dd Ma'lumotlar: <code>{data['order_details']}</code>"
    )
    
    # Forward photo to admins
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_photo(admin_id, message.photo[-1].file_id, caption=admin_text, parse_mode="HTML", 
                                reply_markup=InlineKeyboardMarkup(inline_keyboard=[
                                    [InlineKeyboardButton(text="\u2705 Tasdiqlash", callback_data=f"order_ok_{uid}"),
                                     InlineKeyboardButton(text="\u274c Rad etish", callback_data=f"order_no_{uid}")]
                                ]))
        except: pass
        
    await message.answer("\u2705 <b>Rahmat!</b>\nBuyurtma adminga yuborildi. 1-2 soat ichida javob olasiz.", reply_markup=get_main_kb(uid), parse_mode="HTML")
    await state.clear()

@dp.callback_query(F.data.startswith("order_ok_"))
async def cb_order_ok(callback: CallbackQuery):
    target_id = callback.data.split("_")[2]
    try:
        await bot.send_message(target_id, "\U0001f389 <b>Sizning buyurtmangiz muvaffaqiyatli bajarildi!</b>", parse_mode="HTML")
        await callback.message.edit_caption(caption=callback.message.caption + "\n\n\u2705 <b>BAJARILDI</b>", parse_mode="HTML")
    except: pass
    await callback.answer("Tasdiqlandi!")

@dp.callback_query(F.data.startswith("order_no_"))
async def cb_order_no(callback: CallbackQuery):
    target_id = callback.data.split("_")[2]
    try:
        await bot.send_message(target_id, "\u274c <b>Kechirasiz, sizning buyurtmangiz rad etildi.</b>\nMa'lumotlarni tekshiring yoki adminga murojaat qiling.", parse_mode="HTML")
        await callback.message.edit_caption(caption=callback.message.caption + "\n\n\u274c <b>RAD ETILDI</b>", parse_mode="HTML")
    except: pass
    await callback.answer("Rad etildi!")
@dp.message(F.text == "\u274c Bekor qilish")
async def cmd_cancel_global(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Bekor qilindi.", reply_markup=get_main_kb(message.from_user.id))

# General AI handlers removed.


@dp.message(Command("ping"))
async def cmd_ping(message: Message):
    await message.answer("pong")

@dp.message(Command("start"))
async def cmd_start(message: Message, command: CommandObject, state: FSMContext):
    uid = message.from_user.id
    ref_id = None
    movie_id = None
    
    if command.args:
        args = command.args.strip()
        if args.startswith("ref_"):
            try: ref_id = int(args.split("_")[1])
            except: pass
        elif args.startswith("id_"):
            movie_id = args.split("_")[1]
        else: 
            movie_id = args

    add_user(uid, message.from_user.username, message.from_user.full_name, ref_id)
    if ref_id and ref_id != uid:
        try: await bot.send_message(ref_id, "\u2705 Yangi do'st qo'shildi! Sizga 1 ball berildi.")
        except: pass

    if not await check_sub(uid):
        await message.answer("\u2757 <b>Botdan foydalanish uchun kanalimizga a'zo bo'ling!</b>\n\nObuna bo'lgach '\u2705 Tekshirish' tugmasini bosing:", parse_mode="HTML", reply_markup=get_sub_kb())
        return

    # Check for registration \U0001f464
    if supabase:
        try:
            # Force fresh check
            res = supabase.table('users').select('full_name').eq('user_id', uid).execute()
            user_data = res.data[0] if res.data else None
            
            # If user doesn't exist OR phone is missing -> REGISTER
            if not user_data:
                reg_kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="\U0001f48e Ro'yxatdan o'tish", callback_data="start_reg")]])
                await message.answer(f"<b>Assalomu alaykum, {message.from_user.full_name}! \U0001f44b</b>\n\nFilmlarni ko'rish va AI yordamchisidan foydalanish uchun bitta kichik registratsiyadan o'tib olsak.\n\nBu sizning profilingizni xavfsiz saqlash va premium funksiyalardan foydalanish imkonini beradi.", parse_mode="HTML", reply_markup=reg_kb)
                return
        except Exception as e:
            logger.error(f"Reg check error: {e}")

    # Clear state in start to avoid blocks \U0001f6e1\ufe0f
    await state.clear()
    
    # ALWAYS send main menu to ensure it doesn't "disappear" \U0001f4f1
    welcome_text = (
        f"Assalomu alaykum, {message.from_user.full_name}! \U0001f3ac\n\n"
        f"\U0001f680 <b>HAMKOR:</b> Arzon nakrutka kerakmi? Unda @FlowSafeGarant_bot ga kiring! \U0001f48e"
    )
    await message.answer(welcome_text, reply_markup=get_main_kb(uid), parse_mode="HTML")

    if movie_id:
        await deliver_movie(message, movie_id)
        return

# --- REGISTRATION HANDLERS ---
@dp.message(RegistrationStates.waiting_for_name)
async def process_reg_name(message: Message, state: FSMContext):
    name = message.text.strip()
    if len(name) < 3:
        await message.answer("\u26a0\ufe0f Iltimos, ismingizni to'liqroq yozing:")
        return
    await state.update_data(reg_name=name)
    kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="\U0001f4f1 Telefon raqamni yuborish", request_contact=True)]], resize_keyboard=True, one_time_keyboard=True)
    await message.answer(f"Rahmat, {name}! Endi <b>pastdagi tugmani bosib</b> telefon raqamingizni yuboring:", parse_mode="HTML", reply_markup=kb)
    await state.set_state(RegistrationStates.waiting_for_phone)

@dp.message(RegistrationStates.waiting_for_phone, F.contact | F.text)
async def process_reg_phone(message: Message, state: FSMContext):
    phone = message.contact.phone_number if message.contact else message.text.strip()
    # Simple validation for manual text input
    if not message.contact and not (phone.startswith('+') or phone.isdigit()):
        await message.answer("\u26a0\ufe0f Iltimos, telefon raqamingizni to'g'ri formatda yuboring yoki tugmani bosing:")
        return
        
    data = await state.get_data()
    uid = message.from_user.id
    
    try:
        supabase.table('users').update({
            'full_name': data['reg_name'],
            
        }).eq('user_id', uid).execute()
        
        await message.answer("\U0001f389 <b>Tabriklayman!</b>\nRegistratsiya muvaffaqiyatli yakunlandi. Endi barcha filmlar siz uchun ochiq! \U0001f37f", parse_mode="HTML", reply_markup=get_main_kb(uid))
        await state.clear()
    except Exception as e:
        logger.error(f"Reg error: {e}")
        await message.answer("\u274c Xatolik yuz berdi. Iltimos qaytadan urinib ko'ring.")

@dp.message(Command("menu"))
async def cmd_menu(message: Message):
    await message.answer("Bosh menyu:", reply_markup=get_main_kb(message.from_user.id))

async def deliver_movie(message: Message, mid: str):
    uid = message.from_user.id
    
    # 1. PARSE SERIAL LINK \U0001f4fa
    target_season = 1
    real_mid = mid
    if str(mid).startswith("serial_"):
        try:
            parts = mid.split("_")
            real_mid = parts[1]
            target_season = int(parts[2])
        except: pass

    # FETCH MOVIE \u26a1 (Already verified sub in handle_text/start)
    movie = await asyncio.to_thread(get_movie, int(real_mid)) if str(real_mid).isdigit() else await asyncio.to_thread(get_movie, real_mid)

    if not movie:
        await message.answer("\U0001f614 Kechirasiz, bitta kino topilmadi. Kodni tekshirib ko'ring.")
        return
    
    increase_movie_views(movie['id'])
    try: 
        vids = json.loads(movie['video_file_id'])
        if not isinstance(vids, dict): raise Exception()
    except: 
        vids = {"Standart": movie['video_file_id']}
    
    # Handle Serial (Updated for sX_eY format) \U0001f4fa
    if vids.get('_type') == 'serial':
        # Extract all seasons
        all_keys = [k for k in vids.keys() if k.startswith('s') and '_e' in k]
        
        # LEGACY FALLBACK: If no sX_eY keys, try numeric keys as Season 1 \U0001f570\ufe0f
        if not all_keys:
            num_keys = [k for k in vids.keys() if k.isdigit()]
            if num_keys:
                # Migrate in-memory for this view
                for k in num_keys:
                    vids[f"s1_e{k}"] = vids[k]
                all_keys = [f"s1_e{k}" for k in num_keys]

        seasons = sorted(list(set([int(k.split('_')[0][1:]) for k in all_keys])))
        
        if not seasons:
            await message.answer("\u26a0\ufe0f Bu serial hali bo'sh.", reply_markup=get_main_kb(uid))
            return

        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="\U0001f441 Ko'rish (Onlayn)", url=f"https://ibrohmwvgmai-filmflowbot.hf.space/?id={movie['id']}")],
            [InlineKeyboardButton(text="\U0001f310 Saytga o'tish", url=f"https://ibrohmwvgmai-filmflowbot.hf.space")]
        ])

        # Folder vs Grid Logic \U0001f4c1
        show_grid = str(mid).startswith("serial_")
        
        if show_grid:
            current_view_season = target_season
            eps_in_season = []
            for k in vids.keys():
                if k.startswith(f"s{current_view_season}_e"):
                    try:
                        ep_num = int(k.split('_e')[1])
                        eps_in_season.append(ep_num)
                    except: pass
            eps_in_season.sort()
            
            row = []
            for ep in eps_in_season:
                row.append(InlineKeyboardButton(text=f"{ep}", callback_data=f"ep_{movie['id']}_s{current_view_season}_e{ep}"))
                if len(row) == 6:
                    kb.inline_keyboard.append(row)
                    row = []
            nav_row = []
            nav_row.append(InlineKeyboardButton(text="\u2b05\ufe0f Barcha mavsumlar", callback_data=f"show_{movie['id']}"))
            if (current_view_season + 1) in seasons:
                nav_row.append(InlineKeyboardButton(text="\u23ef Keyingi mavsum", callback_data=f"sea_{movie['id']}_{current_view_season + 1}"))
            
            kb.inline_keyboard.append(nav_row)
            msg_text = f"\U0001f3ac <b>{clean_title}</b>\n\n{current_view_season}-mavsum qismlarini tanlang:"
        else:
            raw_title = movie['caption'].splitlines()[0]
            clean_title = raw_title.replace('\U0001f3ac', '').replace('<b>', '').replace('</b>', '').strip()
            msg_text = f"\U0001f3ac <b>{clean_title}</b>\n\nMarhamat, mavsumni tanlang:"
            s_row = []
            for s in seasons:
                s_row.append(InlineKeyboardButton(text=f"\U0001f4c2 {s}-mavsum", callback_data=f"sea_{movie['id']}_{s}"))
                if len(s_row) == 2:
                    kb.inline_keyboard.append(s_row)
                    s_row = []
            if s_row: kb.inline_keyboard.append(s_row)

        # ADMIN BUTTONS \U0001f6e0\ufe0f
        if uid in ADMIN_IDS:
            admin_row = [
                InlineKeyboardButton(text="\U0001f517 LINK", callback_data=f"editlink_{movie['id']}"),
                InlineKeyboardButton(text="\U0001f5bc POSTER", callback_data=f"editpost_{movie['id']}"),
                InlineKeyboardButton(text="\U0001f5d1\ufe0f O'CHIRISH", callback_data=f"ask_del_{movie['id']}")
            ]
            kb.inline_keyboard.append(admin_row)
            kb.inline_keyboard.append([InlineKeyboardButton(text="\U0001f4e2 Kanalga chiqarish", callback_data=f"post_{movie['id']}")])

        msg_text += "\n\n\U0001f37f Maroqlu hordiq tilaymiz!"
        await message.answer_photo(photo=movie['poster_url'], caption=msg_text, parse_mode="HTML", reply_markup=kb)
        return

    clean_vids = {k:v for k,v in vids.items() if not k.startswith('_') and k != 'Preview' and k != 'poster_fid'}
    title = movie['caption'].split('\n')[0].replace('\U0001f3ac ', '')
    short_cap = f"\U0001f3ac <b>{title}</b>\n\n\u2b07\ufe0f Marhamat, sifatni tanlang:"
    photo = vids.get('_poster_fid', movie['poster_url'])

    # EXTRACT RATING FROM GENRE IF CACHED \u2b50\ufe0f
    genre_str = str(movie.get('genre', 'Kino'))
    rating_label = "AI TAHLIL \u2022 4K"
    if "|" in genre_str:
        rating_label = genre_str.split("|")[1].strip() + " \u2022 4K"

    final_cap = f"\U0001f3ac <b>{title}</b>\n\u2728 <b>{rating_label}</b>\n\n\U0001f50d Saytdan qidirish: <code>{title}</code>\n\U0001f37f Maroqlu hordiq tilaymiz!"

    if len(clean_vids) <= 1:
        vid_id = list(clean_vids.values())[0] if clean_vids else list(vids.values())[0]
        bot_p = await bot.get_me()
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="\U0001f3ac KO'RISH (ELITE PLAYER)", url=f"https://ibrohmwvgmai-filmflowbot.hf.space/?id={movie['id']}")],
            [InlineKeyboardButton(text="\U0001f310 Saytimiz", url=f"https://ibrohmwvgmai-filmflowbot.hf.space")],
            [InlineKeyboardButton(text="\u2197\ufe0f Ulashish", url=f"https://t.me/share/url?url=https://t.me/{bot_p.username}?start={movie['id']}")],
            [InlineKeyboardButton(text="\U0001f4e2 Kanal", url=f"https://t.me/{PRIMARY_CHANNEL[1:]}")]
        ])
        if uid in ADMIN_IDS:
            admin_row = [
                InlineKeyboardButton(text="\U0001f517 LINK", callback_data=f"editlink_{movie['id']}"),
                InlineKeyboardButton(text="\U0001f5bc POSTER", callback_data=f"editpost_{movie['id']}"),
                InlineKeyboardButton(text="\U0001f5d1\ufe0f O'CHIRISH", callback_data=f"ask_del_{movie['id']}")
            ]
            kb.inline_keyboard.append(admin_row)
            
        await message.answer_video(video=vid_id, caption=final_cap[:1024], parse_mode="HTML", reply_markup=kb, supports_streaming=True)
        return
    else:
        kb = InlineKeyboardMarkup(inline_keyboard=[])
        row = []
        for q, fid in clean_vids.items():
            row.append(InlineKeyboardButton(text=f"\U0001f4fa {q}", callback_data=f"watch_{movie['id']}_{q}"))
            if len(row) == 2:
                kb.inline_keyboard.append(row)
                row = []
        if row: kb.inline_keyboard.append(row)
        
        bot_p = await bot.get_me()
        kb.inline_keyboard.append([InlineKeyboardButton(text="\U0001f3ac KO'RISH (ELITE PLAYER)", url=f"https://ibrohmwvgmai-filmflowbot.hf.space/?id={movie['id']}")])
        kb.inline_keyboard.append([InlineKeyboardButton(text="\U0001f310 Saytimiz", url=f"https://ibrohmwvgmai-filmflowbot.hf.space")])
        kb.inline_keyboard.append([InlineKeyboardButton(text="\u2197\ufe0f Ulashish", url=f"https://t.me/share/url?url=https://t.me/{bot_p.username}?start={movie['id']}")])
        if uid in ADMIN_IDS:
            admin_row = [
                InlineKeyboardButton(text="\U0001f517 LINK", callback_data=f"editlink_{movie['id']}"),
                InlineKeyboardButton(text="\U0001f5bc POSTER", callback_data=f"editpost_{movie['id']}"),
                InlineKeyboardButton(text="\U0001f5d1\ufe0f O'CHIRISH", callback_data=f"ask_del_{movie['id']}")
            ]
            kb.inline_keyboard.append(admin_row)
        
        if photo:
            await message.answer_photo(photo=photo, caption=final_cap[:1024], parse_mode="HTML", reply_markup=kb)
        else:
            await message.answer(final_cap[:1024], parse_mode="HTML", reply_markup=kb)
        return

@dp.callback_query(F.data == "check_sub")
async def cb_sub_callback(callback: CallbackQuery):
    # FORCE bypass cache when they click the button manually
    if await check_sub(callback.from_user.id, bypass_cache=True):
        await callback.message.delete()
        uid = callback.from_user.id
        
        # --- CRITICAL REGISTRATION CHECK ---
        try:
            res = supabase.table('users').select('full_name').eq('user_id', uid).execute()
            user_data = res.data[0] if res.data else None
            
            if not user_data or False:
                # User exists but incomplete or doesn't exist at all
                reg_kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="\U0001f48e Ro'yxatdan o'tish", callback_data="start_reg")]])
                await callback.message.answer(f"\u2705 Rahmat! Kanallarga obuna bo'lindi.\n\nEndi botdan to'liq foydalanish uchun <b>registratsiyadan</b> o'tib oling:", parse_mode="HTML", reply_markup=reg_kb)
                return
        except Exception as e:
            logger.error(f"Post-sub reg check error: {e}")

        await callback.message.answer("\u2705 Rahmat! Endi botdan foydalanishingiz mumkin.", reply_markup=get_main_kb(callback.from_user.id))
    else:
        await callback.answer("\u274c Siz hali obuna bo'lmagansiz! Iltimos, kanalga qo'shiling va qayta tekshiring.", show_alert=True)

@dp.callback_query(F.data.startswith("ep_"))
async def cb_ep(callback: CallbackQuery):
    try:
        parts = callback.data.split("_")
        mid = parts[1]
        ep_key = "_".join(parts[2:]) # e.g. s1_e1
        
        movie = await asyncio.to_thread(get_movie, mid)
        if not movie: return
        
        vids = json.loads(movie['video_file_id'])
        fid = vids.get(ep_key)
        if not fid: return
        
        title = movie['caption'].split('\n')[0]
        # Clean up key for display: s1_e1 -> 1-mavsum 1-qism
        s_num = ep_key.split('_')[0][1:]
        e_num = ep_key.split('_')[1][1:]
        
        caption = f"\U0001f3ac {title}\n\U0001f4fa {s_num}-mavsum {e_num}-qism"
        bot_p = await bot.get_me()
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="\U0001f310 Sayt", url=f"https://ibrohmwvgmai-filmflowbot.hf.space")],
            [InlineKeyboardButton(text="\u2197\ufe0f Ulashish", url=f"https://t.me/share/url?url=https://t.me/{bot_p.username}?start={mid}")]
        ])
        await bot.send_video(callback.message.chat.id, video=fid, caption=caption, parse_mode="HTML", supports_streaming=True, reply_markup=kb)
        await callback.answer()
    except Exception as e:
        logger.error(f"Ep delivery error: {e}")
        await callback.answer("Xato yuz berdi")

@dp.callback_query(F.data.startswith("sea_"))
async def cb_sea_switch(callback: CallbackQuery):
    try:
        _, mid, s_num = callback.data.split("_")
        movie = await asyncio.to_thread(get_movie, mid)
        if not movie: return
        
        vids = json.loads(movie['video_file_id'])
        all_keys = [k for k in vids.keys() if k.startswith('s') and '_e' in k]
        seasons = sorted(list(set([int(k.split('_')[0][1:]) for k in all_keys])))
        
        current_view_season = int(s_num)
        kb = InlineKeyboardMarkup(inline_keyboard=[])
        
        eps_in_season = []
        for k in vids.keys():
            if k.startswith(f"s{current_view_season}_e"):
                try:
                    ep_num = int(k.split('_e')[1])
                    eps_in_season.append(ep_num)
                except: pass
        eps_in_season.sort()
        
        row = []
        for ep in eps_in_season:
            row.append(InlineKeyboardButton(text=f"{ep}", callback_data=f"ep_{movie['id']}_s{current_view_season}_e{ep}"))
            if len(row) == 6:
                kb.inline_keyboard.append(row)
                row = []
        if row: kb.inline_keyboard.append(row)
        
        # Navigation bar
        nav_row = []
        nav_row.append(InlineKeyboardButton(text="\u2b05\ufe0f Barcha mavsumlar", callback_data=f"show_{movie['id']}"))
        
        if (current_view_season + 1) in seasons:
            nav_row.append(InlineKeyboardButton(text="\u23ef Keyingi mavsum", callback_data=f"sea_{movie['id']}_{current_view_season + 1}"))
        
        kb.inline_keyboard.append(nav_row)

        # ADMIN BUTTONS FOR SERIALS \U0001f6e0\ufe0f
        if callback.from_user.id in ADMIN_IDS:
             kb.inline_keyboard.append([
                InlineKeyboardButton(text="\U0001f517 Linklarni sozlash", callback_data=f"editlink_{movie['id']}"),
                InlineKeyboardButton(text="\U0001f5d1\ufe0f O'chirish", callback_data=f"ask_del_{movie['id']}")
            ])
             kb.inline_keyboard.append([InlineKeyboardButton(text="\U0001f4e2 Kanalga chiqarish", callback_data=f"post_{movie['id']}")])

        raw_title = movie['caption'].split('\n')[0]
        clean_title = raw_title.replace('\U0001f3ac', '').replace('<b>', '').replace('</b>', '').strip()
        
        await callback.message.edit_media(
            media=types.InputMediaPhoto(media=movie['poster_url'], caption=f"\U0001f3ac <b>{clean_title}</b>\n\n{current_view_season}-mavsum qismlarini tanlang:"),
            reply_markup=kb
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Season switch error: {e}")
        await callback.answer("Xato")

@dp.message(F.text == "\U0001f6e0 Xizmatlarimiz")
async def send_services(message: Message):
    await message.answer("\U0001f6e0 <b>SMM Xizmatlarimiz:</b>\n\n\u2022 Instagram Followers\n\u2022 Telegram Members\n\u2022 TikTok Views\n\nBuyurtma berish uchun @ibrohmwv administratoriga murojaat qiling.")

@dp.message(F.text == "\U0001f4b0 Biznes Kurslar")
async def send_courses(message: Message):
    await message.answer("\U0001f4b0 <b>Premium Kurslar:</b>\n\n1. SMM Mastery\n2. Reels Viral System\n3. Advanced Targeting\n\nSotib olish uchun: @ibrohmwv")

@dp.message(F.text == "\U0001f4de Bog'lanish")
async def contact(message: Message):
    await message.answer("\U0001f468\u200d\U0001f4bb Admin: @ibrohmwv\nKanal: @FlowSMM")

@dp.callback_query(F.data.startswith("show_"))
async def cb_show_seasons(callback: CallbackQuery):
    try:
        mid = callback.data.split("_")[1]
        await deliver_movie(callback.message, mid)
        await callback.message.delete()
        await callback.answer()
    except: pass

@dp.callback_query(F.data.startswith("ser_fold_"))
async def cb_serial_folder(callback: CallbackQuery):
    _, _, mid, start, end = callback.data.split("_")
    movie = await asyncio.to_thread(get_movie, mid)
    if not movie: return
    
    vids = json.loads(movie['video_file_id'])
    eps = {k:v for k,v in vids.items() if k.isdigit() and int(start) <= int(k) <= int(end)}
    ep_numbers = sorted(eps.keys(), key=int)
    
    kb = InlineKeyboardMarkup(inline_keyboard=[])
    row = []
    for ep_num in ep_numbers:
        row.append(InlineKeyboardButton(text=f"{ep_num}-qism", callback_data=f"ep_{movie['id']}_{ep_num}"))
        if len(row) == 4:
            kb.inline_keyboard.append(row)
            row = []
    if row: kb.inline_keyboard.append(row)
    
    kb.inline_keyboard.append([InlineKeyboardButton(text="\u2b05\ufe0f Orqaga", callback_data=f"show_{movie['id']}")])
    
    title = movie['caption'].split('\n')[0].replace('\U0001f3ac ', '')
    await callback.message.edit_caption(caption=f"\U0001f3ac <b>{title}</b>\n\U0001f4c2 {start} - {end} qismlar:", parse_mode="HTML", reply_markup=kb)
    await callback.answer()

@dp.callback_query(F.data.startswith("watch_"))
async def cb_watch(callback: CallbackQuery):
    _, mid, q = callback.data.split("_")
    movie = await asyncio.to_thread(get_movie, mid)
    if movie:
        vids = json.loads(movie['video_file_id'])
        vid_id = vids.get(q)
        if vid_id:
            bot_p = await bot.get_me()
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text="\u2197\ufe0f Ulashish", url=f"https://t.me/share/url?url=https://t.me/{bot_p.username}?start={mid}")]
            ])
            await callback.message.answer_video(video=vid_id, caption=f"\U0001f3ac <b>{q}</b> sifatda muvaffaqiyatli tanlandi\u2705", parse_mode="HTML", supports_streaming=True, reply_markup=kb)
            await callback.answer()

# AI Metadata perform removed.
    if not movie:
        return await callback.answer("Kino topilmadi.")
    
    await callback.message.edit_caption(caption="\u23f3 <b>FlowAI tahlil qilmoqda...</b>\n(Bu biroz vaqt olishi mumkin, iltimos kuting)", parse_mode="HTML")
    
    try:
        # Prepare Auto-Analysis Prompt \U0001f3ac
        full_context = movie['caption']
        prompt = (
            f"Siz dunyoga mashhur professional kino tanqidchisiz. Ushbu film haqida qisqa (2-3 ta ixcham paragraf), hayajonli va PREMIUM tahlil yozing: '{full_context}'.\n\n"
            "VAZIFANGIZ:\n"
            "1. Film mazmunini va falsafasini qisqa, tushunarli tilda tahlil qiling.\n"
            "2. Eng muhim jihatlari uchun bitta iqtibos (Quote) ishlating.\n"
            "3. O'zbek tilida, juda xushmuomala bo'ling.\n"
            "4. Oxirida aniq IMDb reytingini (masalan \u2b50\ufe0f IMDb: 8.5/10) ko'rsating.\n\n"
            "Javob juda uzun bo'lmasin, lekin o'quvchini qiziqtirsin!"
        )
        
        # USE ROBUST ENGINE \U0001f4ca (SPEED OPTIMIZED)
        
        if not ai_resp:
            return await callback.message.answer("\u274c AI tahlil xizmati vaqtincha og'irlashdi. Filmdan bahra oling!")

        # Strip any accidental markdown formatting & Format as Quotes if possible
        ai_meta = ai_resp.replace("*", "").replace("#", "").replace("`", "").strip()
        
        # EXTRACT RATING FOR CACHING \U0001f4ca
        rating_match = re.search(r'(\d+\.?\d*)/10', ai_meta)
        rating = rating_match.group(0) if rating_match else "7.5/10"
        
        # CACHE TO DB (Update Genre to include Rating) \U0001f4be
        clean_genre = movie.get('genre', 'Kino').split('|')[0].strip()
        new_genre = f"{clean_genre} | \u2b50 {rating}"
        supabase.table('movies').update({'genre': new_genre}).eq('id', mid).execute()
        
        title = movie['caption'].split('\n')[0].replace('\U0001f3ac ', '')
        final_text = f"\u2728 <b>{title} - FlowAI Tahlili</b>\n\n<blockquote>{ai_meta}</blockquote>\n\n\U0001f3ac <i>FlowFilm - Kelajak kinosi!</i>"
        
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="\U0001f91d Tushunarli", callback_data="delete_this")]
        ])
        # Use answer instead of edit_text because edit_text on Video caption with long text can fail or look bad
        # Also better to send as new message for long analysis
        await callback.message.answer(final_text, parse_mode="HTML", reply_markup=kb)
        # Try to restore original caption to original message
        try:
            await callback.message.edit_caption(caption=f"\U0001f3ac <b>{title}</b>\n\u2728 <b>{new_genre}</b>", parse_mode="HTML", reply_markup=callback.message.reply_markup)
        except: pass
        
        # Set AI State for follow-up conversation \U0001f5e3\ufe0f
        await state.set_state("waiting_for_ai_query")
    except Exception as e:
        logger.error(f"Bot AI Perform Error: {e}")
        await callback.message.edit_text("\u274c AI tahlilida xatolik yuz berdi. Iltimos keyinroq urinib ko'ring.")

@dp.callback_query(F.data == "delete_this")
async def cb_del_msg(callback: CallbackQuery):
    try: await callback.message.delete()
    except: pass
    await callback.answer()

@dp.message(Command("setpromo"))
async def cmd_set_promo(message: Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS: return
    await message.answer("\U0001f5bc <b>Yangi 'Saytimiz' bannerini yuboring:</b>\n\n(Rasm yuboring, men uni saqlab qo'yaman)", parse_mode="HTML", reply_markup=get_cancel_kb())
    await state.set_state(BotAdminStates.waiting_for_promo)

@dp.message(BotAdminStates.waiting_for_promo, F.photo)
async def process_promo_upload(message: Message, state: FSMContext):
    try:
        msg = await message.answer("\U0001f504 Rasm serverga yuklanmoqda...")
        photo = message.photo[-1]
        file_io = await bot.download(photo)
        url = await upload_bytes_to_cloud(file_io.getvalue())
        
        if url:
            # Save to DB as a "fake" movie config
            supabase.table('movies').upsert({
                'id': PROMO_CONFIG_ID,
                'caption': 'SYSTEM_CONFIG',
                'genre': 'system',
                'poster_url': url,
                'video_file_id': '{}',
                'views': 0,
                'is_vip': 0
            }).execute()
            
            # Update Cache Immediately \u26a1
            global PROMO_CACHE
            PROMO_CACHE = url
            
            await msg.delete()
            await message.answer("\u2705 <b>Yangi Banner O'rnatildi!</b>\n\nEndi '\U0001f310 Saytimiz' tugmasini bosib tekshirib ko'ring.", parse_mode="HTML", reply_markup=get_main_kb(message.from_user.id))
        else:
            await msg.edit_text("\u274c Rasmni yuklab bo'lmadi. Qayta urinib ko'ring.")
    except Exception as e:
        await message.answer(f"\u274c Xato: {e}")
    await state.clear()

# Global Cache for Promo Image URL \U0001f680
PROMO_CACHE = None

async def generate_ai_image(prompt):
    """Generate art using Pollinations AI (FREE & UNLIMITED) \U0001f3a8"""
    try:
        # 1. Translate prompt to English using Gemini (for better quality)
        messages = [{"role": "system", "content": "Siz tarjimonsiz. Foydalanuvchi yozgan rasm tavsifini professional ingliz tili promptga (Stable Diffusion prompt) tarjima qiling. Faqat tarjimani o'zini qaytaring."}]
        messages.append({"role": "user", "content": prompt})
        
        # 2. Build Pollinations URL (Direct Image Endpoint)
        clean_prompt = re.sub(r'[^a-zA-Z0-9 ]', '', en_prompt or prompt).strip().replace(" ", "%20")
        seed = random.randint(0, 999999)
        # Use image.pollinations.ai for direct image stream
        url = f"https://image.pollinations.ai/prompt/{clean_prompt}?width=1024&height=1024&seed={seed}&model=flux&nologo=true"
        return url
    except Exception as e:
        logger.error(f"Image Gen Error: {e}")
        return None

# --- [NEW] Art Generation Handler \U0001f3a8 ---
@dp.message(BotAdminStates.waiting_for_draw_query)
async def process_draw_query(message: Message, state: FSMContext):
    uid = message.from_user.id
    query = message.text
    
    if not query or query == "\u274c Bekor qilish":
        await state.clear()
        return await message.answer("Bekor qilindi.", reply_markup=get_main_kb(uid))

    status_msg = await message.answer("\U0001f3a8 <b>FlowAI rassom ishga tushdi. Biroz kuting...</b>", parse_mode="HTML")
    
    try:
        img_url = await generate_ai_image(query)
        if img_url:
            # --- Robust Sending: Download first to bypass ISP blocks (Error 1033) ---
            from aiohttp import ClientSession, TCPConnector
            import socket
            from aiogram.types import BufferedInputFile
            
            # \U0001f3a8 [SMART WAIT] AI-ga rasm chizish uchun 5 soniya vaqt beramiz
            await asyncio.sleep(5)
            
            try:
                # Use proxy-like connection to download the image
                async with ClientSession(connector=TCPConnector(family=socket.AF_INET, ssl=False)) as session:
                    # Retry once if it returns the "loading" placeholder
                    for attempt in range(2):
                        async with session.get(img_url, timeout=20) as r:
                            if r.status == 200:
                                img_data = await r.read()
                                # Pollinations logo is usually < 30KB. Real art is > 100KB.
                                if len(img_data) > 50000 or attempt == 1:
                                    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="\U0001f5bc Sifatli yuklash", url=img_url), InlineKeyboardButton(text="\U0001f60a Rahmat", callback_data="delete_this")]])
                                    await message.answer_photo(
                                        photo=BufferedInputFile(img_data, filename="ai_art.jpg"),
                                        caption=f"\U0001f3a8 <b>Mening yangi ijodim!</b>\n\nSizning so'rovingiz: <i>'{query}'</i>\n\nYoqdimi? Yana rasm chizishim mumkin!",
                                        parse_mode="HTML",
                                        reply_markup=kb
                                    )
                                    await status_msg.delete()
                                    return
                                else:
                                    await asyncio.sleep(5) # Wait more for real art
            except Exception as download_err:
                logger.error(f"Draw Download Error: {download_err}")
                
            # Fallback to direct URL if download fails (Users might see 1033 here, but we try anyway)
            kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="\U0001f5bc Rasmga o'tish", url=img_url), InlineKeyboardButton(text="\U0001f60a Rahmat", callback_data="delete_this")]])
            await message.answer_photo(
                photo=img_url, 
                caption=f"\U0001f3a8 <b>Mening yangi ijodim!</b>\n\nSiz bu yerdan ko'rishingiz mumkin: [Rasm Havolasi]({img_url})", 
                parse_mode="HTML", 
                reply_markup=kb
            )
            await status_msg.delete()
        else:
            await status_msg.edit_text("\u274c Kechirasiz, hozircha rasm chiza olmayman.")
    except Exception as e:
        logger.error(f"Draw Flow Error: {e}")
        await status_msg.edit_text("\u274c Rasm yaratishda texnik muammo yuz berdi.")

@dp.message(F.text == "\U0001f37f Kino Tavsiya")
async def cmd_ai_recommend_start(message: Message, state: FSMContext):
    await message.answer("\U0001f37f <b>FlowAI Kino Tavsiyasi!</b>\n\nQanday janrdagi yoki qaysi aktyor ishtirokidagi kino kerakligini ayting (masalan: <i>'Tom Cruise ishtirokidagi sarguzasht kino'</i>), men senga ideal variantlarni topib beraman:", parse_mode="HTML", reply_markup=get_cancel_kb())
    await state.set_state("waiting_for_ai_query")

@dp.message(F.text == "\U0001f3ac Top Kinolar")
async def cmd_top_movies(message: Message):
    status = await message.answer("\u23f3 <b>Eng ko'p ko'rilgan kinolar yuklanmoqda...</b>", parse_mode="HTML")
    try:
        def fetch_top():
            return supabase.table('movies').select('*').order('views', desc=True).limit(5).execute().data
        
        top_list = await asyncio.to_thread(fetch_top)
        if not top_list:
            return await status.edit_text("Hozircha kinolar ro'yxati bo'sh.")
        
        await status.delete()
        for m in top_list:
            kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="\U0001f3ac Ko'rish", url=f"https://t.me/filmflowbot?start={m['id']}")]])
            caption = f"\U0001f525 <b>Top Kino (Ko'rish: {m.get('views', 0)})</b>\n\n{m['caption']}"
            if len(caption) > 1024: caption = caption[:1021] + "..."
            
            try:
                await message.answer_photo(photo=m.get('poster_url', ''), caption=caption, parse_mode="HTML", reply_markup=kb)
            except:
                await message.answer(caption, parse_mode="HTML", reply_markup=kb)
    except Exception as e:
        await status.edit_text(f"Xato: {e}")

@dp.message(F.text == "\U0001f3ae Kino Trivia")
async def cmd_start_trivia_bot_v2(message: Message):
    await cmd_start_trivia_bot(message)

@dp.message(F.text == "\U0001f310 Saytimiz")
async def cmd_our_site(message: Message, state: FSMContext):
    global PROMO_CACHE
    
    # Use Cache if available (Instant Response) \u26a1
    if PROMO_CACHE:
        photo_url = PROMO_CACHE
    else:
        # Fetch dynamic promo from DB (First time only)
        photo_url = "https://files.catbox.moe/c2ylvs.png" # Default Fallback
        try:
            res = await asyncio.to_thread(lambda: supabase.table('movies').select('poster_url').eq('id', PROMO_CONFIG_ID).execute())
            if res.data:
                photo_url = res.data[0]['poster_url']
            
            # Save to Cache
            PROMO_CACHE = photo_url
        except: pass

    caption = (
        "\U0001f680 <b>FLOW FILM - Kelajak Kinosi Sizning Qo'lingizda!</b>\n\n"
        "Nega aynan saytimizda ko'rishingiz kerak?\n"
        "\u2705 <b>Sifatli Player:</b> Qotmasdan, yuqori sifatda tomosha qiling.\n"
        "\u2705 <b>Aqlli Boshqaruv:</b> Videoni ikki marta bosib o'tkazish, ovoz va yorug'likni ekran orqali boshqarish.\n"
        "\u2705 <b>Landscape Rejimi:</b> Telefoningizni aylantiring va kinoni to'liq ekranda (cinema mode) mazza qilib ko'ring!\n\n"
        "\U0001f4f1 <b>Diqqat:</b> To'liq ekran (Fullscreen) rejimi ishlashi uchun telefoningizda <b>\"Avto-aylantirish\" (Auto-rotate)</b> yoqilgan bo'lishi kerak yoki player ichidagi \"To'liq ekran\" tugmasini bosing.\n\n"
        "Marhamat, hoziroq kiring va sinab ko'ring! \U0001f447"
    )
    from aiogram.types import WebAppInfo
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="\U0001f310 Saytga Kirish (Mini App)", web_app=WebAppInfo(url="https://ibrohmwvgmai-filmflowbot.hf.space/?tab=movies"))]
    ])
    await message.answer_photo(photo=photo_url, caption=caption, parse_mode="HTML", reply_markup=kb)


@dp.message(F.text == "\U0001f4c2 Kanallarimiz")
async def cmd_our_channels(message: Message):
    text = "\U0001f4e2 <b>Bizning rasmiy kanallarimiz:</b>\n\n"
    kb = InlineKeyboardMarkup(inline_keyboard=[])
    for name, user in CHANNELS.items():
        text += f"\U0001f539 {name}: {user}\n"
        kb.inline_keyboard.append([InlineKeyboardButton(text=name, url=f"https://t.me/{user[1:]}")])
    await message.answer(text, reply_markup=kb, parse_mode="HTML")

@dp.message(F.text == "\U0001f4ca Statistika")
@dp.message(Command("stats"))
async def cmd_stats(message: Message):
    uid = message.from_user.id
    if uid not in ADMIN_IDS:
        # For regular users, maybe just show their own referral link quietly or nothing
        return
        
    try:
        u_total = supabase.table('users').select('*', count='exact').execute().count
        m_total = supabase.table('movies').select('*', count='exact').execute().count
        msg = (f"\U0001f6e0 <b>Admin Stats:</b>\n\n"
               f"\U0001f465 Foydalanuvchilar: {u_total}\n"
               f"\U0001f3ac Kinolar: {m_total}")
        await message.answer(msg, parse_mode="HTML")
    except Exception as e:
        await message.answer(f"Xato: {e}")

@dp.message(F.text == "\u270d\ufe0f Kino so'rash")
async def cmd_ask(message: Message, state: FSMContext):
    await message.answer("Marhamat, qaysi kinoni topib berishimizni xohlaysiz? Nomini yozing:", reply_markup=get_cancel_kb())
    await state.set_state(BotAdminStates.waiting_for_movie_request)

@dp.message(BotAdminStates.waiting_for_movie_request, F.text)
async def process_movie_request(message: Message, state: FSMContext):
    if message.text == "\u274c Bekor qilish":
        await state.clear()
        return await message.answer("Bekor qilindi.", reply_markup=get_main_kb(message.from_user.id))
    
    # Notify Admins
    for admin_id in ADMIN_IDS:
        try:
            await bot.send_message(
                admin_id, 
                f"\U0001f4e9 <b>Yangi kino so'rovi!</b>\n\n"
                f"\U0001f464 Kimdan: {message.from_user.full_name} (@{message.from_user.username})\n"
                f"\U0001f3ac Nomi: <b>{message.text}</b>",
                parse_mode="HTML"
            )
        except: pass
        
    await message.answer("\u2705 So'rovingiz adminlarga yuborildi! Tez orada topishga harakat qilamiz.", reply_markup=get_main_kb(message.from_user.id))
    await state.clear()

@dp.message(F.text == "\U0001f6e0 Admin Panel")
@dp.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS: return
    kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="\U0001f3ac Kino"), KeyboardButton(text="\U0001f4fa Serial")], [KeyboardButton(text="\u274c Bekor qilish")]], resize_keyboard=True)
    await message.answer("Nima qo'shmoqchimiz?", reply_markup=kb)
    await state.set_state(BotAdminStates.waiting_for_type)

@dp.message(BotAdminStates.waiting_for_type, F.text.in_(["\U0001f3ac Kino", "\U0001f4fa Serial"]))
async def process_type(message: Message, state: FSMContext):
    is_serial = message.text == "\U0001f4fa Serial"
    await state.update_data(is_serial=is_serial, videos={})
    if is_serial:
        await state.update_data(videos={'_type': 'serial'})
        await message.answer("\u270d\ufe0f Serial nomini yozing:", reply_markup=get_cancel_kb())
        await state.set_state(BotAdminStates.waiting_for_title)
    else:
        await message.answer("\U0001f3a5 Kino videosini yuboring:", reply_markup=get_cancel_kb())
        await state.set_state(BotAdminStates.waiting_for_video)

# \U0001f6e1\ufe0f WRONG INPUT HANDLER (Video expected, got text/photo/etc)
@dp.message(BotAdminStates.waiting_for_video, ~F.video & ~F.document)
async def process_video_error(message: Message):
    await message.answer("\u274c <b>Iltimos, video fayl yuboring!</b>\n\n(Matn yoki rasm emas)", parse_mode="HTML")

@dp.message(BotAdminStates.waiting_for_video, F.video | F.document)
async def process_video(message: Message, state: FSMContext):
    fid = message.video.file_id if message.video else message.document.file_id
    data = await state.get_data()
    
    if data.get('is_serial'):
        await state.update_data(temp_fid=fid)
        vids = data.get('videos', {})
        existing_eps = [int(k) for k in vids.keys() if k.isdigit()]
        next_ep = max(existing_eps) + 1 if existing_eps else 1
        
        kb = InlineKeyboardMarkup(inline_keyboard=[])
        # Prominent button for the next logical episode
        kb.inline_keyboard.append([InlineKeyboardButton(text=f"\u2705 {next_ep}-qismmi?", callback_data=f"setep_{next_ep}")])
        
        row = []
        # Fallback grid for other numbers (1-16 or nearby)
        for i in range(1, 17):
            if i == next_ep: continue # Skip since it's already shown as the main button
            row.append(InlineKeyboardButton(text=str(i), callback_data=f"setep_{i}"))
            if len(row) == 4:
                kb.inline_keyboard.append(row)
                row = []
        if row: kb.inline_keyboard.append(row)
        
        await message.answer(f"\U0001f4fa Video qabul qilindi. Bu nechinchi qism?\n(Tavsiya: <b>{next_ep}-qism</b>)", parse_mode="HTML", reply_markup=kb)
        return

    # MOVIE FLOW (Quality selection removed per user request \U0001f680)
    await state.update_data(videos={'Standart': fid}, temp_fid=fid)
    await message.answer("\u270d\ufe0f Kino nomini yozing:", reply_markup=get_cancel_kb())
    await state.set_state(BotAdminStates.waiting_for_title)

# Quality handler removed (skipped)

@dp.message(BotAdminStates.waiting_for_title, F.text)
async def process_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text)
    await message.answer("\u270d\ufe0f Endi tavsif (description) yozing:", reply_markup=get_cancel_kb())
    await state.set_state(BotAdminStates.waiting_for_description)

@dp.message(BotAdminStates.waiting_for_description, F.text)
async def process_desc(message: Message, state: FSMContext):
    data = await state.get_data()
    await state.update_data(caption=f"\U0001f3ac <b>{data['title']}</b>\n\n{message.text}")
    
    if data.get('is_serial'):
        # BULK UPLOAD START \U0001f4fa\U0001f680
        await message.answer("\U0001f522 <b>Jami nechta mavsum (sezon) bor?</b>\n\n(Faqat raqam yozing, masalan: 5)", parse_mode="HTML", reply_markup=get_cancel_kb())
        await state.set_state(BotAdminStates.waiting_for_total_seasons)
        return

    # If NOT serial, go straight to poster ask
    await message.answer("\U0001f5bc <b>Poster uchun rasm yuboring:</b>\n\n(O'zim avtomatik linkka aylantirib olaman)", parse_mode="HTML", reply_markup=get_cancel_kb())
    await state.set_state(BotAdminStates.waiting_for_poster)

# \U0001f6e1\ufe0f WRONG INPUT HANDLER (Bulk Video expected)
@dp.message(BotAdminStates.waiting_for_bulk_videos, ~F.video & ~F.document)
async def process_bulk_error(message: Message):
    await message.answer("\u274c <b>Iltimos, faqat VIDEO fayl yuboring!</b>\n\n(Serial qismlarini yuklash jarayoni ketmoqda...)", parse_mode="HTML")

@dp.message(BotAdminStates.waiting_for_more_videos, F.text)
async def process_more(message: Message, state: FSMContext):
    if message.text == "\u2795 Yana video qo'shish":
        await message.answer("Videoni yuboring:")
        await state.set_state(BotAdminStates.waiting_for_video)
    elif message.text == "\u2705 Tugatish":
        await message.answer("\U0001f5bc <b>Poster uchun rasm linkini (URL) yuboring:</b>\n\n(Yoki shunchaki rasm yuboring, o'zim linkka aylantirib olaman)", parse_mode="HTML", reply_markup=get_cancel_kb())
        await state.set_state(BotAdminStates.waiting_for_poster)

# --- BULK SERIAL HANDLERS \U0001f4fa\U0001f680 ---
@dp.message(BotAdminStates.waiting_for_total_seasons, F.text)
async def process_total_seasons(message: Message, state: FSMContext):
    try:
        total = int(message.text.strip())
        await state.update_data(total_seasons=total, current_season=1)
        await message.answer(f"\u2705 Tushunarli, {total} ta mavsum.\n\nEndi <b>1-MAVSUMDA</b> nechta qism bor?", parse_mode="HTML")
        await state.set_state(BotAdminStates.waiting_for_episode_count)
    except:
        await message.answer("\u274c Iltimos, faqat raqam yozing!")

@dp.message(BotAdminStates.waiting_for_episode_count, F.text)
async def process_episode_count(message: Message, state: FSMContext):
    try:
        count = int(message.text.strip())
        data = await state.get_data()
        cur = data['current_season']
        
        await state.update_data(target_ep_count=count, received_ep_count=0)
        await message.answer(f"\u2705 <b>{cur}-mavsum: {count} ta qism.</b>\n\nVideolarni birma-bir tashlang. Men sanab turaman.", parse_mode="HTML")
        await state.set_state(BotAdminStates.waiting_for_bulk_videos)
    except:
        await message.answer("\u274c Iltimos, faqat raqam yozing!")

@dp.message(BotAdminStates.waiting_for_bulk_videos, F.video | F.document)
async def process_bulk_videos(message: Message, state: FSMContext):
    fid = message.video.file_id if message.video else message.document.file_id
    data = await state.get_data()
    
    cur_s = data['current_season']
    target = data['target_ep_count']
    received = data['received_ep_count'] + 1
    
    # Save Key: s1_e1, s1_e2...
    key = f"s{cur_s}_e{received}"
    vids = data.get('videos', {})
    vids[key] = fid
    await state.update_data(videos=vids, received_ep_count=received)
    
    # Progress Report
    if received < target:
        await message.answer(f"\U0001f4e5 <b>{cur_s}-mavsum {received}-qism</b> qabul qilindi. ({received}/{target})", parse_mode="HTML")
    else:
        # Season Finished!
        await message.answer(f"\u2705 <b>{cur_s}-mavsum TUGADI!</b> ({target}/{target})\n\nEndi shu mavsum uchun <b>Poster linkini</b> yuboring.", parse_mode="HTML")
        await state.set_state(BotAdminStates.waiting_for_poster)

# \U0001f6e1\ufe0f WRONG INPUT HANDLER (Poster expected)
@dp.message(BotAdminStates.waiting_for_poster, ~F.photo & ~F.text)
async def process_poster_error(message: Message):
    await message.answer("\u274c <b>Iltimos, RASM yoki URL link yuboring!</b>", parse_mode="HTML")

@dp.message(BotAdminStates.waiting_for_poster, F.photo)
async def process_poster_photo(message: Message, state: FSMContext):
    photo = message.photo[-1]
    await state.update_data(poster_fid=photo.file_id) # SAVE TELEGRAM FID AS BACKUP!
    file_io = await bot.download(photo)
    file_data = file_io.getvalue()
    
    msg = await message.answer("\U0001f504 Rasm linkka aylantirilmoqda...")
    url = await upload_bytes_to_cloud(file_data)
    if url:
        await msg.delete()
        # Mock text message
        message.text = url
        await process_poster(message, state)
    else:
        await msg.edit_text("\u274c Rasmni linkka aylantirib bo'lmadi. Iltimos, tayyor link yuboring (URL).")

@dp.message(BotAdminStates.waiting_for_poster, F.text)
async def process_poster(message: Message, state: FSMContext):
    url = message.text.strip()
    data = await state.get_data()
    
    # URL validation
    if not url.startswith("http"):
        await message.answer("\u274c Iltimos, to'g'ri HTTP/HTTPS link yuboring!")
        return

    # If NOT serial, ask for Genre
    if not data.get('is_serial'):
        await state.update_data(poster_url=url)
        kb = ReplyKeyboardMarkup(keyboard=[
            [KeyboardButton(text="\U0001f3ac Kino"), KeyboardButton(text="\U0001f984 Multfilm")],
            [KeyboardButton(text="\U0001f4fa Serial"), KeyboardButton(text="\U0001f9b8\u200d\u2642\ufe0f Marvel")],
            [KeyboardButton(text="\u274c Bekor qilish")]
        ], resize_keyboard=True)
        await message.answer("\U0001f4c2 <b>Bu videoning turi qanday?</b>", parse_mode="HTML", reply_markup=kb)
        await state.set_state(BotAdminStates.waiting_for_genre)
        return

    # SERIAL FLOW \U0001f4fa
    await message.answer(f"\u2705 <b>{data['current_season']}-mavsum posteri saqlandi!</b>", parse_mode="HTML", reply_markup=types.ReplyKeyboardRemove())
    await state.update_data(poster_url=url, genre="Serial") # Default genre
    
    # AUTO-CHANNEL LOGIC (Skip question if admin is mapped) \U0001f6e1\ufe0f
    target_ch_name = ADMIN_CHANNEL_MAP.get(message.from_user.id)
    if target_ch_name and target_ch_name in CHANNELS:
        await state.update_data(target_channel=CHANNELS[target_ch_name])
        await finish_serial_season(message, state)
    else:
        # If no mapping (like Super Admin), still ask or can be defaulted
        await finish_serial_season(message, state)

async def finish_serial_season(message: Message, state: FSMContext):
    data = await state.get_data()
    url = data['poster_url']
    saved_mid = None
    
    # DATABASE SAVE/UPDATE \U0001f4be
    try:
        vids = data.get('videos', {})
        ins = {
            'caption': data['caption'][:1020],
            'video_file_id': json.dumps(vids),
            'video_url': json.dumps(data.get('video_urls_map', {})),
            'poster_url': url,
            'genre': data.get('genre', 'Serial'),
            'is_vip': 0, 'views': 0
        }
        saved_mid = data.get('mid_current')
        if saved_mid:
            supabase.table('movies').update(ins).eq('id', saved_mid).execute()
        else:
            res = supabase.table('movies').insert(ins).execute()
            saved_mid = res.data[0]['id']
            await state.update_data(mid_current=saved_mid)
    except Exception as e:
        logger.error(f"DB Error: {e}") 
    
    # 2. Post to Channel (REMOVED - per user request to avoid "ugly" partial posts)
    # The admin can now post manually from the bot interface when they want.
    cur_s = data.get('current_season', 1)
    await message.answer(f"\u2705 <b>{cur_s}-mavsum bazaga muvaffaqiyatli saqlandi!</b>", parse_mode="HTML", reply_markup=types.ReplyKeyboardRemove())

    # 3. LOOP LOGIC \U0001f504
    if data['current_season'] < data['total_seasons']:
        next_s = data['current_season'] + 1
        await state.update_data(current_season=next_s)
        await message.answer(f"\u23ef <b>Davom etamiz!</b>\n\n{next_s}-mavsumda nechta qism bor?", parse_mode="HTML", reply_markup=get_cancel_kb())
        await state.set_state(BotAdminStates.waiting_for_episode_count)
    else:
        await message.answer("\U0001f389 <b>Barcha mavsumlar joylandi!</b>\n\n\U0001f4e2 Endi qaysi kanalga chiqarilsin?", reply_markup=get_channels_kb())
        await state.set_state(BotAdminStates.waiting_for_serial_final_post)

@dp.message(BotAdminStates.waiting_for_serial_final_post, F.text)
async def process_serial_final_post(message: Message, state: FSMContext):
    if message.text not in CHANNELS:
        await message.answer("Iltimos, tugmalardan foydalaning.")
        return
    
    data = await state.get_data()
    channel = CHANNELS[message.text]
    mid = data.get('mid_current')
    
    # Final Post to Channel
    try:
        cap = f"\U0001f3ac <b>{data['title']}</b>\n\n\u2705 <b>Barcha mavsumlar va qismlar joylandi!</b>\n\n\U0001f37f Marhamat, botimizda barcha mavsumlarni to'liq holda tomosha qiling."
        bot_p = await bot.get_me()
        btn = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="\u25b6\ufe0f Botda ko'rish", url=f"https://t.me/{bot_p.username}?start={mid}")]])
        
        await bot.send_photo(channel, photo=data['poster_url'], caption=cap, parse_mode="HTML", reply_markup=btn)
        
        # OFFER BULK LINK MODE \U0001f517\U0001f680
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="\U0001f517 HA, LINKLARNI QO'SHISH", callback_data=f"bulklink_{mid}")],
            [InlineKeyboardButton(text="\U0001f3e0 SHART EMAS, CHIQISH", callback_data="main_menu")]
        ])
        await message.answer(f"\U0001f389 <b>Serial muvaffaqiyatli yakunlandi!</b>\n\nEndi ushbu serial qismlari uchun onlayn linklarni (MP4) bittada qo'shishni xohlaysizmi?", parse_mode="HTML", reply_markup=kb)
    except Exception as e:
        logger.error(f"Final post error: {e}")
        await message.answer(f"\u274c Xato: {e}", reply_markup=get_main_kb(message.from_user.id))
    
    await state.clear()

@dp.callback_query(F.data.startswith("setep_"))
async def cb_set_episode(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS: return
    
    ep_num = int(callback.data.split("_")[1])
    data = await state.get_data()
    cur_s = data.get('current_season', 1)

    # Correct Key Format: s{cur_s}_e{ep_num}
    full_ep_key = f"s{cur_s}_e{ep_num}"
    
    vids = data.get('videos', {'_type': 'serial'})
    vids[full_ep_key] = data['temp_fid'] # Save with proper key
    await state.update_data(videos=vids)
    
    kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="\u2705 Tugatish"), KeyboardButton(text="\u2795 Yana qism qo'shish")], [KeyboardButton(text="\u274c Bekor qilish")]], resize_keyboard=True, is_persistent=True)
    try:
        await callback.message.delete() # Clean up inline kb
    except: pass
    await callback.message.answer(f"\u2705 {cur_s}-mavsum, {ep_num}-qism saqlandi.\n\nKeyingi qadam?", reply_markup=kb)
    await state.set_state(BotAdminStates.waiting_for_serial_more)
    await callback.answer()

@dp.message(BotAdminStates.waiting_for_serial_more, F.text)
async def process_serial_more(message: Message, state: FSMContext):
    if message.text == "\u2795 Yana qism qo'shish":
        await message.answer("Keyingi qism videosini yuboring:", reply_markup=get_cancel_kb())
        await state.set_state(BotAdminStates.waiting_for_video)
    elif message.text == "\u2705 Tugatish":
        # AUTO-CHANNEL LOGIC (Skip question if admin is mapped) \U0001f6e1\ufe0f
        target_ch_name = ADMIN_CHANNEL_MAP.get(message.from_user.id, "Asosiy \U0001f3ac")
        await state.update_data(target_channel=CHANNELS[target_ch_name])
        
        data = await state.get_data()
        if data.get('is_serial'):
            await finish_serial_season(message, state)
            return

@dp.message(BotAdminStates.waiting_for_genre, F.text)
async def process_genre_choice(message: Message, state: FSMContext):
    # Clean text from emojis
    g_text = message.text.replace("\U0001f3ac ", "").replace("\U0001f984 ", "").replace("\U0001f4fa ", "").replace("\U0001f9b8\u200d\u2642\ufe0f ", "").strip()
    if g_text not in ["Kino", "Multfilm", "Serial", "Marvel"]:
        await message.answer("Iltimos, tugmalardan foydalaning.")
        return
        
    await state.update_data(genre=g_text)
    
    # NEW: Ask for Video URL (Optional) \U0001f37f
    kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="\u23ed O'tkazib yuborish")]], resize_keyboard=True)
    await message.answer("\U0001f517 <b>Ushbu kinoning video linki bormi?</b>\n(Saytda ko'rish uchun .mp4 yoki YouTube linkini yuboring. Bo'lmasa o'tkazib yuboring).", parse_mode="HTML", reply_markup=kb)
    await state.set_state(BotAdminStates.waiting_for_video_url)

@dp.message(BotAdminStates.waiting_for_video_url, F.text)
async def process_video_url(message: Message, state: FSMContext):
    v_url = message.text.strip()
    if v_url != "\u23ed O'tkazib yuborish":
        if not v_url.startswith("http"):
            await message.answer("\u274c Iltimos, to'g'ri link yuboring yoki o'tkazib yuboring.")
            return
        await state.update_data(video_url=v_url)
    else:
        await state.update_data(video_url=None)

    await message.answer("\u2705 Video link saqlandi!\n\n\U0001f4e2 Qaysi kanalga chiqarilsin?", reply_markup=get_channels_kb())
    await state.set_state(BotAdminStates.waiting_for_channel)

@dp.message(BotAdminStates.waiting_for_channel, F.text)
async def process_channel_select(message: Message, state: FSMContext):
    if message.text not in CHANNELS:
        await message.answer("Iltimos, tugmalardan foydalaning.")
        return
    await state.update_data(target_channel=CHANNELS[message.text])
    
    data = await state.get_data()
    if data.get('is_serial'):
        await finish_serial_season(message, state)
        return

    # Movie logic continues...
    vids = data.get('videos', {})
    if data.get('poster_fid'):
        vids['_poster_fid'] = data['poster_fid'] # Save backup File ID

    try:
        ins = {
            'caption': data['caption'][:1020],
            'video_file_id': json.dumps(vids),
            'poster_url': data['poster_url'],
            'genre': data['genre'],
            'video_url': data.get('video_url'), # NEW: Stream link \U0001f37f
            'is_vip': 0,
            'views': 0
        }
        res = supabase.table('movies').insert(ins).execute()
        mid = res.data[0]['id']
        bot_p = await bot.get_me()
        btn = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="\u25b6\ufe0f Ko'rish", url=f"https://t.me/{bot_p.username}?start={mid}")]])
        share_caption = f"{data['caption']}\n\n\U0001f194 Kod: {mid}"[:1020]
        
        target = data.get('target_channel', PRIMARY_CHANNEL)
        
        # SEND PHOTO WITH GUARANTEED DISPLAY \U0001f6e1\ufe0f
        async def _force_photo_post(chat_id, url, caption, markup, fid=None):
            try:
                # Try 1: Original URL
                return await bot.send_photo(chat_id, photo=url, caption=caption, parse_mode="HTML", reply_markup=markup)
            except:
                # Try 2: If we have Telegram File ID, use it (Instant)
                if fid:
                    try: return await bot.send_photo(chat_id, photo=fid, caption=caption, parse_mode="HTML", reply_markup=markup)
                    except: pass
                # Try 3: Re-upload to a fresh cloud and try again
                new_image_url = await upload_image_from_url(url)
                if new_image_url:
                    try:
                        res_msg = await bot.send_photo(chat_id, photo=new_image_url, caption=caption, parse_mode="HTML", reply_markup=markup)
                        # Sync new good URL back to DB
                        supabase.table('movies').update({'poster_url': new_image_url}).eq('id', mid).execute()
                        return res_msg
                    except: pass
            
            # Final Fallback: Only if EVERYTHING fails, warn admin instead of posting ugly link to channel
            await message.answer(f"\u26a0\ufe0f Kanalga rasmli post chiqarib bo'lmadi (ID: {mid}). Iltimos rasm linkini tekshiring.")
            return None

        await _force_photo_post(target, data['poster_url'], share_caption, btn, data.get('poster_fid'))

        await message.answer(f"\u2705 Qo'shildi! Kod: {mid}\nKanalga yuborildi: {target}", reply_markup=get_main_kb(message.from_user.id))
    except Exception as e:
        logger.error(f"Add error: {e}")
        await message.answer(f"Xato: {e}")
    await state.clear()

@dp.callback_query(F.data.startswith("post_"))
async def cb_post_channel(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS: return
    mid = callback.data.split("_")[1]
    movie = await asyncio.to_thread(get_movie, mid)
    if movie:
        try:
            bot_p = await bot.get_me()
            btn = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="\u25b6\ufe0f Ko'rish", url=f"https://t.me/{bot_p.username}?start={mid}")]])
            cap = f"{movie['caption']}\n\n\U0001f194 Kod: {mid}\n\U0001f4c2 Janr: {movie['genre']}"[:1020]
            
            # Use backup photo if available
            photo = movie['poster_url']
            try:
                vids = json.loads(movie['video_file_id'])
                if vids.get('_poster_fid'): photo = vids['_poster_fid']
            except: pass
            
            # Guaranteed Photo Delivery \U0001f6e1\ufe0f
            async def _force_post_standalone(chat_id, url_orig, caption, markup, fid=None):
                try: return await bot.send_photo(chat_id, photo=url_orig, caption=caption, parse_mode="HTML", reply_markup=markup)
                except:
                    if fid:
                        try: return await bot.send_photo(chat_id, photo=fid, caption=caption, parse_mode="HTML", reply_markup=markup)
                        except: pass
                    nu = await upload_image_from_url(url_orig)
                    if nu:
                        try:
                             ms = await bot.send_photo(chat_id, photo=nu, caption=caption, parse_mode="HTML", reply_markup=markup)
                             supabase.table('movies').update({'poster_url': nu}).eq('id', mid).execute()
                             return ms
                        except: pass
                return None

            if await _force_post_standalone(PRIMARY_CHANNEL, photo, cap, btn, photo if str(photo).startswith('AgAC') else None):
                await callback.answer("\u2705 Kanalga rasm bilan chiqarildi!")
            else:
                await callback.answer("\u274c Rasm yuklashda xato, kanalga chiqarilmadi.", show_alert=True)
        except Exception as e:
            logger.error(f"Post error: {e}")
            await callback.answer("\u274c Xatolik yuz berdi", show_alert=True)

# --- BROADCAST ---
@dp.message(Command("reklama"))
async def cmd_reklama(message: Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS: return
    await message.answer("Xabarni yuboring:", reply_markup=get_cancel_kb())
    await state.set_state(BotAdminStates.waiting_for_broadcast)

@dp.message(BotAdminStates.waiting_for_broadcast)
async def process_broadcast(message: Message, state: FSMContext):
    if message.text == "\u274c Bekor qilish":
        await state.clear()
        return await message.answer("Bekor qilindi.", reply_markup=get_main_kb(message.from_user.id))
    await message.answer("\U0001f680 Reklama boshlandi...")
    users_data = supabase.table('users').select('user_id').execute().data
    count = 0
    for u in users_data:
        try:
            await bot.copy_message(u['user_id'], message.chat.id, message.message_id)
            count += 1
            await asyncio.sleep(0.05)
        except: pass
    await message.answer(f"\u2705 {count} ta foydalanuvchiga yuborildi.", reply_markup=get_main_kb(message.from_user.id))
    await state.clear()

# --- INLINE SEARCH ---
@dp.inline_query()
async def inline_search(query: InlineQuery):
    uid = query.from_user.id
    text = query.query.strip()
    articles = []
    
    # 1. Check Subscription \u2757
    if not await check_sub(uid):
        articles.append(InlineQueryResultArticle(
            id="sub_check",
            title="\u2757 Botdan foydalanish uchun kanalimizga a'zo bo'ling",
            description="Obuna bo'lish uchun bosing",
            thumbnail_url="https://i.ibb.co/VvYfG8P/warning.png",
            input_message_content=InputTextMessageContent(message_text="/start")
        ))
        await query.answer(articles, cache_time=1, is_personal=True)
        return

    if not text:
        await query.answer([], cache_time=1, is_personal=True)
        return
    
    results = await asyncio.to_thread(search_movies, text)
    
    for r in results:
        try:
            raw_cap = r.get('caption', '\U0001f3ac Kino')
            first_line = raw_cap.split('\n')[0]
            clean_title = first_line.replace('<b>','').replace('</b>','').replace('\U0001f3ac','').replace('\U0001f4fa','').strip()
            
            p_url = r.get('poster_url', '')
            thumb = p_url if p_url and str(p_url).startswith('http') else "https://i.ibb.co/47wFqC8/poster-placeholder.png"

            articles.append(InlineQueryResultArticle(
                id=str(uuid.uuid4()),
                title=f"\U0001f3ac {clean_title}",
                description=f"\U0001f37f Ko'rish uchun bosing | \U0001f441 {r.get('views', 0)}",
                thumbnail_url=thumb,
                thumbnail_width=100,
                thumbnail_height=140,
                input_message_content=InputTextMessageContent(message_text=f"id_{r['id']}")
            ))
        except: continue
    
    await query.answer(articles, cache_time=1, is_personal=True)

# --- DIRECT DELETE BY ID (CMD: /delete123) ---
@dp.message(F.text.regexp(r'^/delete(\d+)$'))
async def cmd_delete_by_id(message: Message):
    if message.from_user.id not in ADMIN_IDS: return
    try:
        mid = message.text.replace("/delete", "").strip()
        movie = await asyncio.to_thread(get_movie, mid)
        if movie:
            await asyncio.to_thread(lambda: supabase.table('movies').delete().eq('id', mid).execute())
            await message.answer(f"\u2705 Kino/Serial (ID: {mid}) muvaffaqiyatli o'chirildi.")
        else:
            await message.answer(f"\u274c ID: {mid} bo'lgan kino topilmadi.")
    except Exception as e:
        await message.answer(f"Xato: {e}")

# --- DANGER ZONE: DELETE ALL (Must be before generic text handler) ---
@dp.message(Command("delall"))
async def cmd_del_all(message: Message, state: FSMContext):
    if message.from_user.id not in ADMIN_IDS: return
    kb = ReplyKeyboardMarkup(keyboard=[[KeyboardButton(text="\u26a0\ufe0f HA, HAMMASINI O'CHIRISH"), KeyboardButton(text="\u274c Bekor qilish")]], resize_keyboard=True, is_persistent=True)
    await message.answer("\u26a0\ufe0f <b>DIQQAT!</b>\n\nBarcha kinolarni bazadan o'chirmoqchimisiz?\nBu amalni orqaga qaytarib bo'lmaydi!", reply_markup=kb, parse_mode="HTML")
    await state.set_state(BotAdminStates.are_you_sure)

@dp.message(BotAdminStates.are_you_sure)
async def process_del_all_confirm(message: Message, state: FSMContext):
    if message.text == "\u26a0\ufe0f HA, HAMMASINI O'CHIRISH":
        try:
            # First, clear favorites to avoid foreign key constraints
            try: supabase.table('favorites').delete().gt('id', -1).execute()
            except: pass
            
            # Then delete all movies
            supabase.table('movies').delete().gt('id', -1).execute()
            await message.answer("\u2705 Barcha kinolar va sevimlilar tozalandi.", reply_markup=get_main_kb(message.from_user.id))
        except Exception as e:
            await message.answer(f"Xato: {e}", reply_markup=get_main_kb(message.from_user.id))
    else:
        await message.answer("Bekor qilindi.", reply_markup=get_main_kb(message.from_user.id))
    await state.clear()

@dp.message(BotAdminStates.waiting_for_link_update)
async def process_link_update(message: Message, state: FSMContext):
    uid = message.from_user.id
    msg_text = message.text.strip() if message.text else ""

    if msg_text == "\u274c Bekor qilish" or msg_text == "\U0001f3e0 Bosh menyu":
        await state.clear()
        await message.answer("Amal bekor qilindi.", reply_markup=get_main_kb(uid))
        return
    
    if not msg_text.startswith("http"):
        await message.answer("\u274c Iltimos, to'g'ri link yuboring (HTTP bilan boshlanishi kerak).")
        return
    
    data = await state.get_data()
    mid = data.get('edit_mid')
    edit_type = data.get('edit_type', 'movie') # Support BOTH
    
    try:
        # Fetch current movie data
        res = await asyncio.to_thread(lambda: supabase.table('movies').select('*').eq('id', mid).execute())
        if not res.data:
            await message.answer("\u274c Xato: Bunday ID dagi kino bazada topilmadi.")
            await state.clear()
            return

        movie = res.data[0]
        
        if edit_type == 'serial' and data.get('edit_ep_key'):
            # Handle Serial JSON Storage
            ep_key = data.get('edit_ep_key')
            url_map = {}
            old_val = movie.get('video_url')
            if old_val and old_val.startswith('{'):
                try: url_map = json.loads(old_val)
                except: url_map = {}
            
            url_map[ep_key] = msg_text
            supabase.table('movies').update({'video_url': json.dumps(url_map)}).eq('id', mid).execute()
            
            # SMART AUTO-ADVANCE \U0001f680
            parts = ep_key.split('_e')
            s_key = parts[0]
            curr_e = int(parts[1])
            next_e = curr_e + 1
            
            kb = InlineKeyboardMarkup(inline_keyboard=[
                [InlineKeyboardButton(text=f"\u27a1\ufe0f {next_e}-qismni qo'shish", callback_data=f"selepisode_{mid}_{s_key}_e{next_e}")],
                [InlineKeyboardButton(text="\u2705 Tugatish", callback_data=f"selseason_{mid}_{s_key}")]
            ])
            await message.answer(f"\u2705 <b>{curr_e}-qism</b> muvaffaqiyatli saqlandi! \u2728\n\nKeyingisini qo'shasizmi yoki mavsum ro'yxatiga qaytasizmi?", reply_markup=kb, parse_mode="HTML")
            await state.clear()
        else:
            # Single Movie Update OR Legacy Serial Override
            supabase.table('movies').update({'video_url': msg_text}).eq('id', mid).execute()
            await message.answer(f"\u2705 <b>ID {mid}</b> ko'rish linki muvaffaqiyatli yangilandi!", parse_mode="HTML", reply_markup=get_main_kb(uid))
            await state.clear()
            await deliver_movie(message, mid)
            
    except Exception as e:
        await message.answer(f"\u274c Xato: {e}")
        await state.clear()


@dp.callback_query(F.data.startswith("bulklink_"))
async def cb_bulk_link_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS: return
    mid = callback.data.split("_")[1]
    movie = await asyncio.to_thread(get_movie, mid)
    if not movie: return
    vids = json.loads(movie['video_file_id'])
    eps = sorted([k for k in vids.keys() if k.startswith('s') and '_e' in k], key=lambda x: (int(x.split('_')[0][1:]), int(x.split('_')[1][1:])))
    if not eps:
        await callback.answer("\u26a0\ufe0f Qismlar topilmadi.", show_alert=True)
        return
    await state.update_data(bulk_mid=mid, bulk_eps=eps, bulk_idx=0, bulk_urls={})
    await callback.message.answer(f"\U0001f680 <b>Bulk Link Mode Yoqildi!</b>\n\n\U0001f4fa <b>{eps[0]}</b> uchun onlayn linkni yuboring:\n<i>(O'tkazib yuborish uchun '.' nuqta yuboring)</i>", parse_mode="HTML", reply_markup=get_cancel_kb())
    await state.set_state(BotAdminStates.waiting_for_bulk_videos)
    await callback.answer()

@dp.message(BotAdminStates.waiting_for_bulk_videos)
async def process_bulk_links(message: Message, state: FSMContext):
    if message.text == "\u274c Bekor qilish":
        await state.clear()
        return await message.answer("Bekor qilindi.", reply_markup=get_main_kb(message.from_user.id))
    data = await state.get_data()
    idx, eps, urls, mid = data['bulk_idx'], data['bulk_eps'], data['bulk_urls'], data['bulk_mid']
    if message.text != ".": urls[eps[idx]] = message.text.strip()
    idx += 1
    if idx < len(eps):
        await state.update_data(bulk_idx=idx, bulk_urls=urls)
        await message.answer(f"\u2705 Saqlandi. Endi <b>{eps[idx]}</b> uchun link yuboring:", parse_mode="HTML")
    else:
        supabase.table('movies').update({'video_url': json.dumps(urls)}).eq('id', mid).execute()
        await message.answer("\U0001f38a <b>HAMMASI TAYYOR!</b>\nBarcha qismlar linklari muvaffaqiyatli saqlandi.", parse_mode="HTML", reply_markup=get_main_kb(message.from_user.id))
        await state.clear()

@dp.callback_query(F.data.startswith("editpost_"))
async def cb_edit_poster_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS: return
    mid = callback.data.split("_")[1]
    movie = await asyncio.to_thread(get_movie, mid)
    if not movie: return
    
    await state.update_data(edit_mid=mid)
    await callback.message.answer(f"\U0001f5bc <b>{movie['caption'].splitlines()[0]}</b> uchun yangi poster yuboring:\n\n<i>(Rasm linkini yuboring yoki rasmning o'zini tashlang)</i>", parse_mode="HTML", reply_markup=get_cancel_kb())
    await state.set_state(BotAdminStates.waiting_for_poster_update)
    await callback.answer()

@dp.message(BotAdminStates.waiting_for_poster_update, F.photo | F.text)
async def process_poster_update(message: Message, state: FSMContext):
    uid = message.from_user.id
    data = await state.get_data()
    mid = data.get('edit_mid')
    
    new_url = None
    if message.photo:
        msg = await message.answer("\U0001f504 Rasm linkka aylantirilmoqda...")
        photo = message.photo[-1]
        file_io = await bot.download(photo)
        new_url = await upload_bytes_to_cloud(file_io.getvalue())
        await msg.delete()
    else:
        new_url = message.text.strip()
        if not new_url.startswith("http"):
            return await message.answer("\u274c Iltimos, to'g'ri rasm linkini yuboring!")

    if new_url:
        try:
            await asyncio.to_thread(lambda: supabase.table('movies').update({'poster_url': new_url}).eq('id', mid).execute())
            await message.answer("\u2705 Poster muvaffaqiyatli yangilandi!", reply_markup=get_main_kb(uid))
            await state.clear()
            await deliver_movie(message, mid)
        except Exception as e:
            await message.answer(f"\u274c Xato: {e}")
    else:
        await message.answer("\u274c Nimadir xato ketdi, qaytadan urinib ko'ring.")

@dp.callback_query(F.data == "main_menu")
async def cb_main_menu(callback: CallbackQuery):
    await callback.message.answer("Bosh menyu:", reply_markup=get_main_kb(callback.from_user.id))
    await callback.answer()

@dp.callback_query(F.data.startswith("editlink_"))
async def cb_edit_link_start(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS: return
    mid = callback.data.split("_")[1]
    movie = await asyncio.to_thread(get_movie, mid)
    if not movie: return
    
    vids = {}
    try: vids = json.loads(movie['video_file_id'] or '{}')
    except: vids = {}

    is_serial = (vids.get('_type') == 'serial') or \
                ('serial' in (movie.get('genre') or '').lower()) or \
                any(k.startswith('s') and '_e' in k for k in vids.keys()) or \
                len([k for k in vids.keys() if k.isdigit()]) > 1
    
    if not is_serial:
        await state.update_data(edit_mid=mid, edit_type='movie')
        await callback.message.answer(f"\U0001f3ac <b>{movie['caption'].splitlines()[0]}</b> uchun onlayn ko'rish (MP4) linkini yuboring:", parse_mode="HTML")
        await state.set_state(BotAdminStates.waiting_for_link_update)
    else:
        # Serial flow - Identify seasons
        seasons = sorted(list(set([k.split('_')[0] for k in vids.keys() if k.startswith('s') and '_e' in k])))
        
        # LEGACY: If no sX_eY keys, but it's a serial, check for numeric keys (Season 1)
        if not seasons:
            num_keys = [k for k in vids.keys() if k.isdigit()]
            if num_keys:
                seasons = ['s1']

        if not seasons:
            await callback.answer("\u26a0\ufe0f Bu serialda hali qismlar yo'q.", show_alert=True)
            return

        kb = InlineKeyboardMarkup(inline_keyboard=[])
        for s in seasons:
            kb.inline_keyboard.append([InlineKeyboardButton(text=f"\U0001f4c5 {s.replace('s','')}-mavsum", callback_data=f"selseason_{mid}_{s}")])
        kb.inline_keyboard.append([InlineKeyboardButton(text="\u274c Bekor qilish", callback_data=f"show_{mid}")])
        
        # Use answer instead of edit_caption if the previous message wasn't what we expected
        try:
            await callback.message.edit_caption(caption="\u2753 <b>Qaysi mavsum uchun link qo'shmoqchisiz?</b>", reply_markup=kb, parse_mode="HTML")
        except:
            await callback.message.answer("\u2753 <b>Qaysi mavsum uchun link qo'shmoqchisiz?</b>", reply_markup=kb, parse_mode="HTML")
    await callback.answer()

@dp.callback_query(F.data.startswith("selseason_"))
async def cb_sel_season(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS: return
    _, mid, s_key = callback.data.split("_")
    movie = await asyncio.to_thread(get_movie, mid)
    vids = json.loads(movie['video_file_id'])
    
    # NEW FORMAT KEYS (s1_e1)
    eps = [int(k.split('_e')[1]) for k in vids.keys() if k.startswith(s_key + '_')]
    
    # LEGACY FALLBACK: If s_key is s1 and no eps found, try numeric keys
    if s_key == 's1' and not eps:
        eps = [int(k) for k in vids.keys() if k.isdigit()]
        
    eps = sorted(list(set(eps)))
    
    url_map = {}
    try: url_map = json.loads(movie.get('video_url') or '{}')
    except: url_map = {}

    kb = InlineKeyboardMarkup(inline_keyboard=[])
    row = []
    for e in eps:
        full_key = f"{s_key}_e{e}"
        status = "\u2705" if url_map.get(full_key) else "\u274c"
        row.append(InlineKeyboardButton(text=f"{status} {e}-q", callback_data=f"selepisode_{mid}_{s_key}_e{e}"))
        if len(row) == 4:
            kb.inline_keyboard.append(row)
            row = []
    if row: kb.inline_keyboard.append(row)
    kb.inline_keyboard.append([InlineKeyboardButton(text="\u2b05\ufe0f Orqaga", callback_data=f"editlink_{mid}")])
    
    text = f"\u2753 <b>{s_key.replace('s','')}-mavsum qismlari:</b>\n\n\u2705 - Link bor\n\u274c - Link yo'q\n\nQaysi birini yangilaymiz?"
    try:
        await callback.message.edit_caption(caption=text, reply_markup=kb, parse_mode="HTML")
    except:
        try:
            await callback.message.edit_text(text=text, reply_markup=kb, parse_mode="HTML")
        except:
            await callback.message.answer(text=text, reply_markup=kb, parse_mode="HTML")
    await callback.answer()

@dp.callback_query(F.data.startswith("selepisode_"))
async def cb_sel_episode(callback: CallbackQuery, state: FSMContext):
    if callback.from_user.id not in ADMIN_IDS: return
    parts = callback.data.split("_")
    mid, s_key, e_key = parts[1], parts[2], parts[3]
    full_key = f"{s_key}_{e_key}"
    
    await state.update_data(edit_mid=mid, edit_type='serial', edit_ep_key=full_key)
    await callback.message.answer(f"\U0001f517 <b>{full_key}</b> qismi uchun onlayn linkni yuboring:", parse_mode="HTML")
    await state.set_state(BotAdminStates.waiting_for_link_update)
    await callback.answer()

@dp.callback_query(F.data.startswith("ask_del_"))
async def cb_ask_del(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS: return
    mid = callback.data.split("_")[2]
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="\U0001f5d1\ufe0f HA, O'CHIRILSIN", callback_data=f"del_{mid}")],
        [InlineKeyboardButton(text="\u274c YO'Q, QOLSIN", callback_data=f"show_{mid}")]
    ])
    await callback.message.edit_caption(caption="\u26a0\ufe0f <b>Diqqat! Ushbu kinoni o'chirmoqchimisiz?</b>", parse_mode="HTML", reply_markup=kb)

@dp.callback_query(F.data.startswith("del_"))
async def cb_del(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS: return
    try:
        mid = callback.data.split("_")[1]
        supabase.table('movies').delete().eq('id', mid).execute()
        await callback.message.delete()
        await callback.answer("\u2705 Muvaffaqiyatli o'chirildi", show_alert=True)
    except Exception as e:
        await callback.answer(f"Xato: {e}", show_alert=True)


# --- ROCK PAPER SCISSORS BOT ENGINE (v6.0) ---
@dp.callback_query(F.data == "start_rps_bot", StateFilter("*"))
async def cb_start_rps_bot(callback: CallbackQuery, state: FSMContext):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="\u270a Tosh", callback_data="rps_rock"),
            InlineKeyboardButton(text="\u270c\ufe0f Qaychi", callback_data="rps_scissors"),
            InlineKeyboardButton(text="\u270b Qog'oz", callback_data="rps_paper")
        ]
    ])
    try:
        await callback.message.edit_text("<b>Tosh-Qaychi-Qog'oz!</b>\n\nBittasini tanlang:", reply_markup=kb, parse_mode="HTML")
    except:
        await callback.message.answer("<b>Tosh-Qaychi-Qog'oz!</b>\n\nBittasini tanlang:", reply_markup=kb, parse_mode="HTML")
    await callback.answer()

@dp.callback_query(F.data.startswith("rps_"), StateFilter("*"))
async def cb_rps_move(callback: CallbackQuery):
    user_move = callback.data.split("_")[1]
    moves = ['rock', 'paper', 'scissors']
    bot_move = random.choice(moves)
    
    emoji = {'rock': '\u270a', 'paper': '\u270b', 'scissors': '\u270c\ufe0f'}
    
    result = "Durang! \U0001f91d"
    if user_move == bot_move:
        result = "Durang! \U0001f91d"
    elif (user_move == 'rock' and bot_move == 'scissors') or \
         (user_move == 'scissors' and bot_move == 'paper') or \
         (user_move == 'paper' and bot_move == 'rock'):
        result = "Siz yutdingiz! \U0001f389"
    else:
        result = "Men yutdim! \U0001f608"
        
    text = f"<b>Natija:</b>\n\nSiz: {emoji[user_move]}\nMen: {emoji[bot_move]}\n\n<b>{result}</b>"
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="\U0001f504 Yana o'ynash", callback_data="start_rps_bot")]
    ])
    
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")
    await callback.answer()

@dp.callback_query(F.data == "start_reg", StateFilter("*"))
async def cb_start_reg(callback: CallbackQuery, state: FSMContext):
    await callback.message.edit_text("\U0001f3af <b>Registratsiya boshlandi!</b>\n\nIltimos, ismingizni yozing:", parse_mode="HTML")
    await state.set_state(RegistrationStates.waiting_for_name)
    await callback.answer()


# ============================================================
# \U0001f3af QUIZ ENGINE \u2014 No API keys needed, 100% offline!
# ============================================================
from quiz_data import QUIZ_DB, ENGLISH_LESSONS
import random as _random

# Track which questions each user has answered:
# {user_id: {category: set_of_answered_indices}}
_user_answered: dict = {}

def quiz_get_question(user_id: int, category: str):
    """Get a fresh (not yet answered) question for this user in this category."""
    cat_data = QUIZ_DB.get(category)
    if not cat_data: return None, []
    pool = cat_data["questions"]
    
    answered = _user_answered.setdefault(user_id, {}).setdefault(category, set())
    available = [i for i in range(len(pool)) if i not in answered]
    
    if not available: return None, []
    
    idx = _random.choice(available)
    answered.add(idx)
    q = pool[idx]
    opts = q["options"][:]
    _random.shuffle(opts)
    return q, opts

def quiz_categories_keyboard():
    cats = list(QUIZ_DB.keys())
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=c, callback_data=f"quiz_cat_{i}")]
        for i, c in enumerate(cats)
    ] + [[InlineKeyboardButton(text="\U0001f1ec\U0001f1e7 Ingliz tili o'rganish", callback_data="eng_learn")]])
    return kb

def quiz_question_keyboard(opts):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=opt, callback_data=f"quiz_ans_{opt[:40]}")] for opt in opts
    ] + [[InlineKeyboardButton(text="\u23ed Keyingi savol", callback_data="quiz_next"),
          InlineKeyboardButton(text="\U0001f3e0 Menyu", callback_data="quiz_home")]])

# Quiz state storage: {user_id: {"category": str, "correct_answer": str}}
_quiz_state: dict = {}

# User scores: {user_id: {"correct": int, "total": int}}
_quiz_scores: dict = {}

# ============================================================
# \U0001f3af QUIZ HANDLERS \u2014 Telegram Bot
# ============================================================

@dp.message(Command("quiz"))
async def cmd_quiz(message: Message):
    uid = message.from_user.id
    score = _quiz_scores.get(uid, {"correct": 0, "total": 0})
    cats = list(QUIZ_DB.keys())
    text = (
        "\U0001f3af <b>MEGA QUIZ \u2014 Bilim Testi!</b>\n\n"
        f"\U0001f4ca Sizning natijangiz: <b>{score['correct']}/{score['total']}</b>\n\n"
        "Quyidagi kategoriyalardan birini tanlang:"
    )
    await message.answer(text, parse_mode="HTML", reply_markup=quiz_categories_keyboard())

@dp.callback_query(F.data.startswith("quiz_cat_"))
async def cb_quiz_category(callback: CallbackQuery):
    idx = int(callback.data.split("_")[-1])
    cats = list(QUIZ_DB.keys())
    if idx >= len(cats): return await callback.answer("Xato!")
    cat = cats[idx]
    
    data = QUIZ_DB[cat]
    info = data.get("info", "Ushbu fan bo'yicha ma'lumotlar tez orada qo'shiladi.")
    
    # ADVANCED LEARNING: Enforced Step-by-Step
    text = (
        f"\U0001f4d6 <b>{cat} - PROFESSIONAL DARSLIK</b>\n\n"
        "<i>E'tibor bering! Siz avval ushbu darslikni o'rganib chiqishingiz shart. "
        "Test savollari aynan shu ma'lumotlar ichidan tushadi.</i>\n\n"
        "\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\n\n"
        f"{info}\n\n"
        "\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\u2501\n\n"
        "\u2705 <b>Hamma narsani tushundingizmi?</b> Agar tayyor bo'lsangiz, 'Testni boshlash' tugmasini bosing."
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="\U0001f680 TUSHUNDIM, TESTNI BOSHLASH", callback_data=f"start_test_{idx}")],
        [InlineKeyboardButton(text="\U0001f3e0 Boshqa yo'nalish", callback_data="quiz_home")]
    ])
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=kb)

@dp.callback_query(F.data.startswith("start_test_"))
async def cb_start_test(callback: CallbackQuery):
    uid = callback.from_user.id
    idx = int(callback.data.split("_")[-1])
    cats = list(QUIZ_DB.keys())
    cat = cats[idx]
    
    _quiz_state[uid] = {"category": cat, "correct_answer": ""}
    q, opts = quiz_get_question(uid, cat)
    if not q: return await callback.answer("Savollar qolmadi!")
    
    _quiz_state[uid]["correct_answer"] = q["a"]
    text = f"\U0001f4da <b>{cat}</b>\n\n\u2753 {q['q']}"
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=quiz_question_keyboard(opts))

@dp.callback_query(F.data.startswith("quiz_ans_"))
async def cb_quiz_answer(callback: CallbackQuery):
    uid = callback.from_user.id
    answer = callback.data[len("quiz_ans_"):]
    state = _quiz_state.get(uid)
    if not state:
        return await callback.answer("Yangi test boshlang: /quiz")
    correct = state.get("correct_answer", "")
    
    # Ensure User Score Exists
    if str(uid) not in _quiz_scores:
        _quiz_scores[str(uid)] = {"correct": 0, "total": 0, "streak": 0}
    
    scores = _quiz_scores[str(uid)]
    scores["total"] += 1
    
    if answer == correct or correct.startswith(answer):
        scores["correct"] += 1
        scores["streak"] = scores.get("streak", 0) + 1
        streak_msg = f"\n\U0001f525 <b>{scores['streak']}x Combo!</b>" if scores["streak"] > 2 else ""
        result = f"\u2705 <b>To'g'ri!</b>{streak_msg}\n\nJavob: <b>{correct}</b>"
    else:
        scores["streak"] = 0
        result = f"\u274c <b>Noto'g'ri!</b>\n\nSizning javobingiz: {answer}\n\u2705 To'g'ri javob: <b>{correct}</b>"
    
    save_quiz_scores()
    cat = state["category"]
    q, opts = quiz_get_question(uid, cat)
    _quiz_state[uid]["correct_answer"] = q["a"] if q else ""
    next_kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="\u23ed Keyingi savol", callback_data="quiz_next"),
         InlineKeyboardButton(text="\U0001f4ca Natija", callback_data="quiz_score"),
         InlineKeyboardButton(text="\U0001f3e0 Menyu", callback_data="quiz_home")]
    ])
    await callback.message.edit_text(result, parse_mode="HTML", reply_markup=next_kb)

@dp.callback_query(F.data == "quiz_next")
async def cb_quiz_next(callback: CallbackQuery):
    uid = callback.from_user.id
    state = _quiz_state.get(uid)
    if not state:
        return await callback.message.edit_text("Kategoriya tanlang:", reply_markup=quiz_categories_keyboard())
    cat = state["category"]
    q, opts = quiz_get_question(uid, cat)
    if not q:
        return await callback.answer("Barcha savollar tugatildi! /quiz")
    _quiz_state[uid]["correct_answer"] = q["a"]
    text = f"\U0001f4da <b>{cat}</b>\n\n\u2753 {q['q']}"
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=quiz_question_keyboard(opts))

@dp.callback_query(F.data == "quiz_score")
async def cb_quiz_score(callback: CallbackQuery):
    uid = str(callback.from_user.id)
    score = _quiz_scores.get(uid, {"correct": 0, "total": 0, "streak": 0})
    pct = round(score["correct"]/score["total"]*100) if score["total"] else 0
    if pct >= 90: emoji = "\U0001f3c6"
    elif pct >= 70: emoji = "\u2b50"
    elif pct >= 50: emoji = "\U0001f44d"
    else: emoji = "\U0001f4d6"
    
    # LEADERBOARD GENERATION \U0001f3c6
    sorted_users = sorted(_quiz_scores.items(), key=lambda x: x[1]['correct'], reverse=True)[:5]
    leaderboard_text = "\n\n<b>\U0001f3c5 KUNLIK REYTING (TOP-5):</b>\n"
    for i, (u_id, s) in enumerate(sorted_users, 1):
        medal = ["\U0001f947", "\U0001f948", "\U0001f949", "4\ufe0f\u20e3", "5\ufe0f\u20e3"][i-1] if i <=5 else ""
        # Get name from valid ID? Just mask it
        name = f"User {u_id[-4:]}" 
        leaderboard_text += f"{medal} <b>{name}</b>: {s['correct']} ball\n"

    text = (
        f"{emoji} <b>Sizning natijangiz:</b>\n"
        f"\u2705 To'g'ri: <b>{score['correct']}</b>\n"
        f"\u274c Noto'g'ri: <b>{score['total'] - score['correct']}</b>\n"
        f"\U0001f525 Streak: <b>{score.get('streak', 0)}</b>\n"
        f"\U0001f4ca Samaradorlik: <b>{pct}%</b>"
        f"{leaderboard_text}\n"
        "Davom etish uchun kategoriya tanlang:"
    )
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=quiz_categories_keyboard())

@dp.callback_query(F.data == "quiz_fact")
async def cb_quiz_fact(callback: CallbackQuery):
    fact = random.choice(DAILY_FACTS)
    await callback.message.edit_text(
        f"\U0001f525 <b>QIZIQARLI FAKT:</b>\n\n{fact}\n\n\U0001f4a1 <i>Har kuni yangi bilim oling!</i>",
        parse_mode="HTML",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="\U0001f519 Ortga", callback_data="quiz_home")]])
    )

@dp.callback_query(F.data == "quiz_home")
async def cb_quiz_home(callback: CallbackQuery):
    uid = str(callback.from_user.id)
    score = _quiz_scores.get(uid, {"correct": 0, "total": 0})
    text = (
        "\U0001f3af <b>MEGA QUIZ \u2014 Bilim Testi!</b>\n\n"
        f"\U0001f4ca Sizning natijangiz: <b>{score['correct']}/{score['total']}</b>\n\n"
        "Kategoriyani tanlang:"
    )
    kb = quiz_categories_keyboard()
    # Add random fact button to main quiz menu
    kb.inline_keyboard.insert(0, [InlineKeyboardButton(text="\U0001f525 Qiziqarli Fakt", callback_data="quiz_fact")])
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=kb)

# --- SCORE PERSISTENCE ---
SCORES_FILE = "quiz_scores.json"
def load_quiz_scores():
    global _quiz_scores
    if os.path.exists(SCORES_FILE):
        try:
            with open(SCORES_FILE, 'r') as f:
                _quiz_scores = json.load(f)
        except: _quiz_scores = {}

def save_quiz_scores():
    try:
        with open(SCORES_FILE, 'w') as f:
            json.dump(_quiz_scores, f)
    except: pass

# Load on startup
load_quiz_scores()


# ============================================================
# \U0001f1ec\U0001f1e7 ENGLISH LEARNING HANDLERS
# ============================================================

@dp.message(Command("english"))
async def cmd_english(message: Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="\U0001f4d6 Kundalik so'zlar", callback_data="eng_words")],
        [InlineKeyboardButton(text="\U0001f4dd Grammatika qoidalari", callback_data="eng_grammar")],
        [InlineKeyboardButton(text="\U0001f3af Ingliz tili testi", callback_data="quiz_cat_4")],
    ])
    await message.answer(
        "\U0001f1ec\U0001f1e7 <b>Ingliz tili o'rganish!</b>\n\n"
        "Nimani o'rganmoqchisiz?\n\n"
        "\U0001f4a1 Har kuni yangi so'zlar va qoidalar bilan mashq qilasiz!",
        parse_mode="HTML", reply_markup=kb
    )

@dp.callback_query(F.data == "eng_learn")
async def cb_eng_learn(callback: CallbackQuery):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="\U0001f4d6 Kundalik so'zlar", callback_data="eng_words")],
        [InlineKeyboardButton(text="\U0001f4dd Grammatika qoidalari", callback_data="eng_grammar")],
        [InlineKeyboardButton(text="\U0001f3af Ingliz tili testi", callback_data="quiz_cat_4")],
    ])
    await callback.message.edit_text(
        "\U0001f1ec\U0001f1e7 <b>Ingliz tili o'rganish!</b>\n\nNimani o'rganmoqchisiz?",
        parse_mode="HTML", reply_markup=kb
    )

@dp.callback_query(F.data == "eng_words")
async def cb_eng_words(callback: CallbackQuery):
    words = ENGLISH_LESSONS.get("Kundalik so'zlar", [])
    word = _random.choice(words)
    text = (
        f"\U0001f4d6 <b>Bugungi so'z:</b>\n\n"
        f"\U0001f1ec\U0001f1e7 <b>{word['en']}</b>\n"
        f"\U0001f1fa\U0001f1ff <b>{word['uz']}</b>\n\n"
        f"\U0001f4ac Misol: <i>{word['example']}</i>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="\U0001f504 Yangi so'z", callback_data="eng_words"),
         InlineKeyboardButton(text="\U0001f4dd Grammatika", callback_data="eng_grammar")],
        [InlineKeyboardButton(text="\U0001f3af Test", callback_data="quiz_cat_4")]
    ])
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=kb)

@dp.callback_query(F.data == "eng_grammar")
async def cb_eng_grammar(callback: CallbackQuery):
    rules = ENGLISH_LESSONS.get("Grammatika qoidalari", [])
    rule = _random.choice(rules)
    text = (
        f"\U0001f4dd <b>Grammatika qoidasi:</b>\n\n"
        f"\U0001f516 <b>{rule['rule']}</b>\n\n"
        f"\U0001f4cc {rule['explanation']}\n\n"
        f"\U0001f4ac Misol: <i>{rule['example']}</i>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="\U0001f504 Yangi qoida", callback_data="eng_grammar"),
         InlineKeyboardButton(text="\U0001f4d6 So'zlar", callback_data="eng_words")],
        [InlineKeyboardButton(text="\U0001f3af Test", callback_data="quiz_cat_4")]
    ])
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=kb)

# --- WEB SERVER INTEGRATION ---
async def handle_quiz_api(request):
    """API for the website quiz - serves random questions per category."""
    cat = request.query.get('cat', "\U0001f54c Islomiy bilimlar")
    cat_data = QUIZ_DB.get(cat)
    if not cat_data:
        return web.json_response({"error": "Category not found"}, status=404)
    pool = cat_data["questions"]
    q = _random.choice(pool)
    return web.json_response(q)

async def handle_home(request):
    response = web.FileResponse('./index.html')
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '0'
    return response

async def handle_manifest(request):
    icon_url = "https://cdn-icons-png.flaticon.com/512/2504/2504947.png" # Fallback
    try:
        res = await asyncio.to_thread(lambda: supabase.table('movies').select('poster_url').eq('id', PROMO_CONFIG_ID).execute())
        if res.data and res.data[0].get('poster_url'):
            icon_url = res.data[0]['poster_url']
    except: pass

    manifest = {
        "name": "FILMFLOW \u2022 AETHER CORE",
        "short_name": "FILMFLOW",
        "description": "Premium onlayn kinoteatr va AI tizimi. Eng sara filmlar, seriallar va intellektual yordamchi.",
        "start_url": "/?pwa=true",
        "display": "standalone",
        "background_color": "#05070a",
        "theme_color": "#FFD700",
        "orientation": "portrait",
        "icons": [{
            "src": icon_url,
            "sizes": "192x192",
            "type": "image/png",
            "purpose": "any maskable"
        }, {
            "src": icon_url,
            "sizes": "512x512",
            "type": "image/png",
            "purpose": "any maskable"
        }]
    }
    return web.json_response(manifest)

async def handle_sw(request):
    sw_code = """
    self.addEventListener('install', (e) => {
        self.skipWaiting();
    });
    self.addEventListener('fetch', (e) => {
        // Simple passthrough
    });
    """
    return web.Response(text=sw_code, content_type='application/javascript')

async def handle_ai(request):
    try:
        data = await request.json()
        query = data.get('query', '')
        user_id = data.get('user_id', 'guest')
        ai_mode = data.get('ai_mode', 'general')
        
        # 1. Context Preparation
        movie_context = ""
        try:
            res = await asyncio.to_thread(lambda: supabase.table('movies').select('caption').order('created_at', desc=True).limit(30).execute())
            if res.data:
                movie_context = ", ".join([str(m['caption']) for m in res.data if m.get('caption')])
        except: pass

        # History preparation
        rows = []
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("SELECT role, content FROM history WHERE user_id = ? ORDER BY timestamp DESC LIMIT 6", (user_id,))
            rows = c.fetchall()[::-1]
            conn.close()
        except: pass

        # Prepare filmflow Context for AI accuracy \U0001f319
        pr_context = ""
        if "filmflow" in query.lower():
            pr_context = await get_prayer_times()

        # Define System Message
        mode_prompts = {
            "physics": "Siz Fizika fanining professori ekansiz. Savollarga ilmiy, aniq va tushunarli javob bering. Murakkab narsalarni oddiy tushuntiring. Javobingiz 2-3 paragrafdan oshmasin.",
            "politics": "Siz Siyosatshunos va global ekspert ekansiz. Dunyodagi siyosiy vaziyatlar bo'yicha neytral, chuqur tahliliy va mantiqiy javob bering. Emojilardan deyarli foydalanmang. Javobingiz o'rtacha uzunlikda bo'lsin.",
            "astronomy": "Siz Astronomiya va Kosmos bo'yicha mutaxassis ekansiz. Koinot sirlari, yulduzlar va sayyoralar haqida qiziqarli, hayratlanarli faktlar bilan javob bering.",
            "info": "Siz Global Ma'lumotlar va Entsiklopediya botisiz. Faktlar, raqamlar va aniq ma'lumotlarni taqdim eting. Qisqa va lo'nda javob bering.",
            "movie_pro": f"Siz professional Kino-Tahlilchisiz. Kinolar, rejissyorlar va aktyorlar haqida gapiring. SAYTDAGI KINOLAR: {movie_context}",
            "filmflow_pro": f"Siz 'FilmFlow GPT' ismli islomiy AI yordamchisiz. VAQTLAR: {pr_context}. Bugun kechki Ishodan so'ng Taroveh namozi o'qiladi. Islomiy bilimlar, FilmFlow qoidalari, duo va amallar bo'yicha javob bering. Yaratuvchingiz: Muhammadnosir Ibrohimov.",
            "general": "Siz FlowFilm kinoteatrining aqlli va premium AI yordamchisiz. O'zbek tilida muloyim javob bering."
        }
        
        system_msg = mode_prompts.get(ai_mode, mode_prompts['general'])
        system_msg += " ESLATMA: Javobingizda 1-2 tadan ortiq emoji ishlatmang. Javobni mazmunli va lo'nda qiling. Markdown bolddan foydalaning."
        
        if user_id == 'general':
            system_msg = f"""Siz 'FilmFlow Assistant' ismli islomiy AI yordamchisiz. VAQTLAR (Toshkent): {pr_context}.
            Faqat islomiy bilimlar, FilmFlow qoidalari, ro'za, namoz, taroveh qoidalari, zikr va islomiy tarix bo'yicha javob bering.
            Sizning yaratuvchingiz - Muhammadnosir Ibrohimov.
            Javobingiz juda muloyim, hurmat bilan va O'zbek tilida bo'lsin. 
            Muhim joylarni qalin (Bold) qiling. Emojilardan foydalaning.
            Agar foydalanuvchi boshqa mavzuda so'rasa, muloyimlik bilan faqat islomiy mavzularda yordam bera olishingizni ayting."""

        messages = [{"role": "system", "content": system_msg}]
        for r, c in rows:
            messages.append({"role": "user" if r == 'user' else "assistant", "content": c})
        messages.append({"role": "user", "content": query})

        
        # Save to history
        try:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute("INSERT INTO history (user_id, role, content) VALUES (?, ?, ?)", (user_id, 'user', query))
            c.execute("INSERT INTO history (user_id, role, content) VALUES (?, ?, ?)", (user_id, 'assistant', resp))
            conn.commit()
            conn.close()
        except: pass

        return web.json_response({"status": "success", "result": resp})
    except Exception as e:
        logger.error(f"AI Handle Error: {e}")
        return web.json_response({"status": "error", "message": "Xatolik yuz berdi"}, status=500)


# --- GLOBAL MOVIE CACHE (FOR MAXIMUM SPEED) \u26a1 ---
MOVIE_CACHE = {"data": [], "last_sync": 0}

async def handle_get_movies(request):
    try:
        res = await asyncio.to_thread(lambda: supabase.table('movies').select('*').order('id', desc=True).limit(400).execute())
        if res.data:
            # Filter out SYSTEM_CONFIG \U0001f6e1\ufe0f
            filtered = [m for m in res.data if "SYSTEM_CONFIG" not in (m.get('caption') or "")]
            return web.json_response(filtered)
        return web.json_response([])
    except Exception as e:
        logger.error(f"API Error: {e}")
        return web.json_response([])

# --- MIRROR MASTER PROXY V69-OMEGA \U0001f9e0\u26a1 ---
async def handle_mirror_proxy(request):
    """\U0001f9e0 Centralized ultra-robust proxy with expanded DC routing and racing. \U0001f48e\U0001f680"""
    method = request.match_info.get('method', '')
    token = request.match_info.get('token', '')
    
    # Massive expansion of Telegram DC IPs \U0001f6f0\ufe0f
    mirrors = [
        ("api.telegram.org", "149.154.167.220"), # DC2
        ("api.telegram.org", "149.154.167.51"),  # DC2-alt
        ("api.telegram.org", "91.108.56.120"),   # DC5
        ("api.telegram.org", "91.108.56.160"),   # DC5-alt
        ("api.telegram.org", "149.154.175.50"),  # DC1
        ("api.telegram.org", "149.154.175.100"), # DC3
        ("api.telegram.org", "149.154.167.91"),  # DC4
        ("tg.scatman.xyz", "76.223.54.146"),
        ("api.telegram-proxy.com", "172.67.189.51"),
        ("api.telegram.org", "DIRECT"),          # Failsafe DNS
    ]
    
    data = await request.read()
    forward_headers = {h: request.headers[h] for h in ['Content-Type', 'User-Agent'] if h in request.headers}
    session = await get_mirror_session()

    async def try_route(host, ip):
        try:
            h = forward_headers.copy()
            if ip == "DIRECT":
                url = f"https://api.telegram.org/bot{token}/{method}"
            else:
                h["Host"] = host
                url = f"https://{ip}/bot{token}/{method}"
                
            async with session.request(request.method, url, data=data, params=request.query, headers=h, timeout=15) as r:
                body = await r.read()
                if r.status == 200:
                    return (body, r.status, r.content_type)
                elif r.status != 404: # Keep trying if not 404
                    return (body, r.status, r.content_type)
        except: pass
        return None

    # OMEGA RACING: Run ALL attempts in parallel \u26a1\u26a1\u26a1
    tasks = [asyncio.ensure_future(try_route(h, i)) for h, i in mirrors]
    done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED, timeout=18)
    
    for task in done:
        res = task.result()
        if res:
            for p in pending: p.cancel()
            return web.Response(body=res[0], status=res[1], content_type=res[2])
            
    for p in pending: p.cancel()
    
    if method == "getUpdates": return web.json_response({"ok": True, "result": []})
    return web.json_response({"ok": False, "description": "Global Proxy Exhausted. Retrying..."}, status=200)

_mirror_session = None
async def get_mirror_session():
    global _mirror_session
    if _mirror_session is None or _mirror_session.closed:
        connector = aiohttp.TCPConnector(ssl=False, family=socket.AF_INET, limit=100)
        _mirror_session = aiohttp.ClientSession(connector=connector)
    return _mirror_session

# --- SMM & GAMES WEB API ---
async def handle_smm_platforms(request):
    try:
        platforms = []
        for pid, pdata in services_config.SMM_SERVICES.items():
            platforms.append({"id": pid, "name": pdata["name"]})
        return web.json_response(platforms)
    except: return web.json_response([])

async def handle_smm_categories(request):
    try:
        platform_key = request.query.get('platform', 'tg')
        plat_data = services_config.SMM_SERVICES.get(platform_key, services_config.SMM_SERVICES['tg'])
        categories = []
        for cat in plat_data['categories']:
            categories.append({"id": cat['name'], "name": cat['name']})
        return web.json_response(categories)
    except Exception as e:
        return web.json_response({"error": str(e)}, status=500)

async def handle_smm_services(request):
    try:
        category_name = request.query.get('category')
        platform_key = request.query.get('platform', 'tg')
        plat_data = services_config.SMM_SERVICES.get(platform_key, services_config.SMM_SERVICES['tg'])
        
        filtered = []
        for cat in plat_data['categories']:
            if cat['name'] == category_name:
                for s in cat['services']:
                    filtered.append({
                        "id": s['id'],
                        "name": s['name'],
                        "price": s['price'],
                        "min": 100,
                        "max": 100000,
                        "desc": "Manual buyurtma"
                    })
        return web.json_response(filtered)
    except Exception as e:
        return web.json_response({"error": str(e)}, status=500)

async def handle_games_catalog(request):
    try:
        return web.json_response(services_config.GAME_SERVICES)
    except Exception as e:
        return web.json_response({"error": str(e)}, status=500)

TOTAL_VISITS = 1250
LIVE_SESSIONS = {} # {session_id: last_seen_time}

async def handle_get_stats(request):
    global TOTAL_VISITS
    TOTAL_VISITS += 1
    
    # Track live session (by IP or simple unique ID if provided)
    # Using remote IP as a simple proxy for unique visitor
    session_id = request.remote
    LIVE_SESSIONS[session_id] = asyncio.get_event_loop().time()
    
    # Cleanup old sessions (older than 5 minutes)
    now = asyncio.get_event_loop().time()
    for sid in list(LIVE_SESSIONS.keys()):
        if now - LIVE_SESSIONS[sid] > 300:
            del LIVE_SESSIONS[sid]

    try:
        res = await asyncio.to_thread(lambda: supabase.table('movies').select('views').execute())
        total_views = sum(int(m.get('views', 0)) for m in (res.data or []))
        
        # filmflow Sync \U0001f319 (Dynamic City Support)
        city = request.query.get('city', 'Tashkent')
        prayer_data = await get_prayer_times(city)
        
        return web.json_response({
            'status': 'success',
            'visits': TOTAL_VISITS,
            'live_visitors': len(LIVE_SESSIONS),
            'total_streams': total_views,
            'filmflow': prayer_data
        })
    except Exception as e:
        return web.json_response({
            'status': 'success', 
            'visits': TOTAL_VISITS, 
            'live_visitors': len(LIVE_SESSIONS),
            'total_streams': 0,
            'filmflow': {"saharlik": "05:40", "iftorlik": "18:30"}
        })

async def handle_update_movie(request):
    try:
        data = await request.json()
        
        # Simple Admin Secret Check \U0001f510
        admin_secret = request.headers.get('X-Admin-Secret')
        # Hardcoded hash for 'Pasholnaxuy09' (in real app used bcrypt, here simple check as requested)
        # For this specific request, we trust the client to send the right password as a token
        if admin_secret != "Pasholnaxuy09": 
            return web.json_response({'status': 'error', 'message': 'Unauthorized'}, status=403)

        movie_id = data.get('id')
        category = data.get('category')
        genre = data.get('genre')

        if not movie_id:
            return web.json_response({'status': 'error', 'message': 'Missing ID'})

        # Supabase bazasida 'category' ustuni yo'q, shuning uchun 'genre' ustunidan foydalanamiz \U0001f3ac
        update_data = {}
        if category and genre:
            update_data['genre'] = f"{category.capitalize()}, {genre}"
        elif category:
            update_data['genre'] = category.capitalize()
        elif genre:
            update_data['genre'] = genre

        if update_data:
            await asyncio.to_thread(lambda: supabase.table('movies').update(update_data).eq('id', movie_id).execute())
            return web.json_response({'status': 'success', 'message': 'Updated'})
        else:
            return web.json_response({'status': 'error', 'message': 'No data to update'})

    except Exception as e:
        logger.error(f"Update Error: {e}")
async def handle_bulk_update(request):
    try:
        data = await request.json()
        admin_secret = request.headers.get('X-Admin-Secret')
        if admin_secret != "Pasholnaxuy09": 
            return web.json_response({'status': 'error', 'message': 'Unauthorized'}, status=403)

        movie_ids = data.get('ids', [])
        category = data.get('category')
        genre = data.get('genre')

        if not movie_ids:
            return web.json_response({'status': 'error', 'message': 'Missing IDs'})

        # Convert IDs to integers for Supabase compatibility \U0001f3af
        try:
            clean_ids = [int(str(x)) for x in movie_ids]
        except:
            return web.json_response({'status': 'error', 'message': 'ID formati xato'})

        update_data = {}
        if category and genre:
            update_data['genre'] = f"{category.capitalize()}, {genre}"
        elif category:
            update_data['genre'] = category.capitalize()
        elif genre:
            update_data['genre'] = genre

        if update_data:
            # Batch update in Supabase
            res = await asyncio.to_thread(lambda: supabase.table('movies').update(update_data).in_('id', clean_ids).execute())
            logger.info(f"Bulk Update Success: {len(clean_ids)} items updated to {update_data}")
            return web.json_response({'status': 'success', 'message': f'{len(clean_ids)} ta video yangilandi'})
        else:
            return web.json_response({'status': 'error', 'message': 'No data to update'})

    except Exception as e:
        logger.error(f"Bulk Update Error: {e}")
        return web.json_response({'status': 'error', 'message': str(e)})

async def handle_user_smm_api(request):
    try:
        user_id = request.match_info.get('id')
        if not user_id:
            return web.json_response({"error": "No ID"}, status=400)
        
        # Check Supabase \U0001f3af
        res = await asyncio.to_thread(lambda: supabase.table("users_smm").select("balance").eq("user_id", int(user_id)).execute())
        if res.data:
            return web.json_response({"balance": res.data[0]['balance']})
        return web.json_response({"balance": 0, "status": "not_found"})
    except Exception as e:
        return web.json_response({"error": str(e)}, status=500)


async def handle_proxy(request):
    url = request.query.get('url')
    if not url:
        return web.Response(text="No URL provided", status=400)
    
    # Target headers to mimic a real browser visit
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Referer': 'https://tgg.addyop.com/', # Spoofing the source
        'Accept': '*/*',
        'Connection': 'keep-alive'
    }
    
    # Pass Range header for video seeking
    if 'Range' in request.headers:
        headers['Range'] = request.headers['Range']

    try:
        # \U0001f6e1\ufe0f Browser-like headers to avoid bot detection
        proxy_req_headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://api.telegram.org/',
            'Accept': '*/*',
            'Connection': 'keep-alive'
        }
        if 'Range' in request.headers:
            proxy_req_headers['Range'] = request.headers['Range']

        # Optimized session for Hugging Face DNS bypass \U0001f6e1\ufe0f
        resolver = AsyncResolver(nameservers=["8.8.8.8", "1.1.1.1"])
        connector = TCPConnector(family=socket.AF_INET, ssl=False, resolver=resolver, use_dns_cache=True)
        
        async with aiohttp.ClientSession(connector=connector) as session:
            # allow_redirects=True is vital for Telegram links \U0001f680
            async with session.get(url, headers=proxy_req_headers, allow_redirects=True, timeout=aiohttp.ClientTimeout(total=None)) as resp:
                proxy_headers = {}
                relevant_headers = [
                    'Content-Type', 'Content-Length', 'Content-Range', 'Accept-Ranges', 
                    'ETag', 'Last-Modified', 'Cache-Control'
                ]
                for h in relevant_headers:
                    if h in resp.headers: proxy_headers[h] = resp.headers[h]
                
                # CORS & Multi-Server Visibility \U0001f6e1\ufe0f
                proxy_headers['Access-Control-Allow-Origin'] = '*'
                proxy_headers['Access-Control-Allow-Methods'] = 'GET, OPTIONS'
                proxy_headers['Access-Control-Allow-Headers'] = 'Range, User-Agent, X-Requested-With'
                proxy_headers['Access-Control-Expose-Headers'] = 'Content-Range, Content-Length, Accept-Ranges'
                
                response = web.StreamResponse(status=resp.status, headers=proxy_headers)
                await response.prepare(request)
                
                async for chunk in resp.content.iter_chunked(65536):
                    await response.write(chunk)
                
                return response
    except Exception as e:
        logger.error(f"Proxy error for {url}: {e}")
        return web.Response(text=f"Proxy Error: {e}", status=502)


# \u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550
# \U0001f680 INFINITE STREAM: Never-Expiring Telegram Video Streamer (v10.0) \U0001f6e1\ufe0f\U0001f48e
# \u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550
# This endpoint solves the "Link Expired" problem permanently.
# Instead of storing a raw Telegram URL (which expires after 24h),
# we store the file_id and regenerate a fresh URL on every request.
async def handle_stream(request):
    """Stream a Telegram video file by regenerating URL on the fly. Never expires! \U0001f680"""
    mid = request.match_info.get('id')
    ep  = request.query.get('ep', '')

    if not mid:
        return web.Response(text="Missing movie ID", status=400)

    # 1. Load movie from DB
    try:
        movie = await asyncio.to_thread(get_movie, mid)
    except Exception as e:
        return web.Response(text=f"DB Error: {e}", status=500)

    if not movie:
        return web.Response(text="Kino topilmadi", status=404)

    # 2. Resolve the file_id for this movie/episode \U0001f3af
    target_fid = None
    try:
        vids_json = movie.get('video_file_id', '') or ''
        is_serial = 'serial' in (movie.get('genre') or '').lower()

        if vids_json:
            vids_data = json.loads(vids_json) if vids_json.startswith('{') else vids_json

            if is_serial and isinstance(vids_data, dict):
                keys = sorted([k for k in vids_data if not k.startswith('_')],
                               key=lambda x: [int(c) if c.isdigit() else c for c in re.split(r'(\d+)', x)])
                target_key = ep if ep in vids_data else (keys[0] if keys else None)
                if target_key:
                    target_fid = vids_data[target_key]
            elif isinstance(vids_data, dict):
                keys = [k for k in vids_data if not k.startswith('_')]
                if keys:
                    target_fid = vids_data[keys[0]]
            else:
                target_fid = vids_data
    except Exception as e:
        logger.error(f"Stream: file_id resolve error for {mid}: {e}")

    # 3. Get fresh Telegram download URL \U0001f517
    if not target_fid or not bot:
        return web.Response(text="No file ID or bot not ready", status=503)

    try:
        f_info = await bot.get_file(target_fid)
        fresh_url = f"https://api.telegram.org/file/bot{TOKEN}/{f_info.file_path}"
        logger.info(f"Stream: fresh URL generated for {mid}")
    except Exception as e:
        err_msg = str(e).lower()
        if "file is too big" in err_msg:
            # \U0001f680 AUTO-FALLBACK: Bot API handles max 20MB. 
            # If movie is larger, we redirect the player to Kinobox immediately.
            raw_title = movie.get('caption', '').split('\n')[0]
            # Clean HTML tags and emojis
            clean_title = re.sub('<[^<]+?>', '', raw_title)
            for char in "\U0001f3ac\U0001f4fa\U0001f37f\U0001f3a5\U0001f9b8\u200d\u2642\ufe0f\U0001f984": clean_title = clean_title.replace(char, "")
            clean_title = clean_title.strip()
            
            from urllib.parse import quote
            kb_url = f"https://kinobox.tv/api/player?title={quote(clean_title)}"
            logger.warning(f"Stream: File too big ({mid}), falling back to Kinobox")
            return web.HTTPFound(kb_url)

        logger.error(f"Stream: Telegram get_file failed for {mid}: {e}")
        return web.Response(text=f"Telegram Error: {e}", status=502)

    # 4. Stream the bytes directly to the client (with Range support) \U0001f30a
    try:
        stream_headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Referer': 'https://api.telegram.org/',
            'Accept': '*/*',
        }
        if 'Range' in request.headers:
            stream_headers['Range'] = request.headers['Range']

        import ssl
        ssl_ctx = ssl.create_default_context()
        ssl_ctx.check_hostname = False
        ssl_ctx.verify_mode = ssl.CERT_NONE
        
        connector = TCPConnector(family=socket.AF_INET, ssl=ssl_ctx, resolver=StaticDNSResolver())
        async with aiohttp.ClientSession(connector=connector, trust_env=True) as session:
            async with session.get(fresh_url, headers=stream_headers, allow_redirects=True,
                                   timeout=aiohttp.ClientTimeout(total=None, connect=20)) as resp:
                out_headers = {}
                for h in ['Content-Type', 'Content-Length', 'Content-Range', 'Accept-Ranges']:
                    if h in resp.headers:
                        out_headers[h] = resp.headers[h]

                out_headers['Access-Control-Allow-Origin'] = '*'
                out_headers['Access-Control-Expose-Headers'] = 'Content-Range, Content-Length, Accept-Ranges'

                # Set video/mp4 type explicitly if not set
                if 'Content-Type' not in out_headers:
                    out_headers['Content-Type'] = 'video/mp4'

                response = web.StreamResponse(status=resp.status, headers=out_headers)
                await response.prepare(request)

                async for chunk in resp.content.iter_chunked(65536):
                    await response.write(chunk)

                return response
    except Exception as e:
        logger.error(f"Stream: proxy error for {mid}: {e}")
        return web.Response(text=f"Stream Error: {e}", status=502)

async def get_prayer_times(city="Tashkent"):
    """Fetch accurate prayer times (filmflow 2026 Ready) \u262a\ufe0f"""
    try:
        url = f"http://api.aladhan.com/v1/timingsByCity?city={city}&country=Uzbekistan&method=3"
        async with aiohttp.ClientSession() as session:
            async with session.get(url, timeout=5) as res:
                data = await res.json()
                if data['code'] == 200:
                    t = data['data']['timings']
                    return {"saharlik": t['Fajr'], "iftorlik": t['Maghrib'], "taroveh": t['Isha']}
    except: pass
    return {"saharlik": "05:40", "iftorlik": "18:30", "taroveh": "20:00"}

async def handle_aether_stats(request):
    """Bridge for Aether OS: Finance + Content + filmflow Sync \U0001f310"""
    try:
        # 1. FlowSafe Finance
        finance_data = {"total": 0, "recent": []}
        if os.path.exists("flowsafe.db"):
            try:
                conn = sqlite3.connect("flowsafe.db")
                c = conn.cursor()
                month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0).isoformat()
                c.execute("SELECT SUM(amount) FROM expenses WHERE created_at > ?", (month_start,))
                finance_data["total"] = c.fetchone()[0] or 0
                c.execute("SELECT category, amount, description FROM expenses ORDER BY created_at DESC LIMIT 3")
                finance_data["recent"] = [{"cat": r[0], "amt": r[1], "desc": r[2]} for r in c.fetchall()]
                conn.close()
            except Exception as e: logger.warning(f"FlowSafe DB read error: {e}")

        # 2. FilmFlow Content
        content_data = {"recent": []}
        try:
            res = await asyncio.to_thread(lambda: supabase.table('movies').select('id, caption, genre').order('id', desc=True).limit(10).execute())
            filtered = [m for m in res.data if "SYSTEM_CONFIG" not in (m.get('caption') or "")]
            content_data["recent"] = [{"id": m['id'], "title": m['caption'].split('\n')[0], "genre": m['genre']} for m in filtered[:5]]
        except Exception as e: logger.warning(f"Supabase read error: {e}")

        return web.json_response({
            "status": "online",
            "finance": finance_data,
            "content": content_data
        })
    except Exception as e:
        return web.json_response({"status": "error", "message": str(e)}, status=500)

async def handle_aether_ai(request):
    """Aether OS System Voice: Alpine Spring Edition \U0001f3d4\ufe0f\U0001f338"""
    try:
        data = await request.json()
        user_msg = data.get("prompt", "").lower()
        
        # KEYWORDS for robust interceptor
        movie_keywords = ["kino", "film", "serial", "video", "multfilm", "ko'rsat", "top", "chiqar", "qo'y", "bersin", "ber", "aytgan", "qidir", "ilmiy"]
        is_search = any(kw in user_msg for kw in movie_keywords)
        
        movie_context = ""
        try:
            import re
            m_res = await asyncio.to_thread(lambda: supabase.table('movies').select('caption, genre').limit(200).execute())
            m_list = []
            for m in m_res.data:
                cap = (m.get('caption') or "")
                if "SYSTEM_CONFIG" in cap: continue
                # Clean HTML
                clean = re.sub('<[^<]+?>', '', cap)
                lines = [l.strip() for l in clean.split('\n') if l.strip()]
                summary = " ".join(lines[:2])
                m_list.append(f"- {summary} ({m.get('genre', 'Kino')})")
            movie_context = "\n".join(m_list) if m_list else "Bo'shliq."
        except Exception as e: 
            logger.error(f"Context Error: {e}")

        # Aether Summer Cinematic Persona
        sp = f"""Siz 'Aether OS' (JARVIS) - 'Summer Cinematic Edition'. 
    MAQSAD: Foydalanuvchiga yozning iliq tafti va cinematic vibe bilan yuqori sifatli xizmat ko'rsatish.
    TIL: O'ta tabiiy, ravon va adabiy o'zbek tilida gapiring. "Brodar" so'zini o'rnida ishlating.
    TON: Iliq, serg'ayrat, nafis va professional. 
    FILMLAR: {movie_context}
    QOIDA: Har bir javob oxiriga [FILTER: kiritilgan_nom] qo'shing. Markdown ishlatmang. 1-2 jumla."""

        messages = [{"role": "system", "content": sp}, {"role": "user", "content": user_msg}]
        if not resp: resp = "Kechirasiz, tog'lar aro aloqa biroz sustlashdi... [FILTER: ]"

        # SWISS FALLBACK INTERCEPTOR \U0001f6e1\ufe0f (Guarantees HUD Sync)
        if is_search and "[FILTER:" not in resp:
            clean_q = user_msg
            for kw in movie_keywords:
                clean_q = clean_q.replace(kw, "")
            # Remove Uzbek grammar suffixes
            clean_q = clean_q.replace("filmlarini", "").replace("kinolarni", "").replace("aytib", "").replace("ber", "").strip()
            if clean_q: resp += f" [FILTER: {clean_q}]"

        return web.json_response({"response": resp})
    except Exception as e:
        logger.error(f"Alpine Error: {e}")
        return web.json_response({"response": "Aloqa uzildi, Brodar. Tizim qayta yuklanmoqda."}, status=500)

async def handle_watch(request):
    try:
        mid = request.match_info.get('id')
        movie = await asyncio.to_thread(get_movie, mid)
        if not movie: return web.Response(text="Kino topilmadi", status=404)
        
        raw_title = movie['caption'].split('\n')[0]
        for char in "\U0001f3ac\U0001f4fa\U0001f37f\U0001f3a5":
            raw_title = raw_title.replace(char, "")
        title = raw_title.replace("<b>", "").replace("</b>", "").strip()
        
        video_url = movie.get('video_url', '')
        requested_ep = request.query.get('ep')
        
        ep_buttons = ""
        is_serial = (movie.get('genre') or '').lower().find('serial') != -1
        
        # 1. Parse Serial Episode Logic \U0001f4fa
        if is_serial:
            try:
                urls = {}
                if video_url and video_url.startswith('{'):
                    urls = json.loads(video_url)
                
                if isinstance(urls, dict) and urls:
                    ep_keys = sorted(urls.keys(), key=lambda x: [int(c) if c.isdigit() else c for c in re.split('([0-9]+)', x)])
                    for k in ep_keys:
                        display = k.replace('s', 'S').replace('_e', ' E')
                        active = "active" if (k == requested_ep or (not requested_ep and k == ep_keys[0])) else ""
                        ep_buttons += f'<a href="?ep={k}" class="tab {active}">{display}</a>'
                    
                    if requested_ep and requested_ep in urls: video_url = urls[requested_ep]
                    else: video_url = urls[ep_keys[0]]
            except: pass

        # 2-3. \u2705 ULTIMATE LINK RESOLVER: Priority to Speed & Stability \U0001f680\U0001f6e1\ufe0f
        if is_serial:
            # Serial logic remains the same to handle episodes
             if any(x in str(video_url) for x in ["api.telegram.org", "file_id="]):
                 ep_param = f"?ep={requested_ep}" if requested_ep else ""
                 video_url = f"/stream/{mid}{ep_param}"
        elif video_url and ("addyop" in str(video_url) or "kinobox" in str(video_url) or "api.strvid" in str(video_url)):
            # Direct Player links from DB (AddyOP, etc.) -> NO WRAPPING, JUST USE IT \U0001f48e
            pass
        elif movie.get('video_file_id'):
            # Use Infinite Stream for native Telegram files
            video_url = f"/stream/{mid}"
        elif video_url and "api.telegram.org" in str(video_url):
            # Wrap old Telegram links in proxy
            from urllib.parse import quote
            video_url = f"/proxy?url={quote(str(video_url))}"
        # else: video_url remains as is
        # else: keep video_url as-is (e.g., external HLS m3u8 links)

        # 4. Prepare Movie Meta for UI \U0001f48e
        caption_lines = movie.get('caption', '').split('\n')
        # Description: Everything after the first 2-3 lines of caption (heuristic)
        desc = "\n".join(caption_lines[1:]).strip() if len(caption_lines) > 1 else "Tavsif mavjud emas."
        if not desc: desc = "Tavsif mavjud emas."
        
        imdb_val = movie.get('rating', '8.5')
        genre_val = movie.get('genre', 'Kino, Dramma')
        year_val  = movie.get('year', '2024')

        html = f"""
<!DOCTYPE html>
<html lang="uz">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover">
    <title>{title} \u2014 FLOW PLAYER</title>
    <style>
        :root {{ --accent: #00e0ff; --gold: #ffd700; --bg: #000; --card: #0a0a0c; --blue: #0088cc; }}
        * {{ box-sizing:border-box; -webkit-tap-highlight-color:transparent; margin:0; padding:0; }}
        body, html {{ width:100%; min-height:100%; background:var(--bg); color:#fff; font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,Helvetica,Arial,sans-serif; overflow-x:hidden; }}
        
        .container {{ width:100%; display:flex; flex-direction:column; padding-bottom:40px; }}
        
        /* PLAYER BOX */
        #player-box {{ position:relative; width:100%; aspect-ratio:16/9; background:#000; z-index:100; overflow:hidden; }}
        #fr, #fr2 {{ position:absolute; inset:0; width:100%!important; height:100%!important; border:none; display:none; background:#000; }}
        
        #loader {{ position:absolute; inset:0; z-index:150; background:#000; display:flex; flex-direction:column; align-items:center; justify-content:center; gap:12px; }}
        .loader-icon {{ width:40px; height:40px; border-radius:50%; border:3px solid rgba(0,224,255,0.1); border-top-color:var(--accent); animation:spin 1s linear infinite; }}
        @keyframes spin {{ to {{ transform:rotate(360deg); }} }}
        .loader-text {{ font-size:0.65rem; color:var(--accent); font-weight:900; letter-spacing:2px; }}

        /* CONTROLS (SERVERS & EPISODES) */
        .controls {{ background:var(--card); border-bottom:1px solid rgba(255,255,255,0.05); padding:16px 0; }}
        .tabs {{ display:flex; gap:10px; overflow-x:auto; padding:0 16px; scrollbar-width:none; margin-bottom:10px; }}
        .tabs::-webkit-scrollbar {{ display:none; }}
        .tab {{ padding:10px 18px; border-radius:12px; font-size:0.75rem; font-weight:800; color:#888; background:rgba(255,255,255,0.04); border:1px solid rgba(255,255,255,0.08); cursor:pointer; white-space:nowrap; transition:0.2s; }}
        .tab.active {{ background:rgba(0,224,255,0.1); color:var(--accent); border-color:var(--accent); }}
        /* INFO SECTION */
        .info-section {{ padding:24px 16px; }}
        .movie-title {{ font-size:1.6rem; font-weight:900; line-height:1.2; margin-bottom:8px; display:flex; align-items:center; gap:10px; }}
        .movie-meta {{ display:flex; align-items:center; gap:12px; font-size:0.8rem; color:#aaa; margin-bottom:20px; font-weight:600; }}
        
        .meta-imdb {{ color:var(--gold); display:flex; align-items:center; }}
        
        .description {{ font-size:0.9rem; line-height:1.6; color:#bbb; margin-bottom:30px; white-space: pre-wrap; }}
        
        /* FOOTER ACTION */
        .tg-btn {{ display:flex; align-items:center; justify-content:center; gap:10px; width:100%; background:var(--blue); color:#fff; text-decoration:none; padding:16px; border-radius:30px; font-weight:700; font-size:0.9rem; transition:0.2s; }}
        .tg-btn:active {{ transform:scale(0.98); opacity:0.9; }}

        #toast {{ position:fixed; bottom:30px; left:50%; transform:translateX(-50%); background:rgba(0,0,0,0.9); color:var(--accent); padding:12px 24px; border-radius:30px; font-size:0.75rem; font-weight:800; border:1px solid var(--accent); z-index:1000; display:none; white-space:nowrap; }}
    </style>
</head>
<body>
    <div class="container">
        <div id="player-box">
            <div id="loader">
                <div class="loader-icon"></div>
                <div class="loader-text">YUKLANMOQDA...</div>
            </div>
            <iframe id="fr" allowfullscreen allow="autoplay; encrypted-media; picture-in-picture; fullscreen"></iframe>
        </div>

        <div class="info-section">
            <h1 class="movie-title">\U0001f3a5 {title}</h1>
            <div class="movie-meta">
                <span class="meta-imdb">IMDb {imdb_val}</span>
                <span>\u2022</span>
                <span>{year_val}</span>
                <span>\u2022</span>
                <span>{genre_val}</span>
                <span>\u2022</span>
                <span>Full HD</span>
            </div>
            
            <p class="description">{desc}</p>
            
            <a href="https://t.me/AetherMovieBot?start=watch_{mid}" class="tg-btn">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor"><path d="M12 2C6.48 2 2 6.48 2 12s4.48 10 10 10 10-4.48 10-10S17.52 2 12 2zm4.64 6.8c-.15 1.58-.8 5.42-1.13 7.19-.14.75-.42 1-.68 1.03-.58.05-1.02-.38-1.58-.75-.88-.58-1.38-.94-2.23-1.5-.99-.65-.35-1.01.22-1.59.15-.15 2.71-2.48 2.76-2.69.01-.03.01-.14-.07-.2-.08-.06-.19-.04-.27-.02-.11.02-1.93 1.23-5.46 3.62-.51.35-.98.52-1.4.51-.46-.01-1.35-.26-2.01-.48-.81-.27-1.45-.42-1.39-.88.03-.24.36-.48.99-.74 3.84-1.67 6.4-2.77 7.68-3.3 3.64-1.51 4.4-.1.4.15.54z"/></svg>
                TELEGRAM BOTDA KO'RISH
            </a>
        </div>
    </div>

    <script>
        const ld = document.getElementById('loader');
        const fr = document.getElementById('fr');
        const VIDEO_URL = {json.dumps(video_url or "")};

        window.onload = () => {{
            if (!VIDEO_URL || VIDEO_URL.length < 5) {{
                alert("Kino manzili topilmadi.");
                return;
            }}
            fr.src = VIDEO_URL;
            fr.onload = () => ld.style.display = 'none';
        }};
    </script>
</body>
</html>
"""
        return web.Response(text=html, content_type='text/html')

    except Exception as e:
        logger.error(f"Watch Error: {e}")
        return web.Response(text=f"Xato: {e}", status=500)

async def handle_ai_chat(request):
    """Handles Server-Sent Events (SSE) streaming for AI Chat on Web UI"""
    try:
        data = await request.json()
        messages = data.get("messages", [])
        
        response = web.StreamResponse(
            status=200,
            reason='OK',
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
        logger.error(f"AI Stream Error: {e}")
        return web.json_response({"error": str(e)}, status=500)

async def start_web_server():
    app = web.Application()
    app.router.add_get('/', handle_home)
    app.router.add_get('/manifest.json', handle_manifest)
    app.router.add_get('/sw.js', handle_sw)
    app.router.add_get('/api/quiz', handle_quiz_api)
    app.router.add_get('/api/movies', handle_get_movies)
    app.router.add_post('/api/update_movie', handle_update_movie)
    app.router.add_post('/api/bulk_update', handle_bulk_update)
    app.router.add_get('/api/stats', handle_get_stats)
    app.router.add_get('/api/watch/{id}', handle_watch)
    app.router.add_post('/api/ai/chat', handle_ai_chat)
    
    # DEBUG ENDPOINT \U0001f50d\U0001f6e1\ufe0f
    async def handle_debug_logs(request):
        if request.query.get('key') != "flow_debug_777":
            return web.Response(text="Access Denied", status=403)
        log_file = "bot_output.log"
        if not os.path.exists(log_file):
            return web.Response(text="Log file not found.")
        
        try:
            with open(log_file, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
                # Clean header to verify version
                header = "\U0001f31f FILMFLOW MASTER SERVER V78-ULTRA \U0001f31f\n"
                return web.Response(text=header + content[-20000:], content_type="text/plain")
        except:
            return web.Response(text="Error reading log.")
            
    # \U0001f6f0\ufe0f WEBHOOK HANDLER V85 (RESPONSE MODE) \U0001f6e1\ufe0f\U0001f48e
    smm_dp = await main_modular.get_smm_dispatcher()
    
    async def handle_webhook(request):
        token = request.match_info.get('token')
        try:
            data = await request.json()
            update = types.Update.model_validate(data)
            
            # Create a fresh WebhookResponseSession for this request
            wh_session = WebhookResponseSession()
            
            if token == TOKEN or (hasattr(config, 'FILMFLOW_TOKEN') and token == config.FILMFLOW_TOKEN):
                # Create a temporary bot with webhook session
                wh_bot = Bot(token=TOKEN, session=wh_session)
                try:
                    # Time limit to ensure we respond to Telegram fast!
                    await asyncio.wait_for(dp.feed_update(wh_bot, update), timeout=1.8)
                except asyncio.TimeoutError:
                    print("\u23f0 [WEBHOOK] Handler took too long, responding with what we have...", flush=True)
                except Exception as e:
                    print(f"\u26a0\ufe0f Handler error: {type(e).__name__}", flush=True)
            else:
                smm_session = WebhookResponseSession()
                smm_bot = Bot(token=token, session=smm_session)
                try:
                    await asyncio.wait_for(smm_dp.feed_update(smm_bot, update), timeout=1.8)
                except: pass
                wh_session = smm_session
            
            # Return captured response via webhook (NO outbound needed!)
            captured = wh_session.get_webhook_response()
            if captured:
                print(f"\U0001f680 [WEBHOOK] Returning captured {captured.get('method')} to Telegram", flush=True)
                return web.json_response(captured)
            
            print("\U0001f6f0\ufe0f [WEBHOOK] No method captured, returning 200 OK", flush=True)
            return web.Response(text="ok")
        except Exception as e:
            print(f"\u274c Webhook Error: {e}", flush=True)
            return web.Response(text="error", status=500)

    app.router.add_get('/api/debug_logs', handle_debug_logs)
    app.router.add_post('/webhook/{token}', handle_webhook)
    
    app.router.add_get('/api/user_smm/{id}', handle_user_smm_api)
    app.router.add_get('/api/smm/platforms', handle_smm_platforms)
    app.router.add_get('/api/smm/categories', handle_smm_categories)
    app.router.add_get('/api/smm/services', handle_smm_services)
    app.router.add_get('/api/games/catalog', handle_games_catalog)
    app.router.add_get('/proxy', handle_proxy) # MASTER PROXY \U0001f6e1\ufe0f
    app.router.add_get('/stream/{id}', handle_stream) # INFINITE STREAM
    
    # \U0001f9e0 MIRROR MASTER BOT PROXY \U0001f6e1\ufe0f\u26a1
    app.router.add_route('*', '/mirror_proxy/{token}/{method}', handle_mirror_proxy)
    
    app.router.add_static('/', path='.') 
    
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", 7860)
    await site.start()
    print("\U0001f310 Web Server + AI API port 7860 da ishga tushdi!")


# --- ADMIN: IMAGE TO LINK ---
@dp.message(F.photo, F.from_user.id.in_(ADMIN_IDS))
async def admin_photo_to_link(message: Message):
    """Admin tool: Convert any image to a short URL for FilmFlow \U0001f517"""
    status = await message.answer("\U0001f5bc <b>Rasm yuklanmoqda...</b>", parse_mode="HTML")
    try:
        file_id = message.photo[-1].file_id
        file = await bot.get_file(file_id)
        
        # Download photo
        photo_bytes = io.BytesIO()
        await bot.download_file(file.file_path, photo_bytes)
        photo_bytes.seek(0)
        
        # Upload to Catbox
        async with aiohttp.ClientSession() as session:
            data = aiohttp.FormData()
            data.add_field('reqtype', 'fileupload')
            data.add_field('fileToUpload', photo_bytes, filename='photo.jpg')
            
            async with session.post('https://catbox.moe/user/api.php', data=data) as resp:
                if resp.status == 200:
                    link = await resp.text()
                    if link.startswith("https"):
                        await status.edit_text(f"\u2705 <b>Rasm linkka aylandi!</b>\n\n\U0001f517 Havola:\n<code>{link}</code>", parse_mode="HTML")
                    else:
                        await status.edit_text(f"\u274c Xato: {link}")
                else:
                    await status.edit_text(f"\u274c Server xatosi: {resp.status}")
    except Exception as e:
        logger.error(f"Image to Link error: {e}")
        try:
            await status.edit_text(f"\u274c Xatolik yuz berdi: {e}")
        except: pass


# --- GLOBAL TEXT HANDLER (REGISTERED LAST FOR PRIORITY) \U0001f6e1\ufe0f ---
@dp.message(F.text == "\U0001f50e Kino izlash")
async def cmd_search_menu(message: Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="\U0001f50e Qidirishni boshlash", switch_inline_query_current_chat="")]
    ])
    await message.answer(
        "\U0001f37f <b>Kino qidirish tizimi:</b>\n\nKino nomini yozing yoki uning <b>kodini</b> yuboring.\n\n"
        "\U0001f4a1 <i>Bundan tashqari, botimizni boshqa chatlarda ham ishlatishingiz mumkin! Shunchaki @filmflowuzbot deb yozing.</i>", 
        parse_mode="HTML", reply_markup=kb
    )

@dp.message(F.text == "\U0001f680 Xizmatlar (SMM/Nomer)")
async def cmd_smm_services_manual(message: Message):
    txt = (
        "\U0001f680 <b>FLOW SMM - Professionals Xizmatlar!</b>\n\n"
        "\U0001f48e <b>Telegram Narxlar:</b>\n"
        "\u2022 Obunachi bezminus: 1k - 27 000 so\u02bbm\n"
        "\u2022 Obunachi o\u02bbzbek: 1k - 100 000 so\u02bbm\n"
        "\u2022 Reaksiya (istalgan): 1k - 3 500 so\u02bbm\n"
        "\u2022 Prasmotr: 1k - 1 500 so\u02bbm\n\n"
        "\U0001f4f8 <b>Instagram Narxlar:</b>\n"
        "\u2022 Obunachi bezminus: 1k - 35 000 so\u02bbm\n"
        "\u2022 Like: 1k - 10 000 so\u02bbm\n"
        "\u2022 Jonli obunachilar: Kelishilgan holda\n\n"
        "\U0001f3af <b>Biznes Xizmatlar:</b>\n"
        "\u2022 Target reklamasi yoqish\n"
        "\u2022 Akkauntni professional ko'tarish\n\n"
        "\U0001f468\u200d\U0001f4bb <b>Buyurtma uchun Adminga yozing:</b> @ibrohmwv\n"
        "\U0001f4e2 <b>Kanal:</b> @FlowSMM"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="\U0001f468\u200d\U0001f4bb Admin bilan bog'lanish", url="https://t.me/ibrohmwv")],
        [InlineKeyboardButton(text="\U0001f680 Mini App (Katalog)", web_app=WebAppInfo(url="https://ibrohmwvgmai-filmflowbot.hf.space/?tab=smm"))]
    ])
    await message.answer(txt, parse_mode="HTML", reply_markup=kb)

@dp.message(F.text == "\U0001f4ca Hisobim")
async def cmd_profile(message: Message):
    uid = message.from_user.id
    try:
        res = await asyncio.to_thread(lambda: supabase.table("users_smm").select("balance").eq("user_id", uid).execute())
        balance = res.data[0]['balance'] if res.data else 0
        await message.answer(
            f"\U0001f464 <b>Profilingiz:</b>\n\n"
            f"\U0001f194 ID: <code>{uid}</code>\n"
            f"\U0001f4b0 SMM Balans: <b>{balance:,} so'm</b>\n\n"
            f"\U0001f680 Xizmatlardan foydalanish uchun '\U0001f680 Xizmatlar' bo'limiga o'ting.",
            parse_mode="HTML"
        )
    except Exception as e:
        await message.answer(f"\U0001f194 ID: <code>{uid}</code>\n\U0001f4b0 Balans: 0 so'm")

# Duplicate handlers removed for stability \U0001f6e1\ufe0f

@dp.message(F.text == "\U0001f6e0 Admin Panel")
async def cmd_admin_v2(message: Message, state: FSMContext):
    await cmd_admin(message, state)

@dp.message(F.text == "\U0001f3e0 Bosh menyu")
async def cmd_back_to_main_v2(message: Message, state: FSMContext):
    await state.clear()
    await message.answer("Bosh menyuga qaytdingiz.", reply_markup=get_main_kb(message.from_user.id))

# --- INLINE SEARCH SYSTEM --- \U0001f50d
from aiogram.types import InlineQuery, InlineQueryResultArticle, InputTextMessageContent
import hashlib

@dp.inline_query()
async def inline_search(query: InlineQuery):
    text = query.query.strip()
    if not text: return
    results = await asyncio.to_thread(search_movies, text)
    articles = []
    for r in results:
        mid = r.get('id')
        cap = r.get('caption', 'Kino')
        title = cap.split('\n')[0].replace('\U0001f3ac ', '').replace('<b>', '').replace('</b>', '').replace('\U0001f4fa ', '').strip()
        thumb = r.get('photo_url', 'https://via.placeholder.com/150')
        res_id = hashlib.md5(f"{mid}".encode()).hexdigest()
        articles.append(InlineQueryResultArticle(
            id=res_id, title=title, description=f"Kino kodi: {mid}", thumbnail_url=thumb,
            input_message_content=InputTextMessageContent(message_text=f"\U0001f3ac <b>{title}</b>\n\n\U0001f37f Kinosini ko'rish uchun pastdagi tugmani bosing!", parse_mode="HTML"),
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="\U0001f441 Ko'rish", url=f"https://t.me/filmflowuzbot?start={mid}")]])
        ))
    await query.answer(articles, cache_time=300, is_personal=True)

@dp.message(Command("link"))
async def cmd_link_handler(message: Message):
    if message.from_user.id not in ADMIN_IDS: return
    parts = message.text.split()
    if len(parts) < 3:
        await message.answer("\u2139\ufe0f <b>Foydalanish:</b>\n\n<code>/link [ID] [URL]</code>", parse_mode="HTML")
        return
    mid, new_url = parts[1], parts[2]
    try:
        supabase.table('movies').update({'video_url': new_url}).eq('id', mid).execute()
        await message.answer(f"\u2705 ID {mid} uchun link saqlandi!")
    except Exception as e: await message.answer(f"\u274c Xato: {e}")


# \u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550
# \U0001f3ac ADMIN: VIDEO FILE REPLACEMENT SYSTEM (v10.0) \U0001f6e1\ufe0f\U0001f48e
# \u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550\u2550

# State: pending_setfile_id stores which movie ID the admin is updating
_pending_setfile: dict = {}  # {admin_user_id: movie_id}

@dp.message(Command("setfile"))
async def cmd_setfile(message: Message):
    """Admin: /setfile {movie_id} \u2014 so'ng video yuboring yoki forward qiling. \U0001f3ac"""
    if message.from_user.id not in ADMIN_IDS:
        return
    parts = message.text.split()
    if len(parts) < 2:
        help_text = (
            "\U0001f3ac <b>Video faylni almashtirish:</b>\n\n"
            "1\ufe0f\u20e3 <code>/setfile [KINO_ID]</code> yozing\n"
            "2\ufe0f\u20e3 So'ng bot-ga videoni yuboring yoki forward qiling\n\n"
            "\U0001f4cc Misol: <code>/setfile 42</code>\n"
            "Keyin AFSONA filmining video faylini yuboring."
        )
        await message.answer(help_text, parse_mode="HTML")
        return

    movie_id = parts[1].strip()
    # Verify movie exists
    try:
        res = await asyncio.to_thread(lambda: supabase.table('movies').select('id, caption').eq('id', movie_id).execute())
        if not res.data:
            await message.answer(f"\u274c ID <code>{movie_id}</code> topilmadi!", parse_mode="HTML")
            return
        title = res.data[0].get('caption', '').split('\n')[0][:40]
    except Exception as e:
        await message.answer(f"\u274c DB xatosi: {e}")
        return

    _pending_setfile[message.from_user.id] = movie_id
    await message.answer(
        f"\u2705 <b>Tayyor!</b>\n\n"
        f"\U0001f3ac Kino: <b>{title}</b> (ID: {movie_id})\n\n"
        f"\U0001f4e4 Endi shu kinoning <b>video faylini</b> yuboring yoki forward qiling.\n"
        f"(Bekor qilish uchun: /cancel)",
        parse_mode="HTML"
    )


@dp.message(Command("cancel"))
async def cmd_cancel_setfile(message: Message):
    if message.from_user.id in _pending_setfile:
        del _pending_setfile[message.from_user.id]
        await message.answer("\u274c Bekor qilindi.")


@dp.message(F.video | F.document, F.from_user.id.in_(ADMIN_IDS))
async def admin_video_replace(message: Message):
    """Admin video yuborganda \u2014 `/setfile` kutilayotgan bo'lsa, DB-ni yangilash. \U0001f3ac\U0001f6e1\ufe0f"""
    admin_id = message.from_user.id

    # 1. Photo handler (admin image-to-link) \u2014 video bo'lmasa pass
    # 2. Check if setfile is pending
    if admin_id not in _pending_setfile:
        # No pending setfile \u2014 just show file_id
        file_id = None
        if message.video:
            file_id = message.video.file_id
        elif message.document:
            file_id = message.document.file_id
        if file_id:
            await message.answer(
                f"\U0001f4cb <b>File ID (nusxa oling):</b>\n<code>{file_id}</code>\n\n"
                f"\U0001f4a1 Kino bilan bog'lash uchun avval <code>/setfile [ID]</code> yozing.",
                parse_mode="HTML"
            )
        return

    movie_id = _pending_setfile.pop(admin_id)
    status_msg = await message.answer("\u23f3 Saqlanmoqda...")

    # Extract file_id and size
    file_id = None
    file_size = 0
    if message.video:
        file_id = message.video.file_id
        file_size = message.video.file_size
    elif message.document:
        file_id = message.document.file_id
        file_size = message.document.file_size

    if not file_id:
        await status_msg.edit_text("\u274c Video fayl topilmadi!")
        return

    # \U0001f517 Telegram Bot API has a 20MB download limit. 
    # If the file is larger, direct /stream won't work!
    size_mb = round(file_size / (1024 * 1024), 1)
    size_warning = ""
    if size_mb > 20:
        size_warning = f"\n\n\u26a0\ufe0f <b>DIQQAT:</b> Fayl hajmi {size_mb} MB. Telegram Bot API 20MB dan katta fayllarni stream qilishga yo'l qo'ymaydi. Saytda bu kino avtomatik SERVER 1 (Kinobox) ga o'tib ketadi. Yaxshisi, AddyOP kabi tashqi linkdan foydalaning (/link buyrug'i)."

    try:
        # Save to video_file_id column (used by /stream endpoint)
        await asyncio.to_thread(
            lambda: supabase.table('movies').update({'video_file_id': file_id}).eq('id', movie_id).execute()
        )
        # Note: We NO LONGER clear video_url automatically, keeping it as an external link priority! \U0001f48e
        
        await status_msg.edit_text(
            f"\u2705 <b>Muvaffaqiyatli saqlandi!</b>\n\n"
            f"\U0001f3ac Kino ID: <code>{movie_id}</code>\n"
            f"\U0001f511 File ID: <code>{file_id[:30]}...</code>\n"
            f"\U0001f4e6 Hajmi: <code>{size_mb} MB</code>"
            f"{size_warning}\n\n"
            f"\U0001f680 Agar hajmi 20MB dan kichik bo'lsa, endi u <b>hech qachon o'lmaydi</b>!",
            parse_mode="HTML"
        )
    except Exception as e:
        await status_msg.edit_text(f"\u274c Saqlashda xato: {e}")


@dp.inline_query()
async def inline_search(query: types.InlineQuery):
    msg = query.query.strip()
    if not msg:
        return await query.answer([], cache_time=5, switch_pm_parameter="search", switch_pm_text="\U0001f37f Kino nomini yozing...")
    
    results = await asyncio.to_thread(search_movies, msg)
    if not results:
        return await query.answer([], cache_time=5, switch_pm_parameter="none", switch_pm_text="\U0001f614 Hech narsa topilmadi")
    
    items = []
    for m in results[:50]:
        title = (m.get('caption', 'Kino')).split('\n')[0].replace('\U0001f3ac ', '').replace('<b>', '').replace('</b>', '').strip()
        items.append(types.InlineQueryResultArticle(
            id=str(m['id']),
            title=title,
            description=f"\U0001f3ac {m.get('genre', 'Kino')} | \U0001f440 {m.get('views', 0)} ko'rgan",
            thumbnail_url=m.get('poster_url'),
            input_message_content=types.InputTextMessageContent(
                message_text=f"\U0001f3ac <b>{title}</b>\n\n\U0001f37f Filmni ko'rish uchun pastdagi tugmani bosing:",
                parse_mode="HTML"
            ),
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(text="\U0001f441 Ko'rish", url=f"https://t.me/{(await bot.get_me()).username}?start={m['id']}")
            ]])
        ))
    await query.answer(items, cache_time=60)


@dp.message(F.text)
async def handle_text(message: Message, state: FSMContext):
    uid = message.from_user.id
    msg_text = message.text.strip()
    
    # 1. DOUBLE STATE CHECK (Failsafe) \U0001f6e1\ufe0f
    curr = await state.get_state()
    if curr: return 

    # 2. SUBSCRIPTION CHECK \u2757
    if not await check_sub(uid):
        await message.answer("\u2757 Kechirasiz, botdan foydalanish uchun kanalimizga obuna bo'lishingiz shart!", reply_markup=get_sub_kb())
        return

    # 3. RAPID DELIVERY (IDs) \u26a1
    if msg_text.startswith("id_") or msg_text.isdigit():
        mid = msg_text.replace("id_", "")
        try: await message.delete() 
        except: pass
        await deliver_movie(message, mid)
        return

    if msg_text.startswith('/'): return

    # 4. SEARCH LOGIC \U0001f50d
    results = await asyncio.to_thread(search_movies, msg_text)
    if results:
        text = f"\U0001f50d <b>'{msg_text}' bo'yicha qidiruv natijalari:</b>\n\n"
        kb = InlineKeyboardMarkup(inline_keyboard=[])
        for r in results:
            cap = r.get('caption', 'Kino')
            title = cap.split('\n')[0].replace('\U0001f3ac ', '').replace('<b>', '').replace('</b>', '').replace('\U0001f4fa ', '').strip()
            text += f"\U0001f3ac <b>{title}</b> (ID: {r['id']})\n"
            kb.inline_keyboard.append([InlineKeyboardButton(text=f"\U0001f441 {title}", callback_data=f"show_{r['id']}")])
        await message.answer(text, reply_markup=kb, parse_mode="HTML")
    else: 
        await message.answer("\U0001f614 Hech narsa topilmadi. Boshqa nom yozib ko'ring yoki kino kodini yozing.", reply_markup=get_main_kb(uid))

# --- BOOT ---

async def main():
    global bot, supabase
    print("\U0001f680 [SERVER] BOOTING UNIFIED MASTER... (Mode: WEBHOOK)", flush=True)

    # --- SHADOW-SYNC / DB INIT ---
    try:
        from database.sqlite_db import db
        from utils.hf_storage import storage
        await storage.download_latest()
        await db.init_db()
        asyncio.create_task(storage.run_scheduler())
        print("\u2705 [SERVER] Shared DB & Shadow-Sync Active.", flush=True)
    except Exception as e:
        print(f"\u26a0\ufe0f [SERVER] Shared Init Error: {e}", flush=True)

    # --- SUPABASE ---
    if SUPABASE_URL and SUPABASE_KEY:
        try:
            supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
            print("\u2705 [SERVER] Supabase Client Connected.", flush=True)
        except Exception as e:
            print(f"\u26a0\ufe0f [SERVER] Supabase Init Error: {e}", flush=True)

    # --- BOT INSTANCE ---
    try:
        bot = Bot(token=TOKEN, session=get_hf_session())
        print(f"\u2705 [SERVER] Main Bot Instance Ready: {TOKEN[:8]}...", flush=True)
    except Exception as e:
        print(f"\u26a0\ufe0f [SERVER] Bot Setup Error: {e}", flush=True)
        return

    # --- SMM DISPATCHER ---
    try:
        smm_dp = await main_modular.get_smm_dispatcher()
    except Exception as e:
        print(f"\u26a0\ufe0f [SERVER] SMM Init Error: {e}", flush=True)
        smm_dp = None

    # --- AIOHTTP WEB APP ---
    app = web.Application()

    # \u2500\u2500 WEB UI \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    async def handle_root(request):
        try:
            with open("index.html", "r", encoding="utf-8") as f:
                return web.Response(text=f.read(), content_type="text/html")
        except:
            return web.Response(text="<h1>FilmFlow Bot</h1><p>Running \u2705</p>", content_type="text/html")

    # \u2500\u2500 MOVIES API \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    async def handle_movies_api(request):
        try:
            res = supabase.table("movies").select("*").order("id", desc=True).limit(400).execute()
            return web.json_response(res.data)
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    # \u2500\u2500 WATCH / PLAYER API \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    async def handle_watch(request):
        mid = request.match_info.get("id")
        movie = await asyncio.to_thread(get_movie, mid)
        if not movie:
            return web.Response(text="Kino topilmadi", status=404)
        
        # Check if we have a direct file or external link
        video_url = movie.get("video_url")
        video_file_id = movie.get("video_file_id")
        
        # PRIORITY: External Link (Streamable)
        final_url = video_url
        is_external = True
        
        if not final_url and video_file_id:
            # If ONLY file_id exists, we can't easily stream it on web without a proxy
            # Redirect to bot or show local stream warning
            final_url = f"https://t.me/{(await bot.get_me()).username}?start={mid}"
            is_external = False
        
        if not final_url:
            return web.Response(text="Video manzili mavjud emas", status=404)

        # Build a beautiful player page
        player_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>FLOW PLAYER | {mid}</title>
            <style>
                body, html {{ margin: 0; padding: 0; width: 100%; height: 100%; background: #000; overflow: hidden; }}
                #player-container {{ width: 100%; height: 100%; display: flex; align-items: center; justify-content: center; }}
                iframe, video {{ width: 100%; height: 100%; border: none; }}
                .btn-box {{ position: absolute; bottom: 20px; left: 50%; transform: translateX(-50%); display: flex; gap: 10px; z-index: 100; }}
                .btn {{ background: rgba(0,224,255,0.8); color: #000; border: none; padding: 10px 20px; border-radius: 8px; font-weight: bold; text-decoration: none; cursor: pointer; }}
                .btn.dl {{ background: #f59e0b; }}
            </style>
        </head>
        <body>
            <div id="player-container">
        """
        
        if "addyop.com" in str(final_url) or "tgg.addyop.com" in str(final_url):
            player_html += f'<iframe src="{final_url}" allowfullscreen></iframe>'
        elif is_external:
            player_html += f'<video controls autoplay src="{final_url}"></video>'
        else:
            player_html += f'<div style="color: white; text-align: center; padding: 20px;"><h2>\U0001f3ac Telegram Botda ko\'ring</h2><p>Serverdagi video faqat bot orqali ishlaydi.</p><a href="{final_url}" class="btn">BOTGA O\'TISH</a></div>'
            
        player_html += f"""
            </div>
            <div class="btn-box">
                <a href="{final_url}" download class="btn dl"><i class="fas fa-download"></i> YUKLAB OLISH</a>
                <button onclick="window.parent.postMessage('close-theater', '*')" class="btn">YOPISH</button>
            </div>
        </body>
        </html>
        """
        return web.Response(text=player_html, content_type="text/html")

    # \u2500\u2500 DEBUG LOGS \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    async def handle_debug_logs(request):
        if request.query.get("key") != "flow_debug_777":
            return web.Response(text="Access Denied", status=403)
        try:
            if os.path.exists("bot_output.log"):
                with open("bot_output.log", "r", encoding="utf-8", errors="ignore") as f:
                    content = f.read()[-20000:]
            else:
                content = "(no log file)"
            return web.Response(text=content, content_type="text/plain")
        except Exception as ex:
            return web.Response(text=f"Error: {ex}")

    # \u2500\u2500 WEBHOOK HANDLER \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    async def handle_webhook(request):
        token = request.match_info.get("token")
        try:
            data = await request.json()
            update = types.Update.model_validate(data)

            # Determine which bot/dispatcher handles this token
            is_main = (token == TOKEN or token == getattr(config, "FILMFLOW_TOKEN", TOKEN))

            if TG_PROXY_URL:
                # \U0001f680 PROXY MODE: Full outbound, just route and return 200
                if is_main:
                    asyncio.create_task(dp.feed_update(bot, update))
                elif smm_dp:
                    smm_bot = Bot(token=token, session=get_hf_session())
                    asyncio.create_task(smm_dp.feed_update(smm_bot, update))
                return web.Response(text="ok")
            else:
                # \U0001f6f0\ufe0f WEBHOOK RESPONSE MODE: Return response in HTTP body
                wh_session = WebhookResponseSession()
                if is_main:
                    wh_bot = Bot(token=TOKEN, session=wh_session)
                    try:
                        await asyncio.wait_for(dp.feed_update(wh_bot, update), timeout=2.5)
                    except asyncio.TimeoutError:
                        print("\u23f0 [WH] Handler timeout (2.5s) \u2014 returning partial response", flush=True)
                    except Exception as ex:
                        print(f"\u26a0\ufe0f [WH] Handler error: {type(ex).__name__}", flush=True)
                elif smm_dp:
                    smm_session = WebhookResponseSession()
                    smm_bot = Bot(token=token, session=smm_session)
                    # Rename captured method if needed or just let it pass

                captured = wh_session.get_captured()
                if captured:
                    payload = json.dumps(captured)
                    print(f"\U0001f680 [WH] Returning {captured.get('method')} | Size: {len(payload)} chars", flush=True)
                    print(f"\U0001f4e6 [WH-PAYLOAD] {payload}", flush=True)
                    return web.json_response(captured)
                return web.Response(text="ok")
        except Exception as ex:
            print(f"\u274c [WH] Error: {ex}", flush=True)
            return web.Response(text="error", status=500)

    # \u2500\u2500 AUTH API \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    async def handle_register(request):
        try:
            data = await request.json()
            email = data.get("email")
            password = data.get("password")
            name = data.get("name")
            if not email or not password:
                return web.json_response({"error": "Email va parol zarur"}, status=400)
            
            # Simple check if user exists
            res = supabase.table("users_web").select("email").eq("email", email).execute()
            if res.data:
                return web.json_response({"error": "Bu email allaqachon ro'yxatdan o'tgan"}, status=400)
            
            # Create user
            supabase.table("users_web").insert({
                "email": email, 
                "password": password, # In production use hashing!
                "name": name,
                "created_at": "now()"
            }).execute()
            return web.json_response({"success": True})
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    async def handle_login(request):
        try:
            data = await request.json()
            email = data.get("email")
            password = data.get("password")
            res = supabase.table("users_web").select("*").eq("email", email).eq("password", password).execute()
            if res.data:
                user = res.data[0]
                return web.json_response({"success": True, "user": {"email": user["email"], "name": user["name"]}})
            return web.json_response({"error": "Email yoki parol noto'g'ri"}, status=401)
        except Exception as e:
            return web.json_response({"error": str(e)}, status=500)

    # \u2500\u2500 SMM API \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    async def handle_smm_api(request):
        # Hardcoded for now as SQLite is volatile on HF
        platforms = [
            {"id": 1, "name": "Telegram"},
            {"id": 2, "name": "Instagram"},
            {"id": 3, "name": "YouTube"},
            {"id": 4, "name": "TikTok"}
        ]
        return web.json_response(platforms)

    # \u2500\u2500 REGISTER ROUTES \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    app.router.add_get("/", handle_root)
    app.router.add_get("/api/movies", handle_movies_api)
    app.router.add_get("/api/smm/platforms", handle_smm_api)
    app.router.add_get("/api/watch/{id}", handle_watch)
    app.router.add_post("/api/auth/register", handle_register)
    app.router.add_post("/api/auth/login", handle_login)
    app.router.add_get("/api/debug_logs", handle_debug_logs)
    app.router.add_post("/webhook/{token}", handle_webhook)

    # Also import all pre-existing routes from main handlers
    try:
        from main import register_extra_routes
        register_extra_routes(app)
    except: pass

    # \u2500\u2500 START \u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500\u2500
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", 7860)
    await site.start()
    print("\U0001f310 Web Server + AI API port 7860 da ishga tushdi!", flush=True)

    # Keep alive
    while True:
        await asyncio.sleep(3600)

if __name__ == "__main__":
    print("--------------------------------------------------", flush=True)
    print("\U0001f31f FILMFLOW MASTER SERVER V82-ULTRA \U0001f31f", flush=True)
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit): pass
    except Exception as e:
        print(f"\U0001f525 FATAL SERVER CRASH: {e}", flush=True)
        import traceback
        traceback.print_exc()

