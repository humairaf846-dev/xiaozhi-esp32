// Front page: the robot introduces the shop one step at a time. Without JavaScript all steps simply show.
(() => {
  const el = (id) => document.getElementById(id);
  const langkah = [...document.querySelectorAll(".langkah")];
  const lanjut = el("pandu-lanjut"), kembali = el("pandu-kembali"), belanja = el("pandu-belanja"), tombolSuara = el("pandu-suara");
  const teksAwal = lanjut.textContent;
  const bicara = el("pandu-bicara"), kotakTanya = el("pandu-tanya"), kotakLangkah = el("pandu-kotak");
  let bertanya = false;
  let posisi = 0, mulai = false, bersuara = Suara.ada, jeda;

  function tampil() {
    langkah.forEach((l, i) => { l.hidden = i !== posisi; });
    const akhir = posisi === langkah.length - 1;
    kotakTanya.hidden = !bertanya; kotakLangkah.hidden = bertanya; bicara.hidden = bertanya;
    lanjut.textContent = !mulai || bertanya ? teksAwal : akhir ? "Ulangi dari awal" : "Lanjut";
    belanja.textContent = akhir ? "Mulai belanja" : "Langsung belanja";
    kembali.hidden = bertanya || posisi === 0;
    el("pandu-posisi").textContent = bertanya ? "" : `${posisi + 1} dari ${langkah.length}`;
  }
  function ucapkan() {
    clearTimeout(jeda);
    if (!bersuara) return;
    Suara.bicara(langkah[posisi].dataset.ucap, () => {
      if (posisi < langkah.length - 1) jeda = setTimeout(() => ke(posisi + 1), 700);
    });
  }
  function ke(n) { posisi = n; tampil(); ucapkan(); }

  lanjut.addEventListener("click", () => {
    if (!mulai || bertanya) { mulai = true; bertanya = false; Tanya.berhenti(); ke(0); return; }  // the first tap also unlocks sound
    ke((posisi + 1) % langkah.length);
  });
  bicara.addEventListener("click", () => {
    clearTimeout(jeda); Suara.berhenti();
    bertanya = true; tampil();
    Suara.siapkan();
    Tanya.dengar();
  });
  kembali.addEventListener("click", () => ke(posisi - 1));
  tombolSuara.addEventListener("click", () => {
    bersuara = !bersuara;
    tombolSuara.textContent = bersuara ? "Suara: nyala" : "Suara: mati";
    tombolSuara.setAttribute("aria-pressed", bersuara);
    clearTimeout(jeda);
    if (!bersuara) Suara.berhenti(); else if (mulai && !bertanya) ucapkan();
  });

  document.body.classList.add("pandu-aktif");
  lanjut.hidden = false;
  tombolSuara.hidden = !Suara.ada;
  tampil();
})();
