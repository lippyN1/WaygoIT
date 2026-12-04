from datetime import datetime, timedelta, timezone  # текущее время и прибавление дней в UTC
from typing import Optional  # пометка, что значение может быть пустым (None)
import secrets  # случайные токены сессий

from fastapi import APIRouter, HTTPException, Header  # маршрутизатор, HTTP-ошибка и чтение заголовка запроса
from pydantic import BaseModel, EmailStr, Field  # схема тела запроса, проверка email и ограничений длины

from ..auth import current_user, password_hash, verify_password  # проверка сессии и работа с паролями
from ..db import db  # открыть соединение с базой

router = APIRouter()  # группа адресов /api/auth/*

class RegisterBody(BaseModel):  # тело запроса регистрации: имя, почта, пароль
    name: str = Field(min_length=2, max_length=80)  # имя от 2 до 80 символов
    email: EmailStr  # почта должна быть похожа на настоящий адрес
    password: str = Field(min_length=8, max_length=128)  # пароль от 8 до 128 символов
class LoginBody(BaseModel):  # тело запроса входа
    email: EmailStr  # почта
    password: str = Field(min_length=8, max_length=128)  # пароль с теми же границами длины

@router.post("/api/auth/register", status_code=201)  # регистрация; 201 значит «запись создана»
def register(body: RegisterBody):  # тело уже проверено моделью RegisterBody
    with db() as c:  # открыть базу
        if c.execute("SELECT id FROM users WHERE email=?", (body.email.lower(),)).fetchone():  # почта в нижнем регистре уже занята
            raise HTTPException(409, "Аккаунт с этой почтой уже существует")  # 409: конфликт, дубликат
        cur = c.execute("INSERT INTO users(name,email,password_hash,created_at) VALUES(?,?,?,?)",  # новая строка пользователя
          (body.name.strip(), body.email.lower(), password_hash(body.password), datetime.now(timezone.utc).isoformat()))  # имя без краевых пробелов, почта, хеш, время
        user_id = cur.lastrowid  # номер только что созданной строки
        token = secrets.token_urlsafe(32)  # случайный токен сессии, безопасный для URL
        c.execute("INSERT INTO sessions VALUES(?,?,?)", (token,user_id,(datetime.now(timezone.utc)+timedelta(days=7)).isoformat()))  # сессия живёт 7 суток
    return {"token":token,"user":{"id":user_id,"name":body.name.strip(),"email":body.email.lower(),"is_admin":False}}  # клиент сохранит токен и данные пользователя; новый аккаунт не админ

@router.post("/api/auth/login")  # вход по почте и паролю
def login(body: LoginBody):  # проверенные почта и пароль
    with db() as c:  # открыть базу
        row = c.execute("SELECT * FROM users WHERE email=?", (body.email.lower(),)).fetchone()  # найти пользователя по почте
        if not row or not verify_password(body.password,row["password_hash"]):  # нет пользователя или пароль не совпал
            raise HTTPException(401, "Неверная почта или пароль")  # одна и та же фраза, чтобы не подсказывать, что именно неверно
        token = secrets.token_urlsafe(32)  # новая сессия
        c.execute("INSERT INTO sessions VALUES(?,?,?)", (token,row["id"],(datetime.now(timezone.utc)+timedelta(days=7)).isoformat()))  # записать токен на 7 дней
    return {"token":token,"user":{"id":row["id"],"name":row["name"],"email":row["email"],"is_admin":bool(row["is_admin"])}}  # токен и профиль, включая признак администратора

@router.get("/api/auth/me")  # кто сейчас вошёл
def me(authorization: Optional[str]=Header(default=None)):  # токен берётся из заголовка Authorization
    return {"user":current_user(authorization)}  # профиль или ошибка 401, если сессии нет

@router.post("/api/auth/logout")  # выход
def logout(authorization: Optional[str]=Header(default=None)):  # тот же заголовок, может отсутствовать
    if authorization and authorization.startswith("Bearer "):  # токен передан
        with db() as c: c.execute("DELETE FROM sessions WHERE token=?", (authorization[7:],))  # удалить эту сессию, остальные устройства не трогаем
    return {"ok":True}  # выход всегда отвечает успехом, даже без токена
