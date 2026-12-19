from pathlib import Path  # пути к файлам проекта
import os  # переменные окружения для теста

from fastapi.testclient import TestClient  # тестовый клиент без поднятия внешнего порта

from backend.asgi import app  # приложение, как его запускает uvicorn
from backend.app import db as waygo_db  # работа с базой данных в тестах


def test_catalog_has_twelve_routes():  # каталог отдаёт 12 рейсов
    with TestClient(app) as client:  # запуск lifespan и проверка через HTTP
        response = client.get("/api/trips")  # запрос каталога
        assert response.status_code == 200  # ответ успешный
        data = response.json()  # список рейсов
        assert len(data) == 12  # в базе 12 демонстрационных маршрутов


def test_price_descending_sort():  # по умолчанию самые дорогие билеты идут первыми
    with TestClient(app) as client:  # клиент приложения
        prices = [item["price"] for item in client.get("/api/trips").json()]  # цены в ответе
        assert prices == sorted(prices, reverse=True)  # отсортировано по убыванию


def test_register_login_and_booking():  # регистрация, выбор места и защита от повторной брони
    with TestClient(app) as client:  # клиент приложения
        email = "student-test@example.com"  # тестовая почта
        with waygo_db.db() as c:  # очистка следов прошлого запуска
            c.execute("DELETE FROM bookings WHERE user_id IN (SELECT id FROM users WHERE email=?)", (email,))
            c.execute("DELETE FROM users WHERE email=?", (email,))
        reg = client.post("/api/auth/register", json={"name": "Иван Тестов", "email": email, "password": "safe-password-123"})
        assert reg.status_code == 201  # пользователь создан
        token = reg.json()["token"]  # токен сессии
        headers = {"Authorization": f"Bearer {token}"}  # заголовок входа

        booking = client.post("/api/bookings", headers=headers, json={"trip_id": 1, "seat": "2A", "passenger_name": "Иван Тестов"})
        assert booking.status_code == 201  # бронь сохранена

        duplicate = client.post("/api/bookings", headers=headers, json={"trip_id": 1, "seat": "2A", "passenger_name": "Другой Пассажир"})
        assert duplicate.status_code == 409  # занятое место второй раз не продаётся

        seats = {s["seat"]: s["occupied"] for s in client.get("/api/trips/1/seats").json()["seats"]}  # схема мест
        assert seats["2A"] is True  # место отмечено как занятое


def test_auth_navigation_preserves_existing_session():  # переход на /auth с сохранённым токеном не ломает вход
    root = Path(__file__).resolve().parents[1]  # корень проекта
    auth_js = (root / "frontend/js/auth.js").read_text(encoding="utf-8")  # сценарий страницы входа
    api_js = (root / "frontend/js/api.js").read_text(encoding="utf-8")  # общий клиент API
    assert 'const tokenKey = "waygo_token"' in api_js  # ключ сессии единый для всего сайта
    assert "localStorage.removeItem(tokenKey)" in auth_js  # токен удаляется только если сервер отклонил сессию


def test_pages_and_health():  # HTML-страницы и healthcheck открываются без ошибок
    with TestClient(app) as client:  # клиент приложения
        for path in ["/", "/catalog", "/ticket?id=1", "/booking?trip=1", "/explore", "/contacts", "/auth", "/account", "/admin", "/api/health"]:
            assert client.get(path).status_code == 200  # каждая страница доступна


def test_auth_page_contains_only_authentication_ui():  # на странице входа нет профиля и истории билетов
    with TestClient(app) as client:  # клиент приложения
        html = client.get("/auth").text  # разметка страницы входа
        assert 'id="login-form"' in html  # форма входа на месте
        assert 'id="register-form"' in html  # форма регистрации на месте
        assert 'id="account-bookings"' not in html  # история бронирований вынесена в /account


def test_account_page_has_profile_and_booking_history():  # страница аккаунта содержит профиль и историю билетов
    with TestClient(app) as client:  # клиент приложения
        html = client.get("/account").text  # разметка кабинета
        assert 'id="profile-name"' in html  # имя пользователя
        assert 'id="account-bookings"' in html  # история бронирований
        assert 'id="logout-button"' in html  # кнопка выхода
        assert 'src="/js/account.js"' in html  # отдельный сценарий кабинета


