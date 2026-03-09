from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from config import ADMIN_IDS
import logging

logger = logging.getLogger(__name__)
router = Router()

# ── Teacher Categories ──────────────────────────────────────────────────────
TEACHER_CATEGORIES = [
    ("🗣 Ingliz tili", "cat_english"),
    ("🔢 Matematika", "cat_math"),
    ("💻 Dasturlash / IT", "cat_it"),
    ("🔬 Fizika", "cat_physics"),
    ("⚗️ Kimyo", "cat_chemistry"),
    ("🧬 Biologiya", "cat_biology"),
    ("📚 Adabiyot / Ona tili", "cat_literature"),
    ("🌍 Tarix / Geografiya", "cat_history"),
    ("🎨 San'at / Musiqa", "cat_art"),
    ("🏃 Sport / Jismoniy tarbiya", "cat_sport"),
    ("📐 Boshqa fan", "cat_other"),
]

CERT_OPTIONS = {
    "default": [
        ("🎓 Oliy ta'lim diplomi", "cert_degree"),
        ("💡 Tajriba (3+ yil)", "cert_exp3"),
        ("✅ Tajriba (1-2 yil)", "cert_exp1"),
        ("📋 Sertifikat yo'q", "cert_none"),
    ],
    "cat_english": [
        ("🏅 IELTS 7.5+", "cert_ielts75"),
        ("🏅 IELTS 6.5-7.0", "cert_ielts65"),
        ("📜 CEFR C1/C2", "cert_cefrc"),
        ("📜 CEFR B2", "cert_cefrb2"),
    ],
    "cat_it": [
        ("🚀 Senior Developer", "cert_senior"),
        ("💻 Middle Developer", "cert_middle"),
        ("🌱 Junior Developer", "cert_junior"),
        ("📜 IT Sertifikati bor", "cert_it_cert"),
    ]
}

# ── FSM States ──────────────────────────────────────────────────────────────
class TeacherRegState(StatesGroup):
    fullname    = State()
    category    = State()
    certificate = State()
    experience  = State()

# ── /start ──────────────────────────────────────────────────────────────────
@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext):
    await state.clear()
    user_id   = message.from_user.id
    full_name = message.from_user.full_name

    # Register user in Supabase
    try:
        from database.supabase_db import db as sdb
        user = await sdb.get_user(user_id)
        if not user:
            await sdb.add_user(user_id, full_name)
    except Exception as e:
        logger.warning(f"User register error: {e}")

    welcome_text = (
        f"👋 <b>Assalomu alaykum, {full_name}!</b>\n\n"
        f"🚀 <b>Precise Ed-Tech Platformasiga xush kelibsiz!</b>\n\n"
        f"Agar o'qituvchi bo'lsangiz, ariza qoldiring — "
        f"tasdiqlangandan so'ng platforma sahifasiga kirish imkoniga ega bo'lasiz."
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="👨‍🏫 O'qituvchi sifatida ariza topshirish", callback_data="apply_teacher")]
    ])
    await message.answer(welcome_text, reply_markup=kb, parse_mode="HTML")

