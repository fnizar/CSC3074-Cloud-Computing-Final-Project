// Share buttons (templates/_share.html). Uses the device's share sheet where the browser
// has one (navigator.share), otherwise opens a small menu: Copy link, WhatsApp, Telegram,
// Email. Without JavaScript the page shows the plain event link instead.
(function () {
  function closeAll(except) {
    document.querySelectorAll("[data-share] .share__button[aria-expanded='true']").forEach(function (button) {
      if (button === except) return;
      button.setAttribute("aria-expanded", "false");
      document.getElementById(button.getAttribute("aria-controls")).hidden = true;
    });
  }

  function say(box, message) {
    var status = box.querySelector(".share__status");
    status.textContent = message;
    clearTimeout(status._timer);
    status._timer = setTimeout(function () { status.textContent = ""; }, 4000);
  }

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      // If the browser refuses the Clipboard API, fall back to the older way.
      return navigator.clipboard.writeText(text).catch(function () { return copyWithTextBox(text); });
    }
    return copyWithTextBox(text);
  }

  // Older browsers and plain-HTTP pages (such as the AWS load balancer address).
  function copyWithTextBox(text) {
    return new Promise(function (resolve, reject) {
      var area = document.createElement("textarea");
      area.value = text;
      area.setAttribute("readonly", "");
      area.style.position = "fixed";
      area.style.opacity = "0";
      document.body.appendChild(area);
      area.select();
      var ok = false;
      try { ok = document.execCommand("copy"); } catch (e) { ok = false; }
      document.body.removeChild(area);
      ok ? resolve() : reject();
    });
  }

  document.addEventListener("click", function (event) {
    var button = event.target.closest(".share__button");
    if (button) {
      var box = button.closest("[data-share]");
      var menu = document.getElementById(button.getAttribute("aria-controls"));
      if (navigator.share) {
        navigator.share({ title: box.dataset.title, url: box.dataset.url }).catch(function () {});
        return;
      }
      var open = button.getAttribute("aria-expanded") === "true";
      closeAll(button);
      button.setAttribute("aria-expanded", String(!open));
      menu.hidden = open;
      if (!open) menu.querySelector(".share__item").focus();
      return;
    }

    var copy = event.target.closest("[data-share-copy]");
    if (copy) {
      var shareBox = copy.closest("[data-share]");
      copyText(shareBox.dataset.url).then(
        function () { say(shareBox, "Copied! The link is ready to paste."); },
        function () { say(shareBox, "Could not copy. Copy this link: " + shareBox.dataset.url); }
      );
      return;
    }

    if (!event.target.closest(".share__menu")) closeAll(null);
  });

  // Escape closes an open menu and puts focus back on its button.
  document.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    var open = document.querySelector("[data-share] .share__button[aria-expanded='true']");
    if (open) {
      closeAll(null);
      open.focus();
    }
  });
})();
