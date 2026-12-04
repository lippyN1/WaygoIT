// Бронирование: схема мест и форма пассажира.
// Выбранное место, номер рейса и его данные — общие для схемы и формы.
let selectedSeat = null;  // выбранное место, пока пусто
let selectedTrip = null;  // номер рейса из адреса
let selectedTripData = null;  // данные этого рейса

// Страница выбора места.
async function bookingInit() {  // страница выбора места
  const map = $("#seat-map");  // схема мест
  if (!map) return;  // схемы нет — это не страница бронирования
  const params = new URLSearchParams(location.search);  // параметры адреса, например ?city=Казань
  selectedTrip = params.get("trip");  // номер рейса из ?trip=
  if (selectedTrip) {  // рейс в адресе указан
    try {  // начать попытку, ошибку поймаем ниже
      selectedTripData = await getTrip(selectedTrip);  // сохранить данные рейса
      $("#booking-route-hint").textContent = `${selectedTripData.origin} → ${selectedTripData.destination} · ${selectedTripData.date}`;  // подписать маршрут и дату над схемой
      $("#selected-price").textContent = money(selectedTripData.price);  // показать цену выбранного рейса
      const wh = $("#booking-weather-title");  // заголовок погоды на странице брони
      const ws = $("#booking-weather-summary");  // короткая строка прогноза
      if (wh) wh.textContent = `Погода в ${selectedTripData.destination}`;  // подписать город прибытия
      if (ws) {  // строка прогноза на странице есть
        try {  // начать попытку, ошибку поймаем ниже
          await renderWeatherMap(selectedTripData.destination, { summary: ws });  // подставить короткий прогноз, карту здесь не рисуем отдельно
        } catch (err) {  // запрос не удался, дальше обработаем ошибку
          ws.textContent = "Прогноз сейчас недоступен. Попробуй открыть карту и погоду.";  // если прогноз не пришёл — короткая фраза
        }  // конец блока
      }  // конец блока
      const data = await getSeats(selectedTrip);  // заново спросить, какие места свободны
      map.innerHTML = data.seats.map(s => {  // нарисовать кнопку на каждое место
        const label = s.occupied  // подпись кнопки зависит от того, занято ли место
          ? "disabled aria-label='Место занято'"  // занятое место выключено
          : `aria-label="Выбрать место ${s.seat}"`;  // свободное место можно выбрать
        return `<button type="button" class="seat" data-seat="${s.seat}" ${label}>${s.seat}</button>`;  // кнопка с номером места
      }).join("");  // склеить куски разметки
      $$(".seat:not(:disabled)", map).forEach(b => {  // повесить клик только на свободные места
        b.addEventListener("click", () => {  // клик выбирает это место
          $$(".seat", map).forEach(x => x.classList.remove("selected"));  // снять выделение с остальных
          b.classList.add("selected");  // подсветить нажатое место
          selectedSeat = b.dataset.seat;  // запомнить номер места
          $("#selected-seat").textContent = selectedSeat;  // показать номер рядом с ценой
        });  // конец вызова
      });  // конец вызова
    } catch (e) {  // если запрос не удался
      map.innerHTML = `<p class="empty-state">${esc(e.message)}</p>`;  // рейс или места не загрузились
    }  // конец блока
  }  // конец блока
  $("#booking-form")?.addEventListener("submit", async e => {  // отправка формы бронирования
    e.preventDefault();  // отменить обычную отправку формы
    const status = $("#booking-message");  // строка результата брони
    if (!localStorage.getItem(tokenKey)) {  // человек не вошёл
      message(status, "Сначала войди или зарегистрируйся.", "error");  // попросить войти
      setTimeout(() => location.href = "/auth", 900);  // через мгновение открыть страницу входа
      return;  // дальше рисовать нечего
    }  // конец блока
    if (!selectedTripData) {  // рейс не выбран
      message(status, "Сначала выбери маршрут в каталоге.", "error");  // попросить выбрать маршрут
      return;  // дальше рисовать нечего
    }  // конец блока
    if (!selectedSeat) {  // место не выбрано
      message(status, "Выбери свободное место на схеме.", "error");  // попросить выбрать место
      return;  // дальше рисовать нечего
    }  // конец блока
    try {  // начать попытку, ошибку поймаем ниже
      const r = await createBooking({  // создать бронь на сервере
        trip_id: Number(selectedTrip),  // номер рейса числом
        seat: selectedSeat,  // выбранное место
        passenger_name: $("#passenger-name").value.trim(),  // имя пассажира без краевых пробелов
      });  // конец вызова
      message(status, `Бронирование №${r.booking.id} создано. Оплата не требуется в демо-версии.`, "success");  // сообщить номер брони
      await renderBookings();  // обновить список своих билетов
      const b = map.querySelector(`[data-seat="${selectedSeat}"]`);  // кнопка только что занятого места
      if (b) {  // кнопка на схеме нашлась
        b.disabled = true;  // выключить место: его уже нельзя выбрать
        b.classList.remove("selected");  // снять подсветку
      }  // конец блока
      selectedSeat = null;  // сбросить выбор
      $("#selected-seat").textContent = "Не выбрано";  // в сводке снова «не выбрано»
    } catch (err) {  // запрос не удался, дальше обработаем ошибку
      message(status, err.message, "error");  // показать текст ошибки
      if (err.message.includes("занято")) {  // место успели занять раньше
        const data = await getSeats(selectedTrip);  // заново спросить, какие места свободны
        const b = map.querySelector(`[data-seat="${selectedSeat}"]`);  // кнопка только что занятого места
        if (b) b.disabled = true;  // выключить кнопку занятого места
      }  // конец блока
    }  // конец блока
  });  // конец вызова
  await renderBookings();  // обновить список своих билетов
}  // конец блока

