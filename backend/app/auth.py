from datetime import datetime, timezone
from typing import Optional
import hashlib
import hmac
import secrets

from fastapi import HTTPException

from .db import db

def password_hash(password, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 180_000).hex()
    return f"{salt}${digest}"

def verify_password(password, stored):
    try:
        salt, digest = stored.split("$", 1)
        return hmac.compare_digest(password_hash(password, salt).split("$", 1)[1], digest)
    except ValueError:
        return False

def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

def current_user(authorization: Optional[str]):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(401, "Войдите в аккаунт, чтобы продолжить")
    raw_token = authorization[7:]
    if not raw_token:
        raise HTTPException(401, "Войдите в аккаунт, чтобы продолжить")
    token_digest = hash_token(raw_token)
    with db() as c:
        row = c.execute(
            """SELECT users.id, users.name, users.email, users.is_admin FROM users
               JOIN sessions ON sessions.user_id=users.id
               WHERE sessions.token=? AND sessions.expires_at>?""",
            (token_digest, datetime.now(timezone.utc).isoformat()),
        ).fetchone()
    if not row:
        raise HTTPException(401, "Сессия истекла. Войдите снова")
    return dict(row)

def admin_user(authorization: Optional[str]):
    user = current_user(authorization)
    if not bool(user.get("is_admin")):
        raise HTTPException(403, "Доступ только для администратора")
    return user
