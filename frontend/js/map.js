// Карта Leaflet и погода: помощники для билета, бронирования и страницы города.
// Код погоды Open-Meteo перевести в русскую фразу.
function weatherDescription(code) {  // код погоды Open-Meteo перевести в русскую фразу
  const c = Number(code);  // код погоды как число
  if (c === 0) return "Ясно";  // код 0 — ясно
  if ([1, 2, 3].includes(c)) return "Переменная облачность";  // коды 1–3 — переменная облачность
  if ([45, 48].includes(c)) return "Туман";  // коды 45 и 48 — туман
  if ([51, 53, 55, 56, 57].includes(c)) return "Морось";  // коды мороси
  if ([61, 63, 65, 66, 67, 80, 81, 82].includes(c)) return "Дождь";  // коды дождя
  if ([71, 73, 75, 77, 85, 86].includes(c)) return "Снег";  // коды снега
  if ([95, 96, 99].includes(c)) return "Гроза";  // коды грозы
  return "Погодные условия";  // для остальных кодов — общая фраза
}  // конец блока

// Сначала спросить погоду у WayGo, при сбое — напрямую у Open-Meteo.
async function getPlaceWeather(city) {  // сначала спросить погоду у WayGo, при сбое — напрямую у Open-Meteo
  try {  // начать попытку, ошибку поймаем ниже
    return await getWeather(city);  // обычный путь через наш API
  } catch (err) {  // запрос не удался, дальше обработаем ошибку
    try {  // начать попытку, ошибку поймаем ниже
      return await getWeatherDirect(city);  // попробовать прямой запрос из браузера
    } catch {  // этот сбой не прерывает остальной сценарий
      throw err;  // показать исходную ошибку сервера
    }  // конец блока
  }  // конец блока
}  // конец блока

// HTML карточки: иконка, город, температура, ветер и влажность.
function weatherMarkup(data) {  // собрать HTML карточки погоды
  const w = data.weather;  // измерения: температура, ветер, влажность
  const code = Number(w.weather_code);  // числовой код погоды для иконки и подписи
  const icon = code === 0 ? "☀" : code >= 71 ? "❄" : code >= 61 ? "🌧" : "☁";  // солнце, снег, дождь или облако
  const country = data.place.country ? `, ${esc(data.place.country)}` : "";  // страна через запятую, если она есть
  return [  // начать сборку HTML из частей
    `<div class="weather-icon" aria-hidden="true">${icon}</div>`,  // иконка погоды, для скринридера скрыта
    `<div class="weather-details">`,  // блок с городом и цифрами
    `<div class="weather-place">${esc(data.place.name)}${country}</div>`,  // название города и страна
    `<div class="weather-temperature">${Math.round(w.temperature_2m)}°C</div>`,  // температура, округлённая до градуса
    `<h3>${weatherDescription(code)}</h3>`,  // словесное описание: ясно, дождь, снег
    `<p>Ощущается как ${Math.round(w.apparent_temperature)}°C · Ветер ${Math.round(w.wind_speed_10m)} км/ч · Влажность ${Math.round(w.relative_humidity_2m)}%</p>`,  // ощущаемая температура, ветер и влажность
    `</div>`,  // закрыть блок
  ].join("");  // склеить части HTML без лишних пробелов
}  // конец блока

// Обещание загрузки карты, чтобы библиотека качалась один раз.
let leafletReady = null;  // обещание загрузки карты, чтобы библиотека качалась один раз
// Уже созданные карты по id контейнера, чтобы старую можно было убрать.
const mapInstances = {};  // уже созданные карты по id контейнера

// Подключить стили и скрипт Leaflet с CDN.
function loadLeaflet() {  // подключить стили и скрипт Leaflet с CDN
  if (window.L) return Promise.resolve(window.L);  // библиотека уже на странице — сразу её вернуть
  if (leafletReady) return leafletReady;  // загрузка уже идёт — подождать то же обещание
  leafletReady = new Promise((resolve, reject) => {  // начать загрузку и запомнить обещание
    const css = document.createElement("link");  // тег подключения стилей
    css.rel = "stylesheet";  // это таблица стилей
    css.href = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.css";  // адрес CSS Leaflet 1.9.4
    css.integrity = "sha256-p4NxAoJBhIIN+hmNHrzRCf9tD/miZyoHS5obTRR9BMY=";  // контрольная сумма стилей: браузер проверит файл
    css.crossOrigin = "";  // разрешить проверку подписи с чужого домена
    document.head.appendChild(css);  // вставить стили в страницу
    const script = document.createElement("script");  // тег скрипта библиотеки
    script.src = "https://unpkg.com/leaflet@1.9.4/dist/leaflet.js";  // адрес скрипта Leaflet
    script.integrity = "sha256-20nQCchB9co0qIjJZRGuk2/Z9VM+kNiyxNV1lvTlZBo=";  // контрольная сумма скрипта
    script.crossOrigin = "";  // то же разрешение для проверки подписи скрипта
    script.onload = () => window.L ? resolve(window.L) : reject(new Error("Карта не загрузилась"));  // скрипт пришёл: отдать объект L или ошибку
    script.onerror = () => reject(new Error("Не удалось загрузить карту"));  // файл карты не скачался
    document.head.appendChild(script);  // начать загрузку скрипта
  });  // конец вызова
  return leafletReady;  // вернуть обещание загрузки вызывающему коду
}  // конец блока

