from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from database.sqlite_db import db
from utils.states import PUBGState 
from services.g2bulk_api import G2BulkAPI
from config import G2BULK_API_KEY
import asyncio

router = Router()
api = G2BulkAPI(G2BULK_API_KEY)

USD_TO_UZS = 13500 # Current rate + small margin
MARKUP = 1.15 # 15% profit margin

# Cache for products
_cache = {"products": [], "expires": 0}

async def get_cached_products():
    import time
    if not _cache["products"] or time.time() > _cache["expires"]:
        products = await api.get_products()
        if products:
            _cache["products"] = products
            _cache["expires"] = time.time() + 3600 # 1 hour cache
    return _cache["products"]

async def get_categories_kb():
    products = await get_cached_products()
    if not products:
        return None
        
    categories = {}
    # Whitelist of allowed games
    whitelist = ["pubg", "mobile legends", "free fire", "roblox", "efootball", "fc 24", "fc24"]
    
    for p in products:
        cid = p.get("category_id")
        title = p.get("category_title", "").lower()
        if cid not in categories and any(game in title for game in whitelist):
            categories[cid] = p.get("category_title", "Boshqa")
    
    kb = []
    # Project-specific special categories (Stars/Premium handled in start.py for now)
    # or we can move them here if needed, but user wants a separate menu button.
        
    for cid in sorted(categories.keys()):
        kb.append([InlineKeyboardButton(text=f"📦 {categories[cid]}", callback_data=f"gcat_{cid}")])
    
    return InlineKeyboardMarkup(inline_keyboard=kb)

@router.callback_query(F.data == "plat_games") # Renamed from plat_pubg for clarity
async def games_categories_cb(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    kb = await get_categories_kb()
    if not kb:
        await callback.answer("❌ Xizmatlar vaqtincha mavjud emas.", show_alert=True)
        return

    text = (
        "🎮 <b>O'yinlar va Servislar bo'limi</b>\n\n"
        "Kategoriyani tanlang:\n\n"
        "⚡️ Barcha xizmatlar avtomatik va tezkor yetkaziladi."
    )
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")

@router.callback_query(F.data.startswith("gcat_"))
async def game_packages(callback: CallbackQuery, state: FSMContext):
    await callback.answer() # Immediate response
    cat_id = callback.data.split("_")[1]
    products = await get_cached_products()
    
    if cat_id == "tg_stars":
        await callback.message.edit_text(
            "⭐ <b>Telegram Stars xizmati</b>\n\n"
            "Telegram ichki valyutasi (Stars) hozirda adminga bog'langan holda sotiladi.\n\n"
            "💎 50 Stars — 15,000 so'm\n"
            "💎 100 Stars — 28,000 so'm\n"
            "💎 500 Stars — 135,000 so'm\n\n"
            "Buyurtma berish uchun @ibrohmwv ga yozing.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Orqaga", callback_data="plat_games")]])
        )
        return
        
    if cat_id == "tg_prem":
        await callback.message.edit_text(
            "💎 <b>Telegram Premium obunasi</b>\n\n"
            "✨ 3 oy — 120,000 so'm\n"
            "✨ 6 oy — 220,000 so'm\n"
            "✨ 12 oy — 380,000 so'm\n\n"
            "Xarid qilish uchun @ibrohmwv ga murojaat qiling.",
            reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ Orqaga", callback_data="plat_games")]])
        )
        return

    if cat_id == "1": # PUBG MOBILE UC (Special Manual Flow)
        cat_name = "🪂 PUBG MOBILE UC (Direct ID)"
        packages = [
            ("30 UC", 7000), ("60 UC", 14000), ("120 UC", 28000),
            ("180 UC", 41000), ("325 UC", 64000), ("445 UC", 92000),
            ("660 UC", 131000), ("915 UC", 185000), ("1320 UC", 262000),
            ("1800 UC", 328000), ("3850 UC", 635000)
        ]
        return await show_manual_packages(callback, cat_name, packages, "pubg")

    if cat_id == "6": # Garena Free Fire (Special Manual Flow)
        cat_name = "🆓🔥 Free Fire DIAMONDS (Direct ID)"
        packages = [
            ("100 + 10 💎", 15000), ("210 + 21 💎", 28000), ("530 + 53 💎", 68000),
            ("1080 + 108 💎", 135000), ("2200 + 220 💎", 265000), ("4400 + 440 💎", 520000)
        ]
        return await show_manual_packages(callback, cat_name, packages, "ff")

    if cat_id == "mlbb": # Placeholder or if MLBB cid is found
        cat_name = "🎮 Mobile Legends (Direct ID)"
        packages = [
            ("86 💎", 18000), ("172 💎", 35000), ("257 💎", 52000),
            ("706 💎", 138000), ("2195 💎", 410000)
        ]
        return await show_manual_packages(callback, cat_name, packages, "mlbb")

    cat_products = [p for p in products if str(p.get("category_id")) == str(cat_id)]

async def show_manual_packages(callback, cat_name, packages, game_key):
    kb = []
    for title, price in packages:
        kb.append([InlineKeyboardButton(
            text=f"🎁 {title} — {price:,} so'm", 
            callback_data=f"manpkg_{game_key}_{price}_{title.replace(' ', '')}"
        )])
    kb.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="plat_games")])
    await callback.message.edit_text(
        f"📂 <b>{cat_name}</b>\n\nO'zingizga kerakli miqdorni tanlang:\n\n"
        f"⚡️ ID orqali 5-15 daqiqada tushiriladi.",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="HTML"
    )
    if not cat_products:
        await callback.answer("Bu kategoriyada xizmatlar topilmadi.", show_alert=True)
        return

    cat_name = cat_products[0].get("category_title")
    kb = []
    for p in cat_products[:15]: 
        price_uzs = int(float(p['unit_price']) * USD_TO_UZS * MARKUP)
        kb.append([InlineKeyboardButton(
            text=f"💎 {p['title']} — {price_uzs:,} so'm", 
            callback_data=f"gpkg_{p['id']}_{price_uzs}"
        )])
    
    kb.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="plat_games")])

    text = f"📂 <b>{cat_name}</b>\n\nKerakli paketni tanlang:"
    await callback.message.edit_text(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=kb), parse_mode="HTML")

