const tokenKey = "waygo_token";

function apiErrorDetail(data) {
  const d = data?.detail;
  if (typeof d === "string") return d;
  if (Array.isArray(d)) return d.map(item => item?.msg || item?.detail || String(item)).join("; ");
  if (d && typeof d === "object" && d.msg) return d.msg;
  return "Произошла ошибка";
}

async function api(url, options = {}) {
  const headers = { "Content-Type": "application/json", ...(options.headers || {}) };
  const token = localStorage.getItem(tokenKey);
  if (token) headers.Authorization = `Bearer ${token}`;
  const response = await fetch(url, { ...options, headers });
  const data = await response.json().catch(() => ({ detail: "Не удалось прочитать ответ сервера" }));
  if (!response.ok) throw new Error(apiErrorDetail(data));
  return data;
}

const getTrips = query => api("/api/trips" + (query && String(query) ? "?" + query : ""));
const getTrip = id => api(`/api/trips/${encodeURIComponent(id)}`);
const getSeats = id => api(`/api/trips/${encodeURIComponent(id)}/seats`);
const getWeather = city => api(`/api/weather?city=${encodeURIComponent(city)}`);
const getMap = city => api(`/api/map?city=${encodeURIComponent(city)}`);
const authMe = () => api("/api/auth/me");
const authLogin = body => api("/api/auth/login", { method: "POST", body: JSON.stringify(body) });
const authRegister = body => api("/api/auth/register", { method: "POST", body: JSON.stringify(body) });
const authLogout = () => api("/api/auth/logout", { method: "POST" });
const authLogoutAll = () => api("/api/auth/logout-all", { method: "POST" });
const authChangePassword = body => api("/api/auth/change-password", { method: "POST", body: JSON.stringify(body) });
const createBooking = body => api("/api/bookings", { method: "POST", body: JSON.stringify(body) });
const getBookings = () => api("/api/bookings");
const cancelBooking = id => api(`/api/bookings/${encodeURIComponent(id)}`, { method: "DELETE" });
const sendContact = body => api("/api/contacts", { method: "POST", body: JSON.stringify(body) });
const getAdminOverview = () => api("/api/admin/overview");

async function getWeatherDirect(city) {
  const geoHost = "geocoding-api." + "open-meteo" + ".com";
  const geoUrl = "https://" + geoHost + "/v1/search?name="
    + encodeURIComponent(city) + "&count=1&language=ru&format=json";
  const geoRes = await fetch(geoUrl);
  if (!geoRes.ok) throw new Error("Сервис поиска городов временно недоступен");
  const geo = await geoRes.json();
  const hit = (geo.results && geo.results[0]) || null;
  if (!hit) throw new Error("Город не найден. Проверь название и попробуй ещё раз.");
  const place = {
    name: hit.name || city,
    country: hit.country || "",
    latitude: Number(hit.latitude),
    longitude: Number(hit.longitude),
  };
  const apiHost = "api." + "open-meteo" + ".com";
  const weatherUrl = "https://" + apiHost + "/v1/forecast"
    + `?latitude=${place.latitude}&longitude=${place.longitude}`
    + "&current=temperature_2m,relative_humidity_2m,apparent_temperature,weather_code,wind_speed_10m"
    + "&timezone=auto";
  const weatherRes = await fetch(weatherUrl);
  if (!weatherRes.ok) throw new Error("Прогноз погоды временно недоступен");
  const weatherJson = await weatherRes.json();
  if (!weatherJson.current) throw new Error("Сервис погоды не вернул прогноз");
  return { place, weather: weatherJson.current };
}
