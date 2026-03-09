import asyncio
import os
import shutil
import time
import json
import aiohttp
import socket
from huggingface_hub import HfApi
from aiogram.client.session.aiohttp import AiohttpSession
from config import HF_TOKEN

def get_hf_session():
    """Returns a standard Aiogram session or one tuned for proxies."""
    from aiogram.client.telegram import TelegramAPIServer
    from aiogram.client.session.aiohttp import AiohttpSession
    import config
    import os

    proxy_url = os.getenv("TG_PROXY_URL", getattr(config, "TG_PROXY_URL", "https://api.telegram.org")).rstrip("/")
    if proxy_url and "api.telegram.org" not in proxy_url:
        print(f"[SESSION] Using Custom Proxy API: {proxy_url[:30]}...", flush=True)
        base_url = f"{proxy_url}/bot{{token}}/{{method}}" if "{token}" not in proxy_url else proxy_url
        file_url = f"{proxy_url}/file/bot{{token}}/{{path}}" if "{path}" not in proxy_url else proxy_url
        api = TelegramAPIServer(base=base_url, file=file_url)
        return AiohttpSession(api=api)
    
    print("[SESSION] Using STANDARD Telegram API (api.telegram.org)", flush=True)
    return None

# Configuration
DB_PATH = "data/smm_bot.db"
REPO_ID = "ibrohmwvgmai/filmflow-data"
BACKUP_INTERVAL = 300

class ShadowSync:
    def __init__(self, repo_id: str = REPO_ID, token: str = HF_TOKEN):
        self.api = HfApi(token=token)
        self.repo_id = repo_id
        self.db_path = DB_PATH
        self._repo_checked = False

    async def _ensure_repo(self):
        if self._repo_checked or not self.api.token: return
        try:
            self.api.create_repo(repo_id=self.repo_id, repo_type="dataset", private=True, exist_ok=True)
            self._repo_checked = True
        except: pass

    async def download_latest(self):
        await self._ensure_repo()
        if not self.api.token: return
        print("[SHADOW-SYNC] Pulling database from HF Dataset...", flush=True)
        try:
            # Sync hf_hub_download inside a thread to avoid event loop blocking
            path = await asyncio.to_thread(
                self.api.hf_hub_download,
                repo_id=self.repo_id,
                filename="data/smm_bot.db",
                repo_type="dataset"
            )
            os.makedirs(os.path.dirname(self.db_path), exist_ok=True)
            shutil.copy(path, self.db_path)
            print("[SHADOW-SYNC] DB Restored successfully.", flush=True)
        except Exception as e:
            print(f"[SHADOW-SYNC] Restore skipped: {e}", flush=True)

    async def upload_backup(self):
        await self._ensure_repo()
        if not self.api.token or not os.path.exists(self.db_path): return
        try:
            print("[SHADOW-SYNC] Uploading DB backup...", flush=True)
            await asyncio.to_thread(
                self.api.upload_file,
                path_or_fileobj=self.db_path,
                path_in_repo="data/smm_bot.db",
                repo_id=self.repo_id,
                repo_type="dataset"
            )
            print("[SHADOW-SYNC] Backup success.", flush=True)
        except Exception as e:
            print(f"[SHADOW-SYNC] Backup fail: {e}", flush=True)

    async def run_scheduler(self):
        while True:
            await asyncio.sleep(BACKUP_INTERVAL)
            await self.upload_backup()

class WebhookResponseSession(AiohttpSession):
    def __init__(self):
        super().__init__()
        self.captured = None

    async def make_request(self, bot, method, timeout=None):
        from aiogram.types import User
        method_name = method.__api_method__
        
        # Capture methods that send content
        if method_name in {'sendMessage', 'sendPhoto', 'sendVideo', 'answerCallbackQuery', 'answerInlineQuery'}:
            try:
                raw = method.model_dump(exclude_none=True)
                raw["method"] = method_name
                # Sanitize for JSON
                self.captured = json.loads(json.dumps(raw, default=str))
            except: pass

        # Return mock objects for consistency
        now = int(time.time())
        if method_name == "getMe":
            return User(id=bot.id, is_bot=True, first_name="Bot", username="bot")
        
        result = {"message_id": now, "date": now, "chat": {"id": 0, "type": "private"}, "from": {"id": bot.id, "is_bot": True, "first_name": "Bot"}}
        try:
            return method.__returning__.model_validate(result)
        except:
            return result

    def get_webhook_response(self):
        return self.captured

storage = ShadowSync()
