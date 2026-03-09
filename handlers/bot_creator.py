from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from database.sqlite_db import db
from utils.states import WhiteLabelState
from config import BOT_CREATION_PRICE
import asyncio

router = Router()

@router.callback_query(F.data == "create_my_bot")
async def start_bot_creation(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    
    user_id = callback.from_user.id
    user = await db.get_user(user_id)
    
    if user["balance"] < BOT_CREATION_PRICE:
        await callback.message.answer(
            f"❌ <b>Balans yetarli emas!</b>\n\n"
            f"Bot ochish narxi: {BOT_CREATION_PRICE:,} so'm.\n"
            f"Sizning balansingiz: {user['balance']:,} so'm.\n\n"
            f"Iltimos, hisobingizni to'ldiring.",
            parse_mode="HTML"
        )
        return

    text = (
        "🚀 <b>Shaxsiy botingizni yarating!</b>\n\n"
        f"Bot ochish xizmati: <b>{BOT_CREATION_PRICE:,} so'm</b> (balansingizdan yechiladi).\n\n"
        "Biz orqali o'z SMM & SMS botingizni ochishingiz mumkin. Bot sizniki bo'ladi, lekin bizning hamyonbop xizmatlarimizdan foydalanadi.\n\n"
        "<b>Qanday boshlash kerak:</b>\n"
        "1. @BotFather ga kiring.\n"
        "2. <code>/newbot</code> buyrug'ini bering va bot yarating.\n"
        "3. Berilgan <b>API Token</b> nusxasini olib, menga yuboring.\n\n"
        "💡 <i>Bot tayyor bo'lgach, siz o'z ustama narxingizni qo'shishingiz va foyda ko'rishingiz mumkin!</i>"
    )
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="cancel_bot_create")]
    ])
    
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")
    await state.set_state(WhiteLabelState.wait_token)

@router.message(WhiteLabelState.wait_token)
async def process_bot_token(message: Message, state: FSMContext):
    token = message.text.strip()
    user_id = message.from_user.id
    
    # Simple token validation (format check)
    if ":" not in token or len(token) < 40:
        await message.answer("❌ <b>Xato token!</b>\nIltimos, @BotFather bergan to'g'ri tokenni yuboring.", parse_mode="HTML")
        return
    
    user = await db.get_user(user_id)
    if user["balance"] < BOT_CREATION_PRICE:
        await message.answer(f"❌ Balans yetarli emas ({BOT_CREATION_PRICE:,} so'm kerak).")
        await state.clear()
        return

    wait_msg = await message.answer("⌛️ <b>Token tekshirilmoqda...</b>", parse_mode="HTML")
    
    try:
        # Validate with Telegram API
        temp_bot = Bot(token=token)
        me = await temp_bot.get_me()
        await temp_bot.session.close()
        
        # Check if already exists
        exists = await db.check_bot_exists(token)
        if exists:
            await wait_msg.edit_text("❌ <b>Bu bot allaqachon ro'yxatdan o'tgan!</b>", parse_mode="HTML")
            await state.clear()
            return
        
        # Deduct balance
        if await db.update_balance(user_id, -BOT_CREATION_PRICE):
            # Save to DB
            success = await db.add_bot_token(user_id, token, me.username)
            if success:
                await wait_msg.edit_text(
                    f"✅ <b>Tabriklaymiz! Botingiz muvaffaqiyatli ulandi.</b>\n\n"
                    f"🤖 Bot: @{me.username}\n"
                    f"👤 Name: {me.first_name}\n"
                    f"💰 To'lov: {BOT_CREATION_PRICE:,} so'm (balansdan yechildi)\n\n"
                    f"🚀 <b>Bot 1-2 daqiqada ishga tushari.</b>\n"
                    f"Siz bot adminisiz, narxlarni o'zgartirish uchun tez kunda yangi menyu qo'shiladi!",
                    parse_mode="HTML"
                )
            else:
                await db.update_balance(user_id, BOT_CREATION_PRICE) # Refund
                await wait_msg.edit_text("❌ <b>Xatolik:</b> Ma'lumotlar bazasiga saqlashda xato yuz berdi.")
        else:
            await wait_msg.edit_text("❌ Balansni yechishda xatolik!")
            
    except Exception as e:
        await wait_msg.edit_text(f"❌ <b>Xato:</b> Token noto'g'ri yoki bot o'chirilgan.\n({str(e)})")
    
    await state.clear()

@router.callback_query(F.data == "cancel_bot_create")
async def cancel_bot_create(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    await callback.message.edit_text("❌ Bekor qilindi.")
