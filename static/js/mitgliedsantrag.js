(function () {
  "use strict";

  var form = document.getElementById("mitgliedsantrag-form");
  if (!form) return;

  var pad1 = new window.SignatureField(document.getElementById("signature-pad"));
  var pad2 = null;

  var zweite = document.getElementById("zweite-unterschrift-container");
  var abweichend = document.getElementById("abweichenderKontoinhaberCheckbox");
  var kontoinhaber = document.getElementById("id_kontoinhaber");
  var nameField = document.getElementById("id_name");

  function updateKontoinhaber(initial) {
    if (!abweichend.checked) {
      kontoinhaber.value = nameField.value;
      kontoinhaber.readOnly = true;
      zweite.hidden = true;
    } else {
      kontoinhaber.readOnly = false;
      if (!initial) kontoinhaber.value = "";
      zweite.hidden = false;
      if (!pad2) pad2 = new window.SignatureField(document.getElementById("signature-pad-2"));
      else pad2.resize();
    }
  }

  abweichend.addEventListener("change", function () { updateKontoinhaber(false); });
  nameField.addEventListener("input", function () {
    if (!abweichend.checked) kontoinhaber.value = nameField.value;
  });
  updateKontoinhaber(true);

  document.getElementById("clearSignature").addEventListener("click", function () { pad1.clear(); });
  document.getElementById("clearSignature2").addEventListener("click", function () { if (pad2) pad2.clear(); });

  form.addEventListener("submit", function () {
    document.getElementById("id_unterschrift_data").value = pad1.isEmpty() ? "" : pad1.toDataURL();
    document.getElementById("id_unterschrift_data_2").value =
      (abweichend.checked && pad2 && !pad2.isEmpty()) ? pad2.toDataURL() : "";
  });

  var checks = ["zustimmung", "ueber18", "angaben"].map(function (id) { return document.getElementById(id); });
  var submitBtn = document.getElementById("submitBtn");
  function toggleSubmit() {
    submitBtn.disabled = !checks.every(function (c) { return c.checked; });
  }
  checks.forEach(function (c) { c.addEventListener("change", toggleSubmit); });
  toggleSubmit();

  function bindModal(linkId, modalId, closeId) {
    var modal = document.getElementById(modalId);
    document.getElementById(linkId).addEventListener("click", function (e) {
      e.preventDefault();
      modal.style.display = "block";
    });
    document.getElementById(closeId).addEventListener("click", function () { modal.style.display = "none"; });
    window.addEventListener("click", function (e) { if (e.target === modal) modal.style.display = "none"; });
  }
  bindModal("datenschutzLink", "datenschutzModal", "closeDatenschutz");
  bindModal("pdfLink", "pdfModal", "closePdf");
})();
