// Форма обратной связи.
// Форма контактов.
function contactInit() {  // форма контактов
  const form = $("#contact-form");  // форма сообщения
  if (!form) return;  // формы нет — это не эта страница, выходим
  form.addEventListener("submit", async e => {  // отправка формы контактов
    e.preventDefault();  // отменить обычную отправку формы
    const status = $("#contact-status");  // строка результата отправки
    try {  // начать попытку, ошибку поймаем ниже
      const data = await sendContact({  // сохранить сообщение на сервере
        name: $("#contact-name").value.trim(),  // имя отправителя
        email: $("#contact-email").value.trim(),  // почта отправителя
        message: $("#contact-message").value.trim(),  // текст сообщения
      });  // конец вызова
      message(status, data.message, "success");  // показать ответ сервера «сообщение сохранено»
      form.reset();  // очистить поля формы
    } catch (err) {  // запрос не удался, дальше обработаем ошибку
      message(status, err.message, "error");  // показать текст ошибки
    }  // конец блока
  });  // конец вызова
}  // конец блока

document.addEventListener("DOMContentLoaded", () => {  // когда страница разобрана
  contactInit();  // запуск страницы
});  // конец вызова
