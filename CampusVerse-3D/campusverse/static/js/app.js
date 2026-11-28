/* CampusVerse 3D — tiny vanilla JS for live countdowns and toast auto-dismiss. */
(function () {
  "use strict";

  function pad(n) { return String(n).padStart(2, "0"); }

  function tick() {
    var now = Date.now();
    document.querySelectorAll("[data-countdown]").forEach(function (el) {
      var target = Date.parse(el.getAttribute("data-countdown"));
      if (isNaN(target)) return;
      var diff = Math.floor((target - now) / 1000);
      if (diff <= 0) { el.textContent = el.getAttribute("data-live-text") || "LIVE NOW"; el.classList.add("text-violet"); return; }
      var d = Math.floor(diff / 86400), h = Math.floor((diff % 86400) / 3600), m = Math.floor((diff % 3600) / 60), s = diff % 60;
      el.textContent = (d > 0 ? d + "d " : "") + pad(h) + ":" + pad(m) + ":" + pad(s);
    });
  }

  document.addEventListener("DOMContentLoaded", function () {
    tick();
    setInterval(tick, 1000);
    document.querySelectorAll(".toast-stack .alert").forEach(function (el, i) {
      setTimeout(function () { el.style.transition = "opacity .4s ease"; el.style.opacity = "0"; setTimeout(function () { el.remove(); }, 450); }, 6000 + i * 600);
    });
    document.querySelectorAll("form[data-confirm]").forEach(function (form) {
      form.addEventListener("submit", function (e) { if (!window.confirm(form.getAttribute("data-confirm"))) e.preventDefault(); });
    });
  });
})();
