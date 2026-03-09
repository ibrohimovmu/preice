import re
import json

def md_to_html(text: str) -> str:
    """Converts simple Markdown to HTML for Telegram"""
    if not text: return ""
    # Bold **text** -> <b>text</b>
    text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
    # Italic *text* -> <i>\1</i>
    text = re.sub(r'\*(.*?)\*', r'<i>\1</i>', text)
    # Handle single * for bullet points if they are at start of line
    text = re.sub(r'^[\s]*\*[\s]+', '\u2022 ', text, flags=re.MULTILINE)
    return text

def clean_movie_title(title: str) -> str:
    """Cleans movie title from HTML tags and emojis"""
    if not title: return ""
    first_line = title.split('\n')[0]
    return first_line.replace('<b>','').replace('</b>','').replace('🎬','').replace('📺','').strip()

def safe_json_loads(data, default=None):
    """Safely loads JSON data"""
    if not data: return default
    if isinstance(data, dict): return data
    try:
        return json.loads(data)
    except:
        return default
