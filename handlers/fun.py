import random
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton, ReplyKeyboardMarkup, KeyboardButton
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from quiz_data import QUIZ_DB, ENGLISH_LESSONS
import json

router = Router()

class RegistrationStates(StatesGroup):
    waiting_for_name = State()

# --- ROCK PAPER SCISSORS ---
@router.callback_query(F.data == "start_rps_bot")
async def cb_start_rps_bot(callback: CallbackQuery):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [
            InlineKeyboardButton(text="✊ Tosh", callback_data="rps_rock"),
            InlineKeyboardButton(text="✌️ Qaychi", callback_data="rps_scissors"),
            InlineKeyboardButton(text="✋ Qog'oz", callback_data="rps_paper")
        ]
    ])
    await callback.message.edit_text("<b>Tosh-Qaychi-Qog'oz!</b>\n\nBittasini tanlang:", reply_markup=kb, parse_mode="HTML")
    await callback.answer()

@router.callback_query(F.data.startswith("rps_"))
async def cb_rps_move(callback: CallbackQuery):
    user_move = callback.data.split("_")[1]
    moves = ['rock', 'paper', 'scissors']
    bot_move = random.choice(moves)
    emoji = {'rock': '✊', 'paper': '✋', 'scissors': '✌️'}
    
    result = "Durang! 🤝"
    if user_move == bot_move:
        result = "Durang! 🤝"
    elif (user_move == 'rock' and bot_move == 'scissors') or \
         (user_move == 'scissors' and bot_move == 'paper') or \
         (user_move == 'paper' and bot_move == 'rock'):
        result = "Siz yutdingiz! 🎉"
    else:
        result = "Men yutdim! 😈"
        
    text = f"<b>Natija:</b>\n\nSiz: {emoji[user_move]}\nMen: {emoji[bot_move]}\n\n<b>{result}</b>"
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="🔄 Yana o'ynash", callback_data="start_rps_bot")]])
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")
    await callback.answer()

# --- QUIZ ENGINE ---
_user_answered = {}
_quiz_state = {}
_quiz_scores = {}

def quiz_get_question(user_id: int, category: str):
    cat_data = QUIZ_DB.get(category)
    if not cat_data: return None, []
    pool = cat_data["questions"]
    answered = _user_answered.setdefault(user_id, {}).setdefault(category, set())
    available = [i for i in range(len(pool)) if i not in answered]
    if not available: return None, []
    idx = random.choice(available)
    answered.add(idx)
    q = pool[idx]
    opts = q["options"][:]
    random.shuffle(opts)
    return q, opts

def quiz_categories_keyboard():
    cats = list(QUIZ_DB.keys())
    kb = [[InlineKeyboardButton(text=c, callback_data=f"quiz_cat_{i}")] for i, c in enumerate(cats)]
    kb.append([InlineKeyboardButton(text="🇬🇧 Ingliz tili o'rganish", callback_data="eng_learn")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

def quiz_question_keyboard(opts):
    kb = [[InlineKeyboardButton(text=opt, callback_data=f"quiz_ans_{opt[:40]}")] for opt in opts]
    kb.append([InlineKeyboardButton(text="⏭ Keyingi savol", callback_data="quiz_next"),
               InlineKeyboardButton(text="🏠 Menyu", callback_data="quiz_home")])
    return InlineKeyboardMarkup(inline_keyboard=kb)

@router.message(Command("quiz"))
async def cmd_quiz(message: Message):
    uid = message.from_user.id
    score = _quiz_scores.get(uid, {"correct": 0, "total": 0})
    text = (
        "🎯 <b>MEGA QUIZ — Bilim Testi!</b>\n\n"
        f"📊 Sizning natijangiz: <b>{score['correct']}/{score['total']}</b>\n\n"
        "Quyidagi kategoriyalardan birini tanlang:"
    )
    await message.answer(text, parse_mode="HTML", reply_markup=quiz_categories_keyboard())

@router.callback_query(F.data.startswith("quiz_cat_"))
async def cb_quiz_category(callback: CallbackQuery):
    idx = int(callback.data.split("_")[-1])
    cats = list(QUIZ_DB.keys())
    if idx >= len(cats): return await callback.answer("Xato!")
    cat = cats[idx]
    info = QUIZ_DB[cat].get("info", "Ma'lumotlar yaqin orada...")
    text = f"📖 <b>{cat} - DARSLIK</b>\n\n{info}\n\n✅ Tayyor bo'lsangiz, 'Start' tugmasini bosing."
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 BOSHLASH", callback_data=f"start_test_{idx}")],
        [InlineKeyboardButton(text="🏠 Orqaga", callback_data="quiz_home")]
    ])
    await callback.message.edit_text(text, parse_mode="HTML", reply_markup=kb)

@router.callback_query(F.data.startswith("start_test_"))
async def cb_start_test(callback: CallbackQuery):
    uid = callback.from_user.id
    idx = int(callback.data.split("_")[-1])
    cats = list(QUIZ_DB.keys())
    cat = cats[idx]
    _quiz_state[uid] = {"category": cat, "correct_answer": ""}
    q, opts = quiz_get_question(uid, cat)
    if not q: return await callback.answer("Savollar qolmadi!")
    _quiz_state[uid]["correct_answer"] = q["a"]
    await callback.message.edit_text(f"📚 <b>{cat}</b>\n\n❓ {q['q']}", parse_mode="HTML", reply_markup=quiz_question_keyboard(opts))

@router.callback_query(F.data.startswith("quiz_ans_"))
async def cb_quiz_answer(callback: CallbackQuery):
    uid = callback.from_user.id
    answer = callback.data[len("quiz_ans_"):]
    state = _quiz_state.get(uid)
    if not state: return await callback.answer("Testni boshlang: /quiz")
    correct = state.get("correct_answer", "")
    _quiz_scores.setdefault(uid, {"correct": 0, "total": 0})["total"] += 1
    if answer == correct[:40]:
        _quiz_scores[uid]["correct"] += 1
        await callback.answer("To'g'ri! ✅", show_alert=True)
    else:
        await callback.answer(f"Xato! ❌ To'g'ri javob: {correct}", show_alert=True)
    await cb_start_test(callback) # Auto next
