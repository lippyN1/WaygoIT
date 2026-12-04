from datetime import datetime, timezone  # текущее время в UTC
from typing import Optional  # пометка, что значение может быть пустым (None)
import hashlib, hmac, secrets  # хеш пароля, безопасное сравнение, случайная соль

from fastapi import HTTPException  # HTTP-ошибка с кодом

from .db import db  # открыть соединение с базой

def password_hash(password, salt=None):  # превратить пароль в строку, которую можно хранить в базе
    salt = salt or secrets.token_hex(16)  # если соль не передана — сгенерировать 16 случайных байт в виде hex
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 180_000).hex()  # 180 тысяч раундов SHA-256: медленно для подбора пароля
    return f"{salt}${digest}"  # хранить соль и хеш вместе, разделитель — знак $

def verify_password(password, stored):  # сверить введённый пароль с тем, что лежит в базе
    try:  # если формат строки сломан, не падать с ошибкой сервера
        salt, digest = stored.split("$",1)  # отделить соль от хеша по первому $
        return hmac.compare_digest(password_hash(password, salt).split("$",1)[1], digest)  # заново посчитать хеш с той же солью и сравнить без утечки по времени
    except ValueError: return False  # в строке нет $ — пароль считаем неверным

def current_user(authorization: Optional[str]):  # по заголовку Authorization найти вошедшего пользователя
    if not authorization or not authorization.startswith("Bearer "):  # заголовка нет или это не схема Bearer
        raise HTTPException(401, "Войдите в аккаунт, чтобы продолжить")  # 401: нужна авторизация
    token = authorization[7:]  # отрезать «Bearer » — остаются 7 символов префикса, дальше сам токен
    with db() as c:  # открыть базу
        row = c.execute("""SELECT users.id, users.name, users.email, users.is_admin FROM users
          JOIN sessions ON sessions.user_id=users.id WHERE sessions.token=? AND sessions.expires_at>?""",  # пользователь только если токен есть и срок сессии ещё не вышел
          (token, datetime.now(timezone.utc).isoformat())).fetchone()  # подставить токен и текущее время UTC
    if not row: raise HTTPException(401, "Сессия истекла. Войдите снова")  # токен неизвестен или просрочен
    return dict(row)  # id, имя, почта и флаг администратора

def admin_user(authorization: Optional[str]):  # тот же вход, но только для администратора
    user = current_user(authorization)  # обычная проверка сессии
    if not bool(user.get("is_admin")):  # флаг не равен истине
        raise HTTPException(403, "Доступ только для администратора")  # 403: вошли, но прав нет
    return user  # админ подтверждён
