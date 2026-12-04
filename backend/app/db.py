from datetime import datetime, timezone  # текущее время в UTC
import sqlite3  # встроенная база SQLite, отдельный сервер не нужен

from . import config  # пути и настройки администратора

DB_PATH = config.DB_PATH  # файл базы; тесты могут подменить это значение

# Демо-рейсы. Если таблица trips пустая, эти записи один раз копируются в базу.
TRIPS = [
 {"id":1,"origin":"Москва","destination":"Санкт-Петербург","origin_code":"MOW","destination_code":"LED","transport":"Самолёт","carrier":"Nordwind","depart":"07:15","arrive":"08:45","date":"2026-11-04","duration":"1 ч 30 мин","price":5890,"currency":"₽","badge":"Популярное","color":"violet"},  # рейс 1: Москва — Санкт-Петербург, самолёт
 {"id":2,"origin":"Москва","destination":"Казань","origin_code":"MOW","destination_code":"KZN","transport":"Самолёт","carrier":"Smartavia","depart":"09:20","arrive":"10:55","date":"2026-11-05","duration":"1 ч 35 мин","price":4290,"currency":"₽","badge":"Выгодно","color":"blue"},  # рейс 2: Москва — Казань, самолёт
 {"id":3,"origin":"Санкт-Петербург","destination":"Калининград","origin_code":"LED","destination_code":"KGD","transport":"Самолёт","carrier":"Nordwind","depart":"11:40","arrive":"13:15","date":"2026-11-06","duration":"1 ч 35 мин","price":6390,"currency":"₽","badge":"Прямой рейс","color":"orange"},  # рейс 3: Санкт-Петербург — Калининград
 {"id":4,"origin":"Москва","destination":"Сочи","origin_code":"MOW","destination_code":"AER","transport":"Самолёт","carrier":"Pobeda","depart":"06:30","arrive":"10:20","date":"2026-11-07","duration":"3 ч 50 мин","price":7290,"currency":"₽","badge":"Популярное","color":"blue"},  # рейс 4: Москва — Сочи
 {"id":5,"origin":"Казань","destination":"Москва","origin_code":"KZN","destination_code":"MOW","transport":"Поезд","carrier":"РЖД","depart":"20:10","arrive":"08:30","date":"2026-11-08","duration":"12 ч 20 мин","price":3190,"currency":"₽","badge":"Ночной поезд","color":"green"},  # рейс 5: Казань — Москва, поезд
 {"id":6,"origin":"Москва","destination":"Нижний Новгород","origin_code":"MOW","destination_code":"GOJ","transport":"Поезд","carrier":"РЖД","depart":"08:05","arrive":"12:10","date":"2026-11-04","duration":"4 ч 05 мин","price":1890,"currency":"₽","badge":"Быстро","color":"green"},  # рейс 6: Москва — Нижний Новгород, поезд
 {"id":7,"origin":"Санкт-Петербург","destination":"Москва","origin_code":"LED","destination_code":"MOW","transport":"Поезд","carrier":"Сапсан","depart":"07:00","arrive":"10:50","date":"2026-11-05","duration":"3 ч 50 мин","price":3490,"currency":"₽","badge":"Комфорт","color":"green"},  # рейс 7: Санкт-Петербург — Москва, Сапсан
 {"id":8,"origin":"Москва","destination":"Минск","origin_code":"MOW","destination_code":"MSQ","transport":"Самолёт","carrier":"Belavia","depart":"14:25","arrive":"16:00","date":"2026-11-09","duration":"1 ч 35 мин","price":8990,"currency":"₽","badge":"Международный","color":"violet"},  # рейс 8: Москва — Минск
 {"id":9,"origin":"Екатеринбург","destination":"Москва","origin_code":"SVX","destination_code":"MOW","transport":"Самолёт","carrier":"Ural Airlines","depart":"12:15","arrive":"14:35","date":"2026-11-10","duration":"2 ч 20 мин","price":6790,"currency":"₽","badge":"Прямой рейс","color":"orange"},  # рейс 9: Екатеринбург — Москва
 {"id":10,"origin":"Москва","destination":"Ярославль","origin_code":"MOW","destination_code":"IAR","transport":"Автобус","carrier":"BusLine","depart":"10:00","arrive":"14:10","date":"2026-11-04","duration":"4 ч 10 мин","price":990,"currency":"₽","badge":"Бюджетно","color":"orange"},  # рейс 10: Москва — Ярославль, автобус
 {"id":11,"origin":"Сочи","destination":"Москва","origin_code":"AER","destination_code":"MOW","transport":"Самолёт","carrier":"Pobeda","depart":"17:30","arrive":"21:15","date":"2026-11-11","duration":"3 ч 45 мин","price":6990,"currency":"₽","badge":"Выгодно","color":"blue"},  # рейс 11: Сочи — Москва
 {"id":12,"origin":"Москва","destination":"Санкт-Петербург","origin_code":"MOW","destination_code":"LED","transport":"Поезд","carrier":"Сапсан","depart":"15:00","arrive":"18:55","date":"2026-11-12","duration":"3 ч 55 мин","price":2790,"currency":"₽","badge":"Комфорт","color":"green"},  # рейс 12: Москва — Санкт-Петербург, Сапсан
]

