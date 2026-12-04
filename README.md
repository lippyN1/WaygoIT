# WayGo — билеты на транспорт

**Вариант:** собственная тема на основе варианта 17 «Покупка билетов на транспорт».  
**Стек:** HTML5, CSS Grid/Flexbox, JavaScript `fetch` (модуль `api.js`), FastAPI, SQLite, Docker.

## Что реализовано

- **ПР 1:** шесть связанных страниц, семантическая разметка, единый `frontend/css/style.css`, собственный текстовый логотип, адаптивная сетка, каталог из 12 маршрутов.
- **ПР 2:** поиск и фильтрация каталога, сортировка по цене/длительности, выбор маршрута, форма обратной связи, получение данных через `fetch`; конвертация цены в EUR через публичный Frankfurter API с запасным вариантом при недоступности сети.
- **ПР 3:** FastAPI, SQLite, регистрация и вход, безопасное хеширование паролей PBKDF2-HMAC, сессии-токены, личные бронирования, схема мест, запрет двойного бронирования места.
- **ПР 4:** Dockerfile, Compose, health-check endpoint, инструкция по развёртыванию и HTTPS.

Маршруты и тарифы демонстрационные, не являются реальными предложениями перевозчиков. Оплата не подключена: приложение создаёт учебное бронирование в локальной базе данных.

## Запуск локально

Требуется Python 3.11+.

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r backend/requirements.txt
uvicorn backend.asgi:app --reload
```

Команды выполняются из корня проекта (`requirements.txt` в корне — копия `backend/requirements.txt`). Откройте http://127.0.0.1:8000. Документация API: http://127.0.0.1:8000/docs. База `backend/database/waygo.db` создаётся автоматически при запуске (путь можно сменить переменной `WAYGO_DB`); таблицы описаны в `backend/database/schema.sql`.

## Запуск через Docker

```bash
docker compose up --build -d
docker compose logs -f
```

Приложение будет доступно на http://localhost:8000. Данные SQLite сохраняются в Docker volume `waygo_data`.

## Проверка

```bash
pip install pytest httpx
pytest -q
```

## Структура

```text
backend/
  asgi.py                 точка входа: app для uvicorn backend.asgi:app
  requirements.txt        зависимости Python
  app/
    __init__.py           create_app(): подключает маршруты, отдаёт только frontend/
    config.py             пути, WAYGO_DB, данные администратора из окружения
    db.py                 подключение к SQLite, init_db(), демо-рейсы TRIPS
    auth.py               хеш пароля, current_user, admin_user
    routes/
      pages.py            HTML-страницы из frontend/ и /health
      auth.py             /api/auth/*
      catalog.py          /api/trips*
      orders.py           /api/bookings, /api/contacts
      admin.py            /api/admin/*
      weather.py          /api/weather, /api/map
  database/
    schema.sql            CREATE TABLE; файл waygo.db создаётся при запуске и не хранится в git
frontend/
  *.html                  страницы без логики: только подключение css и js
  css/style.css           единые стили сайта
  js/
    api.js                все сетевые запросы (fetch только здесь)
    ui.js                 $, $$, esc, money, message, activeNav, mobileNav
    auth.js               вход, регистрация, ссылка аккаунта в шапке
    map.js                карта Leaflet и погода
    home.js catalog.js ticket.js booking.js explore.js account.js admin.js contacts.js   логика страниц
  images/                 картинки направлений
tests/test_app.py         API- и структурные тесты
Dockerfile
compose.yaml
Procfile
check_db.py               проверка файла базы
requirements.txt          копия backend/requirements.txt
README.md
```

Сервер отдаёт только `frontend/`: страницы по адресам `/`, `/catalog` и т. д., статику по `/css`, `/js`, `/images`. Папки `backend/` и `database/` в раздачу не попадают и по прямым путям отвечают 404. Цены и рейсы браузер берёт из `GET /api/trips`.

## Публикация в интернете и HTTPS (ПР 4)

1. Загрузите проект в Git-репозиторий.
2. Разверните его на VPS с установленным Docker; откройте входящие порты 80 и 443.
3. Запустите `docker compose up --build -d` и проверьте `/health`.
4. Направьте DNS-запись домена на IP сервера.
5. Настройте обратный прокси Caddy или Nginx перед портом 8000. Caddy автоматически получает и обновляет сертификат Let's Encrypt при корректном DNS и доступных портах 80/443.
6. Для Caddy используйте, например, такой `Caddyfile` (замените домен на свой):

```text
tickets.example.com {
    reverse_proxy 127.0.0.1:8000
}
```

Для публичного запуска дополнительно нужны резервные копии БД, ограничение частоты входа, политика конфиденциальности и реальные данные перевозчиков. Не публикуйте тестовые пароли и секреты. Демо-приложение не принимает платежи.

## Кратко для защиты

- HTML задаёт семантическую структуру, CSS Grid/Flexbox — адаптивный макет.
- JavaScript получает маршруты из `/api/trips` через `fetch`, а не держит каталог только в HTML.
- FastAPI проверяет входные данные и возвращает JSON; SQLite хранит пользователей, сессии, маршруты, бронирования и сообщения.
- Пароль не хранится в открытом виде: в БД сохраняются соль и PBKDF2-хеш.
- Ограничение `UNIQUE(trip_id, seat)` не позволяет двум пользователям занять одно место на одном рейсе.
- Docker упаковывает приложение и зависимости; HTTPS настраивается на сервере через обратный прокси.


### Карта и погода

Страница `/explore` показывает прогноз Open-Meteo и интерактивную карту Leaflet (кнопки +/−). Координаты города выдаёт собственный API-прокси; ключ API не требуется.

Каталог по умолчанию сортирует предложения по цене от большей к меньшей.


## Профиль и администрирование

- `/auth` — отдельная страница входа и регистрации.
- `/account` — профиль пользователя и его бронирования; без действующей сессии страница перенаправляет на `/auth`.
- `/contacts` — страница «О нас»: история сервиса и форма обратной связи.
- `/explore` — интерактивная карта и текущая погода.
- `/admin` — административная панель с таблицами пользователей, бронирований и обращений. API не выдаёт парольные хеши или токены сессий.

### Настройка администратора

При первом запуске создаётся учебный аккаунт администратора:

- почта: `admin@waygo.app`
- пароль: `AdminWayGo123`

После входа открывается панель `/admin` со вкладками пользователей, бронирований, сообщений и **БД** (таблицы SQLite и маршруты). В профиле у администратора также есть кнопка «База данных».

Для своего деплоя задай `WAYGO_ADMIN_EMAIL` и `WAYGO_ADMIN_PASSWORD` перед запуском. Если пользователь с этой почтой уже есть, ему выдаётся роль администратора (пароль не перезаписывается).

Пример для PowerShell:

```powershell
$env:WAYGO_ADMIN_EMAIL = "admin@example.com"
$env:WAYGO_ADMIN_PASSWORD = "use-a-long-unique-password"
uvicorn backend.asgi:app --reload
```

Внешние API:

- `GET /api/weather?city=Казань` — геокодирование и погода через Open-Meteo.
- `GET /api/map?city=Казань` — координаты города для интерактивной карты.
- `GET /api/admin/overview` — данные админ-панели, только с токеном администратора.
