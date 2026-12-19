function accountLink() {
  const token = localStorage.getItem(tokenKey);
  const link = $("#account-link");
  if (link && token) {
    link.textContent = "Мой аккаунт";
    link.href = "/account";
  }
}

function authInit() {
  const tabs = $$(".auth-tab");
  if (!tabs.length) return;
  const savedToken = localStorage.getItem(tokenKey);
  if (savedToken) {
    authMe().then(me => {
      location.replace(me.user?.is_admin ? "/admin" : "/account");
    }).catch(() => {
      localStorage.removeItem(tokenKey);
    });
  }
  tabs.forEach(tab => tab.addEventListener("click", () => {
    tabs.forEach(t => {
      const on = t === tab;
      t.classList.toggle("is-active", on);
      t.setAttribute("aria-selected", String(on));
    });
    const reg = tab.dataset.mode === "register";
    const login = $("#login-panel");
    const register = $("#register-panel");
    login.hidden = reg;
    register.hidden = !reg;
    const active = reg ? register : login;
    active.classList.remove("panel-replay");
    void active.offsetWidth;
    active.classList.add("panel-replay");
  }));

  $("#login-form")?.addEventListener("submit", async e => {
    e.preventDefault();
    const status = $("#login-status");
    const password = $("#login-password").value;
    if (!password.trim()) {
      message(status, "Пароль не может состоять из одних пробелов.", "error");
      return;
    }
    try {
      const data = await authLogin({
        email: $("#login-email").value.trim(),
        password,
      });
      localStorage.setItem(tokenKey, data.token);
      message(status, "Вход выполнен. Перенаправляем…", "success");
      const next = data.user?.is_admin ? "/admin" : "/account";
      setTimeout(() => location.href = next, 350);
    } catch (err) {
      message(status, err.message, "error");
    }
  });

  $("#register-form")?.addEventListener("submit", async e => {
    e.preventDefault();
    const status = $("#register-status");
    const name = $("#register-name").value.trim();
    const password = $("#register-password").value;
    if (name.length < 2) {
      message(status, "Имя должно содержать минимум 2 символа без учёта пробелов.", "error");
      return;
    }
    if (password.trim().length < 8) {
      message(status, "Пароль не может состоять из пробелов (минимум 8 символов).", "error");
      return;
    }
    try {
      const data = await authRegister({
        name,
        email: $("#register-email").value.trim(),
        password,
      });
      localStorage.setItem(tokenKey, data.token);
      message(status, "Аккаунт создан. Перенаправляем…", "success");
      setTimeout(() => location.href = "/account", 350);
    } catch (err) {
      message(status, err.message, "error");
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  accountLink();
  authInit();
});
