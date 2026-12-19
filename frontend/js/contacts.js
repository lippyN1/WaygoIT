function contactInit() {
  const form = $("#contact-form");
  if (!form) return;
  let isSubmitting = false;

  form.addEventListener("submit", async e => {
    e.preventDefault();
    if (isSubmitting) return;
    isSubmitting = true;

    const status = $("#contact-status");
    const submitBtn = form.querySelector('button[type="submit"]');
    const originalText = submitBtn ? submitBtn.textContent : "";
    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.textContent = "Отправляем…";
    }

    try {
      const data = await sendContact({
        name: $("#contact-name").value.trim(),
        email: $("#contact-email").value.trim(),
        message: $("#contact-message").value.trim(),
      });
      message(status, data.message, "success");
      form.reset();
    } catch (err) {
      message(status, err.message, "error");
    } finally {
      isSubmitting = false;
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.textContent = originalText || "Отправить сообщение →";
      }
    }
  });
}

document.addEventListener("DOMContentLoaded", () => {
  contactInit();
});
