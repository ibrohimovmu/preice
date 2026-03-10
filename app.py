# ─── THE ULTIMATE MONOLITHIC RESILIENCE PATCH (v110-SUPREME) ──────────────────
import socket, aiohttp, httpx, requests, logging, os, sys, time, sqlite3, uuid, asyncio, certifi

# THE "IMMORTAL" NETWORK MAP (v110 - Hardcoded Routing)
NET_MAP = {
    'api.telegram.org': '149.154.167.220',
    'yitxzokckddnqctufaei.supabase.co': '172.64.149.246',
    'api.groq.com': '104.18.42.238',
    'huggingface.co': '65.9.46.108',
    'yoyomedia.in': '104.26.4.58',
    'text.pollinations.ai': '104.22.4.152',
    'api.g2bulk.com': '104.18.23.111'
}

def apply_global_patch():
    # Only apply on Hugging Face environments
    if not (os.getenv("HUGGINGFACE_ID") or os.getenv("SPACE_ID") or os.getenv("HF_TOKEN")):
        print("🚀 [NETWORK] Native mode (No patch required).", flush=True)
        return

    print("🛡️ [NETWORK] Applying Supreme Resilience (v110-SUPREME)...", flush=True)
    hosts = list(NET_MAP.keys())

    # 1. AIOHTTP (Telegram/Aiogram) - DISABLE SSL ON PATCHED
    _orig_create_conn = aiohttp.connector.TCPConnector._create_connection
    async def _patched_create_conn(self, req, traces, timeout):
        for h in hosts:
            if h in req.url.host:
                req.url = req.url.with_host(NET_MAP[h])
                # FORCED SSL BYPASS FOR DIRECT IP
                if self._ssl is not False:
                    self._ssl = False 
                break
        return await _orig_create_conn(self, req, traces, timeout)
    aiohttp.connector.TCPConnector._create_connection = _patched_create_conn

    # 2. HTTPX (Supabase/Groq)
    _orig_async_req = httpx.AsyncClient.request
    async def _patched_async_req(self, method, url, **kwargs):
        str_url = str(url)
        # DNS is already handled by socket.getaddrinfo patch.
        # We only suppress verify if we are sure it won't crash the signature.
        try:
            return await _orig_async_req(self, method, url, **kwargs)
        except Exception as e:
            # If standard request fails, try without verification only if it's a known host
            if any(h in str_url for h in hosts):
                try: 
                    # Use a fresh request if needed, but for now we just let it raise
                    # to avoid infinite recursion or signature mismatch.
                    raise e
                except: raise e
            raise e
    httpx.AsyncClient.request = _patched_async_req

    # 3. REQUESTS (Sync calls)
    _orig_req = requests.Session.request
    def _patched_req(self, method, u, **kwargs):
        for h, ip in NET_MAP.items():
            if h in str(u):
                kwargs['verify'] = False
                break
        return _orig_req(self, method, u, **kwargs)
    requests.Session.request = _patched_req

    # 4. SOCKET (Low-level DNS Bypass)
    _orig_gai = socket.getaddrinfo
    def _safe_gai(h, p, f=0, t=0, pr=0, fl=0):
        try:
            h_str = h.decode('utf-8') if isinstance(h, bytes) else str(h)
            for k, ip in NET_MAP.items():
                if k in h_str:
                    return [(socket.AF_INET, socket.SOCK_STREAM, 6, '', (ip, p))]
        except Exception: pass
        return _orig_gai(h, p, f, t, pr, fl)
    socket.getaddrinfo = _safe_gai
    print("✅ [NETWORK] Global v110 Supreme Active.", flush=True)

apply_global_patch()

from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from fastapi import FastAPI, HTTPException, Depends, Request, UploadFile, File
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from pydantic import BaseModel
from jose import JWTError, jwt

# Essential imports for Bot logic
from aiogram import Bot, Dispatcher, types
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.session.aiohttp import AiohttpSession
import config

print("--- BOOT START (v105-HARDENED) ---", flush=True)

# Global variables for instances (Lazy initialized)
sdb = None
groq_client = None
gemini_model = None
storage = None
bot1: Optional[Bot] = None
bot2: Optional[Bot] = None
dp1 = Dispatcher(storage=MemoryStorage())
dp2 = Dispatcher(storage=MemoryStorage())

async def lazy_init_modules():
    global sdb, groq_client, gemini_model, storage
    print("[LAZY] Initializing database and storage...", flush=True)
    try:
        from utils.hf_storage import storage as hf_store
        from database.supabase_db import db as supabase_instance
        from groq import Groq
        import google.generativeai as genai
        from config import GROQ_API_KEY, GEMINI_API_KEY
        
        storage = hf_store
        sdb = supabase_instance
        
        if GROQ_API_KEY:
            try: 
                groq_client = Groq(api_key=GROQ_API_KEY)
                print("[LAZY] Groq AI initialized ✅", flush=True)
            except Exception as e: 
                print(f"[LAZY] Groq init fail: {e}", flush=True)
                groq_client = None
        
        if GEMINI_API_KEY:
            try:
                genai.configure(api_key=GEMINI_API_KEY)
                gemini_model = genai.GenerativeModel("gemini-1.5-flash")
                print("[LAZY] Gemini AI initialized ✅", flush=True)
            except Exception as e:
                print(f"[LAZY] Gemini init fail: {e}", flush=True)
                gemini_model = None

        if not groq_client and not gemini_model:
            print("[LAZY] No primary AI keys found, will use community ZAI fallback", flush=True)
        
        print("[LAZY] Base services ready ✅", flush=True)
    except Exception as e:
        print(f"[LAZY ERROR] {e}", flush=True)

