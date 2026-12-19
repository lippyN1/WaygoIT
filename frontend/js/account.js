async function accountInit() {
  const host = $("#account-bookings");
  if (!host) return;
  const token = localStorage.getItem(tokenKey);
  if (!token) {
    location.replace("/auth");
    return;
  }

  const actions = $(".profile-actions");

  async function loadAccountData() {
    const [me, items] = await Promise.all([authMe(), getBookings()]);
    const user = me.user || {};
    $("#profile-name").textContent = user.name || "Путешественник WayGo";
    $("#profile-email").textContent = user.email || "";
    $("#profile-avatar").textContent = (user.name || "W").trim().charAt(0).toLocaleUpperCase("ru-RU");
    $("#profile-booking-count").textContent = items.length;
    $("#profile-member-since").textContent = "Активен";
    if (user.is_admin && actions && !$("#admin-panel-link")) {
      actions.insertAdjacentHTML("beforeend", '<a class="button button-outline" id="admin-panel-link" href="/admin">База данных →</a>');
    }
    if (!items.length) {
      host.innerHTML = [
        `<div class="account-empty">`,
        `<span class="account-empty-icon">✈</span>`,
        `<h3>Пока нет бронирований</h3>`,
        `<p>Самое время запланировать первую поездку.</p>`,
        `<a class="button button-primary" href="/catalog">Посмотреть билеты →</a>`,
        `</div>`,
      ].join("");
    } else {
      host.innerHTML = items.map(b => [
        `<article class="ticket-history">`,
        `<strong>${esc(b.origin)} → ${esc(b.destination)}</strong>`,
        `<small>${esc(b.date)} · отправление ${esc(b.depart)} · место ${esc(b.seat)}</small>`,
	`<small>${esc(b.transport)} · ${esc(b.carrier)} · пассажир: ${esc(b.passenger_name)}</small>`,
        `<div class="history-price">${money(b.price)}</div>`,
        b.can_cancel
          ? `<button type="button" class="button button-small button-outline cancel-booking-btn" data-id="${b.booking_id}">Отменить бронь</button>`
          : `<small class="muted">Отмена недоступна (рейс отправился)</small>`,
        `</article>`,
      ].join("")).join("");

      $$(".cancel-booking-btn", host).forEach(btn => {
        btn.addEventListener("click", async () => {
          btn.disabled = true;
          try {
            await cancelBooking(btn.dataset.id);
            message($("#account-status"), "Бронирование отменено, место снова свободно.", "success");
            await loadAccountData();
          } catch (err) {
            message($("#account-status"), err.message, "error");
            btn.disabled = false;
          }
        });
      });
    }
  }

  try {
    await loadAccountData();
  } catch (e) {
    if (e.message.includes("Войдите") || e.message.includes("Сессия")) {
      localStorage.removeItem(tokenKey);
      location.replace("/auth");
      return;
    }
    host.innerHTML = `<p class="empty-state">${esc(e.message)}</p>`;
    message($("#account-status"), e.message, "error");
  }

  $("#logout-button")?.addEventListener("click", async () => {
    try {
      await authLogout();
    } catch {}
    localStorage.removeItem(tokenKey);
    location.replace("/auth");
  });

  $("#logout-all-button")?.addEventListener("click", async () => {
    try {
      await authLogoutAll();
    } catch {}
    localStorage.removeItem(tokenKey);
    location.replace("/auth");
  });

  $("#change-password-form")?.addEventListener("submit", async e => {
    e.preventDefault();
    const status = $("#password-status");
    const oldPassword = $("#old-password").value;
    const newPassword = $("#new-password").value;
    if (newPassword.trim().length < 8) {
      message(status, "Новый пароль не может состоять из пробелов (минимум 8 символов).", "error");
      return;
    }
    try {
      await authChangePassword({ old_password: oldPassword, new_password: newPassword });
      message(status, "Пароль обновлён. Выполняем вход заново…", "success");
      localStorage.removeItem(tokenKey);
      setTimeout(() => location.replace("/auth"), 800);
    } catch (err) {
      message(status, err.message, "error");
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  accountInit();
});
