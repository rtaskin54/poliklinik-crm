// Aday kartı: yazma kutusunda Enter gönderir (Shift+Enter yeni satır); arama çubuğunda geçen süre sayacı.
(function () {
  document.addEventListener("keydown", function (e) {
    var kutu = e.target;
    if (e.key !== "Enter" || e.shiftKey || e.isComposing || !kutu.matches("[data-enter-gonderir]")) return;
    e.preventDefault();
    if (kutu.value.trim()) kutu.form.requestSubmit();
  });

  function iki(n) { return (n < 10 ? "0" : "") + n; }
  function sayaclar() {
    document.querySelectorAll("[data-baslangic]").forEach(function (el) {
      var s = Math.max(0, Math.floor((Date.now() - Date.parse(el.dataset.baslangic)) / 1000));
      if (!isNaN(s)) el.textContent = Math.floor(s / 60) + ":" + iki(s % 60);
    });
  }
  // Yeni içerik gelince yazışmanın sonuna kaydır.
  function sonaKaydir() {
    document.querySelectorAll(".yazisma").forEach(function (el) { el.scrollTop = el.scrollHeight; });
  }
  document.addEventListener("DOMContentLoaded", function () { sayaclar(); sonaKaydir(); });
  document.addEventListener("htmx:afterSwap", function () { sayaclar(); sonaKaydir(); });
  setInterval(sayaclar, 1000);
})();
