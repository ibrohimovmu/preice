from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from utils.states import SMMState
from database.sqlite_db import db
from services.smm_api import SMMPanelAPI
from config import SMM_URL, SMM_API_KEY, USD_RATE, MARKUP
from keyboards.inline import platform_select_kb, confirm_order_kb

router = Router()
smm_api = SMMPanelAPI(SMM_URL, SMM_API_KEY)

PAGE_SIZE = 8

PLATFORM_MAP = {
    "tg": ["telegram"],
    "ig": ["instagram"],
    "tt": ["tiktok"],
    "yt": ["youtube"],
    "spec": ["facebook", "twitter", "x -", "spotify", "snapchat", "twitch", "discord", "whatsapp"],
    "other": None,
}

# Kategoriya va xizmat nomlarini o'zbekchaga tarjima qilish lug'ati
CAT_TRANSLATE = {
    # Engagement types
    "members": "a'zolar", "followers": "obunachilar", "views": "ko'rishlar",
    "likes": "layklar", "comments": "izohlar", "reactions": "reaksiyalar",
    "shares": "ulashishlar", "auto views": "avto ko'rishlar", "subscribers": "obunachilar",
    "live": "jonli efir", "targeted": "maqsadli", "country targeted": "mamlakat bo'yicha",
    "guaranteed": "kafolatlangan", "not guaranteed": "kafolatsiz",
    "growth": "o'sish", "mentions": "eslatmalar", "saves": "saqlashlar",
    "impressions": "ko'rishlar", "story": "hikoya", "reel": "rils",
    "members": "a'zolar", "group": "guruh", "channel": "kanal", "post": "post",
    
    # Adjectives/Qualities
    "real": "haqiqiy", "active": "faol", "bots": "botlar", "fast": "tezkor",
    "instant": "tezkor", "high quality": "yuqori sifatli", "stable": "barqaror",
    "refill": "qayta to'ldirish", "non drop": "tushmaydigan", "lifetime": "umrbod",
    "speed": "tezlik", "cheap": "arzon", "exclusive": "eksklyuziv",
    "mixed": "aralash", "world wide": "dunyo bo'ylab", "global": "global",
    "organic": "organik", "premium": "premium", "stars": "yulduzlar",
}

def uzbek_cat(name: str) -> str:
    """Nomni o'zbekchaga to'liq tarjima qilishga urinish."""
    if not name: return "?"
    
    result = name.lower()
    # Har bir inglizcha so'zni tekshiramiz va almashtiramiz
    for eng, uzb in CAT_TRANSLATE.items():
        # Butun so'z sifatida yoki qism sifatida almashtirish
        # (Murakkabroq regex yoki logic bilan yaxshilash mumkin, hozircha oddiy replacement)
        if eng in result:
            result = result.replace(eng, uzb)
    
    # Ortiqcha bo'shliqlarni olib tashlash va birinchi harfni katta qilish
    result = result.strip()
    return result.capitalize()

def match_platform(cat: str, key: str) -> bool:
    kws = PLATFORM_MAP.get(key)
    if kws is None:
        return True
    c = cat.lower()
    return any(k in c for k in kws)

def build_cat_page(categories, page, platform):
    total = len(categories)
    start = page * PAGE_SIZE
    end = min(start + PAGE_SIZE, total)
    page_cats = categories[start:end]
    total_pages = (total + PAGE_SIZE - 1) // PAGE_SIZE

    buttons = []
    for i, cat in enumerate(page_cats):
        idx = start + i
        label = uzbek_cat(cat)[:38]
        buttons.append([InlineKeyboardButton(text=f"📂 {label}", callback_data=f"scat_{idx}")])

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"cpg_{platform}_{page-1}"))
    nav.append(InlineKeyboardButton(text=f"📄 {page+1}/{total_pages}", callback_data="noop"))
    if end < total:
        nav.append(InlineKeyboardButton(text="➡️", callback_data=f"cpg_{platform}_{page+1}"))
    buttons.append(nav)

    buttons.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data="smm_back")])
    return buttons, total

