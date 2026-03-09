import time
import secrets
from typing import Dict, Optional

# In-memory store for tokens: token -> {user_id: int, expires_at: float}
_tokens: Dict[str, dict] = {}

TOKEN_EXPIRY = 600  # 10 minutes

def generate_web_token(user_id: int) -> str:
    """Generates a secure, temporary token for web login."""
    # Find and invalidate any existing active tokens for this user
    to_remove = []
    for t, data in _tokens.items():
        if data['user_id'] == user_id:
            to_remove.append(t)
    for t in to_remove:
        del _tokens[t]

    token = secrets.token_urlsafe(32)
    _tokens[token] = {
        'user_id': user_id,
        'expires_at': time.time() + TOKEN_EXPIRY
    }
    return token

def validate_web_token(token: str) -> Optional[int]:
    """Validates a token and returns the user_id if valid."""
    if not token:
        return None
        
    # Cleanup expired tokens periodically during validation
    current_time = time.time()
    expired = [t for t, data in _tokens.items() if data['expires_at'] < current_time]
    for t in expired:
        del _tokens[t]

    data = _tokens.get(token)
    if data and data['expires_at'] >= current_time:
        # One-time use: delete token after successful validation
        del _tokens[token]
        return data['user_id']
        
    return None

# Verification codes for Web -> Bot flow: user_id -> code
_verification_codes: Dict[str, int] = {}

def generate_verification_code(user_id: int) -> str:
    """Generates a random 5-digit code for bot verification."""
    # Find any existing codes and clear them
    to_clear = [c for c, uid in _verification_codes.items() if uid == user_id]
    for c in to_clear: del _verification_codes[c]
    
    code = f"FF-{secrets.randbelow(90000) + 10000}"
    _verification_codes[code] = user_id
    return code

def verify_code(code: str, telegram_user_id: int) -> Optional[int]:
    """Links a Telegram user to a Firebase user via code."""
    if code in _verification_codes:
        uid = _verification_codes[code]
        del _verification_codes[code]
        return uid
    return None
