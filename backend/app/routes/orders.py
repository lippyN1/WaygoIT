from datetime import datetime, timezone
from typing import Optional
from zoneinfo import ZoneInfo
import sqlite3

from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel, EmailStr, Field, field_validator

from ..auth import current_user
from ..db import db
from .catalog import build_seat_codes

router = APIRouter()
MSK = ZoneInfo("Europe/Moscow")
MAX_TICKETS_PER_TRIP = 4

def _parse_depart_msk(date_str: str, depart_str: str) -> datetime:
    return datetime.strptime(f"{date_str} {depart_str}", "%Y-%m-%d %H:%M").replace(tzinfo=MSK)

class BookingBody(BaseModel):
    trip_id: int
    seat: str = Field(pattern=r"^[1-9]\d?[A-F]$")
    passenger_name: str = Field(min_length=2, max_length=100)

    @field_validator("passenger_name")
    @classmethod
    def validate_passenger_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Имя пассажира должно содержать минимум 2 символа без учёта пробелов")
        return cleaned

class ContactBody(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    email: EmailStr
    message: str = Field(min_length=10, max_length=2000)

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 2:
            raise ValueError("Имя должно содержать минимум 2 символа без учёта пробелов")
        return cleaned

    @field_validator("message")
    @classmethod
    def validate_message(cls, v: str) -> str:
        cleaned = v.strip()
        if len(cleaned) < 10:
            raise ValueError("Сообщение должно содержать минимум 10 символов без учёта пробелов")
        return cleaned

@router.post("/api/bookings", status_code=201)
def create_booking(body: BookingBody, authorization: Optional[str] = Header(default=None)):
    user = current_user(authorization)
    with db() as c:
        trip = c.execute("SELECT * FROM trips WHERE id=?", (body.trip_id,)).fetchone()
        if not trip:
            raise HTTPException(404, "Рейс не найден")

        depart_dt = _parse_depart_msk(trip["date"], trip["depart"])
        if depart_dt <= datetime.now(MSK):
            raise HTTPException(400, "Нельзя забронировать билет на прошедший или уже отправившийся рейс")

        _, valid_seats = build_seat_codes(trip["transport"], trip["capacity"])
        if body.seat not in valid_seats:
            raise HTTPException(422, f"Место {body.seat} недоступно для этого рейса")

        user_tickets = c.execute(
            "SELECT COUNT(*) FROM bookings WHERE user_id=? AND trip_id=?",
            (user["id"], body.trip_id),
        ).fetchone()[0]
        if user_tickets >= MAX_TICKETS_PER_TRIP:
            raise HTTPException(400, f"Можно забронировать не более {MAX_TICKETS_PER_TRIP} билетов на один рейс")

        try:
            cur = c.execute(
                "INSERT INTO bookings(user_id,trip_id,seat,passenger_name,created_at) VALUES(?,?,?,?,?)",
                (user["id"], body.trip_id, body.seat, body.passenger_name, datetime.now(timezone.utc).isoformat()),
            )
        except sqlite3.IntegrityError:
            raise HTTPException(409, "Это место уже занято. Выберите другое")
        booking = c.execute("SELECT * FROM bookings WHERE id=?", (cur.lastrowid,)).fetchone()
    return {"booking": dict(booking), "trip": dict(trip), "total": trip["price"]}

@router.get("/api/bookings")
def my_bookings(authorization: Optional[str] = Header(default=None)):
    user = current_user(authorization)
    now_msk = datetime.now(MSK)
    with db() as c:
        rows = c.execute(
            """SELECT b.id AS booking_id, b.trip_id, b.seat, b.passenger_name, b.created_at,
                      t.origin, t.destination, t.date, t.depart, t.arrive, t.carrier, t.transport, t.price, t.currency
               FROM bookings b JOIN trips t ON t.id=b.trip_id
               WHERE b.user_id=? ORDER BY b.id DESC""",
            (user["id"],),
        ).fetchall()
    result = []
    for r in rows:
        item = dict(r)
        try:
            item["can_cancel"] = _parse_depart_msk(item["date"], item["depart"]) > now_msk
        except ValueError:
            item["can_cancel"] = False
        result.append(item)
    return result

@router.delete("/api/bookings/{booking_id}")
def cancel_booking(booking_id: int, authorization: Optional[str] = Header(default=None)):
    user = current_user(authorization)
    with db() as c:
        row = c.execute(
            """SELECT b.id, b.user_id, t.date, t.depart
               FROM bookings b JOIN trips t ON t.id=b.trip_id
               WHERE b.id=?""",
            (booking_id,),
        ).fetchone()
        if not row:
            raise HTTPException(404, "Бронирование не найдено")
        if row["user_id"] != user["id"]:
            raise HTTPException(403, "Можно отменить только своё бронирование")
        if _parse_depart_msk(row["date"], row["depart"]) <= datetime.now(MSK):
            raise HTTPException(400, "Отмена невозможна: рейс уже отправился")
        c.execute("DELETE FROM bookings WHERE id=?", (booking_id,))
    return {"ok": True}

@router.post("/api/contacts", status_code=201)
def send_contact(body: ContactBody):
    with db() as c:
        c.execute(
            "INSERT INTO messages(name,email,message,created_at) VALUES(?,?,?,?)",
            (body.name, body.email.lower(), body.message, datetime.now(timezone.utc).isoformat()),
        )
    return {"ok": True, "message": "Сообщение сохранено. Спасибо!"}
