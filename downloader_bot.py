import os
import asyncio
import logging
import uuid
import socket
import random
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import Message, FSInputFile
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.client.session.aiohttp import AiohttpSession
from aiohttp import ClientSession, TCPConnector
from aiohttp.resolver import AsyncResolver
from dotenv import load_dotenv

load_dotenv()

# --- CONFIG ---
TOKEN = "8258570376:AAELbbb1-af4_sFMIV00-JbHq-JReP8txx4"
DOWNLOAD_DIR = "/tmp/downloads_mega"
if not os.path.exists(DOWNLOAD_DIR):
    os.makedirs(DOWNLOAD_DIR)

# --- LOGGING ---
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- NETWORK ---
class CustomSession(AiohttpSession):
    async def create_session(self) -> ClientSession:
        resolver = AsyncResolver(nameservers=["8.8.8.8", "1.1.1.1"])
        connector = TCPConnector(family=socket.AF_INET, ssl=True, resolver=resolver)
        return ClientSession(connector=connector)

bot = Bot(token=TOKEN, session=CustomSession())
dp = Dispatcher(storage=MemoryStorage())

# --- THE ULTIMATE BYPASS DOWNLOADER ---
async def ultimate_download(url, is_audio=False):
    file_id = str(uuid.uuid4())
    output = os.path.join(DOWNLOAD_DIR, f"{file_id}.%(ext)s")
    
    # User-Agent list to rotate
    UAS = [
        "Instagram 219.0.0.12.117 Android (29/10; 480dpi; 1080x2213; OnePlus; GM1913; OnePlus7Pro; qcom; en_GB; 340941198)",
        "Mozilla/5.0 (iPhone; CPU iPhone OS 15_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/15.0 Mobile/15E148 Safari/604.1",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/108.0.0.0 Safari/537.36"
    ]
    
    cmd = [
        "yt-dlp",
        "--no-playlist",
        "--no-check-certificate",
        "--no-warnings",
        "--ignore-errors",
        "--referer", "https://www.instagram.com/",
        "--user-agent", random.choice(UAS),
        "--add-header", "X-IG-App-ID: 936619743392459", # Secret header to bypass Insta blocks
        "-o", output,
    ]
    
    if is_audio:
        cmd += ["-x", "--audio-format", "mp3"]
    else:
        # Get the BEST single file (ext=mp4 is crucial for Insta)
        cmd += ["-f", "best[ext=mp4]/best"]

    cmd.append(url)
    
    process = await asyncio.create_subprocess_exec(
        *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
    )
    
    try:
        # Give it up to 60s for slow connections
        stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=60)
        
        if process.returncode == 0:
            for f in os.listdir(DOWNLOAD_DIR):
                if f.startswith(file_id):
                    return os.path.join(DOWNLOAD_DIR, f)
    except Exception as e:
        logger.error(f"Download crash: {e}")
        if process: process.kill()
    
    return None

# --- HANDLERS ---
@dp.message(Command("start"))
async def start(m: Message):
    await m.answer("🚀 <b>Mega Downloader v4 (Pro)</b>\n\nInsta, TikTok, YT - hammasi tezkor yuklanadi! Link yuboring: 👇", parse_mode="HTML")

@dp.message(F.text.regexp(r'https?://[^\s]+'))
async def handle_link(m: Message):
    url = m.text
    status = await m.answer("⚡ <b>Yuklash boshlandi...</b>", parse_mode="HTML")
    
    # Retry logic
    file_path = None
    for attempt in range(2):
        file_path = await ultimate_download(url)
        if file_path: break
        await asyncio.sleep(1) # Wait and retry
        
    if file_path and os.path.exists(file_path):
        await status.edit_text("📤 <b>Yuborilmoqda...</b>")
        try:
            await m.answer_video(video=FSInputFile(file_path), caption="🚀 @MegaDownloader")
            os.remove(file_path)
            await status.delete()
        except Exception as e:
            await m.answer(f"❌ Telegramga yuborib bo'lmadi: {e}")
    else:
        await status.edit_text("❌ <b>Xatolik!</b> Video topilmadi.\n\nHarakat qilib ko'ring:\n1. Linkni tekshiring.\n2. Profil ochiqligini ko'ring.\n3. 5 minutdan keyin qayta urinib ko'ring (Insta serveri bizni cheklayapti).")

@dp.message(F.text)
async def handle_music(m: Message):
    if m.text.startswith("/"): return
    q = m.text
    status = await m.answer(f"🔍 <b>'{q}'</b> topilmoqda...", parse_mode="HTML")
    
    file_path = await ultimate_download(f"ytsearch1:{q}", is_audio=True)
    
    if file_path and os.path.exists(file_path):
        await m.answer_audio(audio=FSInputFile(file_path), caption="🎵 @MegaDownloader")
        os.remove(file_path)
        await status.delete()
    else:
        await status.edit_text("😔 Hech narsa topilmadi.")

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
