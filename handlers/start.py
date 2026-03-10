from aiogram import Router, F, types
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, WebAppInfo, ReplyKeyboardMarkup, KeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from config import ADMIN_IDS
from utils.crypto import hash_pw
from database.db_utils import q, execute
import logging
import asyncio
import secrets
import string

logger = logging.getLogger(__name__)
router = Router()

# ── Keyboards ─────────────────────────────────────────────────────────────
def get_main_menu():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🌐 Platformaga kirish")],
            [KeyboardButton(text="👤 Hisobim")]
        ],
        resize_keyboard=True
    )

# ── Categories ─────────────────────────────────────────────────────────────
TEACHER_CATEGORIES = [
    ("🗣 Ingliz tili", "cat_english"), ("🔢 Matematika", "cat_math"),
    ("💻 IT / Dasturlash", "cat_it"), ("🔬 Fizika", "cat_physics"),
    ("⚗️ Kimyo", "cat_chemistry"), ("🧬 Biologiya", "cat_biology"),
    ("📚 Ona tili / Adabiyot", "cat_lit"), ("📐 Boshqa", "cat_other")
]

# ── States ──────────────────────────────────────────────────────────────
class RegState(StatesGroup):
    role = State()
    fullname = State()
    phone = State()
    region = State()
    district = State()
    school = State()
    category = State()
    experience = State()
    setting_password = State()

REGIONS_LIST = [
    "Toshkent sh.", "Toshkent vil.", "Samarqand", "Farg'ona", "Andijon", 
    "Namangan", "Buxoro", "Xorazm", "Qashqadaryo", "Surxondaryo", 
    "Jizzax", "Sirdaryo", "Navoiy", "Qoraqalpog'iston"
]

# ── /start ──────────────────────────────────────────────────────────────────
@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    
    # Check if user already exists
    tg_id = message.from_user.id
    user = q("SELECT * FROM platform_users WHERE telegram_id=?", (tg_id,), fetch="one")
    
    if user and user.get('is_approved'):
        welcome = (
            f"🌟 <b>Xush kelibsiz, {user['full_name']}!</b>\n\n"
            f"Siz tizimdan muvaffaqiyatli ro'yxatdan o'tgansiz.\n"
            f"Platformaga kirish uchun quyidagi tugmani bosing:"
        )
        return await message.answer(welcome, reply_markup=get_main_menu(), parse_mode="HTML")
    
    if user and not user.get('is_approved') and user.get('role') == 'teacher':
        return await message.answer("⏳ <b>Arizangiz hali ko'rib chiqilmoqda.</b>\n\nAdmin tasdiqlashini kuting. Tasdiqlangach sizga xabar beramiz.", parse_mode="HTML")

    welcome_text = (
        f"👋 <b>Assalomu alaykum!</b>\n\n"
        f"Precise Ed-Tech platformasiga xush kelibsiz.\n"
        f"Iltimos, o'zingizga mos ro'yxatdan o'tish turini tanlang:"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🎓 O'quvchi bo'lib ro'yxatdan o'tish", callback_data="reg_student")],
        [InlineKeyboardButton(text="👨‍🏫 O'qituvchi bo'lib ariza topshirish", callback_data="reg_teacher")]
    ])
    await message.answer(welcome_text, reply_markup=kb, parse_mode="HTML")

# ── COMMON: FULLNAME ────────────────────────────────────────────────────────
@router.callback_query(F.data.startswith("reg_"))
async def start_reg(call: CallbackQuery, state: FSMContext):
    role = "student" if "student" in call.data else "teacher"
    await state.update_data(role=role)
    await state.set_state(RegState.fullname)
    await call.message.edit_text("📝 Ism va familyangizni kiriting:")
    await call.answer()

