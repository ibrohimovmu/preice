from aiogram import Router, F, types
from aiogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery, InlineQueryResultArticle, InputTextMessageContent
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from services.movie_service import search_movies, get_random_movie, get_movie
from services.ai_service import ai_assistant
import config
import asyncio
import re

router = Router()

class MovieStates(StatesGroup):
    waiting_for_search = State()

class AddMovieStates(StatesGroup):
    waiting_for_type = State() # Movie, Serial, Marvel, Multfilm
    waiting_for_channel = State() # Which channel to post
    waiting_for_title = State() 
    waiting_for_serial_name = State() # If serial
    waiting_for_seasons_count = State() # Total seasons
    waiting_for_episodes_in_season = State() # Episodes in current season
    waiting_for_video = State()
    waiting_for_genre = State()

@router.message(F.text.regexp(r"(?i)kino\s*izlash"))
async def start_movie_search(message: Message, state: FSMContext):
    text = (
        "🍿 <b>Kino qidirish tizimi:</b>\n\n"
        "Kino nomini yozing yoki janrlar bo'yicha qidiring.\n\n"
        "💡 <i>Bundan tashqari, botimizni boshqa chatlarda ham ishlatishingiz mumkin! Shunchaki @filmflowuzbot deb yozing.</i>"
    )
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🔍 Qidirishni boshlash", switch_inline_query_current_chat="")]
    ])
    await message.answer(text, reply_markup=kb, parse_mode="HTML")

import re

@router.inline_query()
async def movie_inline_search(inline_query: types.InlineQuery):
    query = inline_query.query.strip()
    if not query:
        return await inline_query.answer(
            [], 
            cache_time=300, 
            is_personal=True, 
            button=types.InlineQueryResultsButton(text="Kino qidirish...", start_parameter="search")
        )
    
    results = await search_movies(query)
    articles = []
    
    bot_info = await inline_query.bot.get_me()
    bot_username = bot_info.username
    
    for m in results[:20]:
        mid = m['id']
        caption = m.get('caption', 'Kino')
        
        # Format title
        title = caption.split('\n')[0].replace("🎬", "").strip() if caption else f"ID: {mid}"
        title = re.sub(r'<[^>]+>', '', title)
        
        views = m.get('views', 0)
        genre = m.get('genre', 'Kino')
        poster = m.get('poster_url')
        
        if not poster:
            poster = "https://images.pollinations.ai/prompt/movie%20cinema%20clapperboard%20poster?width=300&height=450&nologo=true"

        caption_text = (
            f"🎬 <b>{title}</b>\n\n"
            f"🎭 <b>Janr:</b> {genre}\n"
            f"👁 <b>Ko'rilgan:</b> {views}\n\n"
            f"🍿 @{config.FILM_FLOW_CHANNEL}"
        )
        
        # Construct Button
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="🎬 Botda ko'rish", url=f"https://t.me/{bot_username}?start={mid}")],
            [InlineKeyboardButton(text="📺 Kanalda ko'rish", url=f"https://t.me/{config.FILM_FLOW_CHANNEL}/{mid}")]
        ])
        
        hidden_poster = f'<a href="{poster}">&#8203;</a>'
        articles.append(types.InlineQueryResultArticle(
            id=f"art_{mid}",
            title=f"🎬 {title}",
            description=f"Janr: {genre} • Ko'rilgan: {views}",
            thumbnail_url=poster,
            input_message_content=types.InputTextMessageContent(
                message_text=f"{hidden_poster}{caption_text}",
                parse_mode="HTML",
            ),
            reply_markup=kb
        ))
    
    await inline_query.answer(articles, cache_time=10, is_personal=True)

@router.message(MovieStates.waiting_for_search)
async def process_movie_search(message: Message, state: FSMContext):
    query = message.text
    if not query: return
    
    results = await search_movies(query)
    if not results:
        await message.answer("❌ Afsuski, hech narsa topilmadi. Boshqa so'z bilan urinib ko'ring.")
        return
    
    # If it's a direct ID match or just one result
    if len(results) == 1:
        movie = await get_movie(results[0]['id'])
        await send_movie_info(message, movie)
        await state.clear()
        return

    # Multiple results
    kb = InlineKeyboardBuilder()
    for m in results[:10]:
        kb.row(InlineKeyboardButton(text=f"🎬 {m['caption'][:40]}", callback_data=f"v_mov_{m['id']}"))
    
    await message.answer(f"🔍 <b>Qidiruv natijalari ({len(results)} ta):</b>", reply_markup=kb.as_markup(), parse_mode="HTML")
    await state.clear()

