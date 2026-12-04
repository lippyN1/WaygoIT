from contextlib import asynccontextmanager  # менеджер «жизнь приложения»: код до yield при старте, после yield при остановке

from fastapi import FastAPI  # приложение
from fastapi.staticfiles import StaticFiles  # раздача папок frontend: стили, скрипты, картинки

from .config import FRONTEND_DIR  # папка frontend
from .db import init_db  # создание таблиц и демо-данных
from .routes import register_routes  # подключение страниц и API


@asynccontextmanager  # функция ниже управляет стартом и остановкой сервера
async def lifespan(app):  # FastAPI вызовет её один раз при запуске
    init_db()  # перед приёмом запросов подготовить базу
    yield  # здесь приложение работает и отвечает на запросы


def create_app():  # собрать приложение: адреса и статика только из frontend
    app = FastAPI(title="WayGo — билеты на транспорт", version="1.0.0", lifespan=lifespan)  # создать API с названием, версией и подготовкой базы при старте
    register_routes(app)  # страницы и /api/*
    # Отдаём только css, js и images из frontend. Папки backend и database в раздачу не попадают.
    for folder in ("css", "js", "images"):  # три публичные папки
        app.mount(f"/{folder}", StaticFiles(directory=FRONTEND_DIR / folder), name=folder)  # адрес /css, /js, /images → frontend/<папка>
    return app  # готовое приложение для uvicorn
