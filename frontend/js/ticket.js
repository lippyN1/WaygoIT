// Карточка рейса: детали, цена, погода пункта прибытия.
// Страница одного билета.
async function ticketInit() {  // страница одного билета
  const host = $("#ticket-detail");  // блок подробностей рейса
  if (!host) return;  // блока нет — на этой странице список не нужен
  const id = new URLSearchParams(location.search).get("id") || "1";  // номер рейса из адреса, иначе рейс 1
  try {  // начать попытку, ошибку поймаем ниже
    const t = await getTrip(id);  // данные рейса с сервера
    host.innerHTML = [  // вставить маршрут, цену, кнопку места и блок погоды
      `<article class="detail-card">`,  // начало карточки рейса
      `<span class="trip-badge">${esc(t.badge)}</span>`,  // плашка вроде «Выгодно» или «Популярное»
      `<h2>${esc(t.origin)} — ${esc(t.destination)}</h2>`,  // заголовок маршрута
      `<p class="muted">${esc(t.transport)} · ${esc(t.carrier)} · ${esc(t.date)}</p>`,  // транспорт, перевозчик и дата
      `<div class="detail-route">`,  // полоса с временем отправления и прибытия
      `<div class="detail-city"><strong>${esc(t.depart)}</strong><small>${esc(t.origin)} (${esc(t.origin_code)})</small></div>`,  // вылет или отправление
      `<div class="detail-route-center"><span>${esc(t.duration)}</span><div class="line"></div><small>Прямой маршрут</small></div>`,  // длительность и пометка «прямой маршрут»
      `<div class="detail-city"><strong>${esc(t.arrive)}</strong><small>${esc(t.destination)} (${esc(t.destination_code)})</small></div>`,  // прибытие
      `</div>`,  // закрыть блок
      `<div class="detail-stats">`,  // три факта о рейсе
      `<div class="stat-box"><small>Перевозчик</small><strong>${esc(t.carrier)}</strong></div>`,  // название перевозчика
      `<div class="stat-box"><small>Дата отправления</small><strong>${esc(t.date)}</strong></div>`,  // дата отправления
      `<div class="stat-box"><small>Вид транспорта</small><strong>${esc(t.transport)}</strong></div>`,  // самолёт, поезд или автобус
      `</div>`,  // закрыть блок
      `<div class="detail-bottom">`,  // цена и кнопка выбора места
      `<div class="detail-price"><small>Стоимость за пассажира</small><strong>${money(t.price)}</strong></div>`,  // стоимость за одного пассажира
      `<button class="button button-primary" id="choose-seat">Выбрать место <span>→</span></button>`,  // кнопка перехода к схеме мест
      `</div>`,  // закрыть блок
      `<p class="form-footnote">Рейс и цена приведены для демонстрации учебного проекта.</p>`,  // сноска, что это учебные данные
      `</article>`,  // закрыть карточку
      `<section class="content-card ticket-weather-block">`,  // блок погоды в пункте прибытия
      `<div class="eyebrow">ПОГОДА В ПУНКТЕ ПРИБЫТИЯ</div>`,  // маленький заголовок над погодой
      `<h2 class="ticket-weather-title">${esc(t.destination)}: перед поездкой</h2>`,  // название города прибытия
      `<div class="ticket-weather-summary" id="ticket-weather-summary"><div class="weather-loading">Загружаем прогноз…</div></div>`,  // место, куда подставится прогноз
      `<div id="ticket-map" class="destination-map ticket-map"></div>`,  // место для карты города
      `<a class="text-link" href="/explore?city=${encodeURIComponent(t.destination)}">Открыть подробную карту и прогноз →</a>`,  // ссылка на страницу города
      `</section>`,  // закрыть секцию
    ].join("");  // склеить части HTML без лишних пробелов
    $("#choose-seat").addEventListener("click", () => {  // клик по кнопке места
      location.href = `/booking?trip=${t.id}`;  // открыть бронирование этого рейса
    });  // конец вызова
    try {  // начать попытку, ошибку поймаем ниже
      await renderWeatherMap(t.destination, {  // подгрузить погоду и карту города прибытия
        weatherHost: $("#ticket-weather-summary"),  // карточка погоды встанет в блок сводки
        mapTitle: $(".ticket-weather-title"),  // заголовок блока погоды
        mapId: "ticket-map",  // карта рисуется в блоке ticket-map
      });  // конец вызова
    } catch (err) {  // запрос не удался, дальше обработаем ошибку
      const w = $("#ticket-weather-summary");  // блок сводки погоды
      if (w) {  // блок на странице есть
        w.innerHTML = `<p class="muted">${esc(err.message)}. Открой <a href="/explore?city=${encodeURIComponent(t.destination)}">карту и погоду</a>.</p>`;  // ошибка прогноза и ссылка на подробную страницу
      }  // конец блока
    }  // конец блока
  } catch (e) {  // если запрос не удался
    host.innerHTML = `<div class="empty-state">${esc(e.message)}. Вернись в <a class="text-link" href="/catalog">каталог</a>.</div>`;  // рейс не найден — предложить вернуться в каталог
  }  // конец блока
}  // конец блока

document.addEventListener("DOMContentLoaded", () => {  // когда страница разобрана
  ticketInit();  // запуск страницы
});  // конец вызова
