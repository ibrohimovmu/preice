"""
Film Bot - Copy Poster to Channel (No Forward Label)
Admins forward a video/message to this bot → bot copies it to channel without "Forwarded from" label
"""

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder
import config
import logging

logger = logging.getLogger(__name__)
router = Router()

class FilmUploadState(StatesGroup):
    waiting_caption = State()  # After admin sends video, ask for caption

# ── /start (Film Bot) ────────────────────────────────────────────────────────
@router.message(Command("start"))
async def film_start(message: Message, command=None, state: FSMContext = None):
    if state: await state.clear()
    
    # Deep-link (movie ID passed)
    if command and command.args:
        movie_id = command.args.strip()
        from services.movie_service import get_movie
        movie = await get_movie(movie_id)
        if movie:
            from handlers.movies import send_movie_info
            await send_movie_info(message, movie)
        else:
            await message.answer("❌ Kino topilmadi.")
        return

    text = (
        "🍿 <b>FilmFlow - Kinolar olamiga xush kelibsiz!</b>\n\n"
        "🔍 Kino qidirish uchun pastdagi tugmani bosing.\n"
        "📣 @filmflowuz — asosiy kanalimiz"
    )
    kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🔍 Kino izlash")],
            [KeyboardButton(text="🎬 Kino qo'shish"), KeyboardButton(text="📊 Statistika")]
        ],
        resize_keyboard=True
    )
    await message.answer(text, reply_markup=kb, parse_mode="HTML")

# ── Admin copies video/document to channel (no forward label) ────────────────
@router.message(F.video | F.document | F.animation)
async def handle_media_for_channel(message: Message, state: FSMContext):
    """
    If admin sends/forwards a video to the bot, bot copies it to the channel
    using copy_to() — this sends WITHOUT "Forwarded from" label.
    """
    if message.from_user.id not in config.ADMIN_IDS:
        return  # Only admins can use this feature

    # Determine file info
    if message.video:
        fid = message.video.file_id
        media_type = "video"
    elif message.document:
        fid = message.document.file_id
        media_type = "document"
    elif message.animation:
        fid = message.animation.file_id
        media_type = "animation"
    else:
        return

    # Store media for later
    await state.update_data(
        file_id=fid,
        media_type=media_type,
        original_chat_id=message.chat.id,
        original_msg_id=message.message_id
    )

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✅ Kanalga tashla (hozirgi caption)", callback_data="copy_with_caption"),
            InlineKeyboardButton(text="✏️ Caption o'zgartir", callback_data="copy_change_caption"),
        ],
        [InlineKeyboardButton(text="❌ Bekor", callback_data="copy_cancel")]
    ])

    original_cap = message.caption or ""
    cap_preview = original_cap[:200] if original_cap else "(caption yo'q)"
    await message.answer(
        f"📹 <b>Kino aniqlandi!</b>\n\n"
        f"Kanalga <b>'Quyidagidan uzatildi'</b> belgisisiz jo'natish uchun tanlang:\n\n"
        f"Hozirgi caption:\n<i>{cap_preview}</i>",
        reply_markup=kb,
        parse_mode="HTML"
    )

# ── Copy with existing caption ───────────────────────────────────────────────
@router.callback_query(F.data == "copy_with_caption")
async def copy_with_caption(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    data = await state.get_data()
    
    if not data.get("original_chat_id"):
        await callback.message.edit_text("❌ Ma'lumot topilmadi. Qayta yuborib ko'ring.")
        return await state.clear()

    try:
        # copy_message copies without forwarded label!
        from aiogram import Bot
        bot = callback.bot
        channel = f"@{config.FILM_FLOW_CHANNEL.lstrip('@')}"
        
        sent = await bot.copy_message(
            chat_id=channel,
            from_chat_id=data["original_chat_id"],
            message_id=data["original_msg_id"],
            protect_content=False   # allow saving
        )
        await callback.message.edit_text(
            f"✅ <b>Kanalga yuborildi!</b>\n\n"
            f"📺 {channel} kanaliga muvaffaqiyatli qo'shildi. "
            f"'Quyidagidan uzatildi' belgisi YO'Q.",
            parse_mode="HTML"
        )
        await state.clear()
    except Exception as e:
        logger.error(f"Copy to channel error: {e}")
        await callback.message.edit_text(f"❌ Xatolik: {e}")
        await state.clear()

# ── Change caption then copy ────────────────────────────────────────────────
@router.callback_query(F.data == "copy_change_caption")
async def copy_change_caption(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.edit_text(
        "✍️ Yangi caption yozing (HTML format mumkin):\n\n"
        "<i>Masalan: 🎬 <b>Avatar 2</b>\n🎭 Janr: Fantastika\n\n🍿 @filmflowuz</i>",
        parse_mode="HTML"
    )
    await state.set_state(FilmUploadState.waiting_caption)

@router.message(FilmUploadState.waiting_caption)
async def process_new_caption(message: Message, state: FSMContext):
    new_caption = message.text
    data = await state.get_data()
    
    if not data.get("original_chat_id"):
        await message.answer("❌ Ma'lumot topilmadi. Qayta yuborib ko'ring.")
        return await state.clear()

    try:
        bot = message.bot
        channel = f"@{config.FILM_FLOW_CHANNEL.lstrip('@')}"
        
        sent = await bot.copy_message(
            chat_id=channel,
            from_chat_id=data["original_chat_id"],
            message_id=data["original_msg_id"],
            caption=new_caption,
            parse_mode="HTML",
            protect_content=False
        )
        await message.answer(
            f"✅ <b>Kanalga yuborildi!</b>\n📺 {channel}\n\n"
            f"Caption yangilangan holda, forward belgisisiz.",
            parse_mode="HTML"
        )
        await state.clear()
    except Exception as e:
        logger.error(f"Copy with new caption error: {e}")
        await message.answer(f"❌ Xatolik: {e}")
        await state.clear()

# ── Cancel ───────────────────────────────────────────────────────────────────
@router.callback_query(F.data == "copy_cancel")
async def copy_cancel(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    await callback.message.edit_text("❌ Bekor qilindi.")
