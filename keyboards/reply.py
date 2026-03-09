from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, WebAppInfo

def main_menu_kb():
    # Only returning an empty markup or minimal buttons since SMM is removed
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🚀 Platformaga kirish", web_app=WebAppInfo(url="https://ibrohmwvgmai-filmflowbot.hf.space"))]
        ],
        resize_keyboard=True
    )
