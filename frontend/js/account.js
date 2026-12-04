// Личный кабинет: профиль и история бронирований.
// Личный кабинет.
async function accountInit() {  // личный кабинет
  const host = $("#account-bookings");  // блок билетов в кабинете
  if (!host) return;  // блока нет — на этой странице список не нужен
  const token = localStorage.getItem(tokenKey);  // прочитать сохранённый токен, если пользователь уже входил
  if (!token) {  // токена нет — кабинет не показываем
    location.replace("/auth");  // сразу открыть страницу входа
    return;  // дальше рисовать нечего
  }  // конец блока
  try {  // начать попытку, ошибку поймаем ниже
    const [me, items] = await Promise.all([authMe(), getBookings()]);  // одновременно спросить «кто я» и список броней
    const user = me.user || {};  // данные пользователя или пустой объект
    $("#profile-name").textContent = user.name || "Путешественник WayGo";  // имя в шапке профиля
    $("#profile-email").textContent = user.email || "";  // почта под именем
    $("#profile-avatar").textContent = (user.name || "W").trim().charAt(0).toLocaleUpperCase("ru-RU");  // первая буква имени в аватаре
    $("#profile-booking-count").textContent = items.length;  // сколько билетов
    $("#profile-member-since").textContent = "Активен";  // короткая подпись статуса аккаунта
    if (user.is_admin) {  // это администратор
      const actions = $(".profile-actions");  // ряд кнопок профиля
      if (actions && !$("#admin-panel-link")) {  // кнопки есть и ссылки в панель ещё нет
        actions.insertAdjacentHTML("beforeend", '<a class="button button-outline" id="admin-panel-link" href="/admin">База данных →</a>');  // добавить кнопку перехода в панель базы
      }  // конец блока
    }  // конец блока
    if (!items.length) {  // броней нет
      host.innerHTML = [  // вставить маршрут, цену, кнопку места и блок погоды
        `<div class="account-empty">`,  // пустое состояние кабинета
        `<span class="account-empty-icon">✈</span>`,  // значок самолёта
        `<h3>Пока нет бронирований</h3>`,  // заголовок пустого списка
        `<p>Самое время запланировать первую поездку.</p>`,  // подсказка выбрать маршрут
        `<a class="button button-primary" href="/catalog">Посмотреть билеты →</a>`,  // кнопка в каталог
        `</div>`,  // закрыть блок
      ].join("");  // склеить части HTML без лишних пробелов
    } else {  // билеты есть
      host.innerHTML = items.map(b => [  // карточка каждого билета
        `<article class="ticket-history">`,  // начало карточки билета
        `<strong>${esc(b.origin)} → ${esc(b.destination)}</strong>`,  // маршрут
        `<small>${esc(b.date)} · отправление ${esc(b.depart)} · место ${esc(b.seat)}</small>`,  // дата, время отправления и место
        `<small>${esc(b.transport)} · ${esc(b.carrier)} · бронирование №${b.booking_id}</small>`,  // транспорт, перевозчик и номер брони
        `<div class="history-price">${money(b.price)}</div>`,  // цена билета
        `</article>`,  // закрыть карточку
      ].join("")).join("");  // склеить карточки в одну разметку
    }  // конец блока
  } catch (e) {  // если запрос не удался
    if (e.message.includes("Войдите") || e.message.includes("Сессия")) {  // сессия протухла
      localStorage.removeItem(tokenKey);  // забыть просроченный токен
      location.replace("/auth");  // сразу открыть страницу входа
      return;  // дальше рисовать нечего
    }  // конец блока
    host.innerHTML = `<p class="empty-state">${esc(e.message)}</p>`;  // в блоке погоды оставить текст ошибки
    message($("#account-status"), e.message, "error");  // другая ошибка остаётся на странице
  }  // конец блока
  $("#logout-button")?.addEventListener("click", async () => {  // кнопка «Выйти»
    try {  // начать попытку, ошибку поймаем ниже
      await authLogout();  // погасить сессию на сервере
    } catch {  // этот сбой не прерывает остальной сценарий
      // Выход на сервере мог не пройти — токен в браузере всё равно стираем.
    }  // конец блока
    localStorage.removeItem(tokenKey);  // забыть просроченный токен
    location.replace("/auth");  // сразу открыть страницу входа
  });  // конец вызова
}  // конец блока

document.addEventListener("DOMContentLoaded", () => {  // когда страница разобрана
  accountInit();  // запуск страницы
});  // конец вызова
