
import asyncio
import os
import random
import time
import aiohttp
import socket
from datetime import datetime
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command, CommandObject, StateFilter
from aiogram.types import Message, ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, ReplyKeyboardRemove
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiohttp import TCPConnector, ClientSession, AsyncResolver
from supabase import create_client, Client

# --- CONFIG & KEYS 🔑 ---
TOKEN = "8567610894:AAFXmmuPri5964uTrpUvSd8fW5bQZjqj9J0"
ADMIN_ID = 7021334895
REQUIRED_CHANNEL = "@filmflowuz"

# API KEYS
SMS_API_KEY = "eyJhbGciOiJSUzUxMiIsInR5cCI6IkpXVCJ9.eyJleHAiOjE4MDMwNTkwMzUsImlhdCI6MTc3MTUyMzAzNSwicmF5IjoiMDA1YWEzODYwZDkwYTJiYWE3MzdmOGJiZDNmMzYxOTYiLCJzdWIiOjM4MTcxMTR9.skVXlxBEWi4Gt6BkEAc21-Nb-gKtVDpT6OhQ_WH1U3JAZaXEC8skddfy55oUTW5BovA6TLj-ffeAfXM28iwUwfyB0AMFJWQoAmYp2xpdyugDaZYwyOvW3ok7VrC4UUwWYkugfbIkJeBGPCfvXSQa_X-CyOGWKI_POJuea1Z1vFPUYwPjrSrI5UVaaAGZ08CQSRXALV0zmtW1m_Tk2VXq0nYyRzQwfNZqYp6mJS81Kz4TWAGlvAPITPC_2U9NY3fy_sqT9MdAHIJy2_fRjTpUxoU-t-5q7cQc4lstLQsyI9HrFgA7wa5k8NAeJYdPPJ5nsjucdzZh_nJrXv_m94A"
SMM_API_KEY = "2d6d7cf72a680aee26e0118a0639758b"
SMM_URL = "https://justanotherpanel.com/api/v2"

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY) if SUPABASE_URL and SUPABASE_KEY else None
if not supabase: print("⚠️ [SMM] Supabase logic will be disabled (no keys).", flush=True)

# --- DNS SESSION ---
class StaticDNSResolver:
    def __init__(self):
        self.default = aiohttp.DefaultResolver()
    async def resolve(self, host, port=0, family=socket.AF_INET):
        if "telegram.org" in host:
            ips = ["149.154.167.220", "149.154.167.51", "149.154.167.99", "91.108.56.126", "149.154.167.50"]
            ip = random.choice(ips)
            return [{'hostname': host, 'host': ip, 'port': port, 'family': family, 'proto': 0, 'flags': 0}]
        return await self.default.resolve(host, port, family)

class SaviorSession(AiohttpSession):
    async def create_session(self) -> ClientSession:
        # Standardize for ALL environments (Match working FilmFlow config) 🛡️
        resolver = AsyncResolver(nameservers=["8.8.8.8", "1.1.1.1"])
        connector = TCPConnector(resolver=resolver, family=socket.AF_INET, use_dns_cache=True)
        timeout = aiohttp.ClientTimeout(total=None, connect=30, sock_read=90)
        return ClientSession(connector=connector, timeout=timeout, trust_env=True)

# --- PERFORMANCE CACHE ⚡ ---
class UserCache:
    data = {} # {uid: {"val": user_dict, "ts": timestamp}}
    TTL = 60 # Cache for 60 seconds

    @classmethod
    def get(cls, uid):
        c = cls.data.get(uid)
        if c and (time.time() - c['ts'] < cls.TTL): return c['val']
        return None

    @classmethod
    def set(cls, uid, user_dict):
        cls.data[uid] = {"val": user_dict, "ts": time.time()}

