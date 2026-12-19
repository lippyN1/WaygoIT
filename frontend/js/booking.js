let selectedSeat = null;
let selectedTrip = null;
let selectedTripData = null;

async function bookingInit() {
  const map = $("#seat-map");
  if (!map) return;

  const form = $("#booking-form");

  async function renderSeatMap() {
    const data = await getSeats(selectedTrip);
    map.style.gridTemplateColumns = `repeat(${data.columns || 6}, minmax(44px, 1fr))`;
    map.innerHTML = data.seats.map(s => {
      const label = s.occupied
        ? "disabled aria-label='Место занято'"
        : `aria-label="Выбрать место ${s.seat}"`;
      return `<button type="button" class="seat" data-seat="${s.seat}" ${label}>${s.seat}</button>`;
    }).join("");
    $$(".seat:not(:disabled)", map).forEach(b => {
      b.addEventListener("click", () => {
        $$(".seat", map).forEach(x => x.classList.remove("selected"));
        b.classList.add("selected");
        selectedSeat = b.dataset.seat;
        $("#selected-seat").textContent = selectedSeat;
      });
    });
  }

  const params = new URLSearchParams(location.search);
  selectedTrip = params.get("trip");
  if (selectedTrip) {
    try {
      selectedTripData = await getTrip(selectedTrip);
      $("#booking-route-hint").textContent = `${selectedTripData.origin} → ${selectedTripData.destination} · ${selectedTripData.date} (${selectedTripData.transport}, мест: ${selectedTripData.capacity || 36})`;
      $("#selected-price").textContent = money(selectedTripData.price);
      const wh = $("#booking-weather-title");
      const ws = $("#booking-weather-summary");
      if (wh) wh.textContent = `Погода в ${selectedTripData.destination}`;
      if (ws) {
        try {
          await renderWeatherMap(selectedTripData.destination, { summary: ws });
        } catch {
          ws.textContent = "Прогноз сейчас недоступен. Попробуй открыть карту и погоду.";
        }
      }
      await renderSeatMap();
    } catch (e) {
      map.innerHTML = `<p class="empty-state">${esc(e.message)}</p>`;
    }
  }

  form?.addEventListener("submit", async e => {
    e.preventDefault();
    const status = $("#booking-message");
    if (!localStorage.getItem(tokenKey)) {
      message(status, "Сначала войди или зарегистрируйся.", "error");
      setTimeout(() => location.href = "/auth", 900);
      return;
    }
    if (!selectedTripData) {
      message(status, "Сначала выбери маршрут в каталоге.", "error");
      return;
    }
    if (!selectedSeat) {
      message(status, "Выбери свободное место на схеме.", "error");
      return;
    }
    const passengerName = $("#passenger-name").value.trim();
    if (passengerName.length < 2) {
      message(status, "Укажи имя и фамилию пассажира (минимум 2 символа).", "error");
      return;
    }
    try {
      const r = await createBooking({
        trip_id: Number(selectedTrip),
        seat: selectedSeat,
        passenger_name: passengerName,
      });
      message(status, `Бронирование создано. Оплата не требуется в демо-версии.`, "success");
      await renderBookings();
      selectedSeat = null;
      $("#selected-seat").textContent = "Не выбрано";
      await renderSeatMap();
    } catch (err) {
      message(status, err.message, "error");
      if (err.message.includes("занято")) {
        selectedSeat = null;
        $("#selected-seat").textContent = "Не выбрано";
        await renderSeatMap();
      }
    }
  });
  await renderBookings();
}

async function renderBookings() {
  const host = $("#my-bookings");
  if (!host) return;
  if (!localStorage.getItem(tokenKey)) {
    host.innerHTML = '<p class="muted">Войди, чтобы увидеть свои бронирования.</p><a class="text-link" href="/auth">Войти →</a>';
    return;
  }
  try {
    const items = await getBookings();
    if (!items.length) {
      host.innerHTML = '<p class="muted">Пока нет билетов. Самое время выбрать маршрут!</p><a class="text-link" href="/catalog">Найти билет →</a>';
      return;
    }
    host.innerHTML = items.map(b => [
      `<article class="ticket-history">`,
      `<strong>${esc(b.origin)} → ${esc(b.destination)}</strong>`,
      `<small>${esc(b.date)} · ${esc(b.depart)} · место ${esc(b.seat)}</small>`,
      `<small>${esc(b.transport)} · ${esc(b.carrier)} · бронирование №${b.booking_id}</small>`,
      `<div class="history-price">${money(b.price)}</div>`,
      `</article>`,
    ].join("")).join("");
  } catch (e) {
    host.innerHTML = `<p class="muted">${esc(e.message)}</p>`;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  bookingInit();
});
