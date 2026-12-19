from datetime import datetime, timedelta, timezone
from typing import Optional
import secrets

from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel, EmailStr, Field, field_validator

from ..auth import current_user, hash_token, password_hash, verify_password
from ..db import db

router = APIRouter()

class RegisterBody(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Имя должно содержать минимум 2 символа без учёта пробелов")
        return cleaned

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v.strip()) < 8:
            raise ValueError("Пароль должен содержать минимум 8 символов без учёта пробелов")
        return v

class LoginBody(BaseModel):
    email: str = Field(min_length=3, max_length=120)
    password: str = Field(min_length=8, max_length=128)

class ChangePasswordBody(BaseModel):
    old_password: str = Field(min_length=8, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        if len(v.strip()) < 8:
            raise ValueError("Новый пароль должен содержать минимум 8 символов без учёта пробелов")
        return v

@router.post("/api/auth/register", status_code=201)
def register(body: RegisterBody):
    with db() as c:
        if c.execute("SELECT id FROM users WHERE email=?", (body.email.lower(),)).fetchone():
            raise HTTPException(409, "Аккаунт с этой почтой уже существует")
        cur = c.execute(
            "INSERT INTO users(name,email,password_hash,created_at) VALUES(?,?,?,?)",
            (body.name, body.email.lower(), password_hash(body.password), datetime.now(timezone.utc).isoformat()),
        )
        user_id = cur.lastrowid
        token = secrets.token_urlsafe(32)
        c.execute(
            "INSERT INTO sessions VALUES(?,?,?)",
            (hash_token(token), user_id, (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()),
        )
    return {"token": token, "user": {"id": user_id, "name": body.name, "email": body.email.lower(), "is_admin": False}}

@router.post("/api/auth/login")
def login(body: LoginBody):
    with db() as c:
        row = c.execute("SELECT * FROM users WHERE email=?", (body.email.strip().lower(),)).fetchone()
        if not row or not verify_password(body.password, row["password_hash"]):
            raise HTTPException(401, "Неверная почта или пароль")
        token = secrets.token_urlsafe(32)
        c.execute(
            "INSERT INTO sessions VALUES(?,?,?)",
            (hash_token(token), row["id"], (datetime.now(timezone.utc) + timedelta(days=7)).isoformat()),
        )
    return {"token": token, "user": {"id": row["id"], "name": row["name"], "email": row["email"], "is_admin": bool(row["is_admin"])}}

@router.get("/api/auth/me")
def me(authorization: Optional[str] = Header(default=None)):
    return {"user": current_user(authorization)}

@router.post("/api/auth/logout")
def logout(authorization: Optional[str] = Header(default=None)):
    if authorization and authorization.startswith("Bearer "):
        raw_token = authorization[7:]
        if raw_token:
            with db() as c:
                c.execute("DELETE FROM sessions WHERE token=?", (hash_token(raw_token),))
    return {"ok": True}

@router.post("/api/auth/logout-all")
def logout_all(authorization: Optional[str] = Header(default=None)):
    user = current_user(authorization)
    with db() as c:
        c.execute("DELETE FROM sessions WHERE user_id=?", (user["id"],))
    return {"ok": True}

@router.post("/api/auth/change-password")
def change_password(body: ChangePasswordBody, authorization: Optional[str] = Header(default=None)):
    user = current_user(authorization)
    with db() as c:
        row = c.execute("SELECT password_hash FROM users WHERE id=?", (user["id"],)).fetchone()
        if not row or not verify_password(body.old_password, row["password_hash"]):
            raise HTTPException(400, "Текущий пароль указан неверно")
        c.execute("UPDATE users SET password_hash=? WHERE id=?", (password_hash(body.new_password), user["id"]))
        c.execute("DELETE FROM sessions WHERE user_id=?", (user["id"],))
    return {"ok": True, "message": "Пароль изменён. Войдите снова с новым паролем"}