# --- SUPABASE DATA LAYER (BUSINESS CLASS) ---
async def get_user_db(uid, m=None):
    cached = UserCache.get(uid)
    if cached: return cached
    try:
        res = await asyncio.to_thread(lambda: supabase.table("users_smm").select("*").eq("user_id", uid).execute())
        if res.data:
            u = res.data[0]
            UserCache.set(uid, u)
            return u
        token = f"sk_live_{random.randint(100000,999999)}"
        new_user = {"user_id": uid, "balance": 0, "api_token": token, "referral_count": 0, "terms_accepted": False}
        await asyncio.to_thread(lambda: supabase.table("users_smm").insert(new_user).execute())
        UserCache.set(uid, new_user)
        return new_user
    except Exception as e:
        if "PGRST205" in str(e):
            if m: await m.answer("🚨 <b>Xatolik:</b> Baza tayyor emas. Admin SQL ni ishga tushirishi kerak.", parse_mode="HTML")
            return {"user_id": uid, "balance": 0, "error": True}
        raise e

async def update_balance_db(uid, amount):
    u = await get_user_db(uid)
    new_bal = u['balance'] + amount
    u['balance'] = new_bal
    UserCache.set(uid, u)
    await asyncio.to_thread(lambda: supabase.table("users_smm").update({"balance": new_bal}).eq("user_id", uid).execute())
    return new_bal

async def log_order_db(uid, service, qty, price):
    date = datetime.now().strftime("%Y-%m-%d %H:%M")
    order = {"user_id": uid, "service": service, "amount": qty, "price": price, "date": date, "status": "COMPLETED"}
    await asyncio.to_thread(lambda: supabase.table("orders_smm").insert(order).execute())

async def get_orders_db(uid):
    res = await asyncio.to_thread(lambda: supabase.table("orders_smm").select("*").eq("user_id", uid).order("id", desc=True).limit(10).execute())
    return res.data

async def accept_terms_db(uid):
    u = await get_user_db(uid)
    u['terms_accepted'] = True
    UserCache.set(uid, u)
    try:
        await asyncio.to_thread(lambda: supabase.table("users_smm").update({"terms_accepted": True}).eq("user_id", uid).execute())
    except: pass # Column might not exist in current schema cache

async def process_referral_db(new_uid, inviter_id):
    u = await get_user_db(new_uid)
    if u.get('invited_by'): return
    await asyncio.to_thread(lambda: supabase.table("users_smm").update({"invited_by": inviter_id}).eq("user_id", new_uid).execute())
    # Bonus: 500 bonus for both
    await update_balance_db(inviter_id, 500)
    await update_balance_db(new_uid, 500)
    inviter = await get_user_db(inviter_id)
    new_count = inviter['referral_count'] + 1
    await asyncio.to_thread(lambda: supabase.table("users_smm").update({"referral_count": new_count}).eq("user_id", inviter_id).execute())

async def get_stats_db():
    users = await asyncio.to_thread(lambda: supabase.table("users_smm").select("user_id", count="exact").execute())
    orders = await asyncio.to_thread(lambda: supabase.table("orders_smm").select("id", count="exact").execute())
    return users.count, orders.count

# --- NETWORK UTILS ---
class PersistentSession:
    _session = None
    
    @classmethod
    async def get_session(cls):
        if cls._session is None or cls._session.closed:
            resolver = AsyncResolver(nameservers=["8.8.8.8", "1.1.1.1"])
            connector = TCPConnector(resolver=resolver, family=socket.AF_INET, use_dns_cache=True)
            cls._session = ClientSession(connector=connector, trust_env=True)
        return cls._session

    @classmethod
    async def close(cls):
        if cls._session and not cls._session.closed:
            await cls._session.close()

