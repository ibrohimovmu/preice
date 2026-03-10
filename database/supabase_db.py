import config
from supabase import create_async_client, AsyncClient
from typing import Optional, Dict, Any

# Use settings from config.py
URL = config.SUPABASE_URL
KEY = config.SUPABASE_KEY

class Database:
    def __init__(self):
        self._client: Optional[AsyncClient] = None

    async def get_client(self) -> AsyncClient:
        if not self._client:
            if URL and KEY:
                self._client = await create_async_client(URL, KEY)
            else:
                raise ValueError("SUPABASE_URL or SUPABASE_KEY is missing!")
        return self._client

    async def get_user(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Get user details from users_smm table."""
        try:
            client = await self.get_client()
            res = await client.table("users_smm").select("*").eq("user_id", user_id).execute()
            return res.data[0] if res.data else None
        except Exception as e:
            print(f"DB Error (get_user): {e}")
            return None

    async def add_user(self, user_id: int, full_name: str, referrer_id: Optional[int] = None) -> bool:
        """Register a new user."""
        try:
            client = await self.get_client()
            data = {
                "user_id": user_id,
                "full_name": full_name,
                "balance": 0,
                "invited_by": referrer_id,
                "referral_count": 0
            }
            await client.table("users_smm").insert(data).execute()
            return True
        except Exception as e:
            print(f"DB Error (add_user): {e}")
            return False

    async def update_balance(self, user_id: int, amount: float) -> bool:
        """Update user balance. Returns True if successful."""
        try:
            client = await self.get_client()
            user = await self.get_user(user_id)
            if not user: return False
            
            new_balance = user['balance'] + amount
            if new_balance < 0: return False # Prevent negative balance
            
            await client.table("users_smm").update({"balance": new_balance}).eq("user_id", user_id).execute()
            return True
        except Exception as e:
            print(f"DB Error (update_balance): {e}")
            return False

    async def log_order(self, user_id: int, service_id: int, quantity: int, price: float, order_id: str) -> None:
        """Log SMM order into DB."""
        try:
            client = await self.get_client()
            data = {
                "user_id": user_id,
                "service_id": service_id,
                "quantity": quantity,
                "price": price,
                "remote_order_id": order_id,
                "status": "pending"
            }
            await client.table("orders_smm").insert(data).execute()
        except Exception as e:
            print(f"DB Error (log_order): {e}")

    async def add_bot_token(self, owner_id: int, token: str, bot_username: str) -> bool:
        """Register a new white-label bot."""
        try:
            client = await self.get_client()
            data = {
                "owner_id": owner_id,
                "token": token,
                "username": bot_username,
                "is_active": True
            }
            await client.table("white_label_bots").insert(data).execute()
            return True
        except Exception as e:
            print(f"DB Error (add_bot_token): {e}")
            return False

    async def get_active_bots(self) -> list:
        """Retrieve all active bot tokens."""
        try:
            client = await self.get_client()
            res = await client.table("white_label_bots").select("token").eq("is_active", True).execute()
            return [r['token'] for r in res.data] if res.data else []
        except Exception as e:
            print(f"DB Error (get_active_bots): {e}")
            return []

    async def add_platform_user(self, username: str, full_name: str, role: str, pwd_hash: str, approved: bool, telegram_id: Optional[int] = None) -> bool:
        try:
            client = await self.get_client()
            data = {
                "username": username,
                "full_name": full_name,
                "role": role,
                "password_hash": pwd_hash,
                "is_approved": approved,
                "telegram_id": telegram_id
            }
            await client.table("platform_users").insert(data).execute()
            return True
        except Exception as e:
            print(f"Supabase Error (add_platform_user): {e}")
            return False

    async def get_platform_user(self, username: str) -> Optional[Dict[str, Any]]:
        try:
            client = await self.get_client()
            res = await client.table("platform_users").select("*").eq("username", username).execute()
            return res.data[0] if res.data else None
        except Exception as e:
            print(f"Supabase Error (get_platform_user): {e}")
            return None

    async def get_classrooms(self, user_id: int, role: str) -> list:
        try:
            client = await self.get_client()
            if role == "teacher":
                res = await client.table("platform_classrooms").select("*").eq("teacher_id", user_id).execute()
            else:
                # Get joined rooms via platform_members
                m_res = await client.table("platform_members").select("classroom_id").eq("student_id", user_id).execute()
                ids = [m['classroom_id'] for m in m_res.data]
                if not ids: return []
                res = await client.table("platform_classrooms").select("*").in_("id", ids).execute()
            return res.data or []
        except Exception as e:
            print(f"Supabase Error (get_classrooms): {e}")
            return []

    async def create_classroom(self, teacher_id: int, name: str, subject: str, code: str, teacher_username: Optional[str] = None) -> bool:
        try:
            client = await self.get_client()
            
            # Use username to find real ID if provided (more reliable than local ID)
            real_id = teacher_id
            if teacher_username:
                u_res = await client.table("platform_users").select("id").eq("username", teacher_username).execute()
                if u_res.data: real_id = u_res.data[0]['id']
            
            data = {"teacher_id": real_id, "name": name, "subject": subject, "invite_code": code}
            await client.table("platform_classrooms").insert(data).execute()
            return True
        except Exception as e:
            print(f"Supabase Error (create_classroom): {e}")
            return False

    async def join_classroom(self, student_id: int, invite_code: str) -> str:
        try:
            client = await self.get_client()
            # Find class
            c_res = await client.table("platform_classrooms").select("id").eq("invite_code", invite_code.upper()).execute()
            if not c_res.data: return "not_found"
            
            c_id = c_res.data[0]['id']
            # Join
            await client.table("platform_members").insert({"classroom_id": c_id, "student_id": student_id}).execute()
            return "success"
        except Exception as e:
            if "duplicate key" in str(e).lower(): return "already_joined"
            print(f"Supabase Error (join_classroom): {e}")
            return "error"

    async def get_classroom_by_id(self, cid: int) -> Optional[Dict[str, Any]]:
        try:
            client = await self.get_client()
            # Join with teacher name
            res = await client.table("platform_classrooms").select("*, platform_users!teacher_id(full_name)").eq("id", cid).execute()
            if not res.data: return None
            data = res.data[0]
            if 'platform_users' in data:
                data['teacher_name'] = data['platform_users']['full_name']
            return data
        except Exception as e:
            print(f"Supabase Error (get_classroom_by_id): {e}")
            return None

    async def get_classroom_members(self, cid: int) -> list:
        try:
            client = await self.get_client()
            res = await client.table("platform_members").select("score, joined_at, platform_users!student_id(id, full_name, avatar_url)").eq("classroom_id", cid).order("score", desc=True).execute()
            output = []
            for r in (res.data or []):
                m = {"score": r['score'], "joined_at": r['joined_at']}
                if 'platform_users' in r:
                    m.update(r['platform_users'])
                output.append(m)
            return output
        except Exception as e:
            print(f"Supabase Error (get_classroom_members): {e}")
            return []

    async def award_points(self, cid: int, student_id: int, points: int) -> bool:
        try:
            client = await self.get_client()
            # Fetch current score
            res = await client.table("platform_members").select("score").eq("classroom_id", cid).eq("student_id", student_id).execute()
            if not res.data: return False
            new_score = res.data[0]['score'] + points
            await client.table("platform_members").update({"score": new_score}).eq("classroom_id", cid).eq("student_id", student_id).execute()
            return True
        except Exception as e:
            print(f"Supabase Error (award_points): {e}")
            return False

    async def get_lessons(self, cid: int) -> list:
        try:
            client = await self.get_client()
            # Join room lessons with teacher (via classroom table teacher_id)
            res = await client.table("platform_lessons").select("*, platform_classrooms!classroom_id(platform_users!teacher_id(full_name))").eq("classroom_id", cid).order("created_at", desc=True).execute()
            output = []
            for r in (res.data or []):
                teacher_name = "N/A"
                if 'platform_classrooms' in r and 'platform_users' in r['platform_classrooms']:
                    teacher_name = r['platform_classrooms']['platform_users']['full_name']
                r['teacher_name'] = teacher_name
                output.append(r)
            return output
        except Exception as e:
            print(f"Supabase Error (get_lessons): {e}")
            return []

    async def add_lesson(self, cid: int, teacher_id: int, title: str, content: str, vid_url: str) -> bool:
        try:
            client = await self.get_client()
            data = {"classroom_id": cid, "teacher_id": teacher_id, "title": title, "content": content, "video_url": vid_url}
            await client.table("platform_lessons").insert(data).execute()
            return True
        except Exception as e:
            print(f"Supabase Error (add_lesson): {e}")
            return False

db = Database()
