from datetime import datetime, timezone  # текущее время в UTC
from typing import Optional  # пометка, что значение может быть пустым (None)
import sqlite3  # ошибка IntegrityError при двойной брони места

from fastapi import APIRouter, HTTPException, Header  # маршрутизатор, HTTP-ошибка и чтение заголовка запроса
from pydantic import BaseModel, EmailStr, Field  # схема тела запроса, проверка email и ограничений длины

from ..auth import current_user  # проверка сессии
from ..db import db  # открыть соединение с базой

router = APIRouter()  # группа адресов /api/bookings и /api/contacts

class BookingBody(BaseModel):  # тело запроса бронирования
    trip_id: int  # номер рейса
    seat: str = Field(pattern=r"^[1-6][A-F]$")  # место строго вида «цифра 1–6 + буква A–F», например 3B
    passenger_name: str = Field(min_length=2, max_length=100)  # имя пассажира
class ContactBody(BaseModel):  # тело сообщения с формы контактов
    name: str = Field(min_length=2, max_length=80)  # имя отправителя
    email: EmailStr  # почта для ответа
    message: str = Field(min_length=10, max_length=2000)  # текст от 10 до 2000 символов

@router.post("/api/bookings", status_code=201)  # создать бронь
def create_booking(body: BookingBody, authorization: Optional[str]=Header(default=None)):  # рейс, место, имя пассажира и токен
    user = current_user(authorization)  # без входа дальше не идём
    with db() as c:  # открыть базу
        trip = c.execute("SELECT * FROM trips WHERE id=?", (body.trip_id,)).fetchone()  # рейс, который бронируют
        if not trip: raise HTTPException(404,"Рейс не найден")  # такого рейса нет
        try:  # вставка может не пройти, если место уже занято
            cur = c.execute("INSERT INTO bookings(user_id,trip_id,seat,passenger_name,created_at) VALUES(?,?,?,?,?)",  # новая бронь
              (user["id"],body.trip_id,body.seat,body.passenger_name.strip(),datetime.now(timezone.utc).isoformat()))  # чей билет, какой рейс, место, имя, время
        except sqlite3.IntegrityError:  # сработало UNIQUE(trip_id, seat): это место на этом рейсе уже есть
            raise HTTPException(409,"Это место уже занято. Выберите другое")  # 409, клиент попросит выбрать другое место
        booking = c.execute("SELECT * FROM bookings WHERE id=?", (cur.lastrowid,)).fetchone()  # прочитать только что созданную бронь целиком
    return {"booking":dict(booking),"trip":dict(trip),"total":trip["price"]}  # бронь, рейс и сумма (цена билета)

@router.get("/api/bookings")  # билеты текущего пользователя
def my_bookings(authorization: Optional[str]=Header(default=None)):  # нужен токен
    user = current_user(authorization)  # узнать, чей это запрос
    with db() as c:  # открыть базу
        rows = c.execute("""SELECT b.id AS booking_id,b.seat,b.passenger_name,b.created_at,
          t.origin,t.destination,t.date,t.depart,t.arrive,t.carrier,t.transport,t.price,t.currency
          FROM bookings b JOIN trips t ON t.id=b.trip_id WHERE b.user_id=? ORDER BY b.id DESC""",(user["id"],)).fetchall()  # брони этого пользователя вместе с данными рейса, новые сверху
    return [dict(r) for r in rows]  # список словарей для кабинета и страницы бронирования

@router.post("/api/contacts", status_code=201)  # сохранить сообщение с формы контактов
def send_contact(body: ContactBody):  # имя, почта и текст уже проверены
    with db() as c:  # открыть базу
        c.execute("INSERT INTO messages(name,email,message,created_at) VALUES(?,?,?,?)",  # новая строка в messages
          (body.name.strip(),body.email.lower(),body.message.strip(),datetime.now(timezone.utc).isoformat()))  # обрезать пробелы, почту привести к нижнему регистру
    return {"ok":True,"message":"Сообщение сохранено. Спасибо!"}  # текст, который страница покажет пользователю

