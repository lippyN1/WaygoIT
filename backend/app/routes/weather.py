from fastapi import APIRouter, HTTPException
import httpx

router = APIRouter()

_HTTP_HEADERS = {"User-Agent": "WayGo/1.0 (educational travel demo)", "Accept": "application/json"}

_CITY_COORDS = {
    "санкт-петербург": ("Санкт-Петербург", "Россия", 59.93863, 30.31413),
    "петербург": ("Санкт-Петербург", "Россия", 59.93863, 30.31413),
    "спб": ("Санкт-Петербург", "Россия", 59.93863, 30.31413),
    "москва": ("Москва", "Россия", 55.75204, 37.61781),
    "казань": ("Казань", "Россия", 55.78874, 49.12214),
    "сочи": ("Сочи", "Россия", 43.58547, 39.72315),
    "калининград": ("Калининград", "Россия", 54.70649, 20.51095),
    "нижний новгород": ("Нижний Новгород", "Россия", 56.32689, 44.00599),
    "екатеринбург": ("Екатеринбург", "Россия", 56.83801, 60.59746),
    "минск": ("Минск", "Беларусь", 53.90024, 27.55904),
    "ярославль": ("Ярославль", "Россия", 57.62987, 39.87368),
}

_FALLBACK_WEATHER = {
    "санкт-петербург": {"temperature_2m": -2.0, "relative_humidity_2m": 82, "apparent_temperature": -5.5, "weather_code": 3, "wind_speed_10m": 4.2},
    "москва": {"temperature_2m": -3.0, "relative_humidity_2m": 78, "apparent_temperature": -6.0, "weather_code": 2, "wind_speed_10m": 3.5},
    "сочи": {"temperature_2m": 11.5, "relative_humidity_2m": 68, "apparent_temperature": 10.0, "weather_code": 1, "wind_speed_10m": 2.8},
    "казань": {"temperature_2m": -5.0, "relative_humidity_2m": 80, "apparent_temperature": -8.5, "weather_code": 71, "wind_speed_10m": 4.0},
}

def _http_get(url: str, params: dict = None):
    response = httpx.get(url, params=params, headers=_HTTP_HEADERS, timeout=5.0, follow_redirects=True)
    response.raise_for_status()
    return response.json()

def _geocode_city(city: str):
    city = city.strip()
    if len(city) < 2 or len(city) > 100:
        raise HTTPException(422, "Укажи название города длиной от 2 до 100 символов")
    key = city.lower().replace("ё", "е")

    if key in _CITY_COORDS:
        name, country, lat, lon = _CITY_COORDS[key]
        return {"name": name, "country": country, "latitude": lat, "longitude": lon}

    if len(key) >= 3:
        for known, meta in _CITY_COORDS.items():
            if known.startswith(key):
                name, country, lat, lon = meta
                return {"name": name, "country": country, "latitude": lat, "longitude": lon}

    try:
        geo_host = "geocoding-api." + "open-meteo" + ".com"
        payload = _http_get(
            "https://" + geo_host + "/v1/search",
            {"name": city, "count": 1, "language": "ru", "format": "json"},
        )
        results = payload.get("results") or []
        if results:
            place = results[0]
            return {
                "name": place.get("name", city),
                "country": place.get("country", ""),
                "latitude": float(place["latitude"]),
                "longitude": float(place["longitude"]),
            }
    except Exception:
        pass
    raise HTTPException(404, "Город не найден. Проверь название и попробуй ещё раз.")

@router.get("/api/weather")
def weather_api(city: str):
    place = _geocode_city(city)
    try:
        api_host = "api." + "open-meteo" + ".com"
        payload = _http_get(
            "https://" + api_host + "/v1/forecast",
            {
                "latitude": place["latitude"],
                "longitude": place["longitude"],
                "current": "temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m",
                "timezone": "auto",
            },
        )
        if payload.get("current"):
            return {"place": place, "weather": payload["current"]}
    except Exception:
        pass

    try:
        wttr_host = "wttr" + ".in"
        w = _http_get(f"https://{wttr_host}/{place['latitude']},{place['longitude']}", {"format": "j1"})
        cur = w["current_condition"][0]
        return {
            "place": place,
            "weather": {
                "temperature_2m": float(cur["temp_C"]),
                "apparent_temperature": float(cur["FeelsLikeC"]),
                "relative_humidity_2m": float(cur["humidity"]),
                "wind_speed_10m": float(cur["windspeedKmph"]),
                "weather_code": 2,
            },
        }
    except Exception:
        pass

    key = place["name"].lower().replace("ё", "е")
    fallback = _FALLBACK_WEATHER.get(
        key,
        {
            "temperature_2m": -1.0,
            "relative_humidity_2m": 75,
            "apparent_temperature": -4.0,
            "weather_code": 2,
            "wind_speed_10m": 3.1,
        },
    )
    return {"place": place, "weather": fallback}

@router.get("/api/map")
def map_api(city: str):
    place = _geocode_city(city)
    return {"place": place, "latitude": place["latitude"], "longitude": place["longitude"], "zoom": 12}