class APIGateway:
    SMS_URL_BASE = "https://5sim.net/v1"
    USD_RATE = 13000 # 1 USD = 13,000 UZS
    MARKUP = 1.3 # 30% Profit

    @staticmethod
    async def get_sm_balance():
        try:
            s = await PersistentSession.get_session()
            async with s.post(SMM_URL, data={'key': SMM_API_KEY, 'action': 'balance'}, timeout=15) as r:
                res = await r.json()
                bal_usd = float(res.get('balance', '0'))
                return f"{int(bal_usd * APIGateway.USD_RATE):,}" # In UZS
        except: return "Nomalum"

    @staticmethod
    async def get_sm_services():
        try:
            s = await PersistentSession.get_session()
            async with s.post(SMM_URL, data={'key': SMM_API_KEY, 'action': 'services'}, timeout=25) as r:
                services = await r.json()
                if not isinstance(services, list): return []
                # Convert rates from USD to UZS with markup
                for s_item in services:
                    rate_usd = float(s_item.get('rate', 0))
                    s_item['rate'] = int(rate_usd * APIGateway.USD_RATE * APIGateway.MARKUP)
                return services
        except: return []

    @staticmethod
    async def get_sms_price(country_slug, app_product):
        headers = {"Authorization": f"Bearer {SMS_API_KEY}", "Accept": "application/json"}
        try:
            s = await PersistentSession.get_session()
            url = f"{APIGateway.SMS_URL_BASE}/guest/prices?country={country_slug}&product={app_product.lower()}"
            async with s.get(url, headers=headers, timeout=15) as resp:
                data = await resp.json()
                if country_slug in data and app_product.lower() in data[country_slug]:
                    p_data = data[country_slug][app_product.lower()]
                    cheapest = min([v['cost'] for v in p_data.values()])
                    return int(cheapest * 155 * 1.3)
        except: pass
        return 7500 # Fallback

    @staticmethod
    async def get_number(country_slug, service):
        headers = {"Authorization": f"Bearer {SMS_API_KEY}", "Accept": "application/json"}
        try:
            s = await PersistentSession.get_session()
            url = f"{APIGateway.SMS_URL_BASE}/user/buy/activation/{country_slug}/any/{service.lower()}"
            async with s.get(url, headers=headers, timeout=20) as resp:
                if resp.status == 401:
                    return {"status": "error", "message": f"401: API Key hato!"}
                data = await resp.json()
                if 'phone' in data: return {"status": "success", "id": data['id'], "number": data['phone']}
                return {"status": "error", "message": data.get("error", "Raqamlar qolmagan.")}
        except Exception as e: return {"status": "error", "message": f"Tizim xatosi: {e}"}

    @staticmethod
    async def check_sms_real(order_id):
        headers = {"Authorization": f"Bearer {SMS_API_KEY}", "Accept": "application/json"}
        try:
            s = await PersistentSession.get_session()
            async with s.get(f"{APIGateway.SMS_URL_BASE}/user/check/{order_id}", headers=headers, timeout=10) as resp:
                data = await resp.json()
                if data.get('sms'): return data['sms'][0]['code']
                return None
        except: return None

    @staticmethod
    async def order_smm(service_id, link, quantity):
        payload = {'key': SMM_API_KEY, 'action': 'add', 'service': service_id, 'link': link, 'quantity': quantity}
        try:
            s = await PersistentSession.get_session()
            async with s.post(SMM_URL, data=payload, timeout=20) as resp:
                res = await resp.json()
                if 'order' in res: return {"order": res['order']}
                return {"error": res.get("error", "Unknown Error")}
        except Exception as e: return {"error": str(e)}

    @staticmethod
    async def get_sms_prices():
        headers = {"Authorization": f"Bearer {SMS_API_KEY}", "Accept": "application/json"}
        countries = ["russia", "uzbekistan", "usa", "kazakhstan", "indonesia", "vietnam"]
        results = {}
        try:
            s = await PersistentSession.get_session()
            for c in countries:
                async with s.get(f"{APIGateway.SMS_URL_BASE}/guest/prices?country={c}&product=telegram", headers=headers, timeout=5) as resp:
                    data = await resp.json()
                    if c in data and 'telegram' in data[c]:
                        p_data = data[c]['telegram']
                        cheapest = min([v['cost'] for v in p_data.values()])
                        results[c] = int(cheapest * 150 * 1.3)
                    else: results[c] = 7500
        except: pass
        return results


    @staticmethod
    async def get_number(country_slug, service):
        # 5sim uses specific bearer token format
        headers = {"Authorization": f"Bearer {SMS_API_KEY}", "Accept": "application/json"}
        async with aiohttp.ClientSession() as session:
            try:
                url = f"{APIGateway.SMS_URL_BASE}/user/buy/activation/{country_slug}/any/{service.lower()}"
                async with session.get(url, headers=headers) as resp:
                    if resp.status == 401:
                        return {"status": "error", "message": f"401: API Key hato yoki expired! Key oxiri: ...{SMS_API_KEY[-10:]}"}
                    if resp.status != 200:
                        txt = await resp.text()
                        return {"status": "error", "message": f"Server xatosi: {resp.status}, {txt[:50]}"}
                    data = await resp.json()
                    if 'phone' in data: return {"status": "success", "id": data['id'], "number": data['phone']}
                    return {"status": "error", "message": data.get("error", "Raqamlar qolmagan.")}
            except Exception as e: return {"status": "error", "message": f"Tizim xatosi: {e}"}

    @staticmethod
    async def check_sms_real(order_id):
        headers = {"Authorization": f"Bearer {SMS_API_KEY}", "Accept": "application/json"}
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get(f"{APIGateway.SMS_URL_BASE}/user/check/{order_id}", headers=headers) as resp:
                    data = await resp.json()
                    if data.get('sms'): return data['sms'][0]['code']
                    return None
            except: return None

    @staticmethod
    async def order_smm(service_id, link, quantity):
        payload = {'key': SMM_API_KEY, 'action': 'add', 'service': service_id, 'link': link, 'quantity': quantity}
        async with aiohttp.ClientSession() as session:
            try:
                async with session.post(SMM_URL, data=payload) as resp:
                    res = await resp.json()
                    if 'order' in res: return {"order": res['order']}
                    return {"error": res.get("error", "Unknown Error")}
            except Exception as e: return {"error": str(e)}

    @staticmethod
    async def get_sms_prices():
        """Fetches dynamic prices for common countries from 5sim for Telegram."""
        headers = {"Authorization": f"Bearer {SMS_API_KEY}", "Accept": "application/json"}
        countries = [
            "russia", "uzbekistan", "usa", "kazakhstan", "indonesia", "vietnam",
            "tajikistan", "kyrgyzstan", "azerbaijan", "nepal", "qatar", "poland"
        ]
        results = {}
        async with aiohttp.ClientSession() as session:
            for c in countries:
                try:
                    async with session.get(f"{APIGateway.SMS_URL_BASE}/guest/prices?country={c}&product=telegram", headers=headers) as resp:
                        if resp.status == 401: return {"error": "Xatolik: 401 - SMS API kaliti xato yoki kiritilmagan. LockSMM kaliti bu xizmat uchun ishlamaydi!"}
                        data = await resp.json()
                        if c in data and 'telegram' in data[c]:
                            p_data = data[c]['telegram']
                            cheapest = min([v['cost'] for v in p_data.values()])
                            # User requested: Ruble to UZS (1 Ruble = 150 UZS) + 30% markup
                            results[c] = int(cheapest * 150 * 1.3)
                except:
                    results[c] = 7500 # Fallback
        return results


