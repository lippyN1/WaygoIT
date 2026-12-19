from fastapi import APIRouter
from fastapi.responses import FileResponse

from .. import config

router = APIRouter()

def _page(name: str):
    return FileResponse(config.FRONTEND_DIR / name)

@router.get("/")
def home():
    return _page("index.html")

@router.get("/catalog")
def catalog():
    return _page("catalog.html")

@router.get("/ticket")
def ticket():
    return _page("ticket.html")

@router.get("/booking")
def booking():
    return _page("booking.html")

@router.get("/explore")
def explore():
    return _page("explore.html")

@router.get("/contacts")
def contacts():
    return _page("contacts.html")

@router.get("/auth")
def auth_page():
    return _page("auth.html")

@router.get("/account")
def account_page():
    return _page("account.html")

@router.get("/admin")
def admin_page():
    return _page("admin.html")

@router.get("/api/health")
def health():
    return {"ok": True}
