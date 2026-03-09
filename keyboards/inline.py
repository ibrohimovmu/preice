from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

def platform_select_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔵 Telegram", callback_data="plat_tg"), InlineKeyboardButton(text="🟣 Instagram", callback_data="plat_ig")],
        [InlineKeyboardButton(text="⚫ TikTok", callback_data="plat_tt"), InlineKeyboardButton(text="🔴 YouTube", callback_data="plat_yt")],
        [InlineKeyboardButton(text="👑 Shaxsiy Baza", callback_data="plat_spec"), InlineKeyboardButton(text="📞 Nomer olish", callback_data="plat_numbers")],
        [InlineKeyboardButton(text="💫 Premium", callback_data="plat_spec"), InlineKeyboardButton(text="🌟 Stars", callback_data="plat_spec")],
        [InlineKeyboardButton(text="🎮 O'yinlar", callback_data="plat_games"), InlineKeyboardButton(text="➡️ Boshqa", callback_data="plat_other")]
    ])

def confirm_order_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ Tasdiqlash", callback_data="order_confirm")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="order_cancel")]
    ])

def deposit_kb(amount: int):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✅ To'ladim", callback_data="deposit_paid")],
        [InlineKeyboardButton(text="❌ Bekor qilish", callback_data="deposit_cancel")]
    ])
def partnership_kb():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚀 Bot Yaratish", callback_data="create_my_bot")],
        [InlineKeyboardButton(text="👨‍💼 Admin bilan bog'lanish", url="https://t.me/ibrohmwv")]
    ])