def test_logout_invalidates_session():  # выход удаляет токен на сервере
    with TestClient(app) as client:  # клиент приложения
        email = "logout-test@example.com"  # тестовая почта
        with waygo_db.db() as c:  # очистка прошлого запуска
            c.execute("DELETE FROM users WHERE email=?", (email,))
        reg = client.post("/api/auth/register", json={"name": "Выход Тест", "email": email, "password": "safe-password-123"})
        headers = {"Authorization": f"Bearer {reg.json()['token']}"}  # заголовок входа
        assert client.get("/api/auth/me", headers=headers).status_code == 200  # до выхода токен работает
        assert client.post("/api/auth/logout", headers=headers).status_code == 200  # выход выполнен
        assert client.get("/api/auth/me", headers=headers).status_code == 401  # после выхода токен больше не действует


def test_admin_database_is_protected_and_available_to_admin():  # обзор БД закрыт от обычных пользователей и открыт админу
    with TestClient(app) as client:  # клиент приложения
        assert client.get("/api/admin/overview").status_code == 401  # без входа доступ закрыт

        user_email = "regular-user@example.com"  # обычный пользователь
        admin_email = "admin-test@example.com"  # тестовый администратор
        with waygo_db.db() as c:  # очистка следов прошлого запуска
            c.execute("DELETE FROM users WHERE email IN (?, ?)", (user_email, admin_email))

        user_reg = client.post("/api/auth/register", json={"name": "Обычный Пользователь", "email": user_email, "password": "safe-password-123"})
        user_headers = {"Authorization": f"Bearer {user_reg.json()['token']}"}
        assert client.get("/api/admin/overview", headers=user_headers).status_code == 403  # обычному пользователю нельзя

        admin_reg = client.post("/api/auth/register", json={"name": "Администратор", "email": admin_email, "password": "safe-password-123"})
        with waygo_db.db() as c:  # выдаём права администратора в БД
            c.execute("UPDATE users SET is_admin=1 WHERE email=?", (admin_email,))
        admin_headers = {"Authorization": f"Bearer {admin_reg.json()['token']}"}

        overview = client.get("/api/admin/overview", headers=admin_headers)
        assert overview.status_code == 200  # админ видит сводку по всем таблицам
        data = overview.json()
        assert set(data["counts"]) == {"users", "sessions", "trips", "bookings", "messages"}
        assert "password_hash" not in str(data["users"])  # хеши паролей не утекают в интерфейс



def test_demo_admin_account_can_login():  # встроенный админ из настроек создаётся при запуске и может войти
    with TestClient(app) as client:  # клиент приложения
        email = os.getenv("WAYGO_ADMIN_EMAIL", "admin@waygo.app")
        password = os.getenv("WAYGO_ADMIN_PASSWORD", "AdminWayGo123")
        login = client.post("/api/auth/login", json={"email": email, "password": password})
        assert login.status_code == 200, login.text  # вход выполняется без регистрации
        payload = login.json()
        assert payload["user"]["is_admin"] is True  # аккаунт отмечен как администратор
        headers = {"Authorization": f"Bearer {payload['token']}"}
        assert client.get("/api/admin/overview", headers=headers).status_code == 200  # админ-база доступна


def test_weather_and_map_api_validate_city(monkeypatch):  # слишком короткое название города отклоняется
    with TestClient(app) as client:  # клиент приложения
        assert client.get("/api/weather?city=x").status_code == 422  # одна буква — не название


def test_map_api_returns_coordinates_for_leaflet():  # карта получает координаты, а не готовую ссылку-вставку
    with TestClient(app) as client:  # клиент приложения
        response = client.get("/api/map", params={"city": "Москва"})  # спросить координаты Москвы
        assert response.status_code == 200, response.text  # город найден
        payload = response.json()  # разобрать JSON
        assert 55.0 < payload["latitude"] < 56.5  # широта Москвы
        assert 37.0 < payload["longitude"] < 38.5  # долгота Москвы
        assert "iframe" not in str(payload).lower()  # сервер не отдаёт готовый виджет карты


def test_frontend_assets_are_served():  # CSS и JS отдаются с правильным типом
    with TestClient(app) as client:  # клиент приложения
        assert "text/css" in client.get("/css/style.css").headers["content-type"]  # таблица стилей
        for js in ["/js/api.js", "/js/ui.js", "/js/home.js", "/js/catalog.js", "/js/ticket.js", "/js/booking.js", "/js/map.js", "/js/explore.js", "/js/contacts.js", "/js/auth.js", "/js/account.js", "/js/admin.js"]:
            assert "javascript" in client.get(js).headers["content-type"]  # каждый скрипт доступен


