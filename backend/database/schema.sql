-- Схема WayGo. Читается функцией init_db() из backend/app/db.py при старте приложения.

CREATE TABLE IF NOT EXISTS users (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE,
  password_hash TEXT NOT NULL,
  created_at TEXT NOT NULL,
  is_admin INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS sessions (
  token TEXT PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS trips (
  id INTEGER PRIMARY KEY,
  origin TEXT NOT NULL,
  destination TEXT NOT NULL,
  origin_code TEXT NOT NULL,
  destination_code TEXT NOT NULL,
  transport TEXT NOT NULL,
  carrier TEXT NOT NULL,
  depart TEXT NOT NULL,
  arrive TEXT NOT NULL,
  date TEXT NOT NULL,
  duration TEXT NOT NULL,
  price INTEGER NOT NULL,
  currency TEXT NOT NULL,
  badge TEXT NOT NULL,
  color TEXT NOT NULL,
  capacity INTEGER NOT NULL DEFAULT 36
);

CREATE TABLE IF NOT EXISTS bookings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id INTEGER NOT NULL REFERENCES users(id),
  trip_id INTEGER NOT NULL REFERENCES trips(id),
  seat TEXT NOT NULL,
  passenger_name TEXT NOT NULL,
  created_at TEXT NOT NULL,
  UNIQUE(trip_id, seat)
);

CREATE TABLE IF NOT EXISTS messages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  email TEXT NOT NULL,
  message TEXT NOT NULL,
  created_at TEXT NOT NULL
);
