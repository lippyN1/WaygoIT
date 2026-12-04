// Страница «Карта и погода»: поиск города.
// Страница «исследовать город».
async function exploreInit() {  // страница «исследовать город»
  const form = $("#explore-form");  // форма поиска города
  if (!form) return;  // формы нет — это не эта страница, выходим
  const input = $("#explore-city");  // поле, куда вводят город
  const host = $("#explore-weather");  // блок карточки погоды
  const status = $("#explore-status");  // строка статуса под формой
  const mapEl = $("#destination-map");  // контейнер карты
  const params = new URLSearchParams(location.search);  // параметры адреса, например ?city=Казань
  if (params.get("city")) input.value = params.get("city");  // если город передан в адресе, подставить его в поле

  const run = async () => {  // один запуск поиска погоды и карты
    const city = input.value.trim();  // город без пробелов по краям
    host.innerHTML = '<div class="weather-loading">Загружаем прогноз…</div>';  // показать, что прогноз ещё грузится
    if (mapEl) mapEl.innerHTML = '<div class="weather-loading map-loading">Загружаем карту…</div>';  // показать, что карта ещё грузится
    message(status, "");  // стереть прошлый статус
    try {  // начать попытку, ошибку поймаем ниже
      const d = await renderWeatherMap(city, { weatherHost: host, mapTitle: $("#explore-map-title") });  // построить карточку и карту, заголовок взять со страницы
      const note = $("#explore-location-note");  // подсказка под картой
      if (note) note.textContent = `${d.place.name}: используй + / − для масштаба карты.`;  // написать, как менять масштаб
      message(status, "");  // стереть прошлый статус
    } catch (e) {  // если запрос не удался
      host.innerHTML = `<p class="empty-state">${esc(e.message)}</p>`;  // в блоке погоды оставить текст ошибки
      if (mapEl && !mapEl.querySelector(".leaflet-container")) {  // карты так и не появилось
        mapEl.innerHTML = `<p class="empty-state">Карта недоступна. Попробуй ещё раз.</p>`;  // написать, что карта недоступна
      }  // конец блока
      message(status, e.message, "error");  // показать ошибку в строке статуса
    }  // конец блока
  };  // конец функции или объекта

  form.addEventListener("submit", e => {  // отправка формы не перезагружает страницу
    e.preventDefault();  // отменить обычную отправку формы
    run();  // сразу запустить поиск
  });  // конец вызова
  run();  // сразу запустить поиск
}  // конец блока

document.addEventListener("DOMContentLoaded", () => {  // когда страница разобрана
  exploreInit();  // запуск страницы
});  // конец вызова
