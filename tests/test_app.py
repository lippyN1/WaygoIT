import os, tempfile, sys  # окружение, временная папка и путь поиска модулей
from pathlib import Path  # путь к файлам проекта
ROOT = Path(__file__).resolve().parents[1]  # корень проекта
sys.path.insert(0, str(ROOT))  # добавить корень проекта в импорт, чтобы нашёлся пакет backend
from fastapi.testclient import TestClient  # клиент, который вызывает API без настоящего сетевого сервера
from backend.asgi import app  # приложение, как его запускает uvicorn
from backend.app import db as waygo_db  # модуль базы: db() и DB_PATH

def setup_module():  # pytest вызывает это один раз перед тестами этого файла
    # Тесты пишут в отдельный файл SQLite, не в рабочую waygo.db.
    waygo_db.DB_PATH = Path(tempfile.gettempdir()) / "waygo_test.db"  # путь к временной базе
    if waygo_db.DB_PATH.exists(): waygo_db.DB_PATH.unlink()  # стереть базу прошлого прогона, чтобы начать с пустой

def test_catalog_has_twelve_routes():  # в каталоге есть все демо-рейсы
    with TestClient(app) as client:  # поднять приложение (и init_db) на время теста
        r = client.get("/api/trips")  # запросить список рейсов
        assert r.status_code == 200  # ответ успешный
        assert len(r.json()) >= 12  # рейсов не меньше двенадцати

def test_price_descending_sort():  # сортировка «сначала дорогие»
    with TestClient(app) as client:  # клиент приложения
        r = client.get("/api/trips?sort=price_desc")  # тот же список с сортировкой по убыванию цены
        assert r.status_code == 200  # ответ успешный
        prices = [trip["price"] for trip in r.json()]  # вытащить только цены в том порядке, как пришли
        assert prices == sorted(prices, reverse=True)  # этот порядок совпадает с убыванием

def test_register_login_and_booking():  # регистрация, бронь места и повторный вход
    with TestClient(app) as client:  # клиент приложения
        email = "test-waygo@example.com"  # почта тестового пользователя
        # Повторный запуск не должен споткнуться о уже созданную почту.
        with waygo_db.db() as c:  # открыть тестовую базу напрямую
            c.execute("DELETE FROM users WHERE email=?", (email,))  # удалить этого пользователя, если он остался
        reg = client.post("/api/auth/register", json={"name":"Test User","email":email,"password":"safe-pass-123"})  # зарегистрировать
        assert reg.status_code == 201, reg.text  # аккаунт создан; если нет — показать тело ответа
        token = reg.json()["token"]  # токен сессии из ответа регистрации
        headers = {"Authorization":f"Bearer {token}"}  # заголовок, который сервер ждёт у защищённых запросов
        booking = client.post("/api/bookings", headers=headers,  # забронировать место от имени этого пользователя
                              json={"trip_id":1,"seat":"6F","passenger_name":"Test User"})  # рейс 1, место 6F
        assert booking.status_code == 201, booking.text  # бронь создана
        assert client.get("/api/bookings", headers=headers).json()[0]["seat"] == "6F"  # в списке билетов первая запись — это место
        assert client.post("/api/bookings", headers=headers,  # второй раз то же место
                           json={"trip_id":1,"seat":"6F","passenger_name":"Other User"}).status_code == 409  # сервер отказывает: место занято
        login = client.post("/api/auth/login", json={"email":email,"password":"safe-pass-123"})  # войти теми же почтой и паролем
        assert login.status_code == 200  # вход успешен
        login_token = login.json()["token"]  # токен новой сессии, он отличается от токена регистрации
        # Сессия после входа должна работать в следующих запросах.
        me = client.get("/api/auth/me", headers={"Authorization": f"Bearer {login_token}"})  # спросить «кто я» новым токеном
        assert me.status_code == 200  # сессия принята
        assert me.json()["user"]["email"] == email  # в профиле та же почта
        assert client.get("/api/bookings", headers={"Authorization": f"Bearer {login_token}"}).status_code == 200  # новой сессией тоже видно билеты


