from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from database.sqlite_db import db
from utils.states import PUBGState
from services.pubg_api import PUBGAPI
from config import G2BULK_API_KEY
import os

router = Router()

# Initialize API
api = PUBGAPI(G2BULK_API_KEY)

# UC Packages (Example - will be dynamic later)
UC_PACKAGES = [
    {"id": "60_uc", "uc": 60, "price": 12000},
    {"id": "325_uc", "uc": 325, "price": 60000},
    {"id": "660_uc", "uc": 660, "price": 115000},
    {"id": "1800_uc", "uc": 1800, "price": 310000},
]

@router.callback_query(F.data == "plat_pubg")
async def pubg_start(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"💎 {pkg['uc']} UC — {pkg['price']:,} so'm", callback_data=f"pubg_{pkg['id']}")]
        for pkg in UC_PACKAGES
    ] + [[InlineKeyboardButton(text="⬅️ Orqaga", callback_data="plat_tg")]]) # plat_tg is just a placeholder to go back to platform select

    text = (
        "🎮 <b>PUBG Mobile UC — Instant Top-up</b>\n\n"
        "Kerakli paketni tanlang:\n\n"
        "⚡️ <i>To'lovdan so'ng UC 5-10 daqiqa ichida Player ID'ingizga tushadi.</i>"
    )
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")

@router.callback_query(F.data.startswith("pubg_"))
async def pubg_pkg_selected(callback: CallbackQuery, state: FSMContext):
    pkg_id = callback.data.split("_")[1]
    pkg = next((p for p in UC_PACKAGES if p["id"] == pkg_id), None)
    
    if not pkg: return
    
    await state.update_data(pkg=pkg)
    await callback.message.edit_text(
        f"💎 <b>Paket:</b> {pkg['uc']} UC\n"
        f"💰 <b>Narxi:</b> {pkg['price']:,} so'm\n\n"
        "🆔 <b>PUBG Player ID'ingizni kiriting:</b>\n"
        "Masalan: <code>5123456789</code>",
        parse_mode="HTML"
    )
    await state.set_state(PUBGState.player_id)

@router.message(PUBGState.player_id)
async def pubg_confirm(message: Message, state: FSMContext):
    player_id = message.text.strip()
    if not player_id.isdigit() or len(player_id) < 5:
        await message.answer("❌ Noto'g'ri Player ID! Faqat raqamlarni kiriting.")
        return
    
    data = await state.get_data()
    pkg = data["pkg"]
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Tasdiqlash", callback_data="pubg_buy_confirm")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="pubg_cancel")]
    ])
    
    text = (
        "📊 <b>Buyurtmani tasdiqlang:</b>\n\n"
        f"🎮 <b>O'yin:</b> PUBG Mobile\n"
        f"💎 <b>Paket:</b> {pkg['uc']} UC\n"
        f"🆔 <b>Player ID:</b> <code>{player_id}</code>\n"
        f"💰 <b>Narxi:</b> {pkg['price']:,} so'm\n\n"
        "💳 Davom etish uchun 'Tasdiqlash' tugmasini bosing."
    )
    await state.update_data(player_id=player_id)
    await message.answer(text, reply_markup=kb, parse_mode="HTML")

@router.callback_query(F.data == "pubg_buy_confirm")
async def pubg_final(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    pkg = data["pkg"]
    player_id = data["player_id"]
    user_id = callback.from_user.id
    
    user = await db.get_user(user_id)
    if user["balance"] < pkg["price"]:
        await callback.answer("❌ Balans yetarli emas!", show_alert=True)
        return
    
    # Placeholder for API call
    # In production: api.place_order(...)
    
    await db.update_balance(user_id, -pkg["price"])
    await callback.message.edit_text(
        "✅ <b>Buyurtma qabul qilindi!</b>\n\n"
        f"💎 {pkg['uc']} UC yaqin daqiqalarda <code>{player_id}</code> hisobiga tushadi.\n\n"
        "Rahmat! 🎮",
        parse_mode="HTML"
    )
    await state.clear()
