// Каталог: фильтры, список рейсов из /api/trips и строка курса.
// Страница каталога: фильтры и список рейсов.
async function catalogInit() {  // страница каталога: фильтры и список рейсов
  const list = $("#trip-list");  // список карточек рейсов
  if (!list) return;  // списка нет — это не страница каталога
  const origin = $("#filter-origin");  // поле «откуда»
  const destination = $("#filter-destination");  // поле «куда»
  const transport = $("#filter-transport");  // выбор вида транспорта
  const sort = $("#sort-trips");  // выбор сортировки
  const params = new URLSearchParams(location.search);  // параметры адреса, например ?city=Казань
  origin.value = params.get("origin") || "";  // восстановить город отправления из адреса
  destination.value = params.get("destination") || "";  // восстановить город прибытия из адреса
  if (params.has("sort")) sort.value = params.get("sort");  // восстановить сортировку, если она была в адресе

  async function render() {  // заново запросить рейсы и нарисовать карточки
    list.innerHTML = '<div class="loading-card">Подбираем маршруты…</div>';  // показать загрузку, пока идёт запрос
    try {  // начать попытку, ошибку поймаем ниже
      const q = new URLSearchParams();  // параметры, которые уйдут в адрес каталога
      if (origin.value.trim()) q.set("origin", origin.value.trim());  // передать город отправления, если поле непустое
      if (destination.value.trim()) q.set("destination", destination.value.trim());  // передать город прибытия, если поле непустое
      if (transport.value !== "Все виды") q.set("transport", transport.value);  // вид транспорта; «Все виды» на сервер не отправляем
      // Дата с главной: в форме каталога отдельного поля даты нет.
      const homeDate = new URLSearchParams(location.search).get("date");  // дата с главной: в форме каталога отдельного поля даты нет
      if (homeDate) q.set("date", homeDate);  // передать дату, если она была в адресе
      q.set("sort", sort.value);  // выбранная сортировка
      const trips = await getTrips(q);  // запросить отфильтрованный список
      $("#results-count").textContent = `Найдено вариантов: ${trips.length}`;  // написать, сколько вариантов найдено
      if (!trips.length) {  // ничего не подошло
        list.innerHTML = '<div class="empty-state">По этим параметрам ничего не найдено. Попробуй изменить фильтры.</div>';  // подсказка сменить фильтры
        return;  // дальше рисовать нечего
      }  // конец блока
      list.innerHTML = trips.map(t => [  // собрать карточку каждого рейса
        `<article class="trip-card">`,  // начало карточки рейса
        `<div>`,  // открыть внутренний блок
        `<span class="trip-badge">${esc(t.badge)}</span>`,  // плашка вроде «Выгодно» или «Популярное»
        `<div class="trip-mainline">`,  // строка с временем выезда и прибытия
        `<div class="trip-city"><strong>${esc(t.depart)}</strong><small>${esc(t.origin)} · ${esc(t.origin_code)}</small></div>`,  // время и город отправления
        `<div class="trip-duration"><div class="duration-line"><span>✈</span></div>${esc(t.duration)}</div>`,  // длительность поездки
        `<div class="trip-city"><strong>${esc(t.arrive)}</strong><small>${esc(t.destination)} · ${esc(t.destination_code)}</small></div>`,  // время и город прибытия
        `</div>`,  // закрыть блок
        `<div class="trip-meta"><span>▣ ${esc(t.date)}</span><span>♧ ${esc(t.transport)}</span><span>✦ ${esc(t.carrier)}</span></div>`,  // дата, транспорт и перевозчик
        `</div>`,  // закрыть блок
        `<div class="trip-price">`,  // блок цены и кнопки
        `<div class="trip-price-value"><strong>${money(t.price)}</strong><small>за пассажира</small></div>`,  // цена за одного пассажира
        `<a class="button button-primary" href="/ticket?id=${t.id}">Выбрать →</a>`,  // кнопка открывает страницу этого билета
        `</div>`,  // закрыть блок
        `</article>`,  // закрыть карточку
      ].join("")).join("");  // склеить карточки в одну разметку
    } catch (e) {  // если запрос не удался
      list.innerHTML = `<div class="empty-state">${esc(e.message)}. Проверь, что сервер запущен.</div>`;  // запрос не удался — показать текст ошибки
    }  // конец блока
  }  // конец блока

  [origin, destination, transport, sort].forEach(el => {  // повесить обновление списка на каждый фильтр
    el.addEventListener(el.tagName === "INPUT" ? "input" : "change", render);  // поле слушает ввод, список — смену значения
  });  // конец вызова
  $("#reset-filters")?.addEventListener("click", () => {  // кнопка сброса фильтров
    origin.value = "";  // очистить «откуда»
    destination.value = "";  // очистить «куда»
    transport.value = "Все виды";  // вернуть «все виды транспорта»
    sort.value = "price_desc";  // сортировка «дорогие сверху»
    render();  // показать список с текущими фильтрами
  });  // конец вызова
  render();  // показать список с текущими фильтрами
}  // конец блока

// Строка курса евро на странице каталога.
async function externalCurrency() {  // строка курса евро на странице каталога
  const target = $("#currency-demo");  // место для курса
  if (!target) return;  // блока нет — курс на этой странице не нужен
  try {  // начать попытку, ошибку поймаем ниже
    const d = await getEurRate();  // курс евро к рублю из api.js
    const rub = Number(d.rates.RUB).toLocaleString("ru-RU", { maximumFractionDigits: 2 });  // рубли с двумя знаками после запятой
    target.textContent = `Ориентировочный курс: 1 € ≈ ${rub} ₽`;  // показать курс на странице
    target.dataset.source = "Frankfurter API";  // запомнить, что курс пришёл из Frankfurter
  } catch {  // этот сбой не прерывает остальной сценарий
    target.textContent = "Конвертация валюты временно недоступна";  // запасная фраза, если сервис не ответил
    target.dataset.source = "fallback";  // пометка, что показана запасная фраза
  }  // конец блока
}  // конец блока

document.addEventListener("DOMContentLoaded", () => {  // когда страница разобрана
  catalogInit();  // запуск страницы
  externalCurrency();  // запуск страницы
});  // конец вызова
