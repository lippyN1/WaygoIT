from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo
import sqlite3

from . import config

DB_PATH = config.DB_PATH
MSK = ZoneInfo("Europe/Moscow")

def _future_date(days_ahead: int) -> str:
    return (datetime.now(MSK) + timedelta(days=days_ahead)).strftime("%Y-%m-%d")

def _build_trips():
    future_trips = [
        {"id": 1, "origin": "Москва", "destination": "Санкт-Петербург", "origin_code": "MOW", "destination_code": "LED", "transport": "Самолёт", "carrier": "Nordwind", "depart": "07:15", "arrive": "08:45", "date": _future_date(1), "duration": "1 ч 30 мин", "price": 5890, "currency": "₽", "badge": "Популярное", "color": "violet", "capacity": 36},
        {"id": 2, "origin": "Москва", "destination": "Казань", "origin_code": "MOW", "destination_code": "KZN", "transport": "Самолёт", "carrier": "Smartavia", "depart": "09:20", "arrive": "10:55", "date": _future_date(1), "duration": "1 ч 35 мин", "price": 4290, "currency": "₽", "badge": "Выгодно", "color": "blue", "capacity": 36},
        {"id": 3, "origin": "Санкт-Петербург", "destination": "Калининград", "origin_code": "LED", "destination_code": "KGD", "transport": "Самолёт", "carrier": "Nordwind", "depart": "11:40", "arrive": "13:15", "date": _future_date(2), "duration": "1 ч 35 мин", "price": 6390, "currency": "₽", "badge": "Прямой рейс", "color": "orange", "capacity": 36},
        {"id": 4, "origin": "Москва", "destination": "Сочи", "origin_code": "MOW", "destination_code": "AER", "transport": "Самолёт", "carrier": "Pobeda", "depart": "06:30", "arrive": "10:20", "date": _future_date(2), "duration": "3 ч 50 мин", "price": 7290, "currency": "₽", "badge": "Популярное", "color": "blue", "capacity": 36},
        {"id": 5, "origin": "Казань", "destination": "Москва", "origin_code": "KZN", "destination_code": "MOW", "transport": "Поезд", "carrier": "РЖД", "depart": "20:10", "arrive": "08:30", "date": _future_date(1), "duration": "12 ч 20 мин", "price": 3190, "currency": "₽", "badge": "Ночной поезд", "color": "green", "capacity": 24},
        {"id": 6, "origin": "Москва", "destination": "Нижний Новгород", "origin_code": "MOW", "destination_code": "GOJ", "transport": "Поезд", "carrier": "РЖД", "depart": "08:05", "arrive": "12:10", "date": _future_date(1), "duration": "4 ч 05 мин", "price": 1890, "currency": "₽", "badge": "Быстро", "color": "green", "capacity": 24},
        {"id": 7, "origin": "Санкт-Петербург", "destination": "Москва", "origin_code": "LED", "destination_code": "MOW", "transport": "Поезд", "carrier": "Сапсан", "depart": "07:00", "arrive": "10:50", "date": _future_date(2), "duration": "3 ч 50 мин", "price": 3490, "currency": "₽", "badge": "Комфорт", "color": "green", "capacity": 24},
        {"id": 8, "origin": "Москва", "destination": "Минск", "origin_code": "MOW", "destination_code": "MSQ", "transport": "Самолёт", "carrier": "Belavia", "depart": "14:25", "arrive": "16:00", "date": _future_date(2), "duration": "1 ч 35 мин", "price": 8990, "currency": "₽", "badge": "Международный", "color": "violet", "capacity": 36},
        {"id": 9, "origin": "Екатеринбург", "destination": "Москва", "origin_code": "SVX", "destination_code": "MOW", "transport": "Самолёт", "carrier": "Ural Airlines", "depart": "12:15", "arrive": "14:35", "date": _future_date(3), "duration": "2 ч 20 мин", "price": 6790, "currency": "₽", "badge": "Прямой рейс", "color": "orange", "capacity": 36},
        {"id": 10, "origin": "Москва", "destination": "Ярославль", "origin_code": "MOW", "destination_code": "IAR", "transport": "Автобус", "carrier": "BusLine", "depart": "10:00", "arrive": "14:10", "date": _future_date(1), "duration": "4 ч 10 мин", "price": 990, "currency": "₽", "badge": "Бюджетно", "color": "orange", "capacity": 20},
        {"id": 11, "origin": "Сочи", "destination": "Москва", "origin_code": "AER", "destination_code": "MOW", "transport": "Самолёт", "carrier": "Pobeda", "depart": "17:30", "arrive": "21:15", "date": _future_date(2), "duration": "3 ч 45 мин", "price": 6990, "currency": "₽", "badge": "Выгодно", "color": "blue", "capacity": 36},
        {"id": 12, "origin": "Москва", "destination": "Санкт-Петербург", "origin_code": "MOW", "destination_code": "LED", "transport": "Поезд", "carrier": "Сапсан", "depart": "15:00", "arrive": "18:55", "date": _future_date(2), "duration": "3 ч 55 мин", "price": 2790, "currency": "₽", "badge": "Комфорт", "color": "green", "capacity": 24},
    ]

    past_trips = [
        {"id": 101, "origin": "Москва", "destination": "Санкт-Петербург", "origin_code": "MOW", "destination_code": "LED", "transport": "Самолёт", "carrier": "Nordwind", "depart": "08:00", "arrive": "09:30", "date": _future_date(-1), "duration": "1 ч 30 мин", "price": 5490, "currency": "₽", "badge": "Завершён", "color": "violet", "capacity": 36},
        {"id": 102, "origin": "Санкт-Петербург", "destination": "Москва", "origin_code": "LED", "destination_code": "MOW", "transport": "Поезд", "carrier": "Сапсан", "depart": "09:00", "arrive": "12:50", "date": _future_date(-1), "duration": "3 ч 50 мин", "price": 3290, "currency": "₽", "badge": "Завершён", "color": "green", "capacity": 24},
        {"id": 103, "origin": "Москва", "destination": "Казань", "origin_code": "MOW", "destination_code": "KZN", "transport": "Самолёт", "carrier": "Smartavia", "depart": "11:15", "arrive": "12:50", "date": _future_date(-1), "duration": "1 ч 35 мин", "price": 4190, "currency": "₽", "badge": "Завершён", "color": "blue", "capacity": 36},
        {"id": 104, "origin": "Москва", "destination": "Ярославль", "origin_code": "MOW", "destination_code": "IAR", "transport": "Автобус", "carrier": "BusLine", "depart": "13:00", "arrive": "17:10", "date": _future_date(-1), "duration": "4 ч 10 мин", "price": 950, "currency": "₽", "badge": "Завершён", "color": "orange", "capacity": 20},
        {"id": 105, "origin": "Москва", "destination": "Сочи", "origin_code": "MOW", "destination_code": "AER", "transport": "Самолёт", "carrier": "Pobeda", "depart": "07:40", "arrive": "11:30", "date": _future_date(-2), "duration": "3 ч 50 мин", "price": 6890, "currency": "₽", "badge": "Завершён", "color": "blue", "capacity": 36},
        {"id": 106, "origin": "Казань", "destination": "Москва", "origin_code": "KZN", "destination_code": "MOW", "transport": "Поезд", "carrier": "РЖД", "depart": "19:20", "arrive": "07:40", "date": _future_date(-2), "duration": "12 ч 20 мин", "price": 2990, "currency": "₽", "badge": "Завершён", "color": "green", "capacity": 24},
        {"id": 107, "origin": "Санкт-Петербург", "destination": "Калининград", "origin_code": "LED", "destination_code": "KGD", "transport": "Самолёт", "carrier": "Nordwind", "depart": "10:10", "arrive": "11:45", "date": _future_date(-2), "duration": "1 ч 35 мин", "price": 6190, "currency": "₽", "badge": "Завершён", "color": "orange", "capacity": 36},
        {"id": 108, "origin": "Москва", "destination": "Нижний Новгород", "origin_code": "MOW", "destination_code": "GOJ", "transport": "Поезд", "carrier": "РЖД", "depart": "06:30", "arrive": "10:35", "date": _future_date(-2), "duration": "4 ч 05 мин", "price": 1790, "currency": "₽", "badge": "Завершён", "color": "green", "capacity": 24},
        {"id": 109, "origin": "Екатеринбург", "destination": "Москва", "origin_code": "SVX", "destination_code": "MOW", "transport": "Самолёт", "carrier": "Ural Airlines", "depart": "14:00", "arrive": "16:20", "date": _future_date(-3), "duration": "2 ч 20 мин", "price": 6590, "currency": "₽", "badge": "Завершён", "color": "orange", "capacity": 36},
        {"id": 110, "origin": "Москва", "destination": "Минск", "origin_code": "MOW", "destination_code": "MSQ", "transport": "Самолёт", "carrier": "Belavia", "depart": "00:05", "arrive": "01:40", "date": _future_date(0), "duration": "1 ч 35 мин", "price": 8590, "currency": "₽", "badge": "Завершён", "color": "violet", "capacity": 36},
    ]

    return future_trips + past_trips

