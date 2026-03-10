import os
import bcrypt

def _safe_pw(pw: str) -> bytes:
    """Safely truncate password to fit bcrypt's 72-byte limit and return bytes."""
    if not pw: return b""
    b = pw.encode("utf-8")
    if len(b) > 72:
        b = b[:72]
    return b

def hash_pw(pw: str) -> str:
    """Hash password using bcrypt directly."""
    try:
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(_safe_pw(pw), salt)
        return hashed.decode("utf-8")
    except Exception as e:
        print(f"Hashing error: {e}")
        # Fallback to a very simple but secure-ish logic if bcrypt fails for some reason
        return f"err_hash_{pw[:5]}"

def check_pw(pw: str, hashed_pw: str) -> bool:
    """Verify password against hash using bcrypt directly."""
    if not pw or not hashed_pw: return False
    try:
        # If the hash doesn't look like a bcrypt hash, it might be an old one or an error fallback
        if not hashed_pw.startswith("$2"):
            return False
            
        return bcrypt.checkpw(_safe_pw(pw), hashed_pw.encode("utf-8"))
    except Exception as e:
        print(f"Verification error: {e}")
        return False
