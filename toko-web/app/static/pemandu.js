// Front page: the robot introduces the shop one step at a time. Without JavaScript all steps simply show.
(() => {
  const el = (id) => document.getElementById(id);
  const langkah = [...document.querySelectorAll(".langkah")];
  const lanjut = el("pandu-lanjut"), kembali = el("pandu-kembali"), belanja = el("pandu-belanja"), tombolSuara = el("pandu-suara");
  const t = Bahasa.t;
  const teksAwal = () => t("Dengarkan perkenalan", "Danga pakenalan");
  const bicara = el("pandu-bicara"), kotakTanya = el("pandu-tanya"), kotakLangkah = el("pandu-kotak");
  let bertanya = false;
  let posisi = 0, mulai = false, bersuara = Suara.ada, jeda;

  function tampil() {
    langkah.forEach((l, i) => { l.hidden = i !== posisi; });
    const akhir = posisi === langkah.length - 1;
    kotakTanya.hidden = !bertanya; kotakLangkah.hidden = bertanya; bicara.hidden = bertanya;
    lanjut.textContent = !mulai || bertanya ? teksAwal() : akhir ? t("Ulangi dari awal", "Ulang dari awa") : t("Lanjut", "Lanjuik");
    belanja.textContent = akhir ? t("Mulai belanja", "Mulai babalanjo") : t("Langsung belanja", "Langsuang babalanjo");
    kembali.textContent = t("Kembali", "Baliak");
    tombolSuara.textContent = bersuara ? t("Suara: nyala", "Suaro: iduik") : t("Suara: mati", "Suaro: mati");
    kembali.hidden = bertanya || posisi === 0;
    el("pandu-posisi").textContent = bertanya ? "" : `${posisi + 1} dari ${langkah.length}`;
  }
  function ucapkan() {
    clearTimeout(jeda);
    if (!bersuara) return;
    const l = langkah[posisi];
    Suara.bicara(Bahasa.sekarang() === "min" ? l.dataset.ucapMin || l.dataset.ucap : l.dataset.ucap, () => {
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
  document.addEventListener("bahasa", () => { tampil(); if (mulai && !bertanya) ucapkan(); });
  tombolSuara.addEventListener("click", () => {
    bersuara = !bersuara;
    tampil();
    tombolSuara.setAttribute("aria-pressed", bersuara);
    clearTimeout(jeda);
    if (!bersuara) Suara.berhenti(); else if (mulai && !bertanya) ucapkan();
  });

  document.body.classList.add("pandu-aktif");
  lanjut.hidden = false;
  tombolSuara.hidden = !Suara.ada;
  tampil();
})();
