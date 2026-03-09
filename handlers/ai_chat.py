from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from services.ai_service import ai_assistant
import asyncio

router = Router()

class AIState(StatesGroup):
    chatting = State()
    drawing = State()
    recommending = State()


@router.message(F.text == "🤖 AI Yordamchi")
async def ai_menu_trigger(message: Message, state: FSMContext):
    await state.clear()
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 Suhbatni boshlash", callback_data="start_ai_chat")]
    ])
    await message.answer(
        "🤖 <b>Ekotizim AI Yordamchisi</b>\n\n"
        "Men platformaning barcha qismlari (FilmFlow & SMM Bot Creator) bo'yicha mutaxassisman.\n\n"
        "Sizga qanday yordam bera olaman?",
        parse_mode="HTML",
        reply_markup=kb
    )

@router.callback_query(F.data == "start_ai_chat")
async def start_ai_chat(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(AIState.chatting)
    await state.update_data(history=[])
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Suhbatni yakunlash", callback_data="stop_ai_chat")]
    ])
    
    await callback.message.answer(
        "🤖 <b>AI Yordamchi ishga tushdi!</b>\n\n"
        "Menga ixtiyoriy savol berishingiz mumkin. Suhbatni to'xtatish uchun pastdagi tugmani bosing.",
        parse_mode="HTML",
        reply_markup=kb
    )

@router.message(AIState.chatting)
async def handle_ai_message(message: Message, state: FSMContext):
    if message.text and message.text.startswith("/"):
        return # Let other handlers catch commands
    
    user_text = message.text
    data = await state.get_data()
    history = data.get("history", [])
    history.append({"role": "user", "content": user_text})
    
    # Show "typing" status
    wait_msg = await message.answer("🤔...")
    
    full_response = ""
    chunk_count = 0
    
    try:
        async for chunk in ai_assistant.get_streaming_response(history):
            full_response += chunk
            chunk_count += 1
            
            # Edit message every 5 chunks to simulate streaming without spamming API
            if chunk_count % 8 == 0:
                try:
                    await wait_msg.edit_text(full_response + " ▌")
                except: pass
        
        # Final response
        await wait_msg.edit_text(full_response)
        history.append({"role": "assistant", "content": full_response})
        
        # Limit history to last 10 messages to save tokens/memory
        if len(history) > 10:
            history = history[-10:]
            
        await state.update_data(history=history)
        
    except Exception as e:
        await wait_msg.edit_text(f"❌ Xatolik yuz berdi: {str(e)}")

@router.message(F.text == "🎨 AI Rassom")
async def ai_draw_start(message: Message, state: FSMContext):
    await state.set_state(AIState.drawing)
    await message.answer("🎨 <b>Nima chizib beray?</b>\n\n(Masalan: 'Futuristik shahar' yoki 'Batman quyosh botishida')", parse_mode="HTML", reply_markup=InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="❌ Bekor qilish", callback_data="stop_ai_chat")]]))

@router.message(AIState.drawing)
async def process_ai_draw(message: Message, state: FSMContext):
    if message.text == "❌ Bekor qilish":
        await state.clear()
        return await message.answer("Bekor qilindi.")

    status = await message.answer("🤔 <b>Rassom ishlamoqda...</b>", parse_mode="HTML")
    try:
        # Simplified direct URL for speed
        prompt = message.text.replace(" ", "%20")
        img_url = f"https://image.pollinations.ai/prompt/{prompt}?width=1024&height=1024&model=flux&nologo=true"
        await message.answer_photo(photo=img_url, caption=f"🎨 <b>Mening ijodim!</b>\n\nSo'rov: <i>{message.text}</i>", parse_mode="HTML")
        await status.delete()
    except Exception as e:
        await status.edit_text(f"❌ Xatolik: {e}")
    await state.clear()

@router.callback_query(F.data == "stop_ai_chat")
async def stop_ai_chat(callback: CallbackQuery, state: FSMContext):
    await callback.answer("Suhbat yakunlandi")
    await state.clear()
    await callback.message.edit_text("✅ AI bilan suhbat yakunlandi.")