def test_auth_navigation_preserves_existing_session():  # скрипт страниц не выкидывает уже вошедшего пользователя
    api_js = (ROOT / "frontend" / "js" / "api.js").read_text(encoding="utf-8")  # клиент запросов как текст
    auth_js = (ROOT / "frontend" / "js" / "auth.js").read_text(encoding="utf-8")  # вход и ссылка аккаунта как текст
    assert 'const tokenKey = "waygo_token"' in api_js  # токен лежит в localStorage под этим ключом
    assert 'link.href = "/account"' in auth_js  # ссылка «аккаунт» ведёт в кабинет, а не на форму входа
    assert 'location.replace(me.user?.is_admin ? "/admin" : "/account")' in auth_js  # живая сессия с /auth уводит админа в панель, остальных в кабинет

def test_pages_and_health():  # HTML-страницы открываются и сервис отвечает на проверку
    with TestClient(app) as client:  # клиент приложения
        for url in ["/","/catalog","/ticket","/booking","/contacts","/auth","/explore","/account","/profile","/admin"]:  # все страницы сайта
            assert client.get(url).status_code == 200  # каждая отдаёт файл, а не ошибку
        assert client.get("/health").json()["status"] == "ok"  # служебный адрес говорит, что сервис в порядке


def test_auth_page_contains_only_authentication_ui():  # страница входа — только формы, без шапки сайта
    with TestClient(app) as client:  # клиент приложения
        page = client.get('/auth').text  # HTML страницы /auth
        assert 'id="login-form"' in page  # есть форма входа
        assert 'id="register-form"' in page  # есть форма регистрации
        assert 'class="site-header"' not in page  # общей шапки на этой странице нет
        assert 'class="site-footer"' not in page  # общего подвала нет
        assert 'class="auth-promo"' not in page  # рекламного блока рядом с формой нет


def test_account_page_has_profile_and_booking_history():  # в кабинете есть профиль и список билетов
    with TestClient(app) as client:  # клиент приложения
        page = client.get('/account').text  # HTML кабинета
        assert 'id="profile-name"' in page  # место для имени
        assert 'id="profile-email"' in page  # место для почты
        assert 'id="profile-booking-count"' in page  # счётчик броней
        assert 'id="account-bookings"' in page  # блок истории билетов
        assert 'id="logout-button"' in page  # кнопка выхода


def test_logout_invalidates_session():  # после выхода старый токен больше не работает
    with TestClient(app) as client:  # клиент приложения
        email = 'logout-waygo@example.com'  # отдельная почта, чтобы не мешать другому тесту
        with waygo_db.db() as c:  # открыть тестовую базу
            c.execute('DELETE FROM users WHERE email=?', (email,))  # убрать пользователя прошлого прогона
        reg = client.post('/api/auth/register', json={  # зарегистрировать
            'name': 'Logout User', 'email': email, 'password': 'safe-pass-456'  # имя, почта, пароль
        })
        assert reg.status_code == 201, reg.text  # аккаунт создан
        headers = {'Authorization': f"Bearer {reg.json()['token']}"}  # заголовок с токеном регистрации
        assert client.get('/api/auth/me', headers=headers).status_code == 200  # до выхода профиль открывается
        assert client.post('/api/auth/logout', headers=headers).status_code == 200  # выход принят
        assert client.get('/api/auth/me', headers=headers).status_code == 401  # тот же токен уже отклонён


def test_admin_database_is_protected_and_available_to_admin():  # сводку базы видит только администратор
    with TestClient(app) as client:  # клиент приложения
        email = "admin-check@example.com"  # обычный пользователь, которого потом повысим
        with waygo_db.db() as c:  # открыть тестовую базу
            c.execute("DELETE FROM users WHERE email=?", (email,))  # очистить прошлый прогон
        reg = client.post("/api/auth/register", json={"name":"Admin Check","email":email,"password":"safe-pass-123"})  # регистрация
        assert reg.status_code == 201  # аккаунт создан
        headers = {"Authorization": f"Bearer {reg.json()['token']}"}  # его токен
        assert client.get("/api/admin/overview", headers=headers).status_code == 403  # без флага админа доступ закрыт
        with waygo_db.db() as c:  # снова база
            c.execute("UPDATE users SET is_admin=1 WHERE email=?", (email,))  # выдать права напрямую, как это делает init_db
        assert client.get("/api/admin/overview", headers=headers).status_code == 200  # теперь сводка открывается
        data = client.get("/api/admin/overview", headers=headers).json()  # тело сводки
        assert {"users", "bookings", "messages", "trips"} <= set(data["stats"])  # в статистике есть все четыре счётчика
        assert "trips" in data and "tables" in data  # есть список рейсов и список таблиц
        assert any(t["name"] == "users" for t in data["tables"])  # среди таблиц есть users
        assert "password_hash" not in str(data)  # хеши паролей в ответ не попали