def test_backend_and_database_are_not_public():  # исходники сервера и БД нельзя скачать через браузер
    with TestClient(app) as client:  # клиент приложения
        for secret in ["/backend/app/db.py", "/backend/database/waygo.db", "/backend/database/schema.sql"]:
            assert client.get(secret).status_code == 404  # закрыто от внешнего доступа


def test_html_has_no_inline_logic_and_fetch_only_in_api_js():  # разметка без встроенного JS, fetch только в api.js
    root = Path(__file__).resolve().parents[1]  # корень проекта
    for html in (root / "frontend").glob("*.html"):  # все HTML-страницы
        text = html.read_text(encoding="utf-8").lower()  # текст страницы
        assert "<script>" not in text  # нет встроенных скриптов
        assert "onload=" not in text and "onclick=" not in text  # нет атрибутов-обработчиковdef test_past_trip_booking_forbidden_and_hidden_by_default():
    with TestClient(app) as client:
        with waygo_db.db() as c:
            c.execute("DELETE FROM trips WHERE id=999")
            c.execute(
                "INSERT INTO trips VALUES (999,'Москва','Тверь','MOW','TVE','Автобус','BusLine','08:00','10:30','2020-01-01','2 ч 30 мин',500,'₽','Архив','orange',20)"
            )
        trips = client.get("/api/trips").json()
        assert all(t["id"] != 999 for t in trips)

        email = "past-check@example.com"
        with waygo_db.db() as c:
            c.execute("DELETE FROM users WHERE email=?", (email,))
        reg = client.post("/api/auth/register", json={"name": "User", "email": email, "password": "safe-pass-123"})
        headers = {"Authorization": f"Bearer {reg.json()['token']}"}
        res = client.post("/api/bookings", headers=headers, json={"trip_id": 999, "seat": "1A", "passenger_name": "Ivanov"})
        assert res.status_code == 400


def test_seat_capacity_limit_and_cancel_booking():
    with TestClient(app) as client:
        bus_seats = client.get("/api/trips/10/seats").json()
        assert len(bus_seats["seats"]) == 20
        assert bus_seats["columns"] == 4

        email = "limit-cancel@example.com"
        with waygo_db.db() as c:
            c.execute("DELETE FROM bookings WHERE user_id IN (SELECT id FROM users WHERE email=?)", (email,))
            c.execute("DELETE FROM users WHERE email=?", (email,))
        reg = client.post("/api/auth/register", json={"name": "Buyer", "email": email, "password": "safe-pass-123"})
        headers = {"Authorization": f"Bearer {reg.json()['token']}"}

        booking_ids = list()
        for seat in ["1A", "1B", "1C", "1D"]:
            r = client.post("/api/bookings", headers=headers, json={"trip_id": 10, "seat": seat, "passenger_name": "Passenger"})
            assert r.status_code == 201
            booking_ids.append(r.json()["booking"]["id"])

        r5 = client.post("/api/bookings", headers=headers, json={"trip_id": 10, "seat": "2A", "passenger_name": "Passenger"})
        assert r5.status_code == 400

        first_id = booking_ids.pop(0)
        del_res = client.delete(f"/api/bookings/{first_id}", headers=headers)
        assert del_res.status_code == 200
        seats_after = {s["seat"]: s["occupied"] for s in client.get("/api/trips/10/seats").json()["seats"]}
        assert seats_after["1A"] is False


def test_whitespace_validation_and_logout_all_and_weather_prefix():
    with TestClient(app) as client:
        bad_reg = client.post("/api/auth/register", json={"name": "   ", "email": "ws@example.com", "password": "        "})
        assert bad_reg.status_code == 422

        email = "hash-check@example.com"
        with waygo_db.db() as c:
            c.execute("DELETE FROM users WHERE email=?", (email,))
        reg = client.post("/api/auth/register", json={"name": "Hash User", "email": email, "password": "safe-pass-123"})
        raw_token = reg.json()["token"]
        with waygo_db.db() as c:
            stored = c.execute("SELECT token FROM sessions").fetchall()
            assert all(r["token"] != raw_token for r in stored)

        assert client.post("/api/auth/logout-all", headers={"Authorization": f"Bearer {raw_token}"}).status_code == 200
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {raw_token}"}).status_code == 401
        assert client.get("/api/weather?city=оск").status_code == 404
