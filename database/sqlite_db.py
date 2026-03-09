import aiosqlite
import os
import json
from typing import Optional, Dict, Any, List

DB_PATH = "data/smm_bot.db"

class SQLiteDatabase:
    def __init__(self, db_path: str = DB_PATH):
        self.db_path = db_path
        # Ensure data directory exists
        os.makedirs(os.path.dirname(db_path), exist_ok=True)

    async def init_db(self):
        """Initialize tables if they don't exist."""
        async with aiosqlite.connect(self.db_path) as db:
            # Users table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS users_smm (
                    user_id INTEGER PRIMARY KEY,
                    full_name TEXT,
                    balance REAL DEFAULT 0,
                    invited_by INTEGER,
                    referral_count INTEGER DEFAULT 0,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            # Orders table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS orders_smm (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER,
                    service_id INTEGER,
                    quantity INTEGER,
                    price REAL,
                    remote_order_id TEXT,
                    status TEXT DEFAULT 'pending',
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            # White Label Bots table
            await db.execute("""
                CREATE TABLE IF NOT EXISTS white_label_bots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    owner_id INTEGER,
                    token TEXT UNIQUE,
                    username TEXT,
                    is_active BOOLEAN DEFAULT 1,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS platform_users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE,
                    full_name TEXT,
                    role TEXT,
                    password_hash TEXT,
                    is_approved INTEGER DEFAULT 0,
                    telegram_id INTEGER,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS platform_classrooms (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    teacher_id INTEGER,
                    name TEXT,
                    subject TEXT,
                    invite_code TEXT UNIQUE,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS platform_members (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    classroom_id INTEGER,
                    student_id INTEGER,
                    score INTEGER DEFAULT 0,
                    joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    UNIQUE(classroom_id, student_id)
                )
            """)
            await db.commit()

    async def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM users_smm WHERE user_id = ?", (user_id,)) as cursor:
                row = await cursor.fetchone()
                return dict(row) if row else None

    async def add_user(self, user_id: int, full_name: str, referrer_id: Optional[int] = None) -> bool:
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    "INSERT OR IGNORE INTO users_smm (user_id, full_name, invited_by) VALUES (?, ?, ?)",
                    (user_id, full_name, referrer_id)
                )
                await db.commit()
                return True
        except Exception as e:
            print(f"SQLite Error (add_user): {e}")
            return False

    async def update_balance(self, user_id: int, amount: float) -> bool:
        try:
            async with aiosqlite.connect(self.db_path) as db:
                user = await self.get_user(user_id)
                if not user: return False
                
                new_balance = user['balance'] + amount
                if new_balance < 0: return False
                
                await db.execute("UPDATE users_smm SET balance = ? WHERE user_id = ?", (new_balance, user_id))
                
                # If this is a referral bonus, we don't increment referral_count here
                # That logic stays in the handler
                await db.commit()
                return True
        except Exception as e:
            print(f"SQLite Error (update_balance): {e}")
            return False

    async def increment_referral(self, user_id: int):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("UPDATE users_smm SET referral_count = referral_count + 1 WHERE user_id = ?", (user_id,))
            await db.commit()

    async def log_order(self, user_id: int, service_id: int, quantity: int, price: float, order_id: str) -> None:
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    "INSERT INTO orders_smm (user_id, service_id, quantity, price, remote_order_id) VALUES (?, ?, ?, ?, ?)",
                    (user_id, service_id, quantity, price, str(order_id))
                )
                await db.commit()
        except Exception as e:
            print(f"SQLite Error (log_order): {e}")

    async def add_bot_token(self, owner_id: int, token: str, bot_username: str) -> bool:
        try:
            async with aiosqlite.connect(self.db_path) as db:
                await db.execute(
                    "INSERT INTO white_label_bots (owner_id, token, username) VALUES (?, ?, ?)",
                    (owner_id, token, bot_username)
                )
                await db.commit()
                return True
        except Exception as e:
            print(f"SQLite Error (add_bot_token): {e}")
            return False

    async def get_active_bots(self) -> List[str]:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT token FROM white_label_bots WHERE is_active = 1") as cursor:
                rows = await cursor.fetchall()
                return [r[0] for r in rows]

    async def check_bot_exists(self, token: str) -> bool:
        async with aiosqlite.connect(self.db_path) as db:
            async with db.execute("SELECT 1 FROM white_label_bots WHERE token = ?", (token,)) as cursor:
                return await cursor.fetchone() is not None

    async def get_recent_orders(self, user_id: int, limit: int = 10) -> List[Dict[str, Any]]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM orders_smm WHERE user_id = ? ORDER BY id DESC LIMIT ?", 
                (user_id, limit)
            ) as cursor:
                rows = await cursor.fetchall()
                return [dict(r) for r in rows]

db = SQLiteDatabase()
