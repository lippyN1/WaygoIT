from datetime import datetime
from typing import Optional
from zoneinfo import ZoneInfo

from fastapi import APIRouter, HTTPException

from ..db import db

router = APIRouter()
MSK = ZoneInfo("Europe/Moscow")

def build_seat_codes(transport: str, capacity: int) -> tuple[int, list[str]]:
    cap = max(1, int(capacity or 36))
    letters = "ABCDEF" if transport == "Самолёт" else "ABCD"
    cols = len(letters)
    codes = [f"{i // cols + 1}{letters[i % cols]}" for i in range(cap)]
    return cols, codes

@router.get("/api/trips")
def list_trips(
    origin: Optional[str] = None,
    destination: Optional[str] = None,
    transport: Optional[str] = None,
    date: Optional[str] = None,
    include_past: bool = False,
    sort: str = "price_desc",
):
    with db() as c:
        rows = [dict(r) for r in c.execute("SELECT * FROM trips").fetchall()]

    if not include_past and not date:
        now_str = datetime.now(MSK).strftime("%Y-%m-%d %H:%M")
        rows = [t for t in rows if f"{t['date']} {t['depart']}" > now_str]

    if origin:
        rows = [t for t in rows if origin.lower() in t["origin"].lower()]
    if destination:
        rows = [t for t in rows if destination.lower() in t["destination"].lower()]
    if transport and transport != "Все виды":
        rows = [t for t in rows if t["transport"] == transport]
    if date:
        rows = [t for t in rows if t["date"] == date]

    if sort == "price":
        rows.sort(key=lambda t: t["price"])
    elif sort == "price_desc":
        rows.sort(key=lambda t: t["price"], reverse=True)
    elif sort == "duration":
        rows.sort(key=lambda t: int(t["duration"].split()[0]) if t["duration"].split()[0].isdigit() else 999)
    return rows

@router.get("/api/trips/{trip_id}")
def get_trip(trip_id: int):
    with db() as c:
        row = c.execute("SELECT * FROM trips WHERE id=?", (trip_id,)).fetchone()
    if not row:
        raise HTTPException(404, "Рейс не найден")
    return dict(row)

@router.get("/api/trips/{trip_id}/seats")
def seats(trip_id: int):
    with db() as c:
        trip = c.execute("SELECT id, transport, capacity FROM trips WHERE id=?", (trip_id,)).fetchone()
        if not trip:
            raise HTTPException(404, "Рейс не найден")
        occupied = {r["seat"] for r in c.execute("SELECT seat FROM bookings WHERE trip_id=?", (trip_id,))}

    cols, codes = build_seat_codes(trip["transport"], trip["capacity"])
    return {
        "trip_id": trip_id,
        "capacity": len(codes),
        "columns": cols,
        "seats": [{"seat": code, "occupied": code in occupied} for code in codes],
    }