# --- BOT ---
bot = Bot(token=TOKEN, session=SaviorSession())
dp = Dispatcher()

class BuyState(StatesGroup):
    cat = State(); srv = State(); sms = State()
class SMMState(StatesGroup):
    cat = State(); srv = State(); link = State(); qty = State(); conf = State()
class DepositState(StatesGroup):
    amount = State()
class AdminState(StatesGroup):
    broadcast = State()
class TermsState(StatesGroup):
    waiting = State()

COUNTRIES = {
    "🇺🇸 USA": {"price": 6000, "code": "usa"},
    "🇷🇺 Rossiya": {"price": 3500, "code": "russia"},
    "🇺🇿 O'zbekiston": {"price": 18000, "code": "uzbekistan"},
    "🇰🇿 Qozog'iston": {"price": 4000, "code": "kazakhstan"},
    "🇮🇩 Indoneziya": {"price": 3000, "code": "indonesia"},
    "🇻🇳 Vyetnam": {"price": 2500, "code": "vietnam"}
}

JAP_SERVICES = {
    "Telegram": [{"name": "👥 Obunachi (Sifatli)", "id": 2690, "rate": 5000}, {"name": "👁 Prosmotr (Arzon)", "id": 3514, "rate": 200}],
    "Instagram": [{"name": "👥 Obunachi", "id": 102, "rate": 6000}, {"name": "❤️ Like", "id": 134, "rate": 3000}],
    "TikTok": [{"name": "👥 Obunachi", "id": 2024, "rate": 12000}, {"name": "❤️ Like", "id": 2025, "rate": 4000}],
    "YouTube": [{"name": "👥 Obunachi", "id": 5600, "rate": 25000}, {"name": "👁 Prosmotr", "id": 5601, "rate": 5000}]
}

