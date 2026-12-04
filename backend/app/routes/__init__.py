from fastapi import FastAPI  # само приложение, к которому подключаем группы адресов

from . import admin, auth, catalog, orders, pages, weather  # модули с адресами


def register_routes(app: FastAPI):  # подключить все группы адресов к приложению
    for module in (pages, catalog, auth, orders, weather, admin):  # страницы и API по очереди
        app.include_router(module.router)  # добавить адреса модуля
