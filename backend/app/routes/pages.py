from fastapi import APIRouter  # группа адресов
from fastapi.responses import FileResponse  # ответ сервера готовым файлом (HTML-страницей)

from ..config import FRONTEND_DIR  # папка frontend — единственный источник страниц

router = APIRouter()  # группа адресов HTML-страниц

PAGES = {"home": "index.html", "catalog": "catalog.html", "ticket": "ticket.html",  # какое имя страницы какому HTML-файлу соответствует
         "booking": "booking.html", "contacts": "contacts.html", "auth": "auth.html", "explore": "explore.html", "account": "account.html", "admin": "admin.html"}

def page(name):  # найти HTML по короткому имени и отдать его браузеру
    return FileResponse(FRONTEND_DIR / PAGES[name])  # например name="home" → файл frontend/index.html

@router.get("/", include_in_schema=False)  # адрес / ; в схему OpenAPI эту страницу не включаем
def home(): return page("home")  # главная страница
@router.get("/catalog", include_in_schema=False)  # адрес каталога рейсов
def catalog(): return page("catalog")  # страница со списком и фильтрами
@router.get("/ticket", include_in_schema=False)  # адрес карточки одного рейса
def ticket_page(): return page("ticket")  # страница подробностей билета
@router.get("/booking", include_in_schema=False)  # адрес выбора места
def booking_page(): return page("booking")  # страница бронирования
@router.get("/explore", include_in_schema=False)  # адрес карты и погоды
def explore_page(): return page("explore")  # страница «исследовать город»
@router.get("/contacts", include_in_schema=False)  # адрес формы обратной связи
def contacts_page(): return page("contacts")  # страница контактов
@router.get("/auth", include_in_schema=False)  # адрес входа и регистрации
def auth_page(): return page("auth")  # страница авторизации
@router.get("/account", include_in_schema=False)  # адрес личного кабинета
def account_page(): return page("account")  # страница профиля и своих билетов
@router.get("/profile", include_in_schema=False)  # запасной адрес того же кабинета
def profile_page(): return page("account")  # /profile открывает тот же account.html
@router.get("/admin", include_in_schema=False)  # адрес панели администратора
def admin_page(): return page("admin")  # страница просмотра базы

@router.get("/health")  # служебная проверка, что сервер жив
def health(): return {"status":"ok","service":"WayGo"}  # короткий JSON: статус и имя сервиса
