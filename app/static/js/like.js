// "Interested" buttons. The button is a normal form, so it works without JavaScript; this
// script sends the same form with fetch (the CSRF token travels in the form data) and
// updates the heart and count in place. If anything goes wrong it falls back to the form.
(function () {
  document.addEventListener("submit", function (event) {
    var form = event.target.closest("form[data-like]");
    if (!form || !window.fetch) return;
    event.preventDefault();
    var button = form.querySelector(".like__button");
    if (button.getAttribute("aria-busy") === "true") return;
    button.setAttribute("aria-busy", "true");

    fetch(form.action, {
      method: "POST",
      body: new FormData(form),
      headers: { "Accept": "application/json" },
      credentials: "same-origin"
    })
      .then(function (response) {
        if (!response.ok) throw new Error("HTTP " + response.status);
        return response.json();
      })
      .then(function (data) {
        // The same event can appear more than once on a page; keep every copy in step.
        document.querySelectorAll("form[data-like][action='" + form.getAttribute("action") + "']").forEach(function (other) {
          var otherButton = other.querySelector(".like__button");
          otherButton.setAttribute("aria-pressed", String(data.liked));
          other.querySelector(".like__count").textContent = data.count;
          var hidden = otherButton.querySelector(".visually-hidden");
          if (hidden) hidden.textContent = hidden.textContent.replace(/^ (person|people)/, data.count === 1 ? " person" : " people");
        });
        button.removeAttribute("aria-busy");
      })
      .catch(function () {
        button.removeAttribute("aria-busy");
        form.submit();  // e.g. the session expired: the normal post redirects to log in
      });
  });
})();
