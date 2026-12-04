// Вход, регистрация и ссылка на аккаунт в шапке.
// Сохранённый токен значит, что сессия уже есть: ведём в кабинет, а не на форму входа.
function accountLink() {  // поправить ссылку аккаунта в шапке
  const token = localStorage.getItem(tokenKey);  // прочитать сохранённый токен, если пользователь уже входил
  const link = $("#account-link");  // ссылка «аккаунт» в шапке
  if (link && token) {  // есть и ссылка, и токен: человек уже вошёл
    link.textContent = "Мой аккаунт";  // текст ссылки для вошедшего
    link.href = "/account";  // вести в кабинет, а не на форму входа
  }  // конец блока
}  // конец блока

// Страница входа и регистрации.
function authInit() {  // страница входа и регистрации
  const tabs = $$(".auth-tab");  // вкладки «вход» и «регистрация»
  if (!tabs.length) return;  // вкладок нет — это не страница авторизации
  // Если сессия ещё жива, форму снова не показываем. Если токен просрочен — забываем только его.
  const savedToken = localStorage.getItem(tokenKey);  // токен прошлого входа
  if (savedToken) {  // токен есть: проверить, жива ли сессия
    authMe().then(me => {  // спросить сервер, кто вошёл
      location.replace(me.user?.is_admin ? "/admin" : "/account");  // админа отправить в панель, остальных в кабинет
    }).catch(() => {  // если сессия просрочена, токен просто забываем
      localStorage.removeItem(tokenKey);  // забыть просроченный токен
    });  // конец вызова
  }  // конец блока
  tabs.forEach(tab => tab.addEventListener("click", () => {  // клик по вкладке переключает форму
    tabs.forEach(t => {  // пройти по обеим вкладкам
      const on = t === tab;  // эта вкладка — нажатая
      t.classList.toggle("is-active", on);  // подсветить только нажатую
      t.setAttribute("aria-selected", String(on));  // сообщить, какая вкладка выбрана
    });  // конец вызова
    const reg = tab.dataset.mode === "register";  // нажата вкладка регистрации
    const login = $("#login-panel");  // панель входа
    const register = $("#register-panel");  // панель регистрации
    login.hidden = reg;  // форму входа спрятать, если открыта регистрация
    register.hidden = !reg;  // форму регистрации показать только на своей вкладке
    const active = reg ? register : login;  // панель, которая сейчас видна
    active.classList.remove("panel-replay");  // сбросить анимацию, чтобы она сыграла снова
    void active.offsetWidth;  // заставить браузер пересчитать стили перед повторной анимацией
    active.classList.add("panel-replay");  // заново проиграть появление панели
  }));  // конец обработчика
  $("#login-form")?.addEventListener("submit", async e => {  // отправка формы входа
    e.preventDefault();  // отменить обычную отправку формы
    const status = $("#login-status");  // строка статуса входа
    try {  // начать попытку, ошибку поймаем ниже
      const data = await authLogin({  // запрос входа
        email: $("#login-email").value.trim(),  // почта без пробелов по краям
        password: $("#login-password").value,  // пароль как ввели
      });  // конец вызова
      localStorage.setItem(tokenKey, data.token);  // сохранить токен сессии в браузере
      message(status, "Вход выполнен. Перенаправляем…", "success");  // сообщить, что вход прошёл
      const next = data.user?.is_admin ? "/admin" : "/account";  // админ идёт в панель, остальные в кабинет
      setTimeout(() => location.href = next, 350);  // через треть секунды открыть нужную страницу
    } catch (err) {  // запрос не удался, дальше обработаем ошибку
      message(status, err.message, "error");  // показать текст ошибки
    }  // конец блока
  });  // конец вызова
  $("#register-form")?.addEventListener("submit", async e => {  // отправка формы регистрации
    e.preventDefault();  // отменить обычную отправку формы
    const status = $("#register-status");  // строка статуса регистрации
    try {  // начать попытку, ошибку поймаем ниже
      const data = await authRegister({  // запрос создания аккаунта
        name: $("#register-name").value.trim(),  // имя без краевых пробелов
        email: $("#register-email").value.trim(),  // почта без краевых пробелов
        password: $("#register-password").value,  // пароль нового аккаунта
      });  // конец вызова
      localStorage.setItem(tokenKey, data.token);  // сохранить токен сессии в браузере
      message(status, "Аккаунт создан. Перенаправляем…", "success");  // сообщить, что аккаунт создан
      setTimeout(() => location.href = "/account", 350);  // через треть секунды открыть кабинет
    } catch (err) {  // запрос не удался, дальше обработаем ошибку
      message(status, err.message, "error");  // показать текст ошибки
    }  // конец блока
  });  // конец вызова
}  // конец блока

document.addEventListener("DOMContentLoaded", () => {  // когда страница разобрана
  accountLink();  // ссылка аккаунта в шапке
  authInit();  // вход и регистрация, если это страница авторизации
});  // конец вызова
