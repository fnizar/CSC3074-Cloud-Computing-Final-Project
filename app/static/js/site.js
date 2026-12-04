// Small progressive enhancements. The site works without JavaScript.
(function () {
  // Mobile menu: the button opens and closes the nav and keeps aria-expanded in step,
  // so screen readers announce whether the menu is open.
  var toggle = document.querySelector(".nav-toggle");
  var nav = document.getElementById("site-nav");
  if (toggle && nav) {
    toggle.addEventListener("click", function () {
      var open = toggle.getAttribute("aria-expanded") === "true";
      toggle.setAttribute("aria-expanded", String(!open));
      nav.classList.toggle("is-open", !open);
    });
    // Escape closes the menu and returns focus to the button.
    document.addEventListener("keydown", function (event) {
      if (event.key === "Escape" && nav.classList.contains("is-open")) {
        toggle.setAttribute("aria-expanded", "false");
        nav.classList.remove("is-open");
        toggle.focus();
      }
    });
  }

  document.addEventListener("click", function (event) {
    // Dismissible alerts: the × button removes its alert.
    var close = event.target.closest(".alert__close");
    if (close) {
      var alert = close.closest(".alert");
      if (alert) alert.remove();
    }
  });
})();
