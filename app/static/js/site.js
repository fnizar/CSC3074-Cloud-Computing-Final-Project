// Small progressive enhancements. The site works without JavaScript.
document.addEventListener("click", function (event) {
  // Dismissible alerts: the × button removes its alert.
  var close = event.target.closest(".alert__close");
  if (close) {
    var alert = close.closest(".alert");
    if (alert) alert.remove();
  }
});
