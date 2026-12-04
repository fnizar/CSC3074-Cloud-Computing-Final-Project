// Shows the chosen poster image before the form is submitted (nothing is uploaded yet).
(function () {
  var input = document.querySelector('input[type="file"][name="poster"]');
  var box = document.getElementById("poster-preview");
  var img = document.getElementById("poster-preview-img");
  if (!input || !box || !img) return;
  var lastUrl = null;

  input.addEventListener("change", function () {
    var file = input.files && input.files[0];
    if (lastUrl) URL.revokeObjectURL(lastUrl);
    if (!file || !/^image\//.test(file.type)) return;
    lastUrl = URL.createObjectURL(file);  // a temporary local link to the file
    img.src = lastUrl;
    img.alt = "Preview of " + file.name;
    img.hidden = false;
    box.dataset.empty = "false";
  });
})();
