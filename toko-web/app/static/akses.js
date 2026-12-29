// Accessibility menu. Each choice is a class on <html> (akses-besar, akses-kontras, ...), remembered in localStorage.
(() => {
  const buka = document.getElementById("akses-buka"), panel = document.getElementById("akses-panel");
  if (!buka) return;
  const akar = document.documentElement;
  let pilihan = {};
  try { pilihan = JSON.parse(localStorage.getItem("akses") || "{}"); } catch (e) { /* private mode */ }

  const tombol = [...panel.querySelectorAll("[data-akses]")];
  function terapkan() {
    tombol.forEach((t) => {
      const nyala = !!pilihan[t.dataset.akses];
      t.setAttribute("aria-pressed", nyala);
      akar.classList.toggle("akses-" + t.dataset.akses, nyala);
    });
    try { localStorage.setItem("akses", JSON.stringify(pilihan)); } catch (e) { /* private mode */ }
  }
  function tampil(ya) {
    panel.hidden = !ya;
    buka.setAttribute("aria-expanded", ya);
    if (ya) tombol[0].focus();
  }

  buka.addEventListener("click", () => tampil(panel.hidden));
  tombol.forEach((t) => t.addEventListener("click", () => {
    pilihan[t.dataset.akses] = !pilihan[t.dataset.akses];
    terapkan();
    ucap(t.textContent + (pilihan[t.dataset.akses] ? " nyala" : " mati"), true);
  }));
  document.getElementById("akses-reset").addEventListener("click", () => { pilihan = {}; terapkan(); });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape" && !panel.hidden) { tampil(false); buka.focus(); }
  });
  document.addEventListener("click", (e) => {
    if (!panel.hidden && !e.target.closest(".akses")) tampil(false);
  });

  // "Bacakan yang disentuh": reads aloud whatever is tapped or reached with the keyboard, for buyers who
  // cannot read the screen well. Uses the browser's own voice, so it needs no screen reader.
  const tts = window.speechSynthesis;
  function ucap(teks, paksa) {
    if (!tts || (!pilihan.bacakan && !paksa)) return;
    teks = (teks || "").replace(/\s+/g, " ").trim().slice(0, 300)
      .replace(/Rp\s?([\d.]+)/g, (_, n) => n.replace(/\./g, "") + " rupiah").replace(/\bkg\b/g, "kilo");
    if (!teks) return;
    tts.cancel();
    const u = new SpeechSynthesisUtterance(teks);
    u.lang = "id-ID";
    const suara = tts.getVoices().find((v) => v.lang.toLowerCase().startsWith("id"));
    if (suara) u.voice = suara;
    tts.speak(u);
  }
  const teksDari = (el) => {
    const sasaran = el.closest("a, button, label, input, select, textarea, h1, h2, h3, p, li, td, th, figcaption, [aria-label]");
    if (!sasaran || sasaran.closest(".akses-panel")) return "";
    if (sasaran.matches("input, select, textarea")) {
      const label = sasaran.labels && sasaran.labels[0];
      return (sasaran.getAttribute("aria-label") || (label && label.textContent) || sasaran.placeholder || "") +
        (sasaran.value ? ", isinya " + sasaran.value : "");
    }
    return sasaran.getAttribute("aria-label") || sasaran.innerText || sasaran.alt || "";
  };
  document.addEventListener("focusin", (e) => { if (e.target.matches("a, button, input, select, textarea")) ucap(teksDari(e.target)); });
  document.addEventListener("pointerup", (e) => { if (pilihan.bacakan) ucap(teksDari(e.target)); });
  terapkan();
})();
