import asyncio
from database.supabase_client import supabase
import logging

logger = logging.getLogger(__name__)

async def get_movie(mid):
    if not supabase: return None
    try:
        # Try as is
        res = await asyncio.to_thread(lambda: supabase.table('movies').select('*').eq('id', mid).execute())
        if res.data: return res.data[0]
        
        # Try as int if it's a string digit
        if isinstance(mid, str) and mid.isdigit():
            res = await asyncio.to_thread(lambda: supabase.table('movies').select('*').eq('id', int(mid)).execute())
            if res.data: return res.data[0]
            
        # Try as string if it's an int
        if isinstance(mid, int):
            res = await asyncio.to_thread(lambda: supabase.table('movies').select('*').eq('id', str(mid)).execute())
            if res.data: return res.data[0]
            
        return None
    except Exception as e:
        logger.error(f"get_movie error for {mid}: {e}")
        return None

async def search_movies(query):
    if not supabase: return []
    try:
        import re
        # Clean query but keep it useful
        q = query.strip().lower()
        if not q: return []
            
        # 1. Try direct ID search
        if q.isdigit():
            res = await asyncio.to_thread(lambda: supabase.table('movies').select('*').eq('id', int(q)).execute())
            if res.data: return res.data
            
        words = q.split()
        if not words: return []
        
        # 2. Search by first word or full string
        # Use ils (ilike) for wider base
        res = await asyncio.to_thread(lambda: supabase.table('movies').select('*').ilike('caption', f'%{words[0]}%').order('id', desc=True).limit(50).execute())
        
        results = res.data or []
        
        # 3. If still no results, try searching by the longest word
        if not results and len(words) > 1:
            longest_word = max(words, key=len)
            res = await asyncio.to_thread(lambda: supabase.table('movies').select('*').ilike('caption', f'%{longest_word}%').order('id', desc=True).limit(50).execute())
            results = res.data or []

        # 4. Score and filter
        scored = []
        for m in results:
            caption = (m.get('caption') or "").lower()
            genre = (m.get('genre') or "").lower()
            m_id = str(m.get('id', ''))
            full_text = f"{caption} {genre} {m_id}"
            
            # Simple scoring: how many query words are present?
            matches = sum(1 for word in words if word in full_text)
            if matches > 0:
                scored.append((matches, m))
        
        # Sort by match count descending
        scored.sort(key=lambda x: x[0], reverse=True)
        
        return [item[1] for item in scored[:20]]
    except Exception as e:
        logger.error(f"Search error: {e}")
        return []

async def get_random_movie():
    if not supabase: return None
    try:
        count_res = await asyncio.to_thread(lambda: supabase.table('movies').select('id', count='exact').execute())
        count = count_res.count
        if not count: return None
        
        import random
        offset = random.randint(0, count - 1)
        res = await asyncio.to_thread(lambda: supabase.table('movies').select('*').limit(1).offset(offset).execute())
        return res.data[0] if res.data else None
    except Exception as e:
        logger.error(f"Random movie error: {e}")
        return None

async def delete_movie(mid):
    if not supabase: return False
    try:
        await asyncio.to_thread(lambda: supabase.table('movies').delete().eq('id', mid).execute())
        return True
    except Exception as e:
        logger.error(f"Delete movie error: {e}")
        return False

async def increment_views(mid):
    if not supabase: return
    try:
        # Note: In a production app, use an RPC for atomic increment
        movie = await get_movie(mid)
        if movie:
            views = movie.get('views', 0) + 1
            await asyncio.to_thread(lambda: supabase.table('movies').update({'views': views}).eq('id', mid).execute())
    except: pass