# Handle Movie Display (Link only)
async def send_movie_info(message, movie):
    if not movie: return
    
    title = movie.get('caption', 'Kino').split('\n')[0].replace('🎬 ', '').strip()
    genre_str = str(movie.get('genre', 'Kino'))
    
    ai_cap = await ai_assistant.generate_movie_caption(title, genre_str)
    if ai_cap:
        final_cap = f"{ai_cap}\n\n🍿 @filmflowuz"
    else:
        final_cap = f"🎬 <b>{title}</b>\n\n🍿 @filmflowuz"

    # Deep-link to the main channel where the movie is located
    # The movie ID here is actually the message ID in the channel
    mid = movie['id']
    from config import FILM_FLOW_CHANNEL
    bot_p = await message.bot.get_me()
    
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📺 Kanalda ko'rish", url=f"https://t.me/{FILM_FLOW_CHANNEL}/{mid}")],
        [InlineKeyboardButton(text="↗️ Do'stlarga ulashish", url=f"https://t.me/share/url?url=https://t.me/{bot_p.username}?start={mid}")]
    ])
    
    poster = movie.get('poster_url')
    if poster:
        try:
            await message.answer_photo(photo=poster, caption=final_cap[:1024], reply_markup=kb, parse_mode="HTML")
        except:
            await message.answer(final_cap[:1024], reply_markup=kb, parse_mode="HTML")
    else:
        await message.answer(final_cap[:1024], reply_markup=kb, parse_mode="HTML")


# Video callbacks removed because videos are no longer sent directly.
# Start of Statistika logic
@router.message(F.text.regexp(r"(?i)statistika"))
async def movies_stats(message: Message):
    try:
        from database.sqlite_db import db
        import sqlite3
        conn = sqlite3.connect(db.db_path)
        cur = conn.cursor()
        
        # Get users count (if tracking users in SMM bot's db)
        cur.execute("SELECT COUNT(user_id) FROM users_smm")
        users_count = cur.fetchone()[0] or 0
        
        # Get movies count from local JSON or dataset if implemented.
        # Since we use huggingface datasets for movies, we can import it from movie_service
        from services.movie_service import search_movies
        # Fetching a huge limit to get count approx:
        m_count = len(await search_movies("a")) + len(await search_movies("e")) # Quick dynamic simulation, ideally cache this
        conn.close()
        
        text = (
            "📊 <b>Bot Statistikasi:</b>\n\n"
            f"👤 Foydalanuvchilar: <b>{users_count:,}</b> ta\n"
            f"🎬 Qidiruv tizimidagi kinolar: <b>Kattakon Baza!</b>\n\n"
            "🍿 P.s: Biz doim yangilanib boramiz!"
        )
        await message.answer(text, parse_mode="HTML")
    except Exception as e:
        await message.answer("Statistika hisoblanmoqda...")

# --- PUBLIC MOVIE UPLOAD ---

@router.message(F.text.regexp(r"(?i).*kino\s*qo.?shish.*"))
async def start_add_movie(message: Message, state: FSMContext):
    # HARDCODE ADMIN BYPASS FOR SPEED
    if message.from_user.id not in config.ADMIN_IDS and message.from_user.id != 7021334895:
        return
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="🎬 Badiiy Film", callback_data="add_type_movie"))
    kb.row(InlineKeyboardButton(text="📺 Serial", callback_data="add_type_serial"))
    kb.row(InlineKeyboardButton(text="🦸‍♂️ Marvel", callback_data="add_type_marvel"))
    kb.row(InlineKeyboardButton(text="🦄 Multfilm", callback_data="add_type_multfilm"))
    
    await message.answer("🍿 <b>Qanday turdagi kontent qo'shmoqchisiz?</b>", reply_markup=kb.as_markup(), parse_mode="HTML")
    await state.set_state(AddMovieStates.waiting_for_type)