def db():  # открыть соединение с базой и вернуть его вызывающему коду
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)  # папка для файла базы должна существовать
    conn = sqlite3.connect(DB_PATH)  # подключиться к файлу SQLite
    conn.row_factory = sqlite3.Row  # строка результата читается по имени колонки, как словарь
    conn.execute("PRAGMA foreign_keys=ON")  # включить проверку связей между таблицами (внешние ключи)
    return conn  # отдать готовое соединение

def init_db():  # создать таблицы и начальные данные, если их ещё нет
    from .auth import password_hash  # импорт здесь, чтобы не было круга: auth.py сам импортирует db
    with db() as c:  # открыть соединение; по выходу из блока оно закроется и изменения сохранятся
        c.executescript(config.SCHEMA_PATH.read_text(encoding="utf-8"))  # создать таблицы из database/schema.sql, если их ещё нет
        # Для баз, созданных старой версией WayGo: добавить колонку is_admin, если её ещё нет.
        user_columns = {row[1] for row in c.execute("PRAGMA table_info(users)").fetchall()}  # множество имён колонок таблицы users
        if "is_admin" not in user_columns:  # старая база без признака администратора
            c.execute("ALTER TABLE users ADD COLUMN is_admin INTEGER NOT NULL DEFAULT 0")  # добавить колонку: 0 — обычный пользователь
        # Учебный администратор. Почту и пароль можно задать переменными окружения при запуске.
        admin_email, admin_password = config.ADMIN_EMAIL, config.ADMIN_PASSWORD  # почта и пароль админа из config.py
        if admin_email and admin_password:  # создавать запись только если оба значения непустые
            row = c.execute("SELECT id FROM users WHERE email=?", (admin_email,)).fetchone()  # есть ли уже пользователь с этой почтой
            if row:  # пользователь найден
                c.execute("UPDATE users SET is_admin=1 WHERE id=?", (row[0],))  # выдать ему права администратора
            else:  # такого пользователя нет
                c.execute("INSERT INTO users(name,email,password_hash,created_at,is_admin) VALUES(?,?,?,?,1)",  # создать администратора
                           ("Администратор WayGo", admin_email, password_hash(admin_password), datetime.now(timezone.utc).isoformat()))  # имя, почта, хеш пароля, время создания, флаг админа
        count = c.execute("SELECT COUNT(*) FROM trips").fetchone()[0]  # сколько рейсов уже лежит в базе
        if count == 0:  # таблица пустая — первый запуск
            c.executemany("""INSERT INTO trips VALUES
              (:id,:origin,:destination,:origin_code,:destination_code,:transport,:carrier,:depart,:arrive,:date,:duration,:price,:currency,:badge,:color)""", TRIPS)  # вставить все демо-рейсы из списка TRIPS
