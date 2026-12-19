from typing import Optional

from fastapi import APIRouter, Header

from ..auth import admin_user
from ..db import db

router = APIRouter()

@router.get("/api/admin/overview")
def admin_overview(authorization: Optional[str] = Header(default=None)):
    admin = admin_user(authorization)
    with db() as c:
        users = [
            {"id": r["id"], "name": r["name"], "email": r["email"], "created_at": r["created_at"], "is_admin": bool(r["is_admin"])}
            for r in c.execute("SELECT id, name, email, created_at, is_admin FROM users ORDER BY id").fetchall()
        ]
        bookings = [
            dict(r)
            for r in c.execute(
                """SELECT b.id AS booking_id, u.email, t.origin, t.destination, t.date, b.seat, t.price
                   FROM bookings b
                   JOIN users u ON u.id = b.user_id
                   JOIN trips t ON t.id = b.trip_id
                   ORDER BY b.id DESC"""
            ).fetchall()
        ]
        messages = [dict(r) for r in c.execute("SELECT id, name, email, message, created_at FROM messages ORDER BY id DESC").fetchall()]
        trips = [dict(r) for r in c.execute("SELECT * FROM trips ORDER BY id").fetchall()]
        sessions_count = c.execute("SELECT COUNT(*) FROM sessions").fetchone()[0]

    stats = {
        "users": len(users),
        "bookings": len(bookings),
        "messages": len(messages),
        "trips": len(trips),
    }
    tables_list = [
        {"name": "users", "rows": len(users)},
        {"name": "sessions", "rows": sessions_count},
        {"name": "trips", "rows": len(trips)},
        {"name": "bookings", "rows": len(bookings)},
        {"name": "messages", "rows": len(messages)},
    ]
    return {
        "admin": admin,
        "stats": stats,
        "counts": {**stats, "sessions": sessions_count},
        "users": users,
        "bookings": bookings,
        "messages": messages,
        "trips": trips,
        "tables": tables_list,
    }