@router.message(RegState.fullname, F.text)
async def process_name(message: Message, state: FSMContext):
    await state.update_data(fullname=message.text.strip())
    data = await state.get_data()
    
    if data['role'] == "student":
        # Suggest username for Student
        clean_name = "".join(filter(str.isalnum, message.text.lower())).replace(" ","")
        suggested = f"{clean_name}_{secrets.choice(string.digits)}{secrets.choice(string.digits)}"
        await state.update_data(username=suggested)
        await state.set_state(RegState.setting_password)
        await message.answer(
            f"✅ Ma'lumot qabul qilindi.\n\n"
            f"👤 Siz uchun login: <code>{suggested}</code>\n"
            f"🔑 Endi saytga kirish uchun <b>parol</b> o'ylab toping va bu yerga yozing:",
            parse_mode="HTML"
        )
    else:
        # Teacher: Ask Phone
        await state.set_state(RegState.phone)
        kb = [[KeyboardButton(text="📱 Telefon raqamni yuborish", request_contact=True)]]
        markup = ReplyKeyboardMarkup(keyboard=kb, resize_keyboard=True, one_time_keyboard=True)
        await message.answer("📱 Telefon raqamingizni yuboring (pastdagi tugmani bosing):", reply_markup=markup)

@router.message(RegState.phone, (F.contact | F.text))
async def process_phone(message: Message, state: FSMContext):
    phone = message.contact.phone_number if message.contact else message.text
    await state.update_data(phone=phone)
    
    await state.set_state(RegState.region)
    kb = []
    for r in REGIONS_LIST:
        kb.append([InlineKeyboardButton(text=r, callback_data=f"reg_loc_{r[:10]}")])
    
    # Simple chunking for regions if needed, but let's just list them
    markup = InlineKeyboardMarkup(inline_keyboard=kb)
    await message.answer("📍 Viloyatingizni tanlang:", reply_markup=markup)

@router.callback_query(RegState.region, F.data.startswith("reg_loc_"))
async def process_region(call: CallbackQuery, state: FSMContext):
    region_raw = call.data.replace("reg_loc_", "")
    # Find full region name
    region = next((r for r in REGIONS_LIST if r.startswith(region_raw)), region_raw)
    await state.update_data(region=region)
    await state.set_state(RegState.district)
    
    # Generic districts or popular ones
    districts = ["Markaz", "1-tuman", "2-tuman", "Shahar markazi", "Boshqa (Yozish)"]
    kb = []
    for d in districts:
        kb.append([InlineKeyboardButton(text=d, callback_data=f"dist_{d[:10]}")])
    
    markup = InlineKeyboardMarkup(inline_keyboard=kb)
    await call.message.edit_text(f"🏙 <b>{region}</b> tanlandi.\n\nEndi <b>tuman/shahar</b>ni tanlang:", reply_markup=markup, parse_mode="HTML")
    await call.answer()

@router.callback_query(RegState.district, F.data.startswith("dist_"))
async def process_dist_btn(call: CallbackQuery, state: FSMContext):
    dist_raw = call.data.replace("dist_", "")
    if "Yozish" in dist_raw:
        await call.message.edit_text("📝 Tuman/shahar nomini yozib yuboring:")
        return await call.answer()
    
    await state.update_data(district=dist_raw)
    await state.set_state(RegState.school)
    
    # Schools inline
    kb = []
    temp_row = []
    for i in range(1, 11):
        temp_row.append(InlineKeyboardButton(text=f"{i}", callback_data=f"sch_{i}"))
        if len(temp_row) == 5:
            kb.append(temp_row); temp_row = []
    kb.append([InlineKeyboardButton(text="Boshqa (Yozish)", callback_data="sch_other")])
    
    markup = InlineKeyboardMarkup(inline_keyboard=kb)
    await call.message.edit_text("🏫 <b>Maktab raqami</b>ni tanlang yoki yozing:", reply_markup=markup, parse_mode="HTML")
    await call.answer()

@router.message(RegState.district, F.text)
async def process_dist_text(message: Message, state: FSMContext):
    await state.update_data(district=message.text.strip())
    await state.set_state(RegState.school)
    # Give same school keyboard
    kb = []
    temp_row = []
    for i in range(1, 11):
        temp_row.append(InlineKeyboardButton(text=f"{i}", callback_data=f"sch_{i}"))
        if len(temp_row) == 5:
            kb.append(temp_row); temp_row = []
    kb.append([InlineKeyboardButton(text="Boshqa (Yozish)", callback_data="sch_other")])
    markup = InlineKeyboardMarkup(inline_keyboard=kb)
    await message.answer("🏫 Maktab raqamini tanlang yoki yozing:", reply_markup=markup)

