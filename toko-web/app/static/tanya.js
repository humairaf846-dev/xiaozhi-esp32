// Talk to the guide robot: browser speech recognition -> /api/tanya -> spoken answer -> listen again.
const Tanya = (() => {
  const el = (id) => document.getElementById(id);
  const mik = el("tanya-mik"), kamu = el("tanya-kamu"), balasan = el("tanya-jawab"), form = el("tanya-form"), input = el("tanya-teks");
  const Pengenal = window.SpeechRecognition || window.webkitSpeechRecognition;
  let konteks = {}, rek = null, sibuk = false;

  function label(teks, aktif) { mik.textContent = teks; mik.classList.toggle("mendengar", !!aktif); }

  function dengar() {
    if (!Pengenal || rek || sibuk) return;
    const r = rek = new Pengenal();
    let hasil = "", galat = "";
    r.lang = "id-ID"; r.interimResults = true;
    r.onstart = () => label("Saya mendengarkan...", true);
    r.onresult = (e) => {
      hasil = [...e.results].map((x) => x[0].transcript).join(" ").trim();
      kamu.hidden = false; kamu.textContent = hasil;
    };
    r.onerror = (e) => { galat = e.error; };
    r.onend = () => {
      if (rek !== r) return;
      rek = null; label("Bicara");
      if (hasil) kirim(hasil, true);
      else if (galat === "not-allowed" || galat === "service-not-allowed") balasan.textContent = "Mikrofonnya belum diizinkan. Izinkan mikrofon di browser, atau ketik saja di bawah.";
      else if (galat === "no-speech") balasan.textContent = "Belum terdengar. Tekan Bicara, lalu coba lagi.";
      else if (galat && galat !== "aborted") balasan.textContent = "Suaranya belum bisa diproses. Coba lagi, atau ketik saja di bawah.";
    };
    try { r.start(); } catch (e) { rek = null; label("Bicara"); }
  }
  function berhenti() {
    const r = rek; rek = null;
    if (r) r.abort();
    label("Bicara");
    Suara.berhenti();
  }

  async function kirim(teks, lewatSuara) {
    if (sibuk) return;
    sibuk = true;
    kamu.hidden = false; kamu.textContent = teks;
    balasan.textContent = "Sebentar ya...";
    let d;
    try {
      const resp = await fetch("/api/tanya", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ teks, konteks }) });
      if (!resp.ok) throw new Error(resp.status);
      d = await resp.json();
    } catch (e) {
      balasan.textContent = "Maaf, sedang ada gangguan. Coba lagi sebentar lagi.";
      return;
    } finally { sibuk = false; }
    konteks = d.konteks;
    balasan.textContent = d.jawab;
    if (d.item) {
      const k = ambilKeranjang();
      k[d.item.id] = (k[d.item.id] || 0) + d.item.kg;
      simpanKeranjang(k);
      if (el("cart-table")) tampilkanKeranjang();
    }
    const pergi = () => { if (d.buka && location.pathname !== d.buka) location.href = d.buka; };
    // "Rp 20.000 per kg" reads wrongly aloud, so say it in words.
    const ucap = d.jawab.replace(/Rp\s?([\d.]+)/g, (_, n) => n.replace(/\./g, "") + " rupiah").replace(/\/kg\b/g, " per kilo").replace(/\bkg\b/g, "kilo").replace(/QRIS/g, "kris");
    const bicara = Suara.bicara(ucap, () => { if (d.buka) pergi(); else if (d.dengar && lewatSuara) dengar(); });
    if (!bicara && d.buka) setTimeout(pergi, 2500);
  }

  mik.hidden = !Pengenal;
  if (!Pengenal) balasan.textContent = "Ketik pertanyaannya, misalnya \u201cmau beli jeruk\u201d.";
  mik.addEventListener("click", () => { if (rek) berhenti(); else { Suara.siapkan(); dengar(); } });
  form.addEventListener("submit", (e) => {
    e.preventDefault();
    const teks = input.value.trim();
    if (!teks) return;
    if (rek) berhenti();
    input.value = "";
    Suara.siapkan();
    kirim(teks, false);
  });
  window.addEventListener("pagehide", berhenti);
  return { dengar, berhenti };
})();