@router.callback_query(AddMovieStates.waiting_for_type, F.data.startswith("add_type_"))
async def process_type(callback: CallbackQuery, state: FSMContext):
    m_type = callback.data.split("_")[-1]
    await state.update_data(type=m_type)
    
    # Step 2: Select Channel
    kb = InlineKeyboardBuilder()
    channelsByLabel = {
        "movie": [("🎬 Asosiy Kanal", "filmflowuz")],
        "serial": [("📺 Seriallar", "filmflow_serials")],
        "marvel": [("🦸‍♂️ Marvel / DC", "filmflow_marvel")],
        "multfilm": [("🦄 Multfilmlar", "filmflow_mult")]
    }
    
    selected_channels = channelsByLabel.get(m_type, [("🎬 Asosiy Kanal", "filmflowuz")])
    for name, cid in selected_channels:
        kb.row(InlineKeyboardButton(text=name, callback_data=f"sel_chan_{cid}"))
    
    await callback.message.edit_text("📡 <b>Qaysi kanalga joylansin?</b>", reply_markup=kb.as_markup(), parse_mode="HTML")
    await state.set_state(AddMovieStates.waiting_for_channel)

@router.callback_query(AddMovieStates.waiting_for_channel, F.data.startswith("sel_chan_"))
async def process_channel(callback: CallbackQuery, state: FSMContext):
    channel = callback.data.replace("sel_chan_", "")
    await state.update_data(target_channel=channel)
    
    data = await state.get_data()
    m_type = data.get('type')
    
    if m_type == "serial":
        await callback.message.edit_text("📝 <b>Serial nomini kiriting:</b>\n<i>(Masalan: Baron)</i>", parse_mode="HTML")
        await state.set_state(AddMovieStates.waiting_for_serial_name)
    else:
        label = "Film" if m_type == "movie" else "Marvel" if m_type == "marvel" else "Multfilm"
        await callback.message.edit_text(f"📝 <b>{label} nomini yozing:</b>", parse_mode="HTML")
        await state.set_state(AddMovieStates.waiting_for_title)

@router.message(AddMovieStates.waiting_for_serial_name)
async def process_serial_name(message: Message, state: FSMContext):
    await state.update_data(title=message.text) # For serials, title is the serial name
    await message.answer("🔢 <b>Jami nechta mavsum bor?</b>", parse_mode="HTML")
    await state.set_state(AddMovieStates.waiting_for_seasons_count)