def build_srv_page(services, page, platform):
    total = len(services)
    start = page * PAGE_SIZE
    end = min(start + PAGE_SIZE, total)
    page_srvs = services[start:end]
    total_pages = (total + PAGE_SIZE - 1) // PAGE_SIZE

    buttons = []
    for s in page_srvs:
        try:
            p = int(float(s.get('rate', 0)) * USD_RATE * MARKUP / 1000)
        except:
            p = 0
        name = uzbek_cat(s.get('name', '?'))[:26]
        sid = s.get('service', 0)
        buttons.append([InlineKeyboardButton(text=f"💎 {name} | {p:,} so'm", callback_data=f"ssrv_{sid}")])

    nav = []
    if page > 0:
        nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"spg_{page-1}"))
    nav.append(InlineKeyboardButton(text=f"📄 {page+1}/{total_pages}", callback_data="noop"))
    if end < total:
        nav.append(InlineKeyboardButton(text="➡️", callback_data=f"spg_{page+1}"))
    buttons.append(nav)

    buttons.append([InlineKeyboardButton(text="🔙 Orqaga", callback_data=f"plat_{platform}")])
    return buttons, total

# ===== 1. XIZMATLAR =====
@router.message(F.text == "📂 Xizmatlar")
async def smm_services(message: Message, state: FSMContext):
    await state.clear()
    await message.answer(
        "🧡 <b>Xizmat turini tanlang:</b>\n\n"
        "💡 <i>Quyidagi tarmoqlardan birini tanlang va kerakli xizmatni buyurtma qiling.</i>",
        reply_markup=platform_select_kb(),
        parse_mode="HTML"
    )

# ===== 2. PLATFORMA =====
@router.callback_query(F.data.startswith("plat_"), ~F.data.in_(["plat_pubg", "plat_numbers"]))
async def process_platform(callback: CallbackQuery, state: FSMContext):
    await callback.answer() # ⚡️
    platform_key = callback.data.split("_", 1)[1]
    services = await smm_api.get_services()

    if not services:
        await callback.answer("❌ Xizmatlar yuklanmadi!", show_alert=True)
        return

    categories = sorted(set(
        s.get("category", "Boshqa") for s in services
        if match_platform(s.get("category", ""), platform_key)
    ))

    if not categories:
        await callback.answer("⚠️ Bu bo'limda xizmatlar topilmadi.", show_alert=True)
        return

    buttons, total = build_cat_page(categories, 0, platform_key)
    await callback.message.edit_text(
        f"✨ <b>Kategoriyani tanlang ({total} ta):</b>\n"
        f"📄 <i>Sahifalarni aylantirish uchun ⬅️ ➡️ bosing</i>\n"
        f"━━━━━━━━━━━━━━\n"
        f"🏘 <b>Rasmiy:</b> @FlowSafeGarant_bot\n🎬 <b>Filmlar:</b> @filmflowuzbot",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML"
    )
    await state.set_state(SMMState.category)
    await state.update_data(platform=platform_key, categories=categories)

