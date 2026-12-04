// Camera scanning for the check-in page.
// Uses the browser's built-in BarcodeDetector (Chrome / Edge on Android, ChromeOS, macOS).
// If the browser has no BarcodeDetector or no camera access, the button stays hidden and
// the text box still works. Browsers only allow the camera on https:// or localhost.
(function () {
  var startBtn = document.getElementById("scan-start");
  var stopBtn = document.getElementById("scan-stop");
  var panel = document.getElementById("scanner");
  var video = document.getElementById("scanner-video");
  var status = document.getElementById("scanner-status");
  var form = document.getElementById("checkin-form");
  var input = document.getElementById("code");
  if (!startBtn || !form || !input) return;

  var supported = "BarcodeDetector" in window && navigator.mediaDevices &&
    typeof navigator.mediaDevices.getUserMedia === "function";
  if (!supported) return;  // the button stays hidden

  var stream = null;
  var running = false;
  var detector;

  window.BarcodeDetector.getSupportedFormats().then(function (formats) {
    if (formats.indexOf("qr_code") === -1) return;
    detector = new window.BarcodeDetector({ formats: ["qr_code"] });
    startBtn.hidden = false;
  }).catch(function () { /* leave hidden */ });

  function stop() {
    running = false;
    if (stream) stream.getTracks().forEach(function (t) { t.stop(); });
    stream = null;
    panel.hidden = true;
    startBtn.hidden = false;
  }

  function scanFrame() {
    if (!running) return;
    detector.detect(video).then(function (codes) {
      var hit = codes.find(function (c) { return c.rawValue && c.rawValue.indexOf("CER-TICKET:") === 0; });
      if (hit) {
        input.value = hit.rawValue;
        status.textContent = "Ticket found – checking…";
        stop();
        form.submit();
      } else {
        requestAnimationFrame(scanFrame);
      }
    }).catch(function () { requestAnimationFrame(scanFrame); });
  }

  startBtn.addEventListener("click", function () {
    navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" }, audio: false })
      .then(function (s) {
        stream = s;
        video.srcObject = s;
        panel.hidden = false;
        startBtn.hidden = true;
        status.textContent = "Point the camera at the QR code.";
        return video.play();
      })
      .then(function () { running = true; scanFrame(); })
      .catch(function () {
        stop();
        status.textContent = "Could not open the camera. Type or paste the code instead.";
        panel.hidden = false;
      });
  });

  stopBtn.addEventListener("click", stop);
  window.addEventListener("pagehide", stop);
})();
