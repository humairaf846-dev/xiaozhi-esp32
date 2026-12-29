// The robot's language on the website: "id" (Indonesia) or "min" (Minang). Remembered in localStorage and
// set as <html data-bahasa> before the page draws. Text in both languages is written as
// <span class="b-id">…</span><span class="b-min">…</span>; CSS shows the right one.
const Bahasa = (() => {
  const akar = document.documentElement;
  const sekarang = () => (akar.dataset.bahasa === "id" ? "id" : "min");  // Minang unless Indonesian was chosen
  let dikunci = false;
  try { dikunci = localStorage.getItem("bahasa-kunci") === "1"; } catch (e) { /* private mode */ }
  const t = (indonesia, minang) => (sekarang() === "min" ? minang : indonesia);

  function atur(kode) {
    kode = kode === "min" ? "min" : "id";
    if (kode === sekarang()) return;
    akar.dataset.bahasa = kode;
    try { localStorage.setItem("bahasa", kode); } catch (e) { /* private mode */ }
    segarkanTombol();
    document.dispatchEvent(new CustomEvent("bahasa", { detail: kode }));
  }
  function segarkanTombol() {
    document.querySelectorAll("[data-ganti-bahasa]").forEach((b) => {
      b.querySelector("span").textContent = t("Bahasa: Indonesia", "Baso: Minang");
      b.setAttribute("aria-label", t("Ganti bahasa robot ke bahasa Minang. Sekarang: Indonesia",
                                     "Ganti baso robot ka bahaso Indonesia. Kini: Minang"));
    });
  }
  document.addEventListener("click", (e) => {
    if (!e.target.closest("[data-ganti-bahasa]")) return;
    dikunci = true;  // picked by hand: the robot keeps this language until the button is pressed again
    try { localStorage.setItem("bahasa-kunci", "1"); } catch (err) { /* private mode */ }
    atur(sekarang() === "min" ? "id" : "min");
  });
  document.addEventListener("DOMContentLoaded", segarkanTombol);
  return { sekarang, t, atur, dikunci: () => dikunci };
})();
