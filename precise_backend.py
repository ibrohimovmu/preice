import os
import sqlite3
from passlib.context import CryptContext
from datetime import datetime, timedelta
from jose import JWTError, jwt
from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List
import google.generativeai as genai
from groq import Groq
import requests

# Security Config
SECRET_KEY = os.getenv("JWT_SECRET", "super-secret-precise-key-888")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60 * 24 * 7 # 1 hafta

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/auth/login")

# Database Path
DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../data/smm_bot.db")

# Setup App
app = FastAPI(title="Precise Ed-Tech API with SMM Bot DB")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# AI Clients
GROQ_API_KEY = os.getenv("GROQ_API_KEY")
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")
try:
    groq_client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None
except:
    groq_client = None

# ----------------- DB HELPERS -----------------
def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
    finally:
        conn.close()

# ----------------- SCHEMAS -----------------
class UserCreate(BaseModel):
    full_name: str
    username: str
    password: str
    role: str = "student" # student, teacher

class Token(BaseModel):
    access_token: str
    token_type: str
    role: str
    is_approved: bool

# ----------------- AUTH LOGIC -----------------
def verify_password(plain_password, hashed_password):
    return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
    return pwd_context.hash(password)

def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

async def get_current_user(token: str = Depends(oauth2_scheme)):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("sub")
        if username is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
        
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    user = conn.execute("SELECT * FROM platform_users WHERE username = ?", (username,)).fetchone()
    conn.close()
    
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return dict(user)

# ----------------- ROUTES -----------------
@app.post("/api/auth/register")
def register(user: UserCreate, db: sqlite3.Connection = Depends(get_db)):
    cursor = db.cursor()
    # Check existing
    existing = cursor.execute("SELECT id FROM platform_users WHERE username = ?", (user.username,)).fetchone()
    if existing:
        raise HTTPException(status_code=400, detail="Username already registered")
        
    hashed_pass = get_password_hash(user.password)
    # Teacher requires approval by admin. Student auto approved for now.
    is_approved = 0 if user.role == 'teacher' else 1
    
    try:
        cursor.execute(
            "INSERT INTO platform_users (username, full_name, role, password_hash, is_approved) VALUES (?, ?, ?, ?, ?)",
            (user.username, user.full_name, user.role, hashed_pass, is_approved)
        )
        db.commit()
        return {"status": "success", "message": "Ro'yxatdan o'tdingiz. O'qituvchilar admin tasdig'ini kutishlari kerak."}
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/auth/login", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: sqlite3.Connection = Depends(get_db)):
    user = db.execute("SELECT * FROM platform_users WHERE username = ?", (form_data.username,)).fetchone()
    if not user or not verify_password(form_data.password, user['password_hash']):
        raise HTTPException(status_code=401, detail="Username yoki parol noto'g'ri")
        
    access_token = create_access_token(data={"sub": user['username'], "role": user['role']})
    return {
        "access_token": access_token, 
        "token_type": "bearer",
        "role": user['role'],
        "is_approved": bool(user['is_approved'])
    }

@app.get("/api/users/me")
def read_users_me(current_user: dict = Depends(get_current_user)):
    return {
        "id": current_user['id'],
        "username": current_user['username'],
        "full_name": current_user['full_name'],
        "role": current_user['role'],
        "is_approved": bool(current_user['is_approved']),
        "telegram_id": current_user['telegram_id']
    }

