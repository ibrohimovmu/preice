# -*- coding: utf-8 -*-
"""
ADMIN BOT HANDLER — SMM Bot + ED-TECH Teacher Approval
Supports: Admin bot (TOKEN), Film bot (FILMFLOW_TOKEN)
"""

from aiogram import Router, F, Bot
from aiogram.types import (
    Message, CallbackQuery, ReplyKeyboardMarkup, KeyboardButton,
    InlineKeyboardMarkup, InlineKeyboardButton
)
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup

from database.sqlite_db import db
from config import ADMIN_ID, ADMIN_IDS

import sqlite3
import os
import json
import aiohttp
import asyncio
import logging

logger = logging.getLogger(__name__)

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../data/smm_bot.db")

router = Router()


# ─── TEACHER APPROVAL (ED-TECH Admin Bot) ──────────────────────────────────
@router.message(Command("pending"))
async def cmd_pending_teachers(message: Message):
    """Show unapproved teachers to admins"""
    if message.from_user.id not in ADMIN_IDS:
        await message.answer("❌ Siz admin emassiz!")
        return

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    teachers = conn.execute(
        "SELECT id, username, full_name, created_at FROM platform_users WHERE role = 'teacher' AND is_approved = 0"
    ).fetchall()
    conn.close()

    if not teachers:
        await message.answer(
            "✅ <b>Barcha o'qituvchilar allaqachon tasdiqlanган!</b>\n"
            "Hozirda tasodiqlanmagan o'qituvchilar yo'q.",
            parse_mode="HTML"
        )
        return

    await message.answer(
        f"📋 <b>Tasodiqlanmagan o'qituvchilar:</b> {len(teachers)} ta\n\n"
        f"<i>Har bir o'qituvchi uchun tugmalarni bosing.</i>",
        parse_mode="HTML"
    )

    for t in teachers:
        text = (
            f"👤 <b>{t['full_name']}</b>\n"
            f"🔑 Username: <code>{t['username']}</code>\n"
            f"🆔 ID: {t['id']}\n"
            f"📅 Ro'yxatdan o'tgan: {str(t['created_at'])[:10]}"
        )
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"approve_teacher_{t['id']}"),
                InlineKeyboardButton(text="❌ Rad etish", callback_data=f"reject_teacher_{t['id']}")
            ]
        ])
        await message.answer(text, reply_markup=kb, parse_mode="HTML")