def kb_main():
    from aiogram.types import WebAppInfo
    return ReplyKeyboardMarkup(keyboard=[
        [KeyboardButton(text="🚀 Yagona Mini App", web_app=WebAppInfo(url="https://ibrohmwvgmai-filmflowbot.hf.space"))],
        [KeyboardButton(text="📞 Nomer olish"), KeyboardButton(text="📂 Xizmatlar")],
        [KeyboardButton(text="📊 Hisobim"), KeyboardButton(text="💸 Pul ishlash")],
        [KeyboardButton(text="🔎 Buyurtmalarim"), KeyboardButton(text="💳 Hisob to'ldirish")],
        [KeyboardButton(text="📚 Qollanma"), KeyboardButton(text="🤝 Hamkorlik ( API )")]
    ], resize_keyboard=True)

# --- ELITE SERVICE CATEGORIZATION ---
# --- ELITE SERVICE CATEGORIZATION ---





class ServiceManager:
    _cache = {"services": [], "ts": 0, "cat_map": {}, "platform_map": {}}
    
    @staticmethod
    async def get_categorized():
        now = time.time()
        if now - ServiceManager._cache["ts"] > 1800 or not ServiceManager._cache["services"]:
            ServiceManager._cache["services"] = await APIGateway.get_sm_services()
            ServiceManager._cache["ts"] = now
            all_s = ServiceManager._cache["services"]
            cats = {}
            for s in all_s:
                c = s.get('category', 'Boshqalar')
                if c not in cats: cats[c] = []
                cats[c].append(s)
            platforms = {
                "tg": {"name": "Telegram", "cats": []},
                "ig": {"name": "Instagram", "cats": []},
                "tt": {"name": "TikTok", "cats": []},
                "yt": {"name": "YouTube", "cats": []},
                "spec": {"name": "Maxsus", "cats": []},
                "other": {"name": "Boshqalar", "cats": []}
            }
            ServiceManager._cache["cat_map"] = {}
            for i, cname in enumerate(sorted(cats.keys())):
                cid = str(i)
                ServiceManager._cache["cat_map"][cid] = cname
                low = cname.lower()
                if "telegram" in low: platforms["tg"]["cats"].append(cid)
                elif "instagram" in low: platforms["ig"]["cats"].append(cid)
                elif "tiktok" in low: platforms["tt"]["cats"].append(cid)
                elif "youtube" in low: platforms["yt"]["cats"].append(cid)
                elif any(word in low for word in ["baza", "premium", "stars", "gift", "uc", "pubg"]): platforms["spec"]["cats"].append(cid)
                else: platforms["other"]["cats"].append(cid)
            ServiceManager._cache["platform_map"] = platforms
            ServiceManager._cache["cats_only"] = cats
        return ServiceManager._cache["cats_only"]

    @staticmethod
    def get_cat_by_id(cid):
        return ServiceManager._cache["cat_map"].get(cid, "Boshqalar")


    @staticmethod
    def get_cat_by_id(cid):
        return ServiceManager._cache["cat_map"].get(cid, "Boshqalar")


    @staticmethod
    def get_cat_by_id(cid):
        return ServiceManager._cache["cat_map"].get(cid, "Boshqalar")




def kb_adm():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Reklama yuborish", callback_data="adm_bc")],
        [InlineKeyboardButton(text="📊 Statistika", callback_data="adm_st")],
        [InlineKeyboardButton(text="💳 API Balans", callback_data="adm_bal")]
    ])



async def get_dynamic_smm_kb():
    await ServiceManager.get_categorized()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔵 Telegram", callback_data="smm_plat_tg"), InlineKeyboardButton(text="🟣 Instagram", callback_data="smm_plat_ig")],
        [InlineKeyboardButton(text="⚫ TikTok", callback_data="smm_plat_tt"), InlineKeyboardButton(text="🔴 YouTube", callback_data="smm_plat_yt")],
        [InlineKeyboardButton(text="👑 Shaxsiy Baza", callback_data="smm_plat_spec"), InlineKeyboardButton(text="TG [ 🌟 Premium Baza ]", callback_data="smm_plat_spec")],
        [InlineKeyboardButton(text="💫 Premium", callback_data="smm_plat_spec"), InlineKeyboardButton(text="🌟 Stars", callback_data="smm_plat_spec")],
        [InlineKeyboardButton(text="🎁 Giftlar", callback_data="smm_plat_spec"), InlineKeyboardButton(text="➡️ Keyingi bo'lim", callback_data="smm_plat_other")]
    ])
    return kb