# ===== 2.5 KATEGORIYA SAHIFALASH =====
@router.callback_query(F.data.startswith("cpg_"))
async def cat_page(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    parts = callback.data.split("_")
    platform_key = parts[1]
    page = int(parts[2])
    data = await state.get_data()
    categories = data.get("categories", [])
    if not categories:
        return
    buttons, total = build_cat_page(categories, page, platform_key)
    await callback.message.edit_text(
        f"✨ <b>Kategoriyani tanlang ({total} ta):</b>\n"
        f"📄 <i>Sahifalarni aylantirish uchun ⬅️ ➡️ bosing</i>\n"
        f"━━━━━━━━━━━━━━\n"
        f"🏘 <b>Rasmiy:</b> @FlowSafeGarant_bot\n🎬 <b>Filmlar:</b> @filmflowuzbot",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML"
    )

# ===== 3. KATEGORIYA TANLASH =====
@router.callback_query(F.data.startswith("scat_"))
async def process_category(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    data = await state.get_data()
    cat_idx = int(callback.data.split("_")[1])
    categories = data.get("categories", [])
    platform = data.get("platform", "tg")

    if cat_idx >= len(categories):
        return

    category_name = categories[cat_idx]
    services = await smm_api.get_services()
    filtered = [s for s in services if s.get("category") == category_name]

    if not filtered:
        await callback.message.answer("❌ Bu kategoriyada xizmat topilmadi.")
        return

    buttons, total = build_srv_page(filtered, 0, platform)
    await callback.message.edit_text(
        f"🛠 <b>{uzbek_cat(category_name)}</b> ({total} ta)\n"
        f"👇 Kerakli xizmatni tanlang:\n\n"
        f"🏘 <b>Rasmiy:</b> @FlowSafeGarant_bot\n🎬 <b>Filmlar:</b> @filmflowuzbot",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML"
    )
    await state.set_state(SMMState.service)
    await state.update_data(cat_name=category_name, cat_services=filtered)

# ===== 3.5 XIZMAT SAHIFALASH =====
@router.callback_query(F.data.startswith("spg_"))
async def srv_page(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    page = int(callback.data.split("_")[1])
    data = await state.get_data()
    filtered = data.get("cat_services", [])
    platform = data.get("platform", "tg")
    cat_name = data.get("cat_name", "")
    if not filtered:
        return
    buttons, total = build_srv_page(filtered, page, platform)
    await callback.message.edit_text(
        f"🛠 <b>{uzbek_cat(cat_name)}</b> ({total} ta)\n"
        f"👇 Kerakli xizmatni tanlang:\n\n"
        f"🏘 <b>Rasmiy:</b> @FlowSafeGarant_bot\n🎬 <b>Filmlar:</b> @filmflowuzbot",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=buttons),
        parse_mode="HTML"
    )

# ===== 4. XIZMAT TANLASH =====
@router.callback_query(F.data.startswith("ssrv_"))
async def process_service(callback: CallbackQuery, state: FSMContext):
    await callback.answer() # ⚡️
    service_id = callback.data.split("_")[1]
    services = await smm_api.get_services()
    service = next((s for s in services if str(s.get('service', '')) == service_id), None)

    if not service:
        await callback.answer("❌ Xizmat topilmadi!", show_alert=True)
        return

    try:
        price_1k = int(float(service.get('rate', 0)) * USD_RATE * MARKUP / 1000)
    except:
        price_1k = 0

    mn = service.get('min', 10)
    mx = service.get('max', 100000)

    await state.update_data(service=service)
    await callback.message.edit_text(
        f"💎 <b>Xizmat:</b> {uzbek_cat(service.get('name', 'Xizmat'))}\n\n"
        f"💰 <b>Narxi (1000 ta uchun):</b> {price_1k:,} so'm\n"
        f"📦 <b>Minimal:</b> {mn} | <b>Maksimal:</b> {mx}\n\n"
        f"🔗 <b>Xizmat havolasini (link) yuboring:</b>\n"
        f"<i>Masalan: https://t.me/kanal_nomi yoki post linki</i>",
        parse_mode="HTML"
    )
    await state.set_state(SMMState.link)

# ===== 5. HAVOLA =====
@router.message(SMMState.link)
async def process_link(message: Message, state: FSMContext):
    link = (message.text or "").strip()
    if not link:
        await message.answer("❌ Havolani to'g'ri formatda yuboring!")
        return
    await state.update_data(link=link)
    data = await state.get_data()
    service = data.get('service', {})
    await message.answer(
        f"🔢 <b>Buyurtma miqdorini kiriting:</b>\n"
        f"📦 <b>Minimal:</b> {service.get('min', 10)} | <b>Maksimal:</b> {service.get('max', 100000)}",
        parse_mode="HTML"
    )
    await state.set_state(SMMState.quantity)

# ===== 6. MIQDOR =====
@router.message(SMMState.quantity)
async def process_quantity(message: Message, state: FSMContext):
    txt = (message.text or "").strip()
    if not txt.isdigit():
        await message.answer("❌ Faqat raqamlarni kiriting!")
        return
    qty = int(txt)
    data = await state.get_data()
    service = data.get('service', {})
    mn, mx = int(service.get('min', 10)), int(service.get('max', 100000))
    if qty < mn or qty > mx:
        await message.answer(f"⚠️ Miqdor {mn} va {mx} orasida bo'lishi kerak.")
        return
    try:
        rate = float(service.get('rate', 0))
    except:
        rate = 0
    price = int(rate * USD_RATE * MARKUP * qty / 1000) 
    await state.update_data(quantity=qty, price=price)
    await message.answer(
        f"🛒 <b>Buyurtmani tasdiqlang:</b>\n\n"
        f"⚙️ <b>Xizmat:</b> {service.get('name', '')}\n"
        f"🔗 <b>Havola:</b> {data.get('link', '')}\n"
        f"🔢 <b>Miqdor:</b> {qty:,} ta\n"
        f"💰 <b>Umumiy narx:</b> <b>{price:,} so'm</b>\n\n"
        f"🚀 <i>Tasdiqlash tugmasini bossangiz, buyurtma darhol bajariladi.</i>",
        reply_markup=confirm_order_kb(),
        parse_mode="HTML"
    )
    await state.set_state(SMMState.confirm)

# ===== 7. TASDIQLASH =====
@router.callback_query(F.data == "order_confirm", SMMState.confirm)
async def finalize_order(callback: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    user_id = callback.from_user.id
    user = await db.get_user(user_id)
    if not user or user.get('balance', 0) < data.get('price', 0):
        await callback.answer("❌ Balans yetarli emas! Avval hisobni to'ldiring.", show_alert=True)
        return
        
    await callback.answer("Buyurtma berilmoqda...", show_alert=False)
    await callback.message.edit_text("⏳ <b>Buyurtmangiz tizimga yuborilmoqda, kuting...</b>", parse_mode="HTML")
    
    price = data.get('price', 0)
    if await db.update_balance(user_id, -price):
        service = data.get('service', {})
        res = await smm_api.place_order(service.get('service', 0), data.get('link', ''), data.get('quantity', 0))
        if res and 'order' in res:
            await db.log_order(user_id, service.get('service', 0), data.get('quantity', 0), price, res['order'])
            await callback.message.edit_text(
                f"✅ <b>Buyurtma muvaffaqiyatli qabul qilindi!</b>\n\n"
                f"🆔 <b>Buyurtma ID:</b> <code>{res['order']}</code>\n"
                f"💰 <b>Narxi:</b> {price:,} so'm\n\n"
                f"📊 Buyurtma holatini <b>'🔎 Buyurtmalarim'</b> bo'limida kuzatishingiz mumkin.\n\n"
                f"🌟 <b>Xizmatimizdan foydalanganingiz uchun rahmat!</b>",
                parse_mode="HTML"
            )
        else:
            await db.update_balance(user_id, price)
            err = res.get('error', 'Noma\'lum xato') if isinstance(res, dict) else 'API javob bermadi'
            await callback.message.edit_text(
                f"❌ <b>Xatolik yuz berdi!</b>\n\n"
                f"⚠️ <b>Sabab:</b> {err}\n"
                f"💰 <b>Mablag':</b> Pulingiz balansingizga qaytarildi.",
                parse_mode="HTML"
            )
    await state.clear()

# ===== 8. BEKOR / ORQAGA =====
@router.callback_query(F.data == "order_cancel")
async def cancel_order(callback: CallbackQuery, state: FSMContext):
    await state.clear()
    await callback.message.edit_text("❌ Buyurtma bekor qilindi.")

@router.callback_query(F.data == "smm_back")
async def smm_go_back(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    try:
        await callback.message.edit_text(
            "🧡 <b>Xizmat turini tanlang:</b>\n\n"
            "💡 <i>Quyidagi tarmoqlardan birini tanlang va kerakli xizmatni buyurtma qiling.</i>",
            reply_markup=platform_select_kb(),
            parse_mode="HTML"
        )
    except:
        await callback.message.answer(
            "🧡 <b>Xizmat turini tanlang:</b>\n\n"
            "💡 <i>Quyidagi tarmoqlardan birini tanlang va kerakli xizmatni buyurtma qiling.</i>",
            reply_markup=platform_select_kb(),
            parse_mode="HTML"
        )

@router.callback_query(F.data == "noop")
async def noop(callback: CallbackQuery):
    await callback.answer()
