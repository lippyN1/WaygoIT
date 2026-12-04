
import os  # чтение переменной окружения WAYGO_DB
import sqlite3  # встроенная база SQLite, отдельный сервер не нужен
from pathlib import Path  # путь к файлу базы как объект, а не строка

DB_PATH = Path(os.environ.get("WAYGO_DB") or Path(__file__).resolve().parent / "backend" / "database" / "waygo.db")  # файл базы: WAYGO_DB или backend/database/waygo.db

if not DB_PATH.exists():  # файла нет — проверять нечего
    print(f"ОШИБКА: файл БД не найден: {DB_PATH.resolve()}")  # показать полный путь, который искали
    raise SystemExit(1)  # завершить скрипт с кодом ошибки 1

try:  # любые ошибки SQLite поймаем ниже и напечатаем
    with sqlite3.connect(  # открыть базу и закрыть её при выходе из блока
        f"file:{DB_PATH.resolve().as_posix()}?mode=ro",  # полный путь и режим только чтения, чтобы скрипт ничего не записал
        uri=True,  # строка выше — это URI, а не обычное имя файла
        timeout=5  # ждать освобождения файла не дольше 5 секунд
    ) as conn:  # conn — соединение на время проверки
        # 1. Проверяем целостность файла БД
        result = conn.execute("PRAGMA integrity_check").fetchone()[0]  # SQLite сама проверяет, не повреждён ли файл; ждём «ok»
        print("Целостность:", result)  # вывести результат проверки

        # 2. Выводим все таблицы
        tables = conn.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            ORDER BY name
        """).fetchall()  # имена всех таблиц из служебного каталога SQLite, по алфавиту

        print("\nТаблицы:")  # заголовок списка
        for (table_name,) in tables:  # каждая строка результата — кортеж из одного имени
            print("-", table_name)  # напечатать имя с маркером

        # 3. Проверяем количество записей в каждой таблице
        print("\nКоличество записей:")  # заголовок счётчиков
        for (table_name,) in tables:  # снова пройти по тем же таблицам
            # Имя берётся из системного каталога SQLite
            safe_name = '"' + table_name.replace('"', '""') + '"'  # заключить имя в кавычки и удвоить " внутри, чтобы его нельзя было сломать как SQL
            count = conn.execute(
                f"SELECT COUNT(*) FROM {safe_name}"  # посчитать строки; имя уже экранировано
            ).fetchone()[0]  # единственное число в первой колонке
            print(f"{table_name}: {count}")  # «таблица: сколько строк»

except sqlite3.Error as error:  # файл есть, но SQLite не смогла его прочитать
    print("ОШИБКА SQLite:", error)  # показать текст ошибки базы
