// Все сетевые запросы сайта живут только здесь: остальные файлы вызывают эти функции.
// Ключ, под которым браузер хранит токен входа.
const tokenKey = "waygo_token";  // ключ, под которым браузер хранит токен входа

// Достать из ответа сервера понятную фразу об ошибке.
function apiErrorDetail(data) {  // достать понятную фразу об ошибке из ответа сервера
  const d = data?.detail;  // поле detail, если сервер его прислал
  if (typeof d === "string") return d;  // готовый текст ошибки возвращаем как есть
  if (Array.isArray(d)) return d.map(item => item?.msg || item?.detail || String(item)).join("; ");  // несколько ошибок полей склеиваем через точку с запятой
  if (d && typeof d === "object" && d.msg) return d.msg;  // если ошибка — объект, берём его текст msg
  return "Произошла ошибка";  // запасная фраза, если формат ошибки неизвестен
}  // конец блока

// Запрос к нашему серверу: JSON, токен входа и понятная ошибка.
async function api(url, options = {}) {  // запрос к нашему серверу: JSON, токен и понятная ошибка
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };  // заголовок JSON и всё, что передал вызывающий код
  const token = localStorage.getItem(tokenKey);  // прочитать сохранённый токен, если пользователь уже входил
  if (token) headers.Authorization = `Bearer ${token}`;  // приложить токен в виде Bearer, как ждёт сервер
  const response = await fetch(url, { ...options, headers });  // отправить запрос и дождаться ответа
  const data = await response.json().catch(() => ({ detail: "Не удалось прочитать ответ сервера" }));  // разобрать JSON или подставить ошибку чтения
  if (!response.ok) throw new Error(apiErrorDetail(data));  // код не 2xx: остановить вызов с текстом ошибки
  return data;  // успешный ответ отдать вызывающему коду
}  // конец блока

// Короткие обёртки над api(): страницы не пишут адреса и методы сами.
const getTrips = query => api("/api/trips" + (query && String(query) ? "?" + query : ""));  // список рейсов с фильтрами; query — URLSearchParams
const getTrip = id => api(`/api/trips/${encodeURIComponent(id)}`);  // один рейс по номеру
const getSeats = id => api(`/api/trips/${encodeURIComponent(id)}/seats`);  // схема мест рейса
const getWeather = city => api(`/api/weather?city=${encodeURIComponent(city)}`);  // погода по названию города
const getMap = city => api(`/api/map?city=${encodeURIComponent(city)}`);  // координаты города для карты
const authMe = () => api("/api/auth/me");  // кто сейчас вошёл
const authLogin = body => api("/api/auth/login", { method: "POST", body: JSON.stringify(body) });  // вход
const authRegister = body => api("/api/auth/register", { method: "POST", body: JSON.stringify(body) });  // регистрация
const authLogout = () => api("/api/auth/logout", { method: "POST" });  // выход
const createBooking = body => api("/api/bookings", { method: "POST", body: JSON.stringify(body) });  // создать бронь
const getBookings = () => api("/api/bookings");  // билеты текущего пользователя
const sendContact = body => api("/api/contacts", { method: "POST", body: JSON.stringify(body) });  // сообщение с формы контактов
const getAdminOverview = () => api("/api/admin/overview");  // сводка базы для администратора

// Курс евро к рублю: публичный Frankfurter API.
async function getEurRate() {  // курс евро к рублю
  const r = await fetch("https://api.frankfurter.app/latest?from=EUR&to=RUB");  // запросить курс евро к рублю
  if (!r.ok) throw new Error("API недоступен");  // сервис курса ответил ошибкой
  return r.json();  // разобрать ответ с курсом
}  // конец блока

// Запасной путь: спросить город и погоду напрямую, если наш сервер не ответил.
async function getWeatherDirect(city) {  // запасной путь: спросить город и погоду напрямую, если сервер не ответил
  const geoRes = await fetch(  // начать запрос поиска города
    `https://geocoding-api.open-meteo.com/v1/search?name=${encodeURIComponent(city)}&count=1&language=ru&format=json`  // адрес геокодера: одно лучшее совпадение на русском
  );  // конец вызова
  if (!geoRes.ok) throw new Error("Сервис поиска городов временно недоступен");  // геокодер ответил ошибкой
  const geo = await geoRes.json();  // разобрать ответ поиска города
  const hit = (geo.results && geo.results[0]) || null;  // первый найденный город или пусто
  if (!hit) throw new Error("Город не найден. Проверь название и попробуй ещё раз.");  // города с таким названием нет
  const place = {  // собрать имя, страну и координаты
    name: hit.name || city,  // название города, если сервис его не дал — то, что ввели
    country: hit.country || "",  // страна или пустая строка
    latitude: Number(hit.latitude),  // широта числом
    longitude: Number(hit.longitude),  // долгота числом
  };  // конец функции или объекта
  const weatherRes = await fetch(  // начать запрос прогноза
    "https://api.open-meteo.com/v1/forecast"  // адрес сервиса погоды
    + `?latitude=${place.latitude}&longitude=${place.longitude}`  // подставить координаты города
    + "&current=temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m"  // запросить температуру, влажность, ощущаемую, код и ветер
    + "&timezone=auto"  // время в часовом поясе этой точки
  );  // конец вызова
  if (!weatherRes.ok) throw new Error("Прогноз погоды временно недоступен");  // сервис прогноза не ответил
  const weatherJson = await weatherRes.json();  // разобрать JSON прогноза
  if (!weatherJson.current) throw new Error("Сервис погоды не вернул прогноз");  // в ответе нет блока «сейчас»
  return { place, weather: weatherJson.current };  // вернуть город и погоду в том же виде, что и наш API
}  // конец блока
