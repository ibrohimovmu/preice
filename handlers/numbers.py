from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.fsm.context import FSMContext
from utils.states import VirtualNumberState
from database.sqlite_db import db
from services.sms_api import SMSManAPI
from config import SMS_API_KEY
import asyncio

router = Router()
number_api = SMSManAPI(SMS_API_KEY)

# SMS-MAN country IDs and labels
COUNTRIES = {
    2:   "🇰🇿 Qozog'iston",
    120: "🇺🇿 O'zbekiston",
    5:   "🇺🇸 AQSH",
    7:   "🇮🇩 Indoneziya",
    10:  "🇻🇳 Vyetnam",
    14:  "🇮🇳 Hindiston",
    8:   "🇵🇭 Filippin",
    132: "🇹🇭 Tailand",
}

TELEGRAM_APP_ID = 3
RUB_TO_SUM = 150  # 1 RUB ≈ 150 so'm (including safety margin)

@router.message(F.text == "📞 Nomer olish")
async def start_number_buy(message: Message, state: FSMContext):
    await state.clear()
    wait_msg = await message.answer("🔄 <b>Narxlar yangilanmoqda...</b>", parse_mode="HTML")
    
    kb_list = []
    found_any = False
    
    for cid, name in COUNTRIES.items():
        try:
            prices = await number_api.get_prices(cid, TELEGRAM_APP_ID)
            if prices and str(TELEGRAM_APP_ID) in prices:
                info = prices[str(TELEGRAM_APP_ID)]
                cost_rub = float(info["cost"])
                count = int(info.get("count", 0))
                if count == 0:
                    continue
                price_sum = int(cost_rub * RUB_TO_SUM * 1.3)
                kb_list.append([InlineKeyboardButton(
                    text=f"{name} — {price_sum:,} so'm ({count} ta)",
                    callback_data=f"buynum_{cid}_{price_sum}"
                )])
                found_any = True
        except Exception as e:
            continue
    
    if not found_any:
        await wait_msg.edit_text("❌ Hozirda raqamlar mavjud emas. Keyinroq urinib ko'ring.")
        return
    
    kb_list.append([InlineKeyboardButton(text="⬅️ Orqaga", callback_data="num_cancel")])
    
    await wait_msg.edit_text(
        "📞 <b>Telegram uchun virtual raqam olish</b>\n\n"
        "Kerakli davlatni tanlang:\n"
        "⚡️ <i>Raqam olganingizdan so'ng, ushbu botga Telegram-kod kelishini kuting.</i>",
        reply_markup=InlineKeyboardMarkup(inline_keyboard=kb_list),
        parse_mode="HTML"
    )
    await state.set_state(VirtualNumberState.country)

@router.callback_query(F.data.startswith("buynum_"))
async def confirm_number_buy(callback: CallbackQuery, state: FSMContext):
    await callback.answer() # ⚡️
    parts = callback.data.split("_")
    cid = int(parts[1])
    price = int(parts[2])
    
    country_name = COUNTRIES.get(cid, f"ID: {cid}")
    await state.update_data(country_id=cid, price=price, country_name=country_name)
    
    text = (
        f"🛍 <b>Buyurtmani tasdiqlang:</b>\n"
        f"━━━━━━━━━━━━━━\n"
        f"🌍 <b>Davlat:</b> {country_name}\n"
        f"📱 <b>Xizmat:</b> Telegram\n"
        f"💰 <b>Narxi:</b> {price:,} so'm\n"
        f"━━━━━━━━━━━━━━\n"
        f"⚠️ <b>Muhim:</b> Raqam olganingizdan keyin 20 daqiqa ichida kod kelmasa, pulingiz qaytariladi."
    )
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Sotib olish", callback_data="num_confirm")],
        [InlineKeyboardButton(text="🔙 Orqaga", callback_data="num_back")],
    ])
    
    await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")
    await state.set_state(VirtualNumberState.confirm)