@router.callback_query(F.data.startswith("approve_teacher_"))
async def approve_teacher(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("❌ Siz admin emassiz!")
        return

    teacher_id = int(callback.data.split("_")[2])

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    teacher = conn.execute("SELECT * FROM platform_users WHERE id = ?", (teacher_id,)).fetchone()
    
    if teacher:
        import string, random
        from passlib.context import CryptContext
        pwd_ctx = CryptContext(schemes=["bcrypt"], deprecated="auto")
        raw_password = "".join(random.choices(string.ascii_letters + string.digits, k=8))
        pwd_hash = pwd_ctx.hash(raw_password)
        uname = f"teacher_{teacher_id}"
        
        conn.execute("UPDATE platform_users SET is_approved = 1, password_hash = ?, username = ? WHERE id = ?", (pwd_hash, uname, teacher_id))
        conn.commit()

    conn.close()

    if not teacher:
        await callback.answer("Teacher topilmadi!")
        return

    await callback.message.edit_text(
        callback.message.text + "\n\n✅ <b>TASDIQLANDI!</b>",
        parse_mode="HTML"
    )
    await callback.answer("✅ O'qituvchi tasdiqlandi!")

    if teacher['telegram_id']:
        try:
            await callback.bot.send_message(
                teacher['telegram_id'],
                f"🎉 <b>Tabriklaymiz!</b>\n\n"
                f"Sizning O'qituvchi hisobingiz admin tomonidan tasdiqlandi! ✅\n\n"
                f"<b>Saytga kirish ma'lumotlaringiz:</b>\n"
                f"👤 Username: <code>{uname}</code>\n"
                f"🔑 Parol: <code>{raw_password}</code>\n\n"
                f"👉 <b><a href='https://ibrohmwvgmai-filmflowbot.hf.space/auth.html'>Tizimga kirish uchun bosing</a></b>\n"
                f"<i>Iltimos, ushbu ma'lumotlarni yo'qotib qo'ymang!</i>",
                parse_mode="HTML"
            )
        except Exception as e:
            logger.warning(f"Could not notify teacher {teacher_id}: {e}")


@router.callback_query(F.data.startswith("reject_teacher_"))
async def reject_teacher(callback: CallbackQuery):
    if callback.from_user.id not in ADMIN_IDS:
        await callback.answer("❌ Siz admin emassiz!")
        return

    teacher_id = int(callback.data.split("_")[2])

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    teacher = conn.execute("SELECT * FROM platform_users WHERE id = ?", (teacher_id,)).fetchone()
    conn.execute("DELETE FROM platform_users WHERE id = ? AND role = 'teacher'", (teacher_id,))
    conn.commit()
    conn.close()

    await callback.message.edit_text(
        callback.message.text + "\n\n❌ <b>RAD ETILDI va o'chirilди!</b>",
        parse_mode="HTML"
    )
    await callback.answer("❌ O'qituvchi rad etildi!")

    if teacher and teacher['telegram_id']:
        try:
            await callback.bot.send_message(
                teacher['telegram_id'],
                "❌ <b>Afsus!</b>\n\nSizning o'qituvchi so'rovingiz admin tomonidan rad etildi.\n"
                "Qo'shimcha ma'lumot uchun: @ibrohmwv",
                parse_mode="HTML"
            )
        except: pass


@router.message(Command("stats"))
async def cmd_stats(message: Message):
    """Platform statistics"""
    if message.from_user.id not in ADMIN_IDS:
        return

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    users = conn.execute("SELECT COUNT(*) as c FROM platform_users").fetchone()['c']
    teachers = conn.execute("SELECT COUNT(*) as c FROM platform_users WHERE role='teacher' AND is_approved=1").fetchone()['c']
    pending = conn.execute("SELECT COUNT(*) as c FROM platform_users WHERE role='teacher' AND is_approved=0").fetchone()['c']
    students = conn.execute("SELECT COUNT(*) as c FROM platform_users WHERE role='student'").fetchone()['c']
    classes = conn.execute("SELECT COUNT(*) as c FROM platform_classrooms").fetchone()['c']
    lessons = 0
    try:
        lessons = conn.execute("SELECT COUNT(*) as c FROM platform_lessons").fetchone()['c']
    except: pass
    smm_users = 0
    try:
        smm_users = conn.execute("SELECT COUNT(*) as c FROM users_smm").fetchone()['c']
    except: pass
    conn.close()

    text = (
        f"📊 <b>Platform Statistikasi</b>\n\n"
        f"👥 <b>Ed-Tech:</b>\n"
        f"  ┣ Jami foydalanuvchilar: {users}\n"
        f"  ┣ O'qituvchilar (tasdiqlangan): {teachers}\n"
        f"  ┣ Kutayotgan o'qituvchilar: {pending}\n"
        f"  ┣ O'quvchilar: {students}\n"
        f"  ┣ Guruhlar: {classes}\n"
        f"  ┗ Darslar: {lessons}\n\n"
        f"🤖 <b>SMM Bot:</b>\n"
        f"  ┗ Bot foydalanuvchilari: {smm_users}"
    )

    await message.answer(text, parse_mode="HTML")


@router.message(Command("broadcast"))
async def cmd_broadcast(message: Message, command: CommandObject = None):
    """Broadcast to all Ed-Tech users"""
    if message.from_user.id not in ADMIN_IDS:
        return
    if not command or not command.args:
        await message.answer(
            "📢 <b>Ommaviy xabar yuborish:</b>\n\n"
            "<code>/broadcast Sizning xabaringiz shu yerga</code>",
            parse_mode="HTML"
        )
        return

    text = command.args
    conn = sqlite3.connect(DB_PATH)
    users = conn.execute(
        "SELECT telegram_id FROM platform_users WHERE telegram_id IS NOT NULL AND telegram_id != 0"
    ).fetchall()
    conn.close()

    sent = 0
    for row in users:
        try:
            await message.bot.send_message(
                row[0],
                f"📢 <b>Admin xabari:</b>\n\n{text}",
                parse_mode="HTML"
            )
            sent += 1
            await asyncio.sleep(0.05)
        except: pass

    await message.answer(f"✅ Xabar {sent} ta foydalanuvchiga yuborildi!")


# ─── SMM Bot Admin Handlers ─────────────────────────────────────────────────
@router.message(Command("addbal"))
async def admin_add_balance(message: Message, command: CommandObject = None):
    if message.from_user.id != ADMIN_ID:
        return
    if not command or not command.args:
        await message.answer(
            "📌 <b>Foydalanish:</b>\n\n"
            "O'zingizga: <code>/addbal 50000</code>\n"
            "Boshqaga: <code>/addbal 7021334895 50000</code>",
            parse_mode="HTML"
        )
        return

    parts = command.args.strip().split()
    if len(parts) == 1:
        try: amount = int(parts[0])
        except: await message.answer("❌ Raqam kiriting!"); return
        target_id = message.from_user.id
    elif len(parts) == 2:
        try: target_id, amount = int(parts[0]), int(parts[1])
        except: await message.answer("❌ Format: /addbal [id] summa"); return
    else:
        await message.answer("❌ Noto'g'ri format!"); return

    success = await db.update_balance(target_id, amount)
    if success:
        user = await db.get_user(target_id)
        await message.answer(
            f"✅ <b>Balans to'ldirildi!</b>\n"
            f"👤 ID: {target_id}\n"
            f"💰 +{amount:,} so'm\n"
            f"💳 Yangi: {user['balance']:,} so'm",
            parse_mode="HTML"
        )
    else:
        await message.answer("❌ Xatolik yoki foydalanuvchi topilmadi!")


@router.callback_query(F.data.startswith("adm_dep_"))
async def admin_approve_deposit(callback: CallbackQuery):
    parts = callback.data.split("_")
    target_user, amount = int(parts[2]), int(parts[3])
    if await db.update_balance(target_user, amount):
        await callback.message.edit_text(callback.message.text + "\n\n✅ <b>TASDIQLANDI!</b>", parse_mode="HTML")
        try:
            await callback.bot.send_message(target_user, f"✅ <b>To'lov tasdiqlandi!</b>\n+{amount:,} so'm 💰", parse_mode="HTML")
        except: pass
    else:
        await callback.answer("❌ Xatolik!")


@router.callback_query(F.data.startswith("adm_rej_"))
async def admin_reject_deposit(callback: CallbackQuery):
    parts = callback.data.split("_")
    target_user, amount = int(parts[2]), int(parts[3])
    await callback.message.edit_text(callback.message.text + "\n\n❌ <b>RAD ETILDI!</b>", parse_mode="HTML")
    try:
        await callback.bot.send_message(target_user, f"❌ <b>To'lov rad etildi.</b>\nSumma: {amount:,} so'm", parse_mode="HTML")
    except: pass

# Force HF sync 4