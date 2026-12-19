async function catalogInit() {
  const list = $("#trip-list");
  if (!list) return;
  const origin = $("#filter-origin");
  const destination = $("#filter-destination");
  const dateInput = $("#filter-date");
  const transport = $("#filter-transport");
  const sort = $("#sort-trips");

  const params = new URLSearchParams(location.search);
  origin.value = params.get("origin") || "";
  destination.value = params.get("destination") || "";
  if (dateInput) dateInput.value = params.get("date") || "";
  if (params.get("transport")) transport.value = params.get("transport");
  sort.value = params.get("sort") || "price_desc";

  async function render() {
    list.innerHTML = '<div class="loading-card">Подбираем маршруты…</div>';
    try {
      const q = new URLSearchParams();
      if (origin.value.trim()) q.set("origin", origin.value.trim());
      if (destination.value.trim()) q.set("destination", destination.value.trim());
      if (dateInput && dateInput.value) q.set("date", dateInput.value);
      if (transport.value !== "Все виды") q.set("transport", transport.value);
      if (sort.value && sort.value !== "price_desc") q.set("sort", sort.value);

      const newUrl = q.toString() ? `/catalog?${q.toString()}` : "/catalog";
      history.replaceState(null, "", newUrl);

      const apiQuery = new URLSearchParams(q);
      apiQuery.set("sort", sort.value || "price_desc");

      const trips = await getTrips(apiQuery);
      $("#results-count").textContent = `Найдено вариантов: ${trips.length}`;
      if (!trips.length) {
        list.innerHTML = '<div class="empty-state">По этим параметрам ничего не найдено. Попробуй изменить фильтры.</div>';
        return;
      }
      list.innerHTML = trips.map(t => [
        `<article class="trip-card">`,
        `<div>`,
        `<span class="trip-badge">${esc(t.badge)}</span>`,
        `<div class="trip-mainline">`,
        `<div class="trip-city"><strong>${esc(t.depart)}</strong><small>${esc(t.origin)} · ${esc(t.origin_code)}</small></div>`,
        `<div class="trip-duration"><div class="duration-line"><span>✈</span></div>${esc(t.duration)}</div>`,
        `<div class="trip-city"><strong>${esc(t.arrive)}</strong><small>${esc(t.destination)} · ${esc(t.destination_code)}</small></div>`,
        `</div>`,
        `<div class="trip-meta"><span>▣ ${esc(t.date)}</span><span>♧ ${esc(t.transport)}</span><span>✦ ${esc(t.carrier)}</span></div>`,
        `</div>`,
        `<div class="trip-price">`,
        `<div class="trip-price-value"><strong>${money(t.price)}</strong><small>за пассажира</small></div>`,
        `<a class="button button-primary" href="/ticket?id=${t.id}">Выбрать →</a>`,
        `</div>`,
        `</article>`,
      ].join("")).join("");
    } catch (e) {
      list.innerHTML = `<div class="empty-state">${esc(e.message)}. Проверь, что сервер запущен.</div>`;
    }
  }

  [origin, destination, dateInput, transport, sort].filter(Boolean).forEach(el => {
    el.addEventListener(el.tagName === "INPUT" && el.type !== "date" ? "input" : "change", render);
  });

  $("#reset-filters")?.addEventListener("click", () => {
    origin.value = "";
    destination.value = "";
    if (dateInput) dateInput.value = "";
    transport.value = "Все виды";
    sort.value = "price_desc";
    history.replaceState(null, "", "/catalog");
    render();
  });

  render();
}

async function externalCurrency() {
  const target = $("#currency-demo");
  if (!target) return;
  try {
    const d = await getEurRate();
    const rub = Number(d.rates.RUB).toLocaleString("ru-RU", { maximumFractionDigits: 2 });
    target.textContent = `Ориентировочный курс: 1 € ≈ ${rub} ₽`;
    target.dataset.source = "Frankfurter API";
  } catch {
    target.textContent = "Конвертация валюты временно недоступна";
    target.dataset.source = "fallback";
  }
}

document.addEventListener("DOMContentLoaded", () => {
  catalogInit();
  externalCurrency();
});