@router.callback_query(F.data == "num_back")
async def go_back_to_countries(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    await start_number_buy(callback.message, state)

@router.callback_query(F.data == "num_confirm")
async def finalize_number_buy(callback: CallbackQuery, state: FSMContext):
    await callback.answer("Raqam olinmoqda...")
    data = await state.get_data()
    user_id = callback.from_user.id
    user = await db.get_user(user_id)
    
    if not user or user['balance'] < data['price']:
        await callback.answer("❌ Mablag' yetarli emas!", show_alert=True)
        return

    await callback.message.edit_text("⌛️ <b>Raqam olinmoqda, kuting...</b>", parse_mode="HTML")
    
    # Buy number from SMS-MAN
    res = await number_api.buy_number(data['country_id'], TELEGRAM_APP_ID)
    
    if res and "request_id" in res:
        request_id = res["request_id"]
        number = res.get("number", "N/A")
        await db.update_balance(user_id, -data['price'])
        
        text = (
            f"✅ <b>Raqam muvaffaqiyatli olindi!</b>\n\n"
            f"📱 <b>Raqam:</b> <code>+{number}</code>\n"
            f"🌍 <b>Mamlakat:</b> {country_name}\n"
            f"🆔 <b>ID:</b> <code>{request_id}</code>\n\n"
            f"⏳ <b>Telegramga kiriting va SMS kuting...</b>\n\n"
            f"🔔 <i>Kod kelsa pastdagi tugmani bosing. Agar 20 daqiqa ichida kod kelmasa, 'Bekor qilish' tugmasini bosing va pulingiz darhol qaytadi.</i>"
        )
        
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 SMSni tekshirish", callback_data=f"chksms_{request_id}")],
            [InlineKeyboardButton(text="❌ Bekor qilish (Pul qaytadi)", callback_data=f"rejnum_{request_id}")],
        ])
        
        await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")
        await state.update_data(request_id=request_id)
    else:
        # Refund on failure
        await db.update_balance(user_id, data['price'])
        error_msg = ""
        if res and "error_msg" in res:
            error_msg = res["error_msg"]
        else:
            error_msg = "Afsuski, hozirda bu davlatda raqamlar qolmagan."
        
        await callback.message.edit_text(
            f"❌ <b>Xatolik:</b> {error_msg}\n"
            f"💰 Mablag' balansingizga qaytarildi.",
            parse_mode="HTML"
        )
    
    await state.clear()

@router.callback_query(F.data.startswith("chksms_"))
async def check_sms_status(callback: CallbackQuery, state: FSMContext):
    request_id = int(callback.data.split("_")[1])
    
    res = await number_api.get_sms(request_id)
    
    if res and "sms_code" in res and res["sms_code"]:
        await callback.answer("✅ Kod topildi!", show_alert=True)
        sms_code = res["sms_code"]
        text = (
            f"✅ <b>SMS kodi:</b>\n\n"
            f"🔑 Kod: <code>{sms_code}</code>\n\n"
            f"📋 Nusxalash uchun ustiga bosing."
        )
        await callback.message.edit_text(text, parse_mode="HTML")
        # Mark as used
        await number_api.set_status(request_id, "used")
    else:
        await callback.answer("⏳ Kod hali kelmadi...", show_alert=False)
        text = (
            f"⏳ <b>SMS hali kelmadi.</b>\n\n"
            f"🆔 ID: <code>{request_id}</code>\n"
            f"Iltimos, 30-60 soniyadan keyin qayta tekshiring."
        )
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🔄 Qayta tekshirish", callback_data=f"chksms_{request_id}")],
            [InlineKeyboardButton(text="❌ Bekor qilish (Pul qaytadi)", callback_data=f"rejnum_{request_id}")],
        ])
        await callback.message.edit_text(text, reply_markup=kb, parse_mode="HTML")

@router.callback_query(F.data.startswith("rejnum_"))
async def reject_number(callback: CallbackQuery, state: FSMContext):
    await callback.answer("❌ Bekor qilindi", show_alert=False)
    request_id = int(callback.data.split("_")[1])
    
    # In reality, we should refund the user in our DB if SMS-MAN accepts the reject
    # But usually, it's safer to check status first. For now, assume refund process:
    # Actually our logic deducted funds at the start.
    # Let's add refund logic here:
    data = await state.get_data()
    price = data.get('price', 0)
    user_id = callback.from_user.id
    
    await number_api.set_status(request_id, "reject")
    await db.update_balance(user_id, price)
    
    await callback.message.edit_text(
        "❌ <b>Raqam bekor qilindi.</b>\n"
        "💰 Mablag' balansingizga qaytarildi.",
        parse_mode="HTML"
    )
    await state.clear()

@router.callback_query(F.data == "num_cancel")
async def cancel_num_buy(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.clear()
    await callback.message.edit_text("❌ Bekor qilindi.")