// Список своих билетов на странице брони.
async function renderBookings() {  // список своих билетов на странице брони
  const host = $("#my-bookings");  // блок списка билетов
  if (!host) return;  // блока нет — на этой странице список не нужен
  if (!localStorage.getItem(tokenKey)) {  // человек не вошёл
    host.innerHTML = '<p class="muted">Войди, чтобы увидеть свои бронирования.</p><a class="text-link" href="/auth">Войти →</a>';  // вместо списка — ссылка на вход
    return;  // дальше рисовать нечего
  }  // конец блока
  try {  // начать попытку, ошибку поймаем ниже
    const items = await getBookings();  // билеты текущего пользователя
    if (!items.length) {  // броней нет
      host.innerHTML = '<p class="muted">Пока нет билетов. Самое время выбрать маршрут!</p><a class="text-link" href="/catalog">Найти билет →</a>';  // предложить открыть каталог
      return;  // дальше рисовать нечего
    }  // конец блока
    host.innerHTML = items.map(b => [  // карточка каждого билета
      `<article class="ticket-history">`,  // начало карточки билета
      `<strong>${esc(b.origin)} → ${esc(b.destination)}</strong>`,  // маршрут
      `<small>${esc(b.date)} · ${esc(b.depart)} · место ${esc(b.seat)}</small>`,  // дата, время и место
      `<small>${esc(b.transport)} · ${esc(b.carrier)} · бронирование №${b.booking_id}</small>`,  // транспорт, перевозчик и номер брони
      `<div class="history-price">${money(b.price)}</div>`,  // цена билета
      `</article>`,  // закрыть карточку
    ].join("")).join("");  // склеить карточки в одну разметку
  } catch (e) {  // если запрос не удался
    host.innerHTML = `<p class="muted">${esc(e.message)}</p>`;  // ошибка запроса списка
  }  // конец блока
}  // конец блока

document.addEventListener("DOMContentLoaded", () => {  // когда страница разобрана
  bookingInit();  // запуск страницы
});  // конец вызова
