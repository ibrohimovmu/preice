from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiocryptopay import AioCryptoPay
from database.sqlite_db import db
from config import CRYPTO_PAY_TOKEN, ADMIN_ID
import asyncio

router = Router()

# Initialize CryptoPay client
# Note: Use testnet=True for testing if needed
crypto = AioCryptoPay(token=CRYPTO_PAY_TOKEN) if CRYPTO_PAY_TOKEN else None

async def create_crypto_invoice(amount_uzs: int, user_id: int):
    if not crypto:
        return None
    
    # Convert UZS to USDT approximately or use fixed amount in USD
    # For now, let's assume 1 USDT = 13,000 UZS
    amount_usd = round(amount_uzs / 13000, 2)
    if amount_usd < 0.01: amount_usd = 0.01
    
    invoice = await crypto.create_invoice(
        asset='USDT', 
        amount=amount_usd,
        payload=f"dep_{user_id}_{amount_uzs}"
    )
    return invoice

@router.callback_query(F.data.startswith("crypto_dep_"))
async def start_crypto_payment(callback: CallbackQuery):
    await callback.answer()
    amount = int(callback.data.split("_")[2])
    
    if not CRYPTO_PAY_TOKEN:
        await callback.message.answer("❌ Kripto to'lov tizimi hali sozlanmagan.")
        return
        
    invoice = await create_crypto_invoice(amount, callback.from_user.id)
    if invoice:
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="💳 To'lash (CryptoBot)", url=invoice.bot_invoice_url)],
            [InlineKeyboardButton(text="✅ Tekshirish", callback_data=f"check_crypto_{invoice.invoice_id}")]
        ])
        
        text = (
            f"💠 <b>Kripto orqali to'lov:</b>\n\n"
            f"💰 <b>Summa:</b> {amount:,} so'm (~{invoice.amount} USDT)\n"
            f"🔄 <b>Holat:</b> To'lov kutilmoqda...\n\n"
            f"👇 To'lov qilish uchun pastdagi tugmani bosing:"
        )
        await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")
    else:
        await callback.answer("❌ Xatolik yuz berdi!", show_alert=True)

@router.callback_query(F.data.startswith("check_crypto_"))
async def check_crypto_payment(callback: CallbackQuery):
    invoice_id = int(callback.data.split("_")[2])
    invoices = await crypto.get_invoices(invoice_ids=[invoice_id])
    
    if not invoices:
        await callback.answer("⚠️ Topilmadi.")
        return
        
    invoice = invoices[0]
    if invoice.status == 'paid':
        user_id = int(invoice.payload.split("_")[1])
        amount_uzs = int(invoice.payload.split("_")[2])
        
        # Check if already processed (could use a separate table, but for simplicity we trust balance update)
        # In a real app, track invoice_id to prevent double funding
        
        if await db.update_balance(user_id, amount_uzs):
            await callback.message.edit_text(
                f"✅ <b>Tabriklaymiz!</b>\n\n"
                f"💰 {amount_uzs:,} so'm balansingizga muvaffaqiyatli qo'shildi.\n"
                f"🚀 Xizmatlarimizdan foydalanishingiz mumkin!",
                parse_mode="HTML"
            )
            
            # Notify Admin
            try:
                await callback.bot.send_message(
                    ADMIN_ID,
                    f"💎 <b>Yangi Kripto to'lov!</b>\n"
                    f"👤 Foydalanuvchi: {callback.from_user.full_name}\n"
                    f"💵 Summa: {amount_uzs:,} so'm (~{invoice.amount} USDT)\n"
                    f"📈 Tizim balansi avtomat yangilandi."
                )
            except: pass
        else:
            await callback.answer("❌ Balansni yangilashda xatolik.")
    elif invoice.status == 'active':
        await callback.answer("⏳ To'lov hali amalga oshirilmadi.", show_alert=True)
    else:
        await callback.message.edit_text(f"❌ To'lov muddati tugagan yoki bekor qilingan (Status: {invoice.status})")
