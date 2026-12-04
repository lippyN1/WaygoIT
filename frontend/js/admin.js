// Панель администратора: сводка базы.
// Панель администратора.
async function adminInit() {  // панель администратора
  const root = $("#admin-root");  // корень панели
  if (!root) return;  // корня нет — это не страница админа
  const token = localStorage.getItem(tokenKey);  // прочитать сохранённый токен, если пользователь уже входил
  if (!token) {  // токена нет — кабинет не показываем
    location.replace("/auth");  // сразу открыть страницу входа
    return;  // дальше рисовать нечего
  }  // конец блока
  try {  // начать попытку, ошибку поймаем ниже
    const me = await authMe();  // проверить, кто открыл страницу
    if (!me.user?.is_admin) {  // это не администратор
      root.innerHTML = [  // собрать счётчики, кнопки и первую таблицу
        `<section class="content-card">`,  // карточка с сообщением
        `<h2>Нет доступа</h2>`,  // заголовок отказа
        `<p>Эта страница доступна только администратору.</p>`,  // пояснение, почему пусто
        `<a class="button button-primary" href="/account">Вернуться в профиль</a>`,  // кнопка назад в кабинет
        `</section>`,  // закрыть секцию
      ].join("");  // склеить части HTML без лишних пробелов
      return;  // дальше рисовать нечего
    }  // конец блока
    const data = await getAdminOverview();  // сводка базы: люди, брони, сообщения, рейсы
    const statNames = { users: "Пользователи", bookings: "Бронирования", messages: "Сообщения", trips: "Маршруты" };  // русские подписи четырёх счётчиков
    const stats = Object.entries(data.stats).map(([k, v]) =>  // пройти по счётчикам
      `<div class="admin-stat"><strong>${v}</strong><span>${statNames[k] || k}</span></div>`  // число и его подпись
    ).join("");  // склеить карточки счётчиков
    const table = (headers, rows) => [  // функция рисует таблицу с заголовками и строками
      `<div class="admin-table-wrap"><table class="admin-table">`,  // обёртка и начало таблицы
      `<thead><tr>${headers.map(h => `<th>${h}</th>`).join("")}</tr></thead>`,  // строка заголовков
      `<tbody>${rows || `<tr><td colspan="${headers.length}">Нет записей</td></tr>`}</tbody>`,  // строки или надпись «нет записей»
      `</table></div>`,  // закрыть таблицу
    ].join("");  // склеить части HTML без лишних пробелов
    const userRows = data.users.map(u => [  // строки таблицы пользователей
      `<tr>`,  // начало строки таблицы
      `<td>${u.id}</td>`,  // номер записи
      `<td>${esc(u.name)}</td>`,  // имя
      `<td>${esc(u.email)}</td>`,  // почта
      `<td>${esc((u.created_at || "").slice(0, 10))}</td>`,  // дата создания, только день
      `<td>${u.is_admin ? "Администратор" : "Пользователь"}</td>`,  // роль
      `</tr>`,  // конец строки таблицы
    ].join("")).join("");  // склеить карточки в одну разметку
    const bookingRows = data.bookings.map(b => [  // строки таблицы бронирований
      `<tr>`,  // начало строки таблицы
      `<td>${b.booking_id}</td>`,  // номер брони
      `<td>${esc(b.email)}</td>`,  // почта пользователя, который бронировал
      `<td>${esc(b.origin)} → ${esc(b.destination)}</td>`,  // маршрут брони
      `<td>${esc(b.date)}</td>`,  // дата поездки
      `<td>${esc(b.seat)}</td>`,  // место
      `<td>${money(b.price)}</td>`,  // цена
      `</tr>`,  // конец строки таблицы
    ].join("")).join("");  // склеить карточки в одну разметку
    const messageRows = data.messages.map(m => [  // строки таблицы сообщений с формы
      `<tr>`,  // начало строки таблицы
      `<td>${m.id}</td>`,  // номер сообщения
      `<td>${esc(m.name)}</td>`,  // имя отправителя
      `<td>${esc(m.email)}</td>`,  // почта отправителя
      `<td>${esc(m.message)}</td>`,  // текст сообщения
      `<td>${esc((m.created_at || "").slice(0, 10))}</td>`,  // дата сообщения, только день
      `</tr>`,  // конец строки таблицы
    ].join("")).join("");  // склеить карточки в одну разметку
    const tableChips = (data.tables || []).map(t =>  // плашки с именами таблиц базы
      `<div class="admin-db-chip"><strong>${esc(t.name)}</strong><span>${t.rows} записей</span></div>`  // имя таблицы и сколько в ней строк
    ).join("");  // склеить карточки счётчиков
    const tripRows = (data.trips || []).map(t => [  // строки таблицы маршрутов
      `<tr>`,  // начало строки таблицы
      `<td>${t.id}</td>`,  // номер рейса
      `<td>${esc(t.origin)} (${esc(t.origin_code)})</td>`,  // город отправления и его код
      `<td>${esc(t.destination)} (${esc(t.destination_code)})</td>`,  // город прибытия и его код
      `<td>${esc(t.transport)}</td>`,  // вид транспорта
      `<td>${esc(t.carrier)}</td>`,  // перевозчик
      `<td>${esc(t.date)}</td>`,  // дата рейса
      `<td>${esc(t.depart)}–${esc(t.arrive)}</td>`,  // время отправления и прибытия
      `<td>${money(t.price)}</td>`,  // цена рейса
      `</tr>`,  // конец строки таблицы
    ].join("")).join("");  // склеить карточки в одну разметку
    const panels = {  // заготовки четырёх вкладок
      users: `<h2>Пользователи</h2>${table(["ID", "Имя", "Почта", "Создан", "Роль"], userRows)}`,  // вкладка пользователей
      bookings: `<h2>Бронирования</h2>${table(["№", "Пользователь", "Маршрут", "Дата", "Место", "Цена"], bookingRows)}`,  // вкладка бронирований
      messages: `<h2>Сообщения</h2>${table(["ID", "Имя", "Почта", "Сообщение", "Дата"], messageRows)}`,  // вкладка сообщений
      db: [  // вкладка базы: таблицы и маршруты
        `<h2>База данных</h2>`,  // заголовок вкладки базы
        `<p class="muted admin-db-note">Таблицы SQLite и содержимое маршрутов. Хеши паролей и токены сессий не показываются.</p>`,  // пояснение, что пароли и токены скрыты
        `<div class="admin-db-tables">${tableChips}</div>`,  // плашки таблиц
        `<h3 class="admin-subheading">Маршруты (trips)</h3>`,  // подзаголовок списка рейсов
        table(["ID", "Откуда", "Куда", "Транспорт", "Перевозчик", "Дата", "Время", "Цена"], tripRows),  // таблица маршрутов
      ].join(""),  // склеить разметку вкладки базы
    };  // конец функции или объекта
    const tabButtons = [  // подписи кнопок вкладок
      ["users", "Пользователи"],  // вкладка пользователей
      ["bookings", "Бронирования"],  // вкладка бронирований
      ["messages", "Сообщения"],  // вкладка сообщений
      ["db", "БД"],  // вкладка базы
    ].map(([id, label], i) =>  // сделать кнопку из каждой пары
      `<button type="button" class="admin-tab${i === 0 ? " is-active" : ""}" role="tab" aria-selected="${i === 0}" data-admin-tab="${id}">${label}</button>`  // кнопка вкладки, первая сразу активна
    ).join("");  // склеить карточки счётчиков
    root.innerHTML = [  // собрать счётчики, кнопки и первую таблицу
      `<div class="admin-stats">${stats}</div>`,  // ряд счётчиков
      `<div class="admin-tabs" role="tablist" aria-label="Разделы панели">${tabButtons}</div>`,  // ряд вкладок
      `<section class="content-card admin-section" id="admin-panel">${panels.users}</section>`,  // сначала открыта вкладка пользователей
    ].join("");  // склеить части HTML без лишних пробелов
    const panel = $("#admin-panel");  // блок, содержимое которого меняется по вкладке
    $$(".admin-tab", root).forEach(tab => tab.addEventListener("click", () => {  // клик по вкладке
      $$(".admin-tab", root).forEach(t => {  // пройти по кнопкам вкладок
        const on = t === tab;  // эта вкладка — нажатая
        t.classList.toggle("is-active", on);  // подсветить только нажатую
        t.setAttribute("aria-selected", String(on));  // сообщить, какая вкладка выбрана
      });  // конец вызова
      panel.innerHTML = panels[tab.dataset.adminTab] || "";  // подставить HTML выбранной вкладки
    }));  // конец обработчика
  } catch (e) {  // если запрос не удался
    if (e.message.includes("Войдите") || e.message.includes("Сессия")) {  // сессия протухла
      localStorage.removeItem(tokenKey);  // забыть просроченный токен
      location.replace("/auth");  // сразу открыть страницу входа
      return;  // дальше рисовать нечего
    }  // конец блока
    root.innerHTML = `<section class="content-card"><h2>Не удалось загрузить базу</h2><p>${esc(e.message)}</p></section>`;  // показать ошибку загрузки панели
  }  // конец блока
}  // конец блока

document.addEventListener("DOMContentLoaded", () => {  // когда страница разобрана
  adminInit();  // запуск страницы
});  // конец вызова