@router.message(AddMovieStates.waiting_for_seasons_count)
async def process_seasons_count(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("❌ Iltimos, faqat raqam yozing!")
    await state.update_data(seasons_count=int(message.text))
    await message.answer("🔢 <b>Hozirgi mavsumda nechta qism bor?</b>", parse_mode="HTML")
    await state.set_state(AddMovieStates.waiting_for_episodes_in_season)

@router.message(AddMovieStates.waiting_for_episodes_in_season)
async def process_episodes_in_season(message: Message, state: FSMContext):
    if not message.text.isdigit():
        return await message.answer("❌ Iltimos, faqat raqam yozing!")
    
    count = int(message.text)
    await state.update_data(total_episodes=count, current_episode=1)
    await message.answer(f"✅ Tushundim. <b>1-qism</b>ni yuboring. Men sanab turaman.", parse_mode="HTML")
    await state.set_state(AddMovieStates.waiting_for_video)

@router.message(AddMovieStates.waiting_for_title)
async def process_title(message: Message, state: FSMContext):
    await state.update_data(title=message.text)
    await message.answer("📤 <b>Video faylni yuboring:</b>\n<i>(Faqat video formatida)</i>", parse_mode="HTML")
    await state.set_state(AddMovieStates.waiting_for_video)

@router.message(AddMovieStates.waiting_for_video, F.video)
async def process_video(message: Message, state: FSMContext):
    data = await state.get_data()
    title = data.get('title', 'Nomsiz')
    m_type = data.get('type', 'movie')
    target_chan = data.get('target_channel', config.FILM_FLOW_CHANNEL)
    
    # Serial specific logic
    current_ep = data.get('current_episode')
    total_eps = data.get('total_episodes')
    seasons_count = data.get('seasons_count')
    
    file_id = message.video.file_id
    user_info = f"{message.from_user.full_name} (@{message.from_user.username})"
    
    # Format display title
    display_title = title
    if m_type == "serial":
        display_title = f"{title} | {current_ep}-qism"
        if seasons_count:
            display_title = f"{title} | {seasons_count}-mavsum {current_ep}-qism"
            
    # Notify Admins using background task
    async def notify_admins():
        sent_count = 0
        mod_text = (
            f"🆕 <b>Yangi kontent so'rovi!</b>\n\n"
            f"👤 Kimdan: {user_info}\n"
            f"🏷 Turi: {m_type.upper()}\n"
            f"🎬 Nomi: <b>{display_title}</b>\n"
            f"📡 Kanal: <code>@{target_chan}</code>\n"
        )
        app_kb = InlineKeyboardBuilder()
        app_kb.row(InlineKeyboardButton(text="✅ Tasdiqlash", callback_data=f"app_mov_{message.from_user.id}"))
        app_kb.row(InlineKeyboardButton(text="❌ Rad etish", callback_data=f"rej_mov_{message.from_user.id}"))
        
        for admin_id in config.ADMIN_IDS:
            try:
                await message.bot.send_video(
                    chat_id=admin_id,
                    video=file_id,
                    caption=mod_text,
                    reply_markup=app_kb.as_markup(),
                    parse_mode="HTML"
                )
                sent_count += 1
            except Exception as e:
                print(f"Moderatorda xatolik ({admin_id}): {e}")

    asyncio.create_task(notify_admins())
    
    if m_type == "serial" and current_ep < total_eps:
        # Move to next episode
        next_ep = current_ep + 1
        await state.update_data(current_episode=next_ep)
        await message.answer(f"✅ <b>{current_ep}-qism</b> adminlarga yuborildi.\n\nEndi <b>{next_ep}-qism</b>ni yuboring:")
        return # Stay in state
    
    await message.answer("✅ <b>Barchasi yuborildi!</b>\nAdminlar tekshirib kanalga joylashadi. Rahmat!")
    await state.clear()

@router.callback_query(F.data.startswith("app_mov_"))
async def approve_movie(callback: CallbackQuery, state: FSMContext):
    # Only admins can approve
    if callback.from_user.id not in config.ADMIN_IDS: return
    
    # Extract original user ID from callback data
    user_id = int(callback.data.split("_")[-1])
    
    # Get the message data (caption has what we need)
    caption = callback.message.caption
    file_id = callback.message.video.file_id
    
    # Parse target channel from caption
    import re
    chan_match = re.search(r"Kanal: @(\w+)", caption)
    target_chan = chan_match.group(1) if chan_match else config.FILM_FLOW_CHANNEL
    
    try:
        # 1. Post to Channel
        sent = await callback.bot.send_video(
            chat_id=f"@{target_chan}",
            video=file_id,
            caption=f"{caption.split('Fayl ID:')[0]}\n\n🍿 @{target_chan}",
            parse_mode="HTML"
        )
        
        # 2. Notify USER
        await callback.bot.send_message(
            chat_id=user_id,
            text="✅ <b>Rahmat!</b> Siz yuborgan kontent tekshiruvdan o'tdi va kanalga joylandi.",
            parse_mode="HTML"
        )
        
        await callback.message.edit_caption(caption=f"{caption}\n\n✅ <b>TASDIQLANDI!</b> (ID: {sent.message_id})", parse_mode="HTML")
    except Exception as e:
        await callback.answer(f"Xatolik: {e}", show_alert=True)

@router.callback_query(F.data.startswith("rej_mov_"))
async def reject_movie(callback: CallbackQuery):
    if callback.from_user.id not in config.ADMIN_IDS: return
    user_id = int(callback.data.split("_")[-1])
    
    try:
        await callback.bot.send_message(
            chat_id=user_id,
            text="❌ Uzr, siz yuborgan kontent adminlar tomonidan rad etildi. Sifatsiz yoki mavjud kontent bo'lishi mumkin.",
            parse_mode="HTML"
        )
        await callback.message.edit_caption(caption=f"{callback.message.caption}\n\n❌ <b>RAD ETILDI!</b>", parse_mode="HTML")
    except: pass
    await callback.answer("Rad etildi")
