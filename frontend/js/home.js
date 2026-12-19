function homeSearch() {
  const form = $("#home-search");
  if (!form) return;

  const dateField = $("#travel-date");
  if (dateField) {
    const d = new Date();
    d.setDate(d.getDate() + 1);
    dateField.value = d.toISOString().slice(0, 10);
  }

  $("#swap-cities")?.addEventListener("click", () => {
    const a = $("#origin");
    const b = $("#destination");
    [a.value, b.value] = [b.value, a.value];
  });

  form.addEventListener("submit", e => {
    e.preventDefault();
    const q = new URLSearchParams();
    if ($("#origin").value.trim()) q.set("origin", $("#origin").value.trim());
    if ($("#destination").value.trim()) q.set("destination", $("#destination").value.trim());
    if ($("#travel-date").value) q.set("date", $("#travel-date").value);
    location.href = "/catalog?" + q.toString();
  });
}

async function loadFeatured() {
  const host = $("#featured-trips");
  if (!host) return;
  try {
    const trips = await getTrips();
    const picks = [trips.find(t => t.id === 12), trips.find(t => t.id === 2), trips.find(t => t.id === 4)].filter(Boolean);
    const classes = ["visual-petersburg", "visual-kazan", "visual-sochi"];
    const labels = ["КУЛЬТУРА И АТМОСФЕРА", "ВКУС ТРАДИЦИЙ", "МОРЕ РЯДОМ"];
    host.innerHTML = picks.map((t, i) => [
      `<article class="destination-card">`,
      `<div class="destination-visual ${classes[i]}"><span class="visual-label">${labels[i]}</span></div>`,
      `<div class="destination-info">`,
      `<div><h3>${esc(t.origin)} <span>→</span> ${esc(t.destination)}</h3><p>${esc(t.transport)} · ${esc(t.duration)}</p></div>`,
      `<span class="price-tag">от ${money(t.price)}</span>`,
      `</div>`,
      `<a class="card-hit" href="/ticket?id=${t.id}" aria-label="Маршрут ${esc(t.origin)} — ${esc(t.destination)}"></a>`,
      `</article>`,
    ].join("")).join("");
  } catch {}
}

document.addEventListener("DOMContentLoaded", () => {
  homeSearch();
  loadFeatured();
});