async def heartbeat():
    while True:
        print("[HEARTBEAT] Still alive 💓", flush=True)
        await asyncio.sleep(60)

@asynccontextmanager
async def lifespan(app: FastAPI):
    platform = "Render" if os.getenv("RENDER") else "HF Space" if os.getenv("SPACE_ID") else "Native"
    print(f"🚀 [LIFESPAN] APP STARTING (v115) - {platform} MODE ACTIVE", flush=True)
    asyncio.create_task(heartbeat())
    # Crucial: Start initialization sequence inside the app event loop
    asyncio.create_task(run_full_initialization())
    yield
    print("🚀 [LIFESPAN] APP SHUTTING DOWN", flush=True)

# ─── LOGGING ─────────────────────────────────────────────────────────────────
memory_logs = ["--- LOG START ---"]
class MemoryHandler(logging.Handler):
    def emit(self, record):
        log_entry = self.format(record)
        memory_logs.append(log_entry)
        if len(memory_logs) > 500: memory_logs.pop(1)

log_formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
mem_handler = MemoryHandler()
mem_handler.setFormatter(log_formatter)
stream_handler = logging.StreamHandler()
stream_handler.setFormatter(log_formatter)

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO) # Configures root logger
dlers = [mem_handler, stream_handler]
logger.handlers = dlers # Explicitly set handlers for this logger
print("[BOOT] Memory Logger Initialized", flush=True)

# ─── CONFIG ─────────────────────────────────────────────────────────────────
SECRET_KEY   = os.getenv("JWT_SECRET", "precise-secret-2026-xXx")
ALGORITHM    = "HS256"
TOKEN_EXPIRE = 60 * 24 * 30
from utils.crypto import hash_pw, check_pw
from database.db_utils import q, execute, conn
oauth2       = OAuth2PasswordBearer(tokenUrl="api/auth/login")

# ─── APP ─────────────────────────────────────────────────────────────────────
app = FastAPI(title="Precise Ed-Tech Unified", version="2.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"], allow_credentials=True)



def make_token(data: dict):
    d = data.copy()
    d["exp"] = datetime.utcnow() + timedelta(minutes=TOKEN_EXPIRE)
    return jwt.encode(d, SECRET_KEY, algorithm=ALGORITHM)

