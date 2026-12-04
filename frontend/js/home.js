// Главная: форма поиска и популярные направления.
// Форма поиска на главной.
function homeSearch() {  // форма поиска на главной
  const form = $("#home-search");  // форма с городами и датой
  if (!form) return;  // формы нет — это не эта страница, выходим
  $("#swap-cities")?.addEventListener("click", () => {  // кнопка меняет города местами
    const a = $("#origin");  // поле города отправления
    const b = $("#destination");  // поле города прибытия
    [a.value, b.value] = [b.value, a.value];  // поменять значения двух полей
  });  // конец вызова
  form.addEventListener("submit", e => {  // отправка формы не перезагружает страницу
    e.preventDefault();  // отменить обычную отправку формы
    const q = new URLSearchParams();  // параметры, которые уйдут в адрес каталога
    if ($("#origin").value.trim()) q.set("origin", $("#origin").value.trim());  // город отправления, если введён
    if ($("#destination").value.trim()) q.set("destination", $("#destination").value.trim());  // город прибытия, если введён
    if ($("#travel-date").value) q.set("date", $("#travel-date").value);  // дата поездки, если выбрана
    location.href = "/catalog?" + q.toString();  // открыть каталог с этими параметрами
  });  // конец вызова
}  // конец блока

// Три карточки направлений на главной.
async function loadFeatured() {  // три карточки направлений на главной
  const host = $("#featured-trips");  // блок популярных направлений
  if (!host) return;  // блока нет — на этой странице список не нужен
  try {  // начать попытку, ошибку поймаем ниже
    const trips = await getTrips();  // все рейсы с сервера
    const picks = [trips.find(t => t.id === 12), trips.find(t => t.id === 2), trips.find(t => t.id === 4)].filter(Boolean);  // Сапсан в Петербург, Казань и Сочи; пропустить, если какого-то нет
    const classes = ["visual-petersburg", "visual-kazan", "visual-sochi"];  // класс картинки у каждой карточки
    const labels = ["КУЛЬТУРА И АТМОСФЕРА", "ВКУС ТРАДИЦИЙ", "МОРЕ РЯДОМ"];  // подпись на картинке
    host.innerHTML = picks.map((t, i) => [  // собрать карточки со ценой и ссылкой на билет
      `<article class="destination-card">`,  // начало карточки направления
      `<div class="destination-visual ${classes[i]}"><span class="visual-label">${labels[i]}</span></div>`,  // картинка и короткая подпись
      `<div class="destination-info">`,  // текст под картинкой
      `<div><h3>${esc(t.origin)} <span>→</span> ${esc(t.destination)}</h3><p>${esc(t.transport)} · ${esc(t.duration)}</p></div>`,  // маршрут, вид транспорта и длительность
      `<span class="price-tag">от ${money(t.price)}</span>`,  // цена «от …»
      `</div>`,  // закрыть блок
      `<a class="card-hit" href="/ticket?id=${t.id}" aria-label="Маршрут ${esc(t.origin)} — ${esc(t.destination)}"></a>`,  // вся карточка ведёт на страницу билета
      `</article>`,  // закрыть карточку
    ].join("")).join("");  // склеить карточки в одну разметку
  } catch (e) {  // если запрос не удался
    // Сервер не ответил: на странице остаются статичные карточки.
  }  // конец блока
}  // конец блока

document.addEventListener("DOMContentLoaded", () => {  // когда страница разобрана
  homeSearch();  // запуск страницы
  loadFeatured();  // запуск страницы
});  // конец вызова