@router.callback_query(F.data.startswith("manpkg_"))
async def manual_game_input(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    parts = callback.data.split("_")
    # manpkg_pubg_price_title
    price = int(parts[2])
    title = parts[3]
    
    await state.update_data(pkg_id=f"MANUAL_{title}", price=price, pkg_title=f"PUBG {title}", manual=True)
    
    text = (
        f"💎 <b>Xizmat:</b> {parts[1].upper()} {title}\n"
        f"💰 <b>Narxi:</b> {price:,} so'm\n\n"
        f"🆔 <b>{'Player ID (Raqamli ID)' if parts[1] != 'mlbb' else 'User ID + Zone ID (Masalan: 12345678 (1234))'} kiriting:</b>\n"
        f" Namuna: {'5123456789' if parts[1] != 'mlbb' else '12345678 (1234)'}"
    )
    await callback.message.edit_text(text, parse_mode="HTML")
    await state.set_state(PUBGState.player_id)

@router.callback_query(F.data.startswith("gpkg_"))
async def game_id_input(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    parts = callback.data.split("_")
    pkg_id = parts[1]
    price = int(parts[2])
    
    products = await get_cached_products()
    pkg = next((p for p in products if str(p['id']) == pkg_id), None)
    
    if not pkg: 
        await callback.answer("Xatolik: Paket topilmadi.")
        return

    await state.update_data(pkg_id=pkg_id, price=price, pkg_title=pkg['title'])
    
    text = (
        f"💎 <b>Xizmat:</b> {pkg['title']}\n"
        f"💰 <b>Narxi:</b> {price:,} so'm\n\n"
        "🆔 <b>Ma'lumotni kiriting (ID yoki login):</b>\n"
        "<i>(Ba'zi xizmatlar uchun redeem code beriladi, bu yerga ixtiyoriy belgi kiritishingiz mumkin)</i>"
    )
    await callback.message.edit_text(text, parse_mode="HTML")
    await state.set_state(PUBGState.player_id)

@router.message(PUBGState.player_id)
async def game_confirm(message: Message, state: FSMContext):
    player_id = message.text.strip()
    data = await state.get_data()
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Tasdiqlash", callback_data="gbuy_confirm")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="gbuy_cancel")]
    ])
    
    text = (
        "📊 <b>Buyurtmani tasdiqlash:</b>\n"
        "━━━━━━━━━━━━━━\n"
        f"💎 <b>Xizmat:</b> {data['pkg_title']}\n"
        f"🆔 <b>Ma'lumot:</b> <code>{player_id}</code>\n"
        f"💰 <b>Narxi:</b> {data['price']:,} so'm\n"
        "━━━━━━━━━━━━━━\n"
        "📝 Davom etish uchun 'Tasdiqlash' tugmasini bosing."
    )
    await state.update_data(id_val=player_id)
    await message.answer(text, reply_markup=kb, parse_mode="HTML")

@router.callback_query(F.data == "gbuy_cancel")
async def game_cancel(callback: CallbackQuery, state: FSMContext):
    await callback.answer("Bekor qilindi")
    await state.clear()
    await callback.message.edit_text("❌ Buyurtma bekor qilindi.")

@router.callback_query(F.data == "gbuy_confirm")
async def game_final(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    user_id = callback.from_user.id
    
    user = await db.get_user(user_id)
    if user["balance"] < data["price"]:
        await callback.answer("❌ Balans yetarli emas!", show_alert=True)
        return
    
    await callback.answer("Bajarilmoqda...", show_alert=False)
    
    if await db.update_balance(user_id, -data["price"]):
        # 1. Notify Admin for Manual Orders
        if data.get("manual"):
            from config import ADMIN_ID
            admin_text = (
                "🚨 <b>YANGI MANUAL BUYURTMA!</b>\n"
                "━━━━━━━━━━━━━━\n"
                f"👤 <b>User:</b> <a href='tg://user?id={user_id}'>{callback.from_user.full_name}</a>\n"
                f"💎 <b>Xizmat:</b> {data['pkg_title']}\n"
                f"🆔 <b>ID:</b> <code>{data['id_val']}</code>\n"
                f"💰 <b>Narxi:</b> {data['price']:,} so'm\n"
                "━━━━━━━━━━━━━━\n"
                "✅ Tushirib bo'lgach foydalanuvchiga xabar bering."
            )
            try:
                await callback.bot.send_message(ADMIN_ID, admin_text, parse_mode="HTML")
            except Exception as e:
                print(f"Admin Notify Error: {e}")

        # 2. Log Order
        await db.log_order(user_id, data['pkg_id'], 1, data['price'], "MANUAL" if data.get("manual") else "API")

        await callback.message.edit_text(
            "🌟 <b>Muvaffaqiyatli!</b>\n\n"
            "Buyurtmangiz tizimga qabul qilindi va mutaxassislarimiz tomonidan qayta ishlanmoqda. ✨\n\n"
            "🚀 Buyurtma holatini <b>'🔎 Buyurtmalarim'</b> bo'limida kuzatishingiz mumkin.",
            parse_mode="HTML"
        )
    else:
        await callback.answer("❌ Xatolik yuz berdi!")
    
    await state.clear()