@dp.callback_query(F.data.startswith("smm_plat_"))
async def smm_plat_select(c: CallbackQuery):
    pid = c.data.split("_")[2]
    await ServiceManager.get_categorized()
    plat = ServiceManager._cache["platform_map"].get(pid)
    if not plat or not plat["cats"]:
        await c.answer("⚠️ Ma'lumot yo'q", show_alert=True); return
    kb_list = []; row = []
    for cid in plat["cats"]:
        name = ServiceManager.get_cat_by_id(cid)
        label = name.replace("Telegram", "TG").replace("Instagram", "IG").replace("TikTok", "TT").replace("YouTube", "YT")
        label = label[:20] + ".." if len(label) > 22 else label
        row.append(InlineKeyboardButton(text=f"📂 {label}", callback_data=f"smm_p_{cid}"))
        if len(row) == 2: kb_list.append(row); row = []
    if row: kb_list.append(row)
    kb_list.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="smm_back_home")])
    await c.message.edit_text(f"👇 <b>{plat['name']} bo'limini tanlang:</b>", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_list), parse_mode="HTML")

@dp.callback_query(F.data == "smm_back_home")
async def smm_back_h(c: CallbackQuery):
    await c.message.edit_text("🧡 <b>Xizmat turini tanlang:</b>", reply_markup=await get_dynamic_smm_kb(), parse_mode="HTML")

@dp.message(F.text == "📂 Xizmatlar")




async def smm_home(m: Message):
    txt = f"🧡 <b>@FlowSafeGarant_bot sizga Tezkor Arzon va Sifatli xizmatlarni taqdim etadi!</b>\n\n💡 <i>Quyidagi tarmoqlar birini tanlang.</i>"
    await m.answer(txt, reply_markup=await get_dynamic_smm_kb(), parse_mode="HTML")

@dp.callback_query(F.data.startswith("smm_next_"))
async def smm_page_nav(c: CallbackQuery):
    p = c.data.split("_")[2]
    kb = kb_smm_p1() if p == "p1" else kb_smm_p2()
    await c.message.edit_reply_markup(reply_markup=kb)

@dp.callback_query(F.data.startswith("smm_p_"))
async def smm_category_select(c: CallbackQuery, state: FSMContext):
    parts = c.data.split("_")
    cid = parts[2]
    page = int(parts[3]) if len(parts) > 3 else 0
    cat_key = ServiceManager.get_cat_by_id(cid)
    all_cats = await ServiceManager.get_categorized()
    services = all_cats.get(cat_key, [])
    if not services: await c.answer("⚠️ Ma'lumot topilmadi", show_alert=True); return
    per_page = 15
    start_idx = page * per_page
    end_idx = start_idx + per_page
    paged_services = services[start_idx:end_idx]
    kb_list = []
    for s in paged_services:
        kb_list.append([InlineKeyboardButton(text=f"{s['name'][:28]} | {s['rate']} s", callback_data=f"smm_srv_{s['service']}")] )
    nav_row = []
    if page > 0: nav_row.append(InlineKeyboardButton(text="⬅️", callback_data=f"smm_p_{cid}_{page-1}"))
    if end_idx < len(services): nav_row.append(InlineKeyboardButton(text="➡️", callback_data=f"smm_p_{cid}_{page+1}"))
    if nav_row: kb_list.append(nav_row)
    kb_list.append([InlineKeyboardButton(text="🏠 Menu", callback_data="smm_next_p1")])
    await c.message.edit_text(f"✨ <b>{cat_key}</b>", reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_list), parse_mode="HTML")
    await state.set_state(SMMState.srv)