// Нарисовать интерактивную карту в элементе с id mapId.
async function renderInteractiveMap(mapId, place, zoom = 12) {  // нарисовать карту в элементе mapId, масштаб по умолчанию 12
  const mapEl = document.getElementById(mapId);  // контейнер карты на странице
  if (!mapEl || !place) return;  // некуда рисовать или нет координат — выходим
  const L = await loadLeaflet();  // дождаться библиотеки Leaflet
  if (mapInstances[mapId]) {  // карта в этом блоке уже была
    mapInstances[mapId].remove();  // убрать старую карту
    delete mapInstances[mapId];  // забыть ссылку на неё
  }  // конец блока
  mapEl.innerHTML = "";  // стереть надпись «загружаем»
  mapEl.classList.add("is-ready");  // пометить контейнер готовым для стилей карты
  const map = L.map(mapEl, { attributionControl: false, zoomControl: true, scrollWheelZoom: true })  // создать карту: зум колёсиком включён, чужая подпись снизу не нужна
    .setView([place.latitude, place.longitude], zoom);  // поставить центр на город и задать масштаб
  L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", {  // подложка OpenStreetMap из тайлов
    maxZoom: 19,  // дальше 19-го масштаба тайлов нет
  }).addTo(map);  // добавить слой на карту
  L.circleMarker([place.latitude, place.longitude], {  // фиолетовая точка в центре города
    radius: 9,  // радиус точки
    color: "#6558e8",  // цвет обводки
    weight: 2,  // толщина обводки
    fillColor: "#6558e8",  // цвет заливки
    fillOpacity: .92,  // заливка почти непрозрачная
  }).addTo(map);  // добавить слой на карту
  mapInstances[mapId] = map;  // запомнить карту, чтобы потом заменить
  // После отрисовки пересчитать размер: блок мог только что появиться.
  requestAnimationFrame(() => {  // после отрисовки кадра пересчитать размер карты
    map.invalidateSize();  // сказать карте, что контейнер уже виден
    setTimeout(() => map.invalidateSize(), 120);  // повторить через 120 мс: блок мог дорисоваться
  });  // конец вызова
  return map;  // вернуть объект карты
}  // конец блока

// Погода и карта для билета, бронирования и страницы города.
async function renderWeatherMap(city, { weatherHost, mapTitle, summary, mapId = "destination-map" } = {}) {  // погода и карта для билета, брони и страницы города
  let data = null;  // прогноза пока нет
  let weatherError = null;  // ошибки прогноза пока нет, карту всё равно попробуем
  try {  // начать попытку, ошибку поймаем ниже
    data = await getPlaceWeather(city);  // получить прогноз города
    if (weatherHost) weatherHost.innerHTML = weatherMarkup(data);  // если на странице есть блок — вставить карточку
    if (summary) {  // короткая строка погоды нужна на этой странице
      const temp = Math.round(data.weather.temperature_2m);  // температура до целого градуса
      const wind = Math.round(data.weather.wind_speed_10m);  // ветер до целого км/ч
      summary.textContent = `${temp}°C · ${weatherDescription(data.weather.weather_code)} · ветер ${wind} км/ч`;  // градусы, описание и ветер одной строкой
    }  // конец блока
    if (mapTitle) mapTitle.textContent = `${data.place.name} на карте`;  // заголовок «город на карте»
  } catch (err) {  // запрос не удался, дальше обработаем ошибку
    weatherError = err;  // запомнить ошибку прогноза
    if (weatherHost) weatherHost.innerHTML = `<p class="empty-state">${esc(err.message)}</p>`;  // вместо карточки показать текст ошибки
    if (summary) summary.textContent = err.message;  // в короткой строке тоже показать ошибку
  }  // конец блока
  const mapEl = document.getElementById(mapId);  // контейнер карты на странице
  if (mapEl) {  // контейнер карты на странице есть
    try {  // начать попытку, ошибку поймаем ниже
      const mapData = await getMap(city);  // координаты берём у нашего сервера
      if (mapTitle && !data) mapTitle.textContent = `${mapData.place?.name || city} на карте`;  // если прогноза нет, заголовок ставим по данным карты
      await renderInteractiveMap(mapId, mapData.place || data?.place, mapData.zoom || 12);  // нарисовать карту по точке и масштабу
    } catch (mapErr) {  // координаты или библиотека карты недоступны
      mapEl.innerHTML = `<p class="empty-state">${esc(mapErr.message || "Карта временно недоступна")}</p>`;  // показать текст вместо карты
    }  // конец блока
  }  // конец блока
  if (weatherError) throw weatherError;  // если прогноз не удался, сообщить вызывающему коду
  return data;  // успешный ответ отдать вызывающему коду
}  // конец блока
