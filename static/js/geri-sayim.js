// data-hedef taşıyan öğelerde dönüş hedefine kalan süreyi saniyede bir günceller; geçince kırmızı olur.
(function () {
  function biçimle(ms) {
    var s = Math.floor(Math.abs(ms) / 1000);
    var sa = Math.floor(s / 3600), dk = Math.floor((s % 3600) / 60), sn = s % 60;
    var iki = function (n) { return (n < 10 ? "0" : "") + n; };
    return (sa ? sa + ":" + iki(dk) : dk) + ":" + iki(sn);
  }
  function güncelle() {
    var şimdi = Date.now();
    document.querySelectorAll("[data-hedef]").forEach(function (el) {
      var kalan = Date.parse(el.dataset.hedef) - şimdi;
      if (isNaN(kalan)) return;
      el.textContent = kalan >= 0 ? biçimle(kalan) + " kaldı" : biçimle(kalan) + " gecikti";
      el.classList.toggle("gecikti", kalan < 0);
    });
  }
  document.addEventListener("DOMContentLoaded", güncelle);
  document.addEventListener("htmx:afterSwap", güncelle);
  setInterval(güncelle, 1000);
})();