@router.callback_query(RegState.school, F.data.startswith("sch_"))
async def process_school_btn(call: CallbackQuery, state: FSMContext):
    sch = call.data.replace("sch_", "")
    if sch == "other":
        await call.message.edit_text("📝 Maktab raqami yoki nomini yozib yuboring:")
        return await call.answer()
    
    await state.update_data(school=f"{sch}-maktab")
    await state.set_state(RegState.category)
    rows = []
    for t, v in TEACHER_CATEGORIES: rows.append([InlineKeyboardButton(text=t, callback_data=v)])
    markup = InlineKeyboardMarkup(inline_keyboard=rows)
    await call.message.edit_text("📚 Qaysi fan bo'yicha dars berasiz?", reply_markup=markup)
    await call.answer()

@router.message(RegState.school, F.text)
async def process_school_text(message: Message, state: FSMContext):
    await state.update_data(school=message.text.strip())
    await state.set_state(RegState.category)
    rows = []
    for t, v in TEACHER_CATEGORIES: rows.append([InlineKeyboardButton(text=t, callback_data=v)])
    markup = InlineKeyboardMarkup(inline_keyboard=rows)
    await message.answer("📚 Qaysi fan bo'yicha dars berasiz?", reply_markup=markup)

@router.callback_query(RegState.category)
async def process_cat(call: CallbackQuery, state: FSMContext):
    cat_text = next((t for t, v in TEACHER_CATEGORIES if v == call.data), call.data)
    await state.update_data(category=cat_text)
    await state.set_state(RegState.experience)
    await call.message.edit_text("⏳ Mutaxassislik bo'yicha necha yillik tajribangiz bor?")
    await call.answer()

@router.message(RegState.experience, F.text)
async def process_exp(message: Message, state: FSMContext):
    exp = message.text
    data = await state.get_data()
    tg_id = message.from_user.id
    
    admin_text = (
        f"👨‍🏫 <b>Yangi o'qituvchi arizasi:</b>\n\n"
        f"👤 Ism: {data['fullname']}\n"
        f"📱 Tel: {data['phone']}\n"
        f"📍 Viloyat: {data.get('region')}\n"
        f"🏙 Tuman: {data.get('district')}\n"
        f"🏫 Maktab: {data.get('school')}\n"
        f"📚 Fan: {data['category']}\n"
        f"⏳ Tajriba: {exp}\n"
        f"🆔 ID: <code>{tg_id}</code>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"adm_app_{tg_id}"),
        InlineKeyboardButton(text="❌ Rad etish", callback_data=f"adm_rej_{tg_id}")
    ]])
    
    for aid in ADMIN_IDS:
        try: await message.bot.send_message(aid, admin_text, reply_markup=kb, parse_mode="HTML")
        except: pass
        
    # Temporary save info to local DB for approval phase
    bio_text = f"Tel: {data['phone']} | {data.get('region')} | {data.get('district')} | {data.get('school')} | {data['category']} | {exp} yillik tajriba"
    execute(
        "INSERT OR REPLACE INTO platform_users (username, full_name, role, is_approved, telegram_id, bio) VALUES (?,?,?,?,?,?)",
        (f"pending_{tg_id}", data['fullname'], "teacher", 0, tg_id, bio_text)
    )
    
    await state.clear()
    await message.answer("✅ <b>Arizangiz muvaffaqiyatli topshirildi!</b>\n\nAdmin tasdiqlashini kuting. Sizga xabar beramiz.", parse_mode="HTML")

# ── ADMIN ACTIONS ───────────────────────────────────────────────────────────
@router.callback_query(F.data.startswith("adm_app_"))
async def admin_approve(call: CallbackQuery):
    tg_id = int(call.data.split("_")[2])
    
    # Update DB to approved
    execute("UPDATE platform_users SET is_approved=1 WHERE telegram_id=?", (tg_id,))
    
    # Inform teacher to set password
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔑 Parol belgilash", callback_data="setup_pass")]])
    try:
        await call.bot.send_message(tg_id, "🎉 <b>Tabriklaymiz! Arizangiz tasdiqlandi.</b>\n\nEndi saytga kirish uchun parol belgilashingiz kerak:", reply_markup=kb, parse_mode="HTML")
        await call.message.edit_text(call.message.text + "\n\n✅ Tasdiqlandi!")
    except:
        await call.answer("O'qituvchiga xabar yuborib bo'lmadi!")
    await call.answer()