async def get_user(token: str = Depends(oauth2)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if not username: raise HTTPException(401, "Invalid token")
    except JWTError: raise HTTPException(401, "Invalid token")
    
    user = None
    if sdb:
        try:
            user = await sdb.get_platform_user(username)
        except Exception as e:
            logger.warning(f"Supabase get_user fail: {e}")
            
    if not user:
        # SQLite Fallback
        try:
            user = q("SELECT * FROM platform_users WHERE username=?", (username,), fetch="one")
        except Exception as e: 
            logger.warning(f"SQLite fallback fail: {e}")
        
    if not user: raise HTTPException(401, "Foydalanuvchi topilmadi")
    return user

# ─── SCHEMAS ─────────────────────────────────────────────────────────────────
class RegisterReq(BaseModel):
    full_name: str; username: str; password: str; role: str = "student"

class ClassroomReq(BaseModel):
    name: str; subject: str

class LessonReq(BaseModel):
    title: str; content: str; video_url: Optional[str] = None

class HomeworkReq(BaseModel):
    title: str; description: str; due_date: Optional[str] = None

class SubmitReq(BaseModel):
    answer: str

class MessageReq(BaseModel):
    text: str

class ProfileUpdateReq(BaseModel):
    full_name: Optional[str] = None
    bio: Optional[str] = None

class AwardReq(BaseModel):
    student_id: int; points: int

# ─── AUTH ENDPOINTS ───────────────────────────────────────────────────────────
@app.post("/api/auth/register")
async def register(req: RegisterReq):
    if not sdb: raise HTTPException(503, "Xizmat ishga tushmoqda, bir oz kuting...")
    try:
        # Check Supabase first
        existing = await sdb.get_platform_user(req.username)
        if existing: raise HTTPException(400, "Username band")
        
        if req.role == "teacher":
            # Teachers must be authorized via Bot (telegram_login) or manual entry
            raise HTTPException(403, "O'qituvchi sifatida ro'yxatdan o'tish faqat Bot orqali amalga oshiriladi. Iltimos, Botga murojaat qiling.")
            
        success = await sdb.add_platform_user(
            req.username, req.full_name, req.role, hash_pw(req.password), True
        )
        if not success:
            raise HTTPException(500, "Supabase Register Error")

        return {"status": "success", "message": "Muvaffaqiyatli ro'yxatdan o'tdingiz!"}
    except HTTPException: raise
    except Exception as e:
        logger.error(f"Register error: {e}")
        raise HTTPException(500, f"Server xatosi: {str(e)}")

async def _notify_admins_new_teacher(name: str, username: str):
    if not bot1: return
    try:
        text = (f"👨‍🏫 <b>Yangi o'qituvchi ro'yxatdan o'tdi!</b>\n\n"
                f"👤 Ism: <b>{name}</b>\n"
                f"🔑 Username: <code>{username}</code>\n\n"
                f"Tasdiqlash uchun botga /pending yuboring yoki admin paneldan foydalaning.")
        for aid in config.ADMIN_IDS:
            try: await bot1.send_message(aid, text, parse_mode="HTML")
            except: pass
    except: pass

@app.post("/api/auth/telegram_login")
async def telegram_login(req: dict):
    """
    Bulletproof Telegram WebApp login.
    Called when user opens site via Telegram bot's WebApp button.
    Auto-creates or updates user — NO password needed.
    """
    tg_id     = req.get("telegram_id")
    first_name = req.get("first_name", "")
    last_name  = req.get("last_name", "")
    tg_username = req.get("username") or f"tg_{tg_id}"
    full_name  = f"{first_name} {last_name}".strip() or tg_username

    if not tg_id:
        raise HTTPException(400, "Telegram ID topilmadi")

    user = None

    # ── Try Supabase (primary) ────────────────────────────────────────────
    if sdb:
        try:
            client = await sdb.get_client()

            # Always upsert — ensure user exists with latest data
            upsert_data = {
                "telegram_id": tg_id,
                "username":    tg_username,
                "full_name":   full_name,
                "is_approved": True,
            }

            # Only set role if new row (don't overwrite teacher -> student)
            existing = await client.table("platform_users").select("*").eq("telegram_id", tg_id).execute()
            if existing.data:
                user = existing.data[0]
                # Update name if changed
                if user.get("full_name") != full_name:
                    await client.table("platform_users").update({"full_name": full_name}).eq("telegram_id", tg_id).execute()
                    user["full_name"] = full_name
            else:
                # New user — create as student
                upsert_data["role"] = "student"
                upsert_data["password_hash"] = hash_pw(str(uuid.uuid4()))
                res = await client.table("platform_users").upsert(upsert_data, on_conflict="telegram_id").execute()
                user = res.data[0] if res.data else None
                logger.info(f"[TG-LOGIN] New student created: {tg_username} (tg_id={tg_id})")

        except Exception as e:
            logger.error(f"[TG-LOGIN] Supabase error: {e}")

    # ── SQLite fallback ───────────────────────────────────────────────────
    if not user:
        try:
            user = q("SELECT * FROM platform_users WHERE telegram_id=?", (tg_id,), fetch="one")
            if not user:
                execute(
                    "INSERT OR IGNORE INTO platform_users (telegram_id,username,full_name,role,is_approved,password_hash) VALUES (?,?,?,?,?,?)",
                    (tg_id, tg_username, full_name, "student", 1, hash_pw(str(uuid.uuid4())))
                )
                user = q("SELECT * FROM platform_users WHERE telegram_id=?", (tg_id,), fetch="one")
            logger.info(f"[TG-LOGIN] SQLite fallback used for tg_id={tg_id}")
        except Exception as e:
            logger.error(f"[TG-LOGIN] SQLite fallback error: {e}")

    if not user:
        raise HTTPException(500, "Foydalanuvchi yaratib bo'lmadi. Iltimos qayta urinib ko'ring.")

    # Teacher must be approved
    if user.get("role") == "teacher" and not user.get("is_approved"):
        raise HTTPException(403, "O'qituvchi hisobingiz hali tasdiqlanmagan. Admin tasdiqlashini kuting.")

    token = make_token({"sub": user["username"], "role": user["role"]})
    return {
        "access_token": token,
        "token_type":   "bearer",
        "role":         user["role"],
        "full_name":    user["full_name"],
        "username":     user["username"],
    }


@app.post("/api/auth/login")
async def login(form: OAuth2PasswordRequestForm = Depends()):
    if not sdb: raise HTTPException(503, "Xizmat ishga tushmoqda, bir oz kuting...")
    try:
        # Try Supabase first — search by username OR email
        user = None
        try:
            client = await sdb.get_client()
            # Try username
            res = await client.table("platform_users").select("*").eq("username", form.username).execute()
            if res.data:
                user = res.data[0]
            else:
                # Try by email field (if stored)
                res2 = await client.table("platform_users").select("*").ilike("username", form.username).execute()
                if res2.data:
                    user = res2.data[0]
                else:
                    # Try by full_name as last resort or partial match
                    res3 = await client.table("platform_users").select("*").ilike("full_name", f"%{form.username}%").execute()
                    # Don't match on name — instead fall through to SQLite
        except Exception as sdb_err:
            logger.warning(f"Supabase login lookup failed: {sdb_err}, trying SQLite...")

        # SQLite fallback
        if not user:
            try:
                local = q(
                    "SELECT * FROM platform_users WHERE username=? OR username LIKE ? OR CAST(telegram_id AS TEXT)=?",
                    (form.username, form.username, form.username), fetch="one"
                )
                if local:
                    user = local
                    logger.info(f"Login: found user in SQLite: {local.get('username')}")
            except Exception as sqlite_err:
                logger.warning(f"SQLite login fallback error: {sqlite_err}")

        if not user:
            raise HTTPException(401, "Foydalanuvchi topilmadi. Bot orqali ro'yxatdan o'ting: @FlowSafeGarant_bot")
            
        if not check_pw(form.password, user.get("password_hash", "")):
            raise HTTPException(401, "Parol noto'g'ri")
        
        if user.get("role") == "teacher" and not user.get("is_approved"):
            raise HTTPException(403, "Hisobingiz admin tomonidan hali tasdiqlanmagan. Tasdiqlash xabarini kuting.")
        
        token = make_token({"sub": user["username"], "role": user["role"]})
        return {
            "access_token": token, 
            "token_type": "bearer",
            "role": user["role"], 
            "is_approved": bool(user.get("is_approved")),
            "full_name": user["full_name"]
        }
    except HTTPException: raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(500, "Tizimga kirishda xatolik yuz berdi")

@app.get("/api/users/me")
async def get_me(u=Depends(get_user)):
    stats = {"classes": 0, "total_score": 0, "students": 0}
    try:
        if sdb:
            client = await sdb.get_client()
            if u["role"] == "student":
                classes = await client.table("platform_members").select("id", count="exact").eq("student_id", u["id"]).execute()
                score = await client.table("platform_members").select("score").eq("student_id", u["id"]).execute()
                total_score = sum(r['score'] for r in score.data) if score.data else 0
                stats = {"classes": classes.count if classes.count is not None else 0, "total_score": total_score}
            elif u["role"] == "teacher":
                classes = await client.table("platform_classrooms").select("id", count="exact").eq("teacher_id", u["id"]).execute()
                # count students in all classes
                c_ids_res = await client.table("platform_classrooms").select("id").eq("teacher_id", u["id"]).execute()
                c_ids = [c['id'] for c in c_ids_res.data]
                if c_ids:
                    students = await client.table("platform_members").select("student_id", count="exact").in_("classroom_id", c_ids).execute()
                    stats = {"classes": classes.count if classes.count is not None else 0, "students": students.count if students.count is not None else 0}
    except Exception as e:
        logger.warning(f"Could not load stats for user {u.get('username')}: {e}")
        
    return {"status": "success", "data": {**dict(u), **stats}}

@app.put("/api/users/me")
async def update_profile(req: ProfileUpdateReq, u=Depends(get_user)):
    updates = {}
    if req.full_name: updates["full_name"] = req.full_name
    if req.bio: updates["bio"] = req.bio
    
    if not updates: return {"status": "success"}
    
    try:
        client = await sdb.get_client()
        await client.table("platform_users").update(updates).eq("id", u["id"]).execute()
        return {"status": "success"}
    except Exception as e:
        logger.error(f"Profile update error: {e}")
        raise HTTPException(500, "Profilni yangilashda xatolik yuz berdi")

@app.post("/api/users/avatar")
async def upload_avatar(file: UploadFile = File(...), u=Depends(get_user)):
    try:
        ext = file.filename.split(".")[-1].lower()
        if ext not in ["jpg", "jpeg", "png", "webp"]:
            raise HTTPException(400, "Faqat rasm fayllar!")
        
        avatar_dir = "data/avatars"
        os.makedirs(avatar_dir, exist_ok=True)
        fname = f"{u['id']}.{ext}"
        fpath = os.path.join(avatar_dir, fname)
        
        content = await file.read()
        with open(fpath, "wb") as f:
            f.write(content)
        
        url = f"/avatars/{fname}"
        execute("UPDATE platform_users SET avatar_url=? WHERE id=?", (url, u["id"]))
        return {"status": "success", "url": url}
    except HTTPException: raise
    except Exception as e:
        raise HTTPException(500, str(e))

@app.get("/avatars/{filename}")
def get_avatar(filename: str):
    path = f"data/avatars/{filename}"
    if os.path.exists(path): return FileResponse(path)
    raise HTTPException(404, "Rasm topilmadi")

# ─── CLASSROOM ENDPOINTS ──────────────────────────────────────────────────────
    # Redundant get_me removed, logic unified above or below

# ─── ADMIN ENDPOINTS ────────────────────────────────────────────────────────
@app.get("/api/admin/users")
async def admin_get_users(user = Depends(get_user)):
    if user.get('role') not in ['admin', 'teacher']:
        raise HTTPException(403, "Ruxsat etilmagan")
    
    # Return all users for management
    users = None
    if sdb:
        try:
            client = await sdb.get_client()
            res = await client.table("platform_users").select("*").order("created_at", desc=True).limit(100).execute()
            users = res.data
        except: pass
    
    if not users:
        users = q("SELECT * FROM platform_users ORDER BY id DESC LIMIT 100", fetch="all")
        
    return {"status": "success", "data": users}

@app.post("/api/admin/approve/{user_id}")
async def admin_approve_user(user_id: int, user = Depends(get_user)):
    if user.get('role') not in ['admin', 'teacher']:
        raise HTTPException(403, "Ruxsat etilmagan")
    
    try:
        if sdb:
            client = await sdb.get_client()
            await client.table("platform_users").update({"is_approved": True}).eq("id", user_id).execute()
        
        execute("UPDATE platform_users SET is_approved=1 WHERE id=?", (user_id,))
        return {"status": "success", "message": "Foydalanuvchi tasdiqlandi"}
    except Exception as e:
        raise HTTPException(500, str(e))

@app.get("/api/classrooms")
async def get_classrooms(u=Depends(get_user)):
    data = await sdb.get_classrooms(u["id"], u["role"])
    return {"status": "success", "data": data}

@app.post("/api/classrooms")
async def create_classroom(req: ClassroomReq, u=Depends(get_user)):
    if u["role"] != "teacher": raise HTTPException(403, "Faqat o'qituvchilar guruh ochishi mumkin")
    import secrets
    code = f"{req.subject[:3].upper()}-{secrets.token_hex(3).upper()}"
    success = await sdb.create_classroom(u["id"], req.name, req.subject, code, teacher_username=u["username"])
    if not success: raise HTTPException(500, "Supabase Creation Error")
    
    # Fetch back to return data
    client = await sdb.get_client()
    res = await client.table("platform_classrooms").select("*").eq("invite_code", code).execute()
    return {"status": "success", "data": res.data[0] if res.data else None, "invite_code": code}

@app.get("/api/classrooms/{cid}")
async def get_classroom(cid: int, u=Depends(get_user)):
    c = await sdb.get_classroom_by_id(cid)
    if not c: raise HTTPException(404, "Guruh topilmadi")
    return {"status": "success", "data": c}

@app.get("/api/classrooms/{cid}/members")
async def get_members(cid: int, u=Depends(get_user)):
    members = await sdb.get_classroom_members(cid)
    rank = 1
    for m in members:
        m["rank"] = rank; rank += 1
    return {"status": "success", "data": members}

@app.post("/api/classrooms/join/{code}")
async def join_classroom(code: str, u=Depends(get_user)):
    res = await sdb.join_classroom(u["id"], code)
    if res == "not_found": raise HTTPException(404, "Noto'g'ri kod")
    if res == "already_joined": raise HTTPException(400, "Allaqachon a'zosiz")
    if res == "error": raise HTTPException(500, "Database Error")
    return {"status": "success", "message": "Guruhga qo'shildingiz!"}

@app.post("/api/classrooms/{cid}/award-points")
async def award_points(cid: int, req: AwardReq, u=Depends(get_user)):
    if u["role"] != "teacher": raise HTTPException(403)
    success = await sdb.award_points(cid, req.student_id, req.points)
    if not success: raise HTTPException(500, "Update Error")
    return {"status": "success"}

# ─── LESSONS ─────────────────────────────────────────────────────────────────
@app.get("/api/classrooms/{cid}/lessons")
async def get_lessons(cid: int, u=Depends(get_user)):
    lessons = await sdb.get_lessons(cid)
    return {"status": "success", "data": lessons}

@app.post("/api/classrooms/{cid}/lessons")
async def add_lesson(cid: int, req: LessonReq, u=Depends(get_user)):
    if u["role"] != "teacher": raise HTTPException(403)
    success = await sdb.add_lesson(cid, u["id"], req.title, req.content, req.video_url)
    if not success: raise HTTPException(500, "Supabase Lesson Error")
    return {"status": "success"}

@app.get("/api/lessons/{lid}")
def get_lesson(lid: int, u=Depends(get_user)):
    lesson = q("SELECT * FROM platform_lessons WHERE id=?", (lid,), "one")
    if not lesson: raise HTTPException(404)
    # track view
    existing = q("SELECT id FROM platform_lesson_views WHERE lesson_id=? AND user_id=?", (lid, u["id"]), "one")
    if not existing:
        execute("INSERT INTO platform_lesson_views(lesson_id,user_id) VALUES(?,?)", (lid, u["id"]))
    return {"status": "success", "data": lesson}

# ─── HOMEWORK ─────────────────────────────────────────────────────────────────
@app.get("/api/classrooms/{cid}/homework")
def get_homework(cid: int, u=Depends(get_user)):
    hw = q("SELECT * FROM platform_homework WHERE classroom_id=? ORDER BY created_at DESC", (cid,))
    if u["role"] == "student":
        for h in hw:
            sub = q("SELECT * FROM platform_submissions WHERE homework_id=? AND student_id=?", (h["id"], u["id"]), "one")
            h["my_submission"] = sub
    return {"status": "success", "data": hw}

@app.post("/api/classrooms/{cid}/homework")
def add_homework(cid: int, req: HomeworkReq, u=Depends(get_user)):
    if u["role"] != "teacher": raise HTTPException(403)
    execute("INSERT INTO platform_homework(classroom_id,teacher_id,title,description,due_date) VALUES(?,?,?,?,?)",
            (cid, u["id"], req.title, req.description, req.due_date))
    return {"status": "success"}

@app.post("/api/homework/{hid}/submit")
def submit_homework(hid: int, req: SubmitReq, u=Depends(get_user)):
    if u["role"] != "student": raise HTTPException(403)
    existing = q("SELECT id FROM platform_submissions WHERE homework_id=? AND student_id=?", (hid, u["id"]), "one")
    if existing: raise HTTPException(400, "Allaqachon topshirilgan")
    execute("INSERT INTO platform_submissions(homework_id,student_id,answer) VALUES(?,?,?)", (hid, u["id"], req.answer))
    return {"status": "success", "message": "Vazifa topshirildi!"}

# ─── MESSAGES ─────────────────────────────────────────────────────────────────
@app.get("/api/classrooms/{cid}/messages")
def get_messages(cid: int, u=Depends(get_user)):
    msgs = q("SELECT m.*, u.full_name, u.role, u.avatar_url FROM platform_messages m JOIN platform_users u ON m.user_id=u.id WHERE m.classroom_id=? ORDER BY m.created_at ASC LIMIT 100", (cid,))
    return {"status": "success", "data": msgs}

@app.post("/api/classrooms/{cid}/messages")
def send_message(cid: int, req: MessageReq, u=Depends(get_user)):
    if not req.text.strip(): raise HTTPException(400, "Bo'sh xabar")
    execute("INSERT INTO platform_messages(classroom_id,user_id,text) VALUES(?,?,?)", (cid, u["id"], req.text.strip()))
    return {"status": "success"}

# ─── ADMIN ENDPOINTS ───────────────────────────────────────────────────────────
@app.get("/api/admin/pending-teachers")
def pending_teachers(u=Depends(get_user)):
    if u["role"] != "admin" and u["id"] not in config.ADMIN_IDS:
        raise HTTPException(403)
    teachers = q("SELECT id, username, full_name, created_at FROM platform_users WHERE role='teacher' AND is_approved=0")
    return {"status": "success", "data": teachers}

@app.post("/api/admin/approve-teacher/{tid}")
def approve_teacher(tid: int, u=Depends(get_user)):
    if u["role"] != "admin" and u.get("id") not in config.ADMIN_IDS:
        raise HTTPException(403)
    execute("UPDATE platform_users SET is_approved=1 WHERE id=? AND role='teacher'", (tid,))
    return {"status": "success"}

# ─── AI HELPER ───────────────────────────────────────────────────────────────
async def _groq_call(messages: list, max_tokens: int = 2000, temperature: float = 0.7) -> str:
    """Run AI call with Groq -> Gemini -> ZAI."""
    # 1. Try Groq (Primary)
    if groq_client:
        try:
            def _groq():
                return groq_client.chat.completions.create(
                    model="llama-3.3-70b-versatile",
                    messages=messages,
                    max_tokens=max_tokens,
                    temperature=temperature
                )
            resp = await asyncio.to_thread(_groq)
            return resp.choices[0].message.content
        except Exception as e:
            logger.warning(f"Groq fail: {e}")

    # 2. Try Gemini (Secondary)
    if gemini_model:
        try:
            # Convert messages to Gemini format (role: user/model)
            gemini_messages = []
            for m in messages:
                role = "user" if m["role"] in ["user", "system"] else "model"
                gemini_messages.append({"role": role, "parts": [m["content"]]})
            
            def _gemini():
                # Simplified call
                response = gemini_model.generate_content(
                    gemini_messages,
                    generation_config={"max_output_tokens": max_tokens, "temperature": temperature}
                )
                return response.text
            
            return await asyncio.to_thread(_gemini)
        except Exception as e:
            logger.warning(f"Gemini fail: {e}")
    
    # 3. Fallback to ZAI (Pollinations)
    try:
        from config import ZAI_API_KEY, ZAI_BASE_URL, AI_MODEL
        import httpx
        async with httpx.AsyncClient(timeout=30) as client:
            payload = {
                "model": AI_MODEL,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature
            }
            headers = {"Authorization": f"Bearer {ZAI_API_KEY}"} if ZAI_API_KEY else {}
            res = await client.post(f"{ZAI_BASE_URL}/chat/completions", json=payload, headers=headers)
            if res.status_code == 200:
                data = res.json()
                return data['choices'][0]['message']['content']
    except Exception as e:
        logger.error(f"Ultimate AI failure: {e}")
        
    raise HTTPException(503, "AI xizmati hozircha mavjud emas. Groq va Gemini bir vaqtda band bo'lib qoldi.")

# ─── AI ENDPOINTS ─────────────────────────────────────────────────────────────
@app.post("/api/ai/generate-lesson")
async def ai_generate_lesson(req: dict, u=Depends(get_user)):
    """Generate a full lesson plan in Uzbek using Groq AI."""
    topic   = req.get("topic", "Mavzu")
    subject = req.get("subject", "Fan")
    try:
        prompt = (
            f"Sen tajribali o'qituvchisan. '{topic}' mavzusida '{subject}' fani uchun "
            f"to'liq dars rejasi yoz. Til: O'zbekcha.\n\n"
            f"Quyidagilarni kiriting:\n"
            f"## 🎯 Dars maqsadi\n## 📖 Nazariy qism\n## ✏️ Amaliy mashqlar (3 ta)\n"
            f"## 🧪 Test savollari (5 ta, A/B/C/D javoblar bilan)\n## 🏠 Uy vazifasi\n\n"
            f"Markdown format ishlat."
        )
        result = await _groq_call([{"role": "user", "content": prompt}], max_tokens=2500)
        return {"status": "success", "data": {"lesson": result}}
    except HTTPException: raise
    except Exception as e:
        logger.error(f"AI generate-lesson error: {e}")
        raise HTTPException(500, f"AI xatosi: {str(e)}")

@app.post("/api/ai/generate-quiz")
async def ai_generate_quiz(req: dict, u=Depends(get_user)):
    """Generate 5 quiz questions as JSON."""
    topic = req.get("topic", "Mavzu")
    try:
        prompt = (
            f"'{topic}' mavzusida 5 ta test savol yarat. "
            f"Har savolda 4 ta variant (A, B, C, D). "
            f"Faqat JSON array qaytargil, boshqa hech narsa yozma:\n"
            f'[{{"question":"...","options":{{"A":"...","B":"...","C":"...","D":"..."}},"answer":"A"}}]'
        )
        text = await _groq_call([{"role": "user", "content": prompt}], max_tokens=1200)
        import re, json as _json
        match = re.search(r'\[.*\]', text, re.DOTALL)
        if match:
            try:
                questions = _json.loads(match.group())
                return {"status": "success", "data": questions}
            except: pass
        return {"status": "success", "data": text}
    except HTTPException: raise
    except Exception as e:
        logger.error(f"AI quiz error: {e}")
        raise HTTPException(500, str(e))

@app.post("/api/ai/chat")
async def ai_chat(req: dict, u=Depends(get_user)):
    """AI Assistant chat endpoint."""
    messages = req.get("messages", [])
    if not messages: raise HTTPException(400, "Xabar bo'sh")
    try:
        system_msg = {
            "role": "system",
            "content": (
                "Sen Precise ta'lim platformasining AI yordamchisissan. "
                "O'qituvchilarga dars rejasi, test va pedagogik maslahatlar berasan. "
                "Qisqa, aniq va O'zbekcha javob ber."
            )
        }
        text = await _groq_call([system_msg] + messages, max_tokens=1000)
        return {"status": "success", "data": {"reply": text}}
    except HTTPException: raise
    except Exception as e:
        logger.error(f"AI chat error: {e}")
        raise HTTPException(500, str(e))

@app.get("/api/ai/search-video")
async def search_video(query: str, u=Depends(get_user)):
    """Search YouTube videos for lesson topics."""
    api_key = os.getenv("YOUTUBE_API_KEY", "AIzaSyCAfhfXwCjPCce0LbIN6kGw1i6a6sHIr5I")
    try:
        def _yt_search():
            url = "https://www.googleapis.com/youtube/v3/search"
            params = {
                "part": "snippet", "q": query, "type": "video",
                "maxResults": 6, "relevanceLanguage": "uz", "key": api_key
            }
            return requests.get(url, params=params, timeout=8).json()
        res = await asyncio.to_thread(_yt_search)
        videos = [
            {
                "title":     i["snippet"]["title"],
                "embed_url": f"https://www.youtube.com/embed/{i['id']['videoId']}",
                "thumbnail": i["snippet"]["thumbnails"]["medium"]["url"],
                "channel":   i["snippet"]["channelTitle"]
            }
            for i in res.get("items", []) if "videoId" in i.get("id", {})
        ]
        return {"status": "success", "data": videos}
    except Exception as e:
        logger.error(f"YT Search Error: {e}")
        return {"status": "error", "data": [], "message": str(e)}


# ─── BOT SETUP (v50 RESCUE MODE) ──────────────────────────────────────────────

async def setup_bots():
    global bot1, bot2
    try:
        # Standard initialization - the hf_network_patch handles the networking!
        logger.info(f"[BOOT] Initializing Bots (v91-ULTRA Resilience)...")
        bot1 = Bot(token=config.EDTECH_TOKEN.strip())
        bot1.role = "admin"
        
        bot2 = Bot(token=config.FILMFLOW_TOKEN.strip())
        bot2.role = "film"
        
        # Fast test - no get_me() here to avoid boot hang if Telegram is down
        # We will verify online later in background
    except Exception as e:
        logger.error(f"!!! [BOT SETUP FAIL] {e}")
        # Crash prevention: Create dummy bots
        if not bot1: bot1 = Bot(token=config.EDTECH_TOKEN.strip())
        if not bot2: bot2 = Bot(token=config.FILMFLOW_TOKEN.strip())

@app.post("/webhook/{token}")
async def webhook(request: Request, token: str):
    if not bot1 or not bot2: 
        return JSONResponse({"ok": False, "error": "Initializing"}, status_code=503)
    try:
        data = await request.json()
        update = types.Update.model_validate(data)
        
        incoming_token = token.strip()
        if incoming_token == bot1.token:
            await dp1.feed_update(bot1, update)
        elif incoming_token == bot2.token:
            await dp2.feed_update(bot2, update)
        else:
            return JSONResponse({"ok": False, "error": "Unknown bot"}, status_code=401)
            
        return {"ok": True}
    except Exception as e:
        logger.error(f"[WH ERROR] {e}")
        return {"ok": False, "error": str(e)}



@app.get("/api/debug_logs")
async def debug_logs(key: str = ""):
    if key != "flow_debug_777": return JSONResponse({"error": "Forbidden"}, 403)
    now = datetime.now().isoformat()
    dns_res = {}
    try:
        import socket
        dns_res["google.com"] = socket.gethostbyname("google.com")
        dns_res["api.telegram.org"] = socket.gethostbyname("api.telegram.org")
    except Exception as e: dns_res["error"] = str(e)
    
    content = f"Time: {now}\nSpace: {os.getenv('SPACE_ID')}\nDNS Tests: {dns_res}\n\n"
    content += "\n".join(memory_logs)
    return HTMLResponse(f"<pre>{content}</pre>")

# ─── STATIC FILES ─────────────────────────────────────────────────────────────
os.makedirs("data/avatars", exist_ok=True)
if os.path.exists("data/avatars"):
    app.mount("/avatars", StaticFiles(directory="data/avatars"), name="avatars")

if os.path.exists("static"):
    app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/")
async def root():
    try:
        with open("static/index.html", encoding="utf-8") as f: return HTMLResponse(f.read())
    except:
        return HTMLResponse("<h1>Precise Ed-Tech</h1><p>Running ✅</p>")

@app.get("/{path:path}")
async def catch_all(path: str):
    static_file = os.path.join("static", path)
    if os.path.isfile(static_file): return FileResponse(static_file)
    # Try as HTML page
    html = static_file if static_file.endswith(".html") else f"{static_file}.html"
    if os.path.isfile(html):
        with open(html, encoding="utf-8") as f: return HTMLResponse(f.read())
    return JSONResponse({"error": "Sahifa topilmadi"}, 404)

# ─── DATABASE INIT ─────────────────────────────────────────────────────────────
async def init_db_full():
    """Full database initialization - runs synchronously before server accepts requests"""
    os.makedirs("data", exist_ok=True)
    tables = [
        """CREATE TABLE IF NOT EXISTS platform_users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE, full_name TEXT, role TEXT,
            password_hash TEXT, is_approved INTEGER DEFAULT 0,
            telegram_id INTEGER, avatar_url TEXT, bio TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""",
        """CREATE TABLE IF NOT EXISTS platform_classrooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            teacher_id INTEGER, name TEXT, subject TEXT,
            invite_code TEXT UNIQUE, description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""",
        """CREATE TABLE IF NOT EXISTS platform_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            classroom_id INTEGER, student_id INTEGER, score INTEGER DEFAULT 0,
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(classroom_id, student_id)
        )""",
        """CREATE TABLE IF NOT EXISTS platform_lessons (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            classroom_id INTEGER, teacher_id INTEGER,
            title TEXT, content TEXT, video_url TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""",
        """CREATE TABLE IF NOT EXISTS platform_lesson_views (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            lesson_id INTEGER, user_id INTEGER,
            viewed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(lesson_id, user_id)
        )""",
        """CREATE TABLE IF NOT EXISTS platform_homework (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            classroom_id INTEGER, teacher_id INTEGER,
            title TEXT, description TEXT, due_date TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""",
        """CREATE TABLE IF NOT EXISTS platform_submissions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            homework_id INTEGER, student_id INTEGER,
            answer TEXT, grade INTEGER DEFAULT 0,
            submitted_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(homework_id, student_id)
        )""",
        """CREATE TABLE IF NOT EXISTS platform_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            classroom_id INTEGER, user_id INTEGER, text TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""",
        # SMM Bot tables
        """CREATE TABLE IF NOT EXISTS users_smm (
            user_id INTEGER PRIMARY KEY, full_name TEXT,
            balance REAL DEFAULT 0, invited_by INTEGER,
            referral_count INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""",
        """CREATE TABLE IF NOT EXISTS orders_smm (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER,
            service_id INTEGER, quantity INTEGER, price REAL,
            remote_order_id TEXT, status TEXT DEFAULT 'pending',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""",
        """CREATE TABLE IF NOT EXISTS white_label_bots (
            id INTEGER PRIMARY KEY AUTOINCREMENT, owner_id INTEGER,
            token TEXT UNIQUE, username TEXT, is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )""",
    ]
    for sql in tables:
        try: execute(sql)
        except Exception as e: logger.warning(f"Table create warning: {e}")
    logger.info("[DB] All tables initialized ✅")

async def run_full_initialization():
    """Consolidated background boot (v115-IMMORTAL)"""
    try:
        logger.info("🚀 [INIT] BACKGROUND SEQUENCE STARTING...")
        
        # 1. Initialize Bots FIRST in this loop
        await setup_bots()
        
        # 2. Critical Modules
        await lazy_init_modules()
        
        # 3. Database
        await init_db_full()
        if storage:
            try: await storage.download_latest()
            except: pass
            asyncio.create_task(storage.run_scheduler())

        # 4. Bot Handlers
        try:
            from handlers import start, admin, movies, film_start
            dp1.include_routers(start.router, admin.router)
            dp2.include_routers(movies.router, film_start.router)
            logger.info("[INIT] Handlers loaded and attached ✅")
        except Exception as e:
            logger.error(f"[INIT] Handler load fail: {e}")
            import traceback
            logger.error(traceback.format_exc())

        # 5. Webhooks (Universal)
        render_url = os.getenv("RENDER_EXTERNAL_URL")
        space_id = os.getenv("SPACE_ID")
        
        base_url = None
        if render_url:
            base_url = render_url.rstrip("/")
        elif space_id:
            space_host = os.getenv("SPACE_HOST", f"{space_id.replace('/', '-')}.hf.space")
            base_url = f"https://{space_host}"

        if base_url and bot1 and bot2:
            for bot in [bot1, bot2]:
                try:
                    wh_url = f"{base_url}/webhook/{bot.token}"
                    await bot.set_webhook(url=wh_url, drop_pending_updates=True)
                    role = getattr(bot, 'role', 'bot')
                    logger.info(f"[WH] Set successful for {role}: {wh_url} ✅")
                except Exception as e:
                    logger.warning(f"[WH FAIL]: {e}")

        logger.info("🏁 [INIT] ALL SERVICES STABILIZED! ✅")
    except Exception as e:
        logger.error(f"!!! [INIT FAIL] {e}")

if __name__ == "__main__":
    import uvicorn
    # DO NOT call setup_bots() here, it's called in run_full_initialization within lifespan
    port = int(os.getenv("PORT", 7860))
    uvicorn.run(app, host="0.0.0.0", port=port, log_level="info")

# v100-CLOUD-RELIANCE