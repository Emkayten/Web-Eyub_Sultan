/* Allgemeine Seitenfunktionen. Jede Funktion prüft selbst, ob ihre Elemente vorhanden sind. */
(function () {
  "use strict";

  // Burger-Menü (mobil)
  var burger = document.getElementById("burger");
  var navMenu = document.getElementById("nav-menu");
  if (burger && navMenu) {
    burger.addEventListener("click", function () {
      var open = navMenu.classList.toggle("open");
      burger.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  // Dropdown per Klick (wichtig für Touch-Geräte)
  document.querySelectorAll(".dropdown-toggle").forEach(function (toggle) {
    toggle.addEventListener("click", function (e) {
      e.preventDefault();
      toggle.parentElement.classList.toggle("open");
    });
  });

  // 2-Klick-Lösung für externe Einbettungen (YouTube, Google Maps)
  document.querySelectorAll(".consent-embed").forEach(function (box) {
    var btn = box.querySelector(".consent-button");
    if (!btn) return;
    btn.addEventListener("click", function () {
      var iframe = document.createElement("iframe");
      iframe.src = box.dataset.embedSrc;
      iframe.title = box.dataset.embedTitle || "Eingebetteter Inhalt";
      iframe.setAttribute("allowfullscreen", "");
      iframe.setAttribute("loading", "lazy");
      iframe.setAttribute("referrerpolicy", "strict-origin-when-cross-origin");
      iframe.style.border = "0";
      iframe.width = "100%";
      iframe.height = box.dataset.embedHeight || "100%";
      box.innerHTML = "";
      box.appendChild(iframe);
    });
  });

  // Detail-Modals im Adminpanel: Zeile anklicken -> Daten aus data-*-Attributen anzeigen
  document.querySelectorAll("[data-detail-modal]").forEach(function (row) {
    row.addEventListener("click", function (e) {
      if (e.target.closest("form, a, button")) return;
      var modal = document.getElementById(row.dataset.detailModal);
      if (!modal) return;
      modal.querySelectorAll("[data-field]").forEach(function (el) {
        el.textContent = row.dataset[el.dataset.field] || "–";
      });
      modal.style.display = "flex";
    });
  });

  // Allgemeine Modals schließen
  document.querySelectorAll(".modal").forEach(function (modal) {
    modal.addEventListener("click", function (e) {
      if (e.target === modal || e.target.closest(".close-modal")) modal.style.display = "none";
    });
  });
  document.querySelectorAll("[data-open-modal]").forEach(function (btn) {
    btn.addEventListener("click", function () {
      var modal = document.getElementById(btn.dataset.openModal);
      if (modal) modal.style.display = "flex";
    });
  });

  // Sicherheitsabfrage vor dem Löschen
  document.querySelectorAll("form[data-confirm]").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      if (!window.confirm(form.dataset.confirm)) e.preventDefault();
    });
  });
})();