# ── Step 1: Ask fullname ─────────────────────────────────────────────────────
@router.callback_query(F.data == "apply_teacher")
async def apply_teacher(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await callback.message.answer(
        "📝 <b>1-qadam:</b> Ism va familiyangizni to'liq kiriting:",
        parse_mode="HTML"
    )
    await state.set_state(TeacherRegState.fullname)

# ── Step 2: Ask category ─────────────────────────────────────────────────────
@router.message(TeacherRegState.fullname)
async def teacher_fullname(message: Message, state: FSMContext):
    await state.update_data(fullname=message.text.strip())
    
    # Build category keyboard (2 per row)
    rows = []
    for i in range(0, len(TEACHER_CATEGORIES), 2):
        row = []
        for label, data in TEACHER_CATEGORIES[i:i+2]:
            row.append(InlineKeyboardButton(text=label, callback_data=data))
        rows.append(row)
    
    kb = InlineKeyboardMarkup(inline_keyboard=rows)
    await message.answer(
        "📌 <b>2-qadam:</b> Qaysi fan bo'yicha dars berasiz?",
        reply_markup=kb, parse_mode="HTML"
    )
    await state.set_state(TeacherRegState.category)

# ── Step 3: Ask certificates ─────────────────────────────────────────────────
@router.callback_query(TeacherRegState.category, F.data.startswith("cat_"))
async def teacher_category(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    cat_label = next((l for l, d in TEACHER_CATEGORIES if d == callback.data), callback.data)
    await state.update_data(category=cat_label, category_id=callback.data)

    # Pick certificate options based on category
    options = CERT_OPTIONS.get(callback.data, CERT_OPTIONS["default"])
    
    rows = []
    for i in range(0, len(options), 2):
        row = []
        for label, data in options[i:i+2]:
            row.append(InlineKeyboardButton(text=label, callback_data=data))
        rows.append(row)

    kb = InlineKeyboardMarkup(inline_keyboard=rows)
    await callback.message.edit_text(
        f"🏅 <b>3-qadam:</b> Sertifikat yoki darajangizni tanlang:",
        reply_markup=kb, parse_mode="HTML"
    )
    await state.set_state(TeacherRegState.certificate)

# ── Step 4: Ask experience text ──────────────────────────────────────────────
@router.callback_query(TeacherRegState.certificate, F.data.startswith("cert_"))
async def teacher_certificate(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    # Find label in a flattened version of our dict
    all_options = []
    for opts in CERT_OPTIONS.values(): all_options.extend(opts)
    
    cert_label = next((l for l, d in all_options if d == callback.data), callback.data)
    await state.update_data(certificate=cert_label)

    await callback.message.edit_text(
        "✍️ <b>4-qadam (oxirgi):</b>\n\n"
        "O'zingiz haqingizda qisqacha ma'lumot qoldiring:\n"
        "<i>Masalan: 5 yillik tajriba, IELTS 7.5, onlayn dars berish imkoniyati bor...</i>",
        parse_mode="HTML"
    )
    await state.set_state(TeacherRegState.experience)

# ── Step 5: Save to Supabase + notify admins ──────────────────────────────────
@router.message(TeacherRegState.experience)
async def teacher_experience(message: Message, state: FSMContext):
    data      = await state.get_data()
    fullname  = data.get("fullname", "")
    category  = data.get("category", "")
    cert      = data.get("certificate", "")
    experience= message.text.strip()
    tg_id     = message.from_user.id
    uname     = message.from_user.username or ""

    await state.clear()

    try:
        from database.supabase_db import db as sdb
        client = await sdb.get_client()

        # Save to Supabase (UPSERT on telegram_id to handle existing users)
        bio_text = f"Fan: {category} | Sertifikat: {cert} | Tajriba: {experience}"
        
        insert_data = {
            "telegram_id":   tg_id,
            "username":      f"tg_{tg_id}",
            "full_name":     fullname,
            "role":          "teacher",
            "is_approved":   False,
            "bio":           bio_text
        }
        
        try:
            res = await client.table("platform_users").upsert(insert_data, on_conflict="telegram_id").execute()
        except Exception as e:
            # Fallback for old schema
            insert_data.pop("bio", None)
            res = await client.table("platform_users").upsert(insert_data, on_conflict="telegram_id").execute()

        teacher_db_id = res.data[0]["id"] if res.data else "N/A"

        await message.answer(
            "✅ <b>Arizangiz muvaffaqiyatli qabul qilindi!</b>\n\n"
            "Admin tasdiqlashini kuting. Sizga xabar yuboramiz.",
            parse_mode="HTML"
        )

        # Notify admins using background task for speed
        async def notify():
            text = (
                f"👨‍🏫 <b>Yangi o'qituvchi arizasi!</b>\n\n"
                f"👤 Ism: <b>{fullname}</b>\n"
                f"📌 Fan: {category}\n"
                f"🏅 Level/Cert: {cert}\n"
                f"💬 Tajriba: {experience}\n"
                f"🔗 TG: @{uname} (<code>{tg_id}</code>)"
            )
            kb = InlineKeyboardMarkup(inline_keyboard=[[
                InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"approve_{teacher_db_id}_{tg_id}"),
                InlineKeyboardButton(text="❌ Rad etish",  callback_data=f"reject_{teacher_db_id}_{tg_id}")
            ]])
            for aid in ADMIN_IDS:
                try: await message.bot.send_message(aid, text, reply_markup=kb, parse_mode="HTML")
                except: pass
        
        asyncio.create_task(notify())

    except Exception as e:
        err_detail = str(e)
        logger.error(f"Teacher reg error: {err_detail}")
        if message.from_user.id == 7021334895 or message.from_user.id in ADMIN_IDS:
            await message.answer(f"⚠️ <b>DB Error (Debug):</b>\n<code>{err_detail[:400]}</code>", parse_mode="HTML")
        else:
            await message.answer("⚠️ Texnik xatolik (DB). Iltimos, admin @ibrohmwv ga yozing.")

# ── Admin: Approve ────────────────────────────────────────────────────────────
@router.callback_query(F.data.startswith("approve_"))
async def approve_teacher(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        return await callback.answer("❌ Siz admin emassiz!")
    
    parts = callback.data.split("_")
    teacher_db_id = parts[1]
    tg_id         = int(parts[2])

    try:
        from database.supabase_db import db as sdb
        import secrets, string
        client = await sdb.get_client()

        # Generate username + password
        username = f"teacher_{tg_id}"
        password = "".join(secrets.choice(string.ascii_letters + string.digits) for _ in range(10))

        from passlib.context import CryptContext
        pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
        hashed  = pwd_ctx.hash(password[:72])

        await client.table("platform_users").update({
            "is_approved":   True,
            "username":      username,
            "password_hash": hashed
        }).eq("id", teacher_db_id).execute()

        # Notify the teacher
        try:
            await callback.bot.send_message(
                tg_id,
                f"🎉 <b>Tabriklaymiz! Arizangiz tasdiqlandi!</b>\n\n"
                f"Saytga kirish ma'lumotlaringiz:\n"
                f"🔑 Login: <code>{username}</code>\n"
                f"🔒 Parol: <code>{password}</code>\n\n"
                f"🌐 Sayt: https://ibrohmwvgmai-filmflowbot.hf.space",
                parse_mode="HTML"
            )
        except Exception as e:
            logger.warning(f"Teacher notify error: {e}")

        await callback.message.edit_text(
            callback.message.text + "\n\n✅ <b>TASDIQLANDI</b>", parse_mode="HTML"
        )
        await callback.answer("✅ O'qituvchi tasdiqlandi!")

    except Exception as e:
        logger.error(f"Approve error: {e}")
        await callback.answer("❌ Xatolik yuz berdi")

# ── Admin: Reject ─────────────────────────────────────────────────────────────
@router.callback_query(F.data.startswith("reject_"))
async def reject_teacher(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        return await callback.answer("❌ Siz admin emassiz!")
    
    parts = callback.data.split("_")
    teacher_db_id = parts[1]
    tg_id         = int(parts[2])

    try:
        from database.supabase_db import db as sdb
        client = await sdb.get_client()
        await client.table("platform_users").delete().eq("id", teacher_db_id).execute()

        try:
            await callback.bot.send_message(
                tg_id,
                "😔 <b>Afsuski, arizangiz rad etildi.</b>\n\n"
                "Sababini bilish uchun @ibrohmwv ga murojaat qiling.",
                parse_mode="HTML"
            )
        except: pass

        await callback.message.edit_text(
            callback.message.text + "\n\n❌ <b>RAD ETILDI</b>", parse_mode="HTML"
        )
        await callback.answer("❌ Rad etildi")

    except Exception as e:
        logger.error(f"Reject error: {e}")
        await callback.answer("❌ Xatolik")