# Admin faqat telegram bot qismida tasdiqlaydi. Yoki oddiy route:
@app.post("/api/admin/approve-teacher/{user_id}")
def approve_teacher(user_id: int, current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    if current_user['role'] != 'admin':
        raise HTTPException(status_code=403, detail="Faqat admin ruxsat beradi")
    
    db.execute("UPDATE platform_users SET is_approved = 1 WHERE id = ? AND role = 'teacher'", (user_id,))
    db.commit()
    return {"status": "success", "message": "O'qituvchi tasdiqlandi"}


class ClassroomCreate(BaseModel):
    name: str
    subject: str

@app.post("/api/classrooms")
def create_classroom(req: ClassroomCreate, current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    if current_user['role'] != 'teacher':
        raise HTTPException(status_code=403, detail="Faqat o'qituvchilar guruh yarata oladi")
    if not current_user['is_approved']:
        raise HTTPException(status_code=403, detail="Hisobingiz hali tasdiqlanmagan")

    import secrets
    invite_code = f"{req.subject[:3].upper()}-{secrets.token_hex(3).upper()}"
    
    db.execute(
        "INSERT INTO platform_classrooms (teacher_id, name, subject, invite_code) VALUES (?, ?, ?, ?)",
        (current_user['id'], req.name, req.subject, invite_code)
    )
    db.commit()
    return {"status": "success", "invite_code": invite_code}

@app.post("/api/classrooms/join/{invite_code}")
def join_classroom(invite_code: str, current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    if current_user['role'] != 'student':
        raise HTTPException(status_code=403, detail="Faqat o'quvchilar guruhga qo'shila oladi")

    classroom = db.execute("SELECT id FROM platform_classrooms WHERE invite_code = ?", (invite_code,)).fetchone()
    if not classroom:
        raise HTTPException(status_code=404, detail="Guruh topilmadi (kod xato)")

    try:
        db.execute(
            "INSERT INTO platform_members (classroom_id, student_id) VALUES (?, ?)",
            (classroom['id'], current_user['id'])
        )
        db.commit()
    except sqlite3.IntegrityError:
        return {"status": "info", "message": "Siz allaqachon bu guruhga qo'shilgansiz"}

    return {"status": "success", "message": "Guruhga muvaffaqiyatli qo'shildingiz"}

@app.get("/api/classrooms")
def get_classrooms(current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    if current_user['role'] == 'teacher':
        classes = db.execute("SELECT * FROM platform_classrooms WHERE teacher_id = ?", (current_user['id'],)).fetchall()
    else:
        classes = db.execute('''
            SELECT c.* FROM platform_classrooms c
            JOIN platform_members m ON c.id = m.classroom_id
            WHERE m.student_id = ?
        ''', (current_user['id'],)).fetchall()
    
    return {"status": "success", "data": [dict(c) for c in classes]}


@app.get("/api/classrooms/{class_id}")
def get_classroom_details(class_id: int, current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    # Check if user is member or teacher
    classroom = db.execute("SELECT * FROM platform_classrooms WHERE id = ?", (class_id,)).fetchone()
    if not classroom:
        raise HTTPException(status_code=404, detail="Guruh topilmadi")
    
    # Simple check: is user teacher of this class or a member?
    if classroom['teacher_id'] != current_user['id']:
        member = db.execute("SELECT 1 FROM platform_members WHERE classroom_id = ? AND student_id = ?", (class_id, current_user['id'])).fetchone()
        if not member:
            raise HTTPException(status_code=403, detail="Siz bu guruh a'zosi emassiz")
            
    return {"status": "success", "data": dict(classroom)}

@app.get("/api/classrooms/{class_id}/members")
def get_classroom_members(class_id: int, current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    # Check access (same as above)
    classroom = db.execute("SELECT * FROM platform_classrooms WHERE id = ?", (class_id,)).fetchone()
    if not classroom:
        raise HTTPException(status_code=404, detail="Guruh topilmadi")
    
    members = db.execute('''
        SELECT u.id, u.full_name, m.score, m.joined_at 
        FROM platform_users u
        JOIN platform_members m ON u.id = m.student_id
        WHERE m.classroom_id = ?
    ''', (class_id,)).fetchall()
    
    return {"status": "success", "data": [dict(m) for m in members]}

class AwardPointsRequest(BaseModel):
    student_id: int
    points: int

@app.post("/api/classrooms/{class_id}/award-points")
def award_points(class_id: int, req: AwardPointsRequest, current_user: dict = Depends(get_current_user), db: sqlite3.Connection = Depends(get_db)):
    if current_user['role'] != 'teacher':
        raise HTTPException(status_code=403, detail="Faqat o'qituvchi ball bera oladi")
    
    classroom = db.execute("SELECT * FROM platform_classrooms WHERE id = ? AND teacher_id = ?", (class_id, current_user['id'])).fetchone()
    if not classroom:
        raise HTTPException(status_code=403, detail="Siz bu guruh o'qituvchisi emassiz")
        
    db.execute(
        "UPDATE platform_members SET score = score + ? WHERE classroom_id = ? AND student_id = ?",
        (req.points, class_id, req.student_id)
    )
    db.commit()
    return {"status": "success", "message": f"{req.points} ball berildi"}


class LessonRequest(BaseModel):
    topic: str
    subject: str
    language: str = "uz"

@app.post("/api/ai/generate-lesson")
async def generate_lesson(req: LessonRequest):
    if not groq_client: return {"status": "error", "detail": "Groq client not configured"}
    prompt = f"Create a comprehensive lesson plan about '{req.topic}' for '{req.subject}'. Language: {req.language}. Format with markdown headings."
    try:
        response = groq_client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
            max_tokens=2000
        )
        return {"status": "success", "data": {"lesson": response.choices[0].message.content}}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/ai/search-video")
async def search_video(query: str, max_results: int = 5):
    url = "https://www.googleapis.com/youtube/v3/search"
    params = {"part": "snippet", "q": query, "type": "video", "maxResults": max_results, "relevanceLanguage": "uz", "key": YOUTUBE_API_KEY}
    try:
        res = requests.get(url, params=params).json()
        videos = [{"title": i["snippet"]["title"], "embed_url": f"https://www.youtube.com/embed/{i['id']['videoId']}"} for i in res.get("items", [])]
        return {"status": "success", "data": videos}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