def db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db():
    from .auth import password_hash
    with db() as c:
        c.executescript(config.SCHEMA_PATH.read_text(encoding="utf-8"))
        user_columns = {row[1] for row in c.execute("PRAGMA table_info(users)").fetchall()}
        if "is_admin" not in user_columns:
            c.execute("ALTER TABLE users ADD COLUMN is_admin INTEGER NOT NULL DEFAULT 0")

        trip_columns = {row[1] for row in c.execute("PRAGMA table_info(trips)").fetchall()}
        if "capacity" not in trip_columns:
            c.execute("ALTER TABLE trips ADD COLUMN capacity INTEGER NOT NULL DEFAULT 36")

        admin_email, admin_password = config.ADMIN_EMAIL, config.ADMIN_PASSWORD
        if admin_email and admin_password:
            row = c.execute("SELECT id FROM users WHERE email=?", (admin_email.lower(),)).fetchone()
            if row:
                c.execute("UPDATE users SET is_admin=1, password_hash=? WHERE id=?", (password_hash(admin_password), row[0]))
            else:
                c.execute(
                    "INSERT INTO users(name,email,password_hash,created_at,is_admin) VALUES(?,?,?,?,1)",
                    ("Администратор WayGo", admin_email.lower(), password_hash(admin_password), datetime.now(timezone.utc).isoformat()),
                )

        trips = _build_trips()
        for t in trips:
            c.execute(
                """INSERT INTO trips(id,origin,destination,origin_code,destination_code,transport,carrier,depart,arrive,date,duration,price,currency,badge,color,capacity)
                   VALUES(:id,:origin,:destination,:origin_code,:destination_code,:transport,:carrier,:depart,:arrive,:date,:duration,:price,:currency,:badge,:color,:capacity)
                   ON CONFLICT(id) DO UPDATE SET
                   date=excluded.date, capacity=excluded.capacity, badge=excluded.badge""",
                t,
            )
