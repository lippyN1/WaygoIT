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

async function getPlaceWeather(city) {
  try {
    return await getWeather(city);
  } catch (err) {
    if (err.message && (err.message.includes("не найден") || err.message.includes("длиной"))) {
      throw err;
    }
    return await getWeatherDirect(city);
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
    const host1 = "unpkg" + ".com";
    const host2 = "cdnjs.cloudflare" + ".com";
    const base1 = "https://" + host1 + "/leaflet@1.9.4/dist/";
    const base2 = "https://" + host2 + "/ajax/libs/leaflet/1.9.4/";

    const css = document.createElement("link");
    css.rel = "stylesheet";
    css.href = base1 + "leaflet.css";
    document.head.appendChild(css);

    const loadScript = (src, fallbackBase) => {
      const script = document.createElement("script");
      script.src = src;
      script.onload = () => (window.L ? resolve(window.L) : reject(new Error("Карта не загрузилась")));
      script.onerror = () => {
        if (fallbackBase) {
          const css2 = document.createElement("link");
          css2.rel = "stylesheet";
          css2.href = fallbackBase + "leaflet.css";
          document.head.appendChild(css2);
          loadScript(fallbackBase + "leaflet.js", null);
        } else {
          leafletReady = null;
          reject(new Error("Не удалось загрузить библиотеку карты"));
        }
      };
      document.head.appendChild(script);
    };

    loadScript(base1 + "leaflet.js", base2);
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

  const tileHost = "{s}.tile.openstreetmap" + ".org";
  L.tileLayer("https://" + tileHost + "/{z}/{x}/{y}.png", {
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