@dp.callback_query(F.data.startswith("smm_srv_"))
async def smm_srv_select(c: CallbackQuery, state: FSMContext):
    sid = c.data.split("_")[2]
    all_s = await APIGateway.get_sm_services()
    svc = next((x for x in all_s if str(x['service']) == str(sid)), None)
    
    if not svc:
        await c.answer("❌ Xizmat topilmadi!", show_alert=True)
        return
    
    await state.update_data(svc=svc)
    await c.message.edit_text(f"🔗 <b>Xizmat: {svc['name']}</b>\n\n💡 <b>Namuna:</b> <code>https://t.me/kanal</code>\n📦 <b>Havola (Link) yuboring:</b>", parse_mode="HTML")
    await state.set_state(SMMState.link)

@dp.message(SMMState.link)
async def smm_link_input(m: Message, state: FSMContext):
    await state.update_data(link=m.text)
    d = await state.get_data()
    svc = d['svc']
    txt = (
        f"🔢 <b>Buyurtma miqdorini kiriting:</b>\n\n"
        f"➡️ Minimal: {svc.get('min', 10)}\n"
        f"⬅️ Maksimal: {svc.get('max', 1000000)}"
    )
    await m.answer(txt, parse_mode="HTML")
    await state.set_state(SMMState.qty)

@dp.message(SMMState.qty)
async def smm_qty_input(m: Message, state: FSMContext):
    if not m.text.isdigit():
        await m.answer("⚠️ Iltimos, faqat raqam kiriting!")
        return
    
    q = int(m.text)
    d = await state.get_data()
    svc = d['svc']
    
    if q < int(svc.get('min', 10)) or q > int(svc.get('max', 1000000)):
        await m.answer(f"⚠️ Miqdor noto'g'ri! {svc['min']} va {svc['max']} orasida bo'lishi kerak.")
        return
        
    rate = float(svc['rate'])
    price = int((rate * q) / 1000)
    
    await state.update_data(qty=q, price=price)
    
    txt = (
        f"🤝 <b>Buyurtmani tasdiqlang:</b>\n\n"
        f"⚙️ <b>Xizmat:</b> {svc['name']}\n"
        f"🔢 <b>Miqdor:</b> {q:,} ta\n"
        f"💰 <b>Umumiy narx:</b> {price:,} so'm\n\n"
        f"🚀 <i>Siz bilan ishlashdan mamnunmiz!</i>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Tasdiqlash", callback_data="smm_confirm_yes")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="smm_cancel")]
    ])
    await m.answer("🧡 <b>@FlowSafeGarant_bot sizga Tezkor Arzon va Sifatli xizmatlarni taqdim etadi!</b>\n\n💡 <i>Quyidagi tarmoqlar birini tanlang.</i>", reply_markup=await get_dynamic_smm_kb(), parse_mode="HTML")
    await state.set_state(SMMState.conf)

@dp.callback_query(F.data == "smm_confirm_yes")
async def smm_final_exec(c: CallbackQuery, state: FSMContext):
    d = await state.get_data()
    u = await get_user_db(c.from_user.id)
    
    if u['balance'] < d['price']:
        await c.answer("❌ Hisobingizda mablag' yetarli emas!", show_alert=True)
        return
    
    await c.message.edit_text("⌛️ <b>Buyurtma qayta ishlanmoqda...</b>", parse_mode="HTML")
    res = await APIGateway.order_smm(d['svc']['service'], d['link'], d['qty'])
    
    if 'order' in res:
        await update_balance_db(c.from_user.id, -d['price'])
        await log_order_db(c.from_user.id, f"SMM: {d['svc']['name']}", d['qty'], d['price'])
        await c.message.edit_text(f"✅ <b>Buyurtma qabul qilindi!</b>\n\n🆔 ID: <code>{res['order']}</code>\n💰 Sarflandi: {d['price']:,} so'm", parse_mode="HTML")
    else:
        await c.message.edit_text(f"❌ <b>Xatolik yuz berdi:</b>\n<code>{res.get('error', 'Nomalum xato')}</code>", parse_mode="HTML")
    
    await state.clear()

@dp.callback_query(F.data == "smm_cancel")
async def smm_cancel_handler(c: CallbackQuery, state: FSMContext):
    await state.clear()
    await c.message.edit_text("❌ Buyurtma bekor qilindi.")

