from typing import Optional  # пометка, что значение может быть пустым (None)

from fastapi import APIRouter, HTTPException  # маршрутизатор группы адресов и HTTP-ошибка с кодом

from ..db import db  # открыть соединение с базой

router = APIRouter()  # группа адресов /api/trips*

@router.get("/api/trips")  # список рейсов с необязательными фильтрами в адресе
def list_trips(origin: Optional[str]=None, destination: Optional[str]=None,  # город отправления и город прибытия, можно не передавать
               transport: Optional[str]=None, date: Optional[str]=None, sort: str="price_desc"):  # вид транспорта, дата и сортировка (по умолчанию цена по убыванию)
    with db() as c:  # открыть базу на время запроса
        rows = [dict(r) for r in c.execute("SELECT * FROM trips").fetchall()]  # все рейсы превратить в обычные словари
    if origin:  # если в запросе указан город отправления
        rows = [t for t in rows if origin.lower() in t["origin"].lower()]  # оставить рейсы, где этот текст входит в название города
    if destination:  # если указан город прибытия
        rows = [t for t in rows if destination.lower() in t["destination"].lower()]  # такая же проверка по полю destination
    if transport and transport != "Все виды":  # фильтр по транспорту, пункт «Все виды» ничего не отсекает
        rows = [t for t in rows if t["transport"] == transport]  # точное совпадение: Самолёт, Поезд или Автобус
    if date:  # если передана дата
        rows = [t for t in rows if t["date"] == date]  # оставить рейсы только на эту дату
    if sort == "price": rows.sort(key=lambda t:t["price"])  # дешёвые сверху
    elif sort == "price_desc": rows.sort(key=lambda t:t["price"], reverse=True)  # дорогие сверху
    elif sort == "duration": rows.sort(key=lambda t:int(t["duration"].split()[0]) if t["duration"].split()[0].isdigit() else 999)  # короче по первому числу в строке длительности; если числа нет — в конец
    return rows  # отдать отфильтрованный и отсортированный список

@router.get("/api/trips/{trip_id}")  # один рейс по номеру в адресе
def get_trip(trip_id: int):  # номер приходит как целое число
    with db() as c:  # открыть базу
        row = c.execute("SELECT * FROM trips WHERE id=?", (trip_id,)).fetchone()  # найти строку с этим id; ? защищает от подстановки SQL
    if not row: raise HTTPException(404, "Рейс не найден")  # нет такой строки — ответ 404
    return dict(row)  # найденный рейс как словарь

@router.get("/api/trips/{trip_id}/seats")  # схема мест выбранного рейса
def seats(trip_id: int):  # номер рейса
    with db() as c:  # открыть базу
        exists = c.execute("SELECT id FROM trips WHERE id=?", (trip_id,)).fetchone()  # проверить, что рейс существует
        if not exists: raise HTTPException(404, "Рейс не найден")  # чужой номер — 404
        occupied = {r["seat"] for r in c.execute("SELECT seat FROM bookings WHERE trip_id=?", (trip_id,))}  # множество уже занятых мест этого рейса
    return {"trip_id":trip_id, "seats":[{"seat":f"{row}{letter}","occupied":f"{row}{letter}" in occupied}  # ответ: номер рейса и список мест
       for row in range(1,7) for letter in "ABCDEF"]}  # ряды 1–6 и буквы A–F, всего 36 мест; occupied=true, если место уже в бронях
