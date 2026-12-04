from fastapi import APIRouter, HTTPException  # маршрутизатор и HTTP-ошибка с кодом
import httpx  # HTTP-клиент: запросы к сервисам погоды и поиска города

router = APIRouter()  # группа адресов /api/weather и /api/map

# Погода и координаты: бесплатный Open-Meteo. Саму карту рисует браузер.
_HTTP_HEADERS = {"User-Agent": "WayGo/1.0 (educational travel demo)", "Accept": "application/json"}  # представляемся сервису и просим JSON

# Запасные координаты, если внешний поиск города временно недоступен.
_CITY_COORDS = {
    "санкт-петербург": ("Санкт-Петербург", "Россия", 59.93863, 30.31413),  # название, страна, широта, долгота
    "петербург": ("Санкт-Петербург", "Россия", 59.93863, 30.31413),  # короткое имя того же города
    "спб": ("Санкт-Петербург", "Россия", 59.93863, 30.31413),  # разговорное сокращение
    "москва": ("Москва", "Россия", 55.75204, 37.61781),
    "казань": ("Казань", "Россия", 55.78874, 49.12214),
    "сочи": ("Сочи", "Россия", 43.58547, 39.72315),
    "калининград": ("Калининград", "Россия", 54.70649, 20.51095),
    "нижний новгород": ("Нижний Новгород", "Россия", 56.32689, 44.00599),
    "екатеринбург": ("Екатеринбург", "Россия", 56.83801, 60.59746),
    "минск": ("Минск", "Беларусь", 53.90024, 27.55904),
    "ярославль": ("Ярославль", "Россия", 57.62987, 39.87368),
}

def _http_get(url: str, params: dict):  # GET к внешнему адресу с тремя попытками
    last_error = None  # сюда попадёт последняя ошибка, если все попытки неудачны
    for attempt in range(3):  # три одинаковые попытки
        try:  # одна попытка запроса
            response = httpx.get(url, params=params, headers=_HTTP_HEADERS,  # адрес, параметры запроса и заголовки
                                 timeout=12.0, follow_redirects=True, trust_env=False)  # ждать не дольше 12 секунд, идти по редиректам, не брать прокси из окружения
            response.raise_for_status()  # код 4xx/5xx превратить в исключение
            return response.json()  # разобрать тело как JSON и сразу вернуть его
        except (httpx.HTTPError, ValueError) as exc:  # сеть, HTTP-код или не-JSON
            last_error = exc  # запомнить и перейти к следующей попытке
    raise last_error or HTTPException(502, "Внешний сервис временно недоступен")  # отдать последнюю ошибку; 502 — чужой сервис не ответил

def _geocode_city(city: str):  # название города → название, страна и координаты
    city = city.strip()  # убрать пробелы по краям
    if len(city) < 2 or len(city) > 100:  # слишком короткое или слишком длинное название
        raise HTTPException(422, "Укажи название города длиной от 2 до 100 символов")  # 422: запрос понятен, но данные неверные
    key = city.lower().replace("ё", "е")  # ключ для словаря: нижний регистр и «ё» как «е»
    try:  # сначала спросить внешний геокодер
        payload = _http_get("https://geocoding-api.open-meteo.com/v1/search",  # поиск населённого пункта
                            {"name": city, "count": 1, "language": "ru", "format": "json"})  # одно лучшее совпадение на русском
        results = payload.get("results") or []  # список результатов или пустой список, если ключа нет
        if results:  # геокодер что-то нашёл
            place = results[0]  # берём первый (самый подходящий) вариант
            return {"name": place.get("name", city), "country": place.get("country", ""),  # имя и страна, с запасом на пустые поля
                    "latitude": float(place["latitude"]), "longitude": float(place["longitude"])}  # координаты как числа
    except Exception:  # сеть, разбор или неожиданный формат — переходим к локальному словарю
        results = []  # ниже по коду «ничего не нашли снаружи»
    if key in _CITY_COORDS:  # точное совпадение с запасным словарём
        name, country, lat, lon = _CITY_COORDS[key]  # распаковать четвёрку
        return {"name": name, "country": country, "latitude": lat, "longitude": lon}  # тот же формат, что у геокодера
    for known, meta in _CITY_COORDS.items():  # неточное совпадение: «петер» внутри «санкт-петербург» и наоборот
        if known in key or key in known:  # одна строка содержится в другой
            name, country, lat, lon = meta  # взять координаты этого города
            return {"name": name, "country": country, "latitude": lat, "longitude": lon}
    if not results:  # ни геокодер, ни словарь ничего не дали
        raise HTTPException(404, "Город не найден. Проверь название и попробуй ещё раз.")  # город неизвестен
    raise HTTPException(502, "Сервис поиска городов временно недоступен")  # геокодер ответил ошибкой, а запасного города нет

@router.get("/api/weather")  # прогноз по названию города
def weather_api(city: str):  # обязательный параметр city в адресе
    place = _geocode_city(city)  # сначала координаты
    try:  # запрос прогноза может не пройти
        payload = _http_get("https://api.open-meteo.com/v1/forecast", {  # API текущей погоды
            "latitude": place["latitude"], "longitude": place["longitude"],  # точка на карте
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",  # температура, влажность, ощущаемая, код погоды, ветер
            "timezone": "auto"})  # время в часовом поясе этой точки
        current = payload.get("current")  # блок «сейчас» или None
    except Exception:  # сервис не ответил
        raise HTTPException(502, "Прогноз погоды временно недоступен")
    if not current:  # ответ пришёл, но без текущих данных
        raise HTTPException(502, "Сервис погоды не вернул прогноз")
    return {"place": place, "weather": current}  # город и измерения для карточки на странице

@router.get("/api/map")  # координаты города для карты в браузере
def map_api(city: str):  # тот же параметр city
    place = _geocode_city(city)  # найти точку
    # Страница сама строит карту Leaflet по этим числам.
    return {"place": place, "latitude": place["latitude"], "longitude": place["longitude"], "zoom": 12}  # место, координаты и масштаб 12