@router.callback_query(F.data == "setup_pass")
async def setup_pass_start(call: CallbackQuery, state: FSMContext):
    # Check if teacher exists in pending state
    user = q("SELECT * FROM platform_users WHERE telegram_id=?", (call.from_user.id,), fetch="one")
    if not user: return await call.answer("Xatolik! Foydalanuvchi topilmadi.")
    
    suggested = f"teacher_{call.from_user.id % 10000}"
    await state.update_data(role="teacher", fullname=user['full_name'], username=suggested)
    await state.set_state(RegState.setting_password)
    await call.message.edit_text(f"👤 Sizning loginingiz: <code>{suggested}</code>\n\n🔑 <b>Parol yozing:</b>", parse_mode="HTML")
    await call.answer()

# ── FINISH REGISTRATION (PASSWORD) ──────────────────────────────────────────
@router.message(RegState.setting_password, F.text)
async def finish_reg(message: Message, state: FSMContext):
    password = message.text.strip()
    if len(password) < 5:
        return await message.answer("⚠ Parol juda qisqa. Kamida 5 ta belgi yozing.")
    
    data = await state.get_data()
    from database.supabase_db import db as sdb
    
    pwd_hash = hash_pw(password)
    tg_id = message.from_user.id
    
    try:
        # Save to DBs
        await sdb.add_platform_user(data['username'], data['fullname'], data['role'], pwd_hash, True, telegram_id=tg_id)
        execute(
            "INSERT OR REPLACE INTO platform_users (username, full_name, role, password_hash, is_approved, telegram_id) VALUES (?,?,?,?,?,?)",
            (data['username'], data['fullname'], data['role'], pwd_hash, 1, tg_id)
        )
        
        await message.answer(
            f"🎊 <b>Muvaffaqiyatli ro'yxatdan o'tdingiz!</b>\n\n"
            f"👤 Login: <code>{data['username']}</code>\n"
            f"🔑 Parol: <i>Siz kiritgan parol</i>\n\n"
            f"Endi saytdan pastdagi menyu orqali doimiy foydalanishingiz mumkin:",
            reply_markup=get_main_menu(),
            parse_mode="HTML"
        )
        await state.clear()
    except Exception as e:
        logger.error(f"Reg Error: {e}")
        await message.answer("❌ Saqlashda xatolik yuz berdi. Iltimos qayta urinib ko'ring.")

# ── MAIN MENU HANDLERS ─────────────────────────────────────────────────────
@router.message(F.text == "🌐 Platformaga kirish")
async def enter_platform(message: Message):
    kb = InlineKeyboardMarkup(inline_keyboard=[[
        InlineKeyboardButton(text="🚀 Saytni ochish", web_app=WebAppInfo(url="https://ibrohmwvgmai-filmflowbot.hf.space"))
    ]])
    await message.answer("Platformaga kirish uchun quyidagi tugmani bosing:", reply_markup=kb)

@router.message(F.text == "👤 Hisobim")
async def show_account(message: Message):
    user = q("SELECT * FROM platform_users WHERE telegram_id=?", (message.from_user.id,), fetch="one")
    if not user:
        return await message.answer("Siz hali ro'yxatdan o'tmagansiz. /start bosing.")
    
    role_uz = "O'quvchi" if user['role'] == "student" else "O'qituvchi"
    text = (
        f"👤 <b>Sizning profilingiz:</b>\n\n"
        f"📝 Ism: {user['full_name']}\n"
        f"🆔 Login: <code>{user['username']}</code>\n"
        f"🎭 Rol: {role_uz}\n\n"
        f"💡 <i>Eslatma: Parol xavfsizlik yuzasidan bu yerda ko'rsatilmaydi.</i>"
    )
    await message.answer(text, parse_mode="HTML")
