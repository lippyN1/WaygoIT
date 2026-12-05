// Карта Leaflet и погода: помощники для билета, бронирования и страницы города.
function weatherDescription(code) {
  const c = Number(code);
  if (c === 0) return "Ясно";
  if ([1, 2, 3].includes(c)) return "Переменная облачность";
  if ([45, 48].includes(c)) return "Туман";
  if ([51, 53, 55, 56, 57].includes(c)) return "Морось";
  if ([61, 63, 65, 66, 67, 80, 81, 82].includes(c)) return "Дождь";
  if ([71, 73, 75, 77, 85, 86].includes(c)) return "Снег";
  if ([95, 96, 99].includes(c)) return "Гроза";
  return "Погодные условия";
}

function fallbackWeatherData(city) {
  const clean = (city || "Санкт-Петербург").trim();
  const key = clean.toLowerCase().replace("ё", "е");
  const presets = {
    "санкт-петербург": { name: "Санкт-Петербург", country: "Россия", temp: -2, app: -5, wind: 14, hum: 82, code: 3 },
    "петербург": { name: "Санкт-Петербург", country: "Россия", temp: -2, app: -5, wind: 14, hum: 82, code: 3 },
    "спб": { name: "Санкт-Петербург", country: "Россия", temp: -2, app: -5, wind: 14, hum: 82, code: 3 },
    "москва": { name: "Москва", country: "Россия", temp: -3, app: -6, wind: 12, hum: 78, code: 2 },
    "сочи": { name: "Сочи", country: "Россия", temp: 12, app: 10, wind: 9, hum: 68, code: 1 },
    "казань": { name: "Казань", country: "Россия", temp: -5, app: -9, wind: 15, hum: 80, code: 71 },
    "калининград": { name: "Калининград", country: "Россия", temp: 2, app: -1, wind: 16, hum: 84, code: 3 },
    "екатеринбург": { name: "Екатеринбург", country: "Россия", temp: -8, app: -12, wind: 13, hum: 76, code: 71 },
    "нижний новгород": { name: "Нижний Новгород", country: "Россия", temp: -4, app: -8, wind: 11, hum: 79, code: 3 },
    "минск": { name: "Минск", country: "Беларусь", temp: -2, app: -5, wind: 12, hum: 81, code: 3 },
    "ярославль": { name: "Ярославль", country: "Россия", temp: -4, app: -8, wind: 11, hum: 80, code: 3 },
  };
  const p = presets[key] || { name: clean, country: "Россия", temp: -1, app: -4, wind: 11, hum: 75, code: 2 };
  return {
    place: { name: p.name, country: p.country },
    weather: {
      temperature_2m: p.temp,
      apparent_temperature: p.app,
      wind_speed_10m: p.wind,
      relative_humidity_2m: p.hum,
      weather_code: p.code,
    },
  };
}

async function getPlaceWeather(city) {
  try {
    return await getWeather(city);
  } catch (err) {
    try {
      return await getWeatherDirect(city);
    } catch {
      return fallbackWeatherData(city);
    }
  }
}

function weatherMarkup(data) {
  const w = data.weather;
  const code = Number(w.weather_code);
  const icon = code === 0 ? "☀" : code >= 71 ? "❄" : code >= 61 ? "🌧" : "☁";
  const country = data.place.country ? `, ${esc(data.place.country)}` : "";
  return [
    `<div class="weather-icon" aria-hidden="true">${icon}</div>`,
    `<div class="weather-details">`,
    `<div class="weather-place">${esc(data.place.name)}${country}</div>`,
    `<div class="weather-temperature">${Math.round(w.temperature_2m)}°C</div>`,
    `<h3>${weatherDescription(code)}</h3>`,
    `<p>Ощущается как ${Math.round(w.apparent_temperature)}°C · Ветер ${Math.round(w.wind_speed_10m)} км/ч · Влажность ${Math.round(w.relative_humidity_2m)}%</p>`,
    `</div>`,
  ].join("");
}

let leafletReady = null;
const mapInstances = {};

function loadLeaflet() {
  if (window.L) return Promise.resolve(window.L);
  if (leafletReady) return leafletReady;
  leafletReady = new Promise((resolve, reject) => {
    const css = document.createElement("link");
    css.rel = "stylesheet";
    css.href = "https://cloudflare.com";
    document.head.appendChild(css);

    const loadScript = (src, fallbackSrc) => {
      const script = document.createElement("script");
      script.src = src;
      script.onload = () => (window.L ? resolve(window.L) : reject(new Error("Карта не загрузилась")));
      script.onerror = () => {
        if (fallbackSrc) {
          const css2 = document.createElement("link");
          css2.rel = "stylesheet";
          css2.href = "https://jsdelivr.net";
          document.head.appendChild(css2);
          loadScript(fallbackSrc, null);
        } else {
          leafletReady = null;
          reject(new Error("Не удалось загрузить библиотеку карты"));
        }
      };
      document.head.appendChild(script);
    };

    loadScript(
      "https://cloudflare.com",
      "https://jsdelivr.net"
    );
  });
  return leafletReady;
}

async function renderInteractiveMap(mapId, place, zoom = 12) {
  const mapEl = document.getElementById(mapId);
  if (!mapEl || !place) return;
  const L = await loadLeaflet();
  if (mapInstances[mapId]) {
    mapInstances[mapId].remove();
    delete mapInstances[mapId];
  }
  mapEl.innerHTML = "";
  mapEl.classList.add("is-ready");
  const map = L.map(mapEl, { attributionControl: false, zoomControl: true, scrollWheelZoom: true })
    .setView([place.latitude, place.longitude], zoom);

  L.tileLayer("https://{s}about:sanitized{z}/{x}/{y}{r}.png", {
    maxZoom: 19,
  }).addTo(map);

  L.circleMarker([place.latitude, place.longitude], {
    radius: 9,
    color: "#6558e8",
    weight: 2,
    fillColor: "#6558e8",
    fillOpacity: 0.92,
  }).addTo(map);

  mapInstances[mapId] = map;
  requestAnimationFrame(() => {
    map.invalidateSize();
    setTimeout(() => map.invalidateSize(), 120);
  });
  return map;
}

async function renderWeatherMap(city, { weatherHost, mapTitle, summary, mapId = "destination-map" } = {}) {
  let data = null;
  let weatherError = null;
  try {
    data = await getPlaceWeather(city);
    if (weatherHost) weatherHost.innerHTML = weatherMarkup(data);
    if (summary) {
      const temp = Math.round(data.weather.temperature_2m);
      const wind = Math.round(data.weather.wind_speed_10m);
      summary.textContent = `${temp}°C · ${weatherDescription(data.weather.weather_code)} · ветер ${wind} км/ч`;
    }
    if (mapTitle) mapTitle.textContent = `${data.place.name} на карте`;
  } catch (err) {
    weatherError = err;
    if (weatherHost) weatherHost.innerHTML = `<p class="empty-state">${esc(err.message)}</p>`;
    if (summary) summary.textContent = err.message;
  }
  const mapEl = document.getElementById(mapId);
  if (mapEl) {
    try {
      const mapData = await getMap(city);
      if (mapTitle && !data) mapTitle.textContent = `${mapData.place?.name || city} на карте`;
      await renderInteractiveMap(mapId, mapData.place || data?.place, mapData.zoom || 12);
    } catch (mapErr) {
      mapEl.innerHTML = `<p class="empty-state">${esc(mapErr.message || "Карта временно недоступна")}</p>`;
    }
  }
  if (weatherError) throw weatherError;
  return data;
}