def test_demo_admin_account_can_login():  # учебный администратор из init_db может войти
    with TestClient(app) as client:  # клиент приложения
        login = client.post("/api/auth/login", json={  # вход заранее созданным админом
            "email": "admin@waygo.app",  # почта по умолчанию
            "password": "AdminWayGo123",  # пароль по умолчанию
        })
        assert login.status_code == 200, login.text  # вход успешен
        body = login.json()  # разобрать ответ
        assert body["user"]["is_admin"] is True  # сервер помечает этого пользователя администратором
        headers = {"Authorization": f"Bearer {body['token']}"}  # токен админа
        overview = client.get("/api/admin/overview", headers=headers)  # запросить сводку
        assert overview.status_code == 200  # админу она доступна
        assert 'id="admin-root"' in client.get("/admin").text  # HTML панели содержит корень, куда скрипт вставит таблицы


def test_weather_and_map_api_validate_city(monkeypatch):  # слишком короткое название города отклоняется
    with TestClient(app) as client:  # клиент приложения
        assert client.get("/api/weather?city=x").status_code == 422  # одна буква — не название
        assert client.get("/api/map?city=x").status_code == 422  # то же правило у карты


def test_map_api_returns_coordinates_for_leaflet():  # карта получает координаты, а не готовую ссылку-вставку
    with TestClient(app) as client:  # клиент приложения
        response = client.get("/api/map", params={"city": "Москва"})  # спросить координаты Москвы
        assert response.status_code == 200, response.text  # город найден
        data = response.json()  # тело ответа
        assert "latitude" in data and "longitude" in data  # есть широта и долгота для Leaflet
        assert data["place"]["name"]  # название места непустое
        assert "embed_url" not in data  # старого поля со ссылкой на чужую карту больше нет


def test_frontend_assets_are_served():  # стили, скрипты и картинки отдаются из frontend
    with TestClient(app) as client:  # клиент приложения
        assert client.get("/css/style.css").status_code == 200  # общий стиль
        assert client.get("/js/api.js").status_code == 200  # клиент запросов
        assert client.get("/images/kazan.jpg").status_code == 200  # картинка направления
        assert "/static/" not in client.get("/css/style.css").text  # в стилях нет старых путей


def test_backend_and_database_are_not_public():  # исходники и база напрямую недоступны
    with TestClient(app) as client:  # клиент приложения
        for url in ["/backend/asgi.py", "/backend/app/config.py", "/backend/app/db.py", "/backend/database/schema.sql",
                    "/backend/database/waygo.db", "/database/schema.sql", "/app/db.py", "/asgi.py",
                    "/static/style.css", "/js/../../backend/app/config.py", "/index.html"]:  # пути к коду, базе и старой статике
            assert client.get(url).status_code == 404, url  # все они дают 404


def test_html_has_no_inline_logic_and_fetch_only_in_api_js():  # страницы без своей логики, сеть только в api.js
    import re
    for html in (ROOT / "frontend").glob("*.html"):  # каждая страница
        text = html.read_text(encoding="utf-8")  # её разметка
        assert not re.search(r"<script(?![^>]*\bsrc=)", text), html.name  # нет встроенных скриптов
        assert not re.search(r"\son[a-z]+=", text), html.name  # нет обработчиков onclick и т. п.
        assert 'href="/css/style.css"' in text, html.name  # подключён общий стиль
        assert '<script src="/js/api.js" defer>' in text, html.name  # api.js есть везде
    for js in (ROOT / "frontend" / "js").glob("*.js"):  # каждый скрипт
        has_fetch = "fetch(" in js.read_text(encoding="utf-8")  # есть ли прямой вызов fetch
        assert has_fetch == (js.name == "api.js"), js.name  # fetch живёт только в api.js
