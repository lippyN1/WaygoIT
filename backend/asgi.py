import sys  # путь поиска модулей
from pathlib import Path  # путь к корню проекта

ROOT = Path(__file__).resolve().parents[1]  # корень проекта, где лежат backend и frontend
if str(ROOT) not in sys.path:  # корня нет в путях — добавить, чтобы работал и запуск из папки backend
    sys.path.insert(0, str(ROOT))

from backend.app import create_app  # фабрика приложения

app = create_app()  # точка входа для uvicorn: uvicorn backend.asgi:app
