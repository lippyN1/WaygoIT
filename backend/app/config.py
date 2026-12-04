from pathlib import Path  # объект пути к файлам и папкам вместо обычных строк
import os  # чтение переменных окружения (база, почта и пароль администратора)

BACKEND_DIR = Path(__file__).resolve().parents[1]  # абсолютный путь к папке backend
BASE_DIR = BACKEND_DIR.parent  # корень проекта: рядом лежат backend и frontend
FRONTEND_DIR = BASE_DIR / "frontend"  # единственная папка, которую сервер отдаёт браузеру
DATABASE_DIR = BACKEND_DIR / "database"  # схема SQL и файл базы (в браузер не отдаётся)
SCHEMA_PATH = DATABASE_DIR / "schema.sql"  # CREATE TABLE для init_db
DB_PATH = Path(os.environ.get("WAYGO_DB", DATABASE_DIR / "waygo.db"))  # файл базы: из WAYGO_DB или backend/database/waygo.db

ADMIN_EMAIL = (os.getenv("WAYGO_ADMIN_EMAIL") or "admin@waygo.app").strip().lower()  # почта админа, без пробелов и в нижнем регистре
ADMIN_PASSWORD = os.getenv("WAYGO_ADMIN_PASSWORD") or "AdminWayGo123"  # пароль админа или учебный пароль по умолчанию
