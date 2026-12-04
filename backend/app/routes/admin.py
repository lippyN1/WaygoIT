from typing import Optional  # пометка, что значение может быть пустым (None)

from fastapi import APIRouter, Header  # маршрутизатор и чтение заголовка запроса

from ..auth import admin_user  # проверка прав администратора
from ..db import db  # открыть соединение с базой

router = APIRouter()  # группа адресов /api/admin/*

@router.get("/api/admin/overview")  # сводка базы для панели администратора
def admin_overview(authorization: Optional[str]=Header(default=None)):  # токен из заголовка
    admin_user(authorization)  # отсечь гостя и обычного пользователя
    with db() as c:  # открыть базу
        users = [dict(r) for r in c.execute("SELECT id,name,email,created_at,is_admin FROM users ORDER BY id DESC LIMIT 500")]  # последние 500 пользователей без хеша пароля
        bookings = [dict(r) for r in c.execute("""SELECT b.id AS booking_id,b.user_id,u.email,b.trip_id,b.seat,b.passenger_name,b.created_at,
            t.origin,t.destination,t.date,t.price,t.transport FROM bookings b JOIN users u ON u.id=b.user_id
            JOIN trips t ON t.id=b.trip_id ORDER BY b.id DESC LIMIT 500""")]  # последние 500 броней с почтой и маршрутом
        messages = [dict(r) for r in c.execute("SELECT id,name,email,message,created_at FROM messages ORDER BY id DESC LIMIT 200")]  # последние 200 сообщений с формы
        trips = [dict(r) for r in c.execute("""SELECT id,origin,destination,origin_code,destination_code,transport,carrier,
            date,depart,arrive,duration,price,currency,badge FROM trips ORDER BY id ASC LIMIT 500""")]  # маршруты по возрастанию номера
        tables = [{"name": r[0], "rows": c.execute(f'SELECT COUNT(*) FROM "{r[0]}"').fetchone()[0]}  # имя таблицы и число строк в ней
                  for r in c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]  # все пользовательские таблицы, без служебных sqlite_
        stats = {"users": c.execute("SELECT COUNT(*) FROM users").fetchone()[0],  # сколько пользователей всего
                 "bookings": c.execute("SELECT COUNT(*) FROM bookings").fetchone()[0],  # сколько броней
                 "messages": c.execute("SELECT COUNT(*) FROM messages").fetchone()[0],  # сколько сообщений
                 "trips": c.execute("SELECT COUNT(*) FROM trips").fetchone()[0]}  # сколько рейсов
    # В ответ не попадают хеши паролей и токены сессий.
    return {"stats": stats, "users": users, "bookings": bookings, "messages": messages, "trips": trips, "tables": tables}  # всё, что рисует вкладки админ-панели