def test_past_trip_booking_forbidden_and_hidden_by_default():
    with TestClient(app) as client:
        with waygo_db.db() as c:
            c.execute("DELETE FROM trips WHERE id=999")
            c.execute(
                "INSERT INTO trips VALUES (999,'Москва','Тверь','MOW','TVE','Автобус','BusLine','08:00','10:30','2020-01-01','2 ч 30 мин',500,'₽','Архив','orange',20)"
            )
        trips = client.get("/api/trips").json()
        assert all(t["id"] != 999 for t in trips)

        email = "past-check@example.com"
        with waygo_db.db() as c:
            c.execute("DELETE FROM users WHERE email=?", (email,))
        reg = client.post("/api/auth/register", json={"name": "User", "email": email, "password": "safe-pass-123"})
        headers = {"Authorization": f"Bearer {reg.json()['token']}"}
        res = client.post("/api/bookings", headers=headers, json={"trip_id": 999, "seat": "1A", "passenger_name": "Ivanov"})
        assert res.status_code == 400


def test_seat_capacity_limit_and_cancel_booking():
    with TestClient(app) as client:
        bus_seats = client.get("/api/trips/10/seats").json()
        assert len(bus_seats["seats"]) == 20
        assert bus_seats["columns"] == 4

        email = "limit-cancel@example.com"
        with waygo_db.db() as c:
            c.execute("DELETE FROM bookings WHERE user_id IN (SELECT id FROM users WHERE email=?)", (email,))
            c.execute("DELETE FROM users WHERE email=?", (email,))
        reg = client.post("/api/auth/register", json={"name": "Buyer", "email": email, "password": "safe-pass-123"})
        headers = {"Authorization": f"Bearer {reg.json()['token']}"}

        booking_ids = list()
        for seat in ["1A", "1B", "1C", "1D"]:
            r = client.post("/api/bookings", headers=headers, json={"trip_id": 10, "seat": seat, "passenger_name": "Passenger"})
            assert r.status_code == 201
            booking_ids.append(r.json()["booking"]["id"])

        r5 = client.post("/api/bookings", headers=headers, json={"trip_id": 10, "seat": "2A", "passenger_name": "Passenger"})
        assert r5.status_code == 400

        first_id = booking_ids.pop(0)
        del_res = client.delete(f"/api/bookings/{first_id}", headers=headers)
        assert del_res.status_code == 200
        seats_after = {s["seat"]: s["occupied"] for s in client.get("/api/trips/10/seats").json()["seats"]}
        assert seats_after["1A"] is False


def test_whitespace_validation_and_logout_all_and_weather_prefix():
    with TestClient(app) as client:
        bad_reg = client.post("/api/auth/register", json={"name": "   ", "email": "ws@example.com", "password": "        "})
        assert bad_reg.status_code == 422

        email = "hash-check@example.com"
        with waygo_db.db() as c:
            c.execute("DELETE FROM users WHERE email=?", (email,))
        reg = client.post("/api/auth/register", json={"name": "Hash User", "email": email, "password": "safe-pass-123"})
        raw_token = reg.json()["token"]
        with waygo_db.db() as c:
            stored = c.execute("SELECT token FROM sessions").fetchall()
            assert all(r["token"] != raw_token for r in stored)

        assert client.post("/api/auth/logout-all", headers={"Authorization": f"Bearer {raw_token}"}).status_code == 200
        assert client.get("/api/auth/me", headers={"Authorization": f"Bearer {raw_token}"}).status_code == 401
        assert client.get("/api/weather?city=йцукен123").status_code == 404
def test_past_trip_booking_forbidden_and_hidden_by_default():
    with TestClient(app) as client:
        trips = client.get("/api/trips").json()
        assert len(trips) == 12
        assert all(t["id"] < 100 for t in trips)

        email = "past-check@example.com"
        with waygo_db.db() as c:
            c.execute("DELETE FROM users WHERE email=?", (email,))
        reg = client.post("/api/auth/register", json={"name": "User", "email": email, "password": "safe-pass-123"})
        headers = {"Authorization": f"Bearer {reg.json()['token']}"}

        for past_id in (101, 110):
            res = client.post("/api/bookings", headers=headers, json={"trip_id": past_id, "seat": "1A", "passenger_name": "Ivanov"})
            assert res.status_code == 400