@dp.message(F.text.contains("Hisob to'ldirish"))
async def dep(m: Message, state: FSMContext):
    txt = (
        "‼️ <b>DIQQAT:</b> Buyurtma qilingan obunachilarga biz kafolat bermaymiz va pulingiz qaytarib berilmaydi! 🚫\n\n"
        "💰 <b>To'ldirish miqdorini yuboring:</b>\n"
        "📺 <b>Hamkorimiz:</b> @filmflowuzbot"
    )
    await m.answer(txt, parse_mode="HTML")
    await state.set_state(DepositState.amount)

@dp.message(DepositState.amount)
async def d_a(m: Message, state: FSMContext):
    if not m.text.isdigit(): await m.answer("Faqat raqam!"); return
    s = int(m.text); card = "6262 5700 9808 8232"; name = "HUSENXONOV ZOKIRXON"
    await state.update_data(s=s)
    txt = f"💳 <b>To'lov ma'lumotlari:</b>\n\n🏛 <b>Karta:</b> <code>{card}</code>\n👤 <b>Ega:</b> {name}\n💰 <b>Summa:</b> {s:,} so'm\n\n✅ To'lovdan so'ng 'To'ladim' tugmasini bosing."
    await m.answer("🧡 <b>@FlowSafeGarant_bot sizga Tezkor Arzon va Sifatli xizmatlarni taqdim etadi!</b>\n\n💡 <i>Quyidagi tarmoqlar birini tanlang.</i>", reply_markup=await get_dynamic_smm_kb(), parse_mode="HTML")

@dp.callback_query(F.data == "paid")
async def p_check(c: CallbackQuery, state: FSMContext):
    d = await state.get_data(); s = d.get('s', 0)
    await c.message.edit_text("✅ <b>Sorov yuborildi.</b> Admin tasdiqlashini kuting.")
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="✅ Tasdiq", callback_data=f"ok_{c.from_user.id}_{s}"), InlineKeyboardButton(text="❌ Rad", callback_data=f"no_{c.from_user.id}")]])
    await bot.send_message(ADMIN_ID, f"💰 <b>DEPOZIT:</b>\n👤 ID: {c.from_user.id}\n💸 Summa: {s:,} so'm", reply_markup=kb, parse_mode="HTML")
    await state.clear()

@dp.callback_query(F.data.startswith("ok_"))
async def adm_ok(c: CallbackQuery):
    _, uid, s = c.data.split("_"); await update_balance_db(int(uid), int(s))
    await c.message.edit_text(f"✅ ID {uid} uchun {s} so'm tasdiqlandi."); await bot.send_message(int(uid), f"🥳 <b>Tabriklaymiz!</b>\nHisobingiz {s:,} so'mga to'ldirildi!", parse_mode="HTML")

@dp.message(F.text == "📚 Qollanma")
async def help_cmd(m: Message):
    txt = (
        "📚 <b>Botdan foydalanish bo'yicha qo'llanma:</b>\n\n"
        "1️⃣ <b>Nakrutka urish:</b> '📂 Xizmatlar' tugmasini bosing va ijtimoiy tarmoqni tanlang.\n"
        "2️⃣ <b>Nomer olish:</b> '📞 Nomer olish' tugmasi orqali turli davlatlar raqamlarini sotib oling.\n"
        "3️⃣ <b>Hisobni to'ldirish:</b> '💳 Hisob to'ldirish' tugmasini bosing va ko'rsatmalarga amal qiling.\n\n"
        "👨‍💻 <b>Savollaringiz bo'lsa:</b> @Husenxonov"
    )
    await m.answer(txt, parse_mode="HTML")

@dp.callback_query(F.data == "x")
async def cancel(c: CallbackQuery, state: FSMContext):
    await state.clear(); await c.message.edit_text("❌ Bekor qilindi.")

async def main():
    print("🚀 Business Bot Polling Started (V35) - Max Resilience...", flush=True)
    try:
        me = await bot.get_me()
        print(f"✅ SMM Bot Ready: @{me.username}", flush=True)
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot, handle_signals=False)
    except BaseException as e:
        print(f"🔥 SMM Bot CRITICAL EXIT: {type(e).__name__}: {e}", flush=True)
        import traceback
        traceback.print_exc()
    finally:
        await bot.session.close()
        await PersistentSession.close()

if __name__ == "__main__":
    asyncio.run(main())
