// The small robot on the shop and cart pages: tells the buyer what to do next, aloud when tapped.
(() => {
  const kotak = document.getElementById("bantu");
  const teks = document.getElementById("bantu-teks"), tujuan = document.getElementById("bantu-tujuan");
  const balon = document.getElementById("bantu-balon"), robot = document.getElementById("bantu-robot");
  const layarKecil = window.matchMedia("(max-width: 760px)").matches;  // there the bubble would cover the products and form
  let tutupNanti;
  const berisi = () => Object.keys(ambilKeranjang()).length > 0;

  const t = Bahasa.t;
  function pesan() {
    if (location.pathname === "/keranjang") {
      return berisi()
        ? [t("Isi nama dan nomor WhatsApp, pilih daerah tujuan atau ambil di toko, lalu tekan Kirim Pesanan.",
             "Isi namo jo nomor WhatsApp, piliah daerah tujuan atau ambiak ka kadai, lalu takan Kirim Pesanan."),
           t("Isi data pemesan", "Isi data pamasan"), "#checkout"]
        : [t("Keranjangnya masih kosong. Pilih jeruk dulu, yuk!", "Karanjangnyo masih kosong. Piliah limau dulu, yo!"),
           t("Pilih jeruk", "Piliah limau"), "/toko#produk"];
    }
    return berisi()
      ? [t("Jeruknya sudah masuk keranjang. Mau tambah lagi boleh, atau buka keranjang untuk memesan.",
           "Limaunyo alah masuak ka karanjang. Nio tambah lai buliah, atau bukak karanjang untuak mamasan."),
         t("Buka keranjang", "Bukak karanjang"), "/keranjang"]
      : [t("Pilih jeruknya, isi berapa kilo, lalu tekan tombol Keranjang.", "Piliah limaunyo, isi bara kilo, lalu takan tombol Keranjang."),
         t("Lihat jeruk", "Caliak limau"), "#produk"];
  }
  document.addEventListener("bahasa", () => { if (!balon.hidden) segarkan(); });
  function segarkan() {
    const [isi, label, ke] = pesan();
    teks.textContent = isi; tujuan.textContent = label; tujuan.href = ke;
  }
  function buka(ya) {
    clearTimeout(tutupNanti);
    balon.hidden = !ya;
    robot.setAttribute("aria-expanded", ya);
    if (ya) segarkan(); else Tanya.berhenti();
  }

  robot.addEventListener("click", () => {
    buka(balon.hidden);
    if (!balon.hidden) Suara.bicara(teks.textContent);
  });
  document.getElementById("bantu-tutup").addEventListener("click", () => {
    buka(false);
    try { sessionStorage.setItem("bantu-tutup", "1"); } catch (e) { /* private mode */ }
  });
  // Runs after the button's own handler has filled the cart.
  document.addEventListener("click", (e) => {
    if (!e.target.closest("button[data-id]")) return;
    buka(true);
    if (layarKecil) tutupNanti = setTimeout(() => buka(false), 6000);
  });

  let ditutup = false;
  try { ditutup = sessionStorage.getItem("bantu-tutup") === "1"; } catch (e) { /* private mode */ }
  kotak.hidden = false;
  buka(!ditutup && !layarKecil);
})();
