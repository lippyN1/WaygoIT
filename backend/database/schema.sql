-- Схема WayGo. Читается функцией init_db() из backend/app/db.py при старте приложения.
-- Файл базы waygo.db создаётся рядом при запуске и не хранится в git.

CREATE TABLE IF NOT EXISTS users ( -- аккаунты: создаётся только если таблицы ещё нет
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, -- номер и имя
  email TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at TEXT NOT NULL, is_admin INTEGER NOT NULL DEFAULT 0 -- почта уникальна, пароль хранится хешем, is_admin=0 у обычного пользователя
);

CREATE TABLE IF NOT EXISTS sessions ( -- сессии входа
  token TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE, -- токен и ссылка на пользователя; удаление пользователя стирает его сессии
  expires_at TEXT NOT NULL -- момент, когда сессия перестаёт действовать
);

CREATE TABLE IF NOT EXISTS trips ( -- рейсы каталога
  id INTEGER PRIMARY KEY, origin TEXT NOT NULL, destination TEXT NOT NULL, -- номер, откуда и куда
  origin_code TEXT NOT NULL, destination_code TEXT NOT NULL, transport TEXT NOT NULL, -- коды городов и вид транспорта
  carrier TEXT NOT NULL, depart TEXT NOT NULL, arrive TEXT NOT NULL, date TEXT NOT NULL, -- перевозчик, время выезда, прибытия и дата
  duration TEXT NOT NULL, price INTEGER NOT NULL, currency TEXT NOT NULL, -- длительность, цена и валюта
  badge TEXT NOT NULL, color TEXT NOT NULL -- подпись вроде «Выгодно» и цвет карточки
);

CREATE TABLE IF NOT EXISTS bookings ( -- бронирования
  id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL REFERENCES users(id), -- номер брони и чей это билет
  trip_id INTEGER NOT NULL REFERENCES trips(id), seat TEXT NOT NULL, -- какой рейс и какое место
  passenger_name TEXT NOT NULL, created_at TEXT NOT NULL, -- имя пассажира и время брони
  UNIQUE(trip_id, seat) -- одно и то же место на одном рейсе нельзя занять дважды
);

CREATE TABLE IF NOT EXISTS messages ( -- сообщения с формы контактов
  id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, email TEXT NOT NULL, -- номер, имя и почта
  message TEXT NOT NULL, created_at TEXT NOT NULL -- текст и время отправки
);
