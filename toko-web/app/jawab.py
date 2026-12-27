"""Answers a visitor who talks to the guide robot on the website.

Rule-based on purpose: prices, stock and FAQ answers come straight from the database, so the robot cannot
invent them. The physical robot uses the same data through mcp_server.py.
"""

import re

from sqlalchemy.orm import Session

from . import config, services

_ANGKA = {"satu": 1, "dua": 2, "tiga": 3, "empat": 4, "lima": 5, "enam": 6, "tujuh": 7, "delapan": 8,
          "sembilan": 9, "sepuluh": 10, "sebelas": 11, "sekilo": 1, "sekilogram": 1}
_UKURAN = {"besar": "Besar", "gede": "Besar", "sedang": "Sedang", "kecil": "Kecil"}
_BELI = {"beli", "membeli", "pesan", "memesan", "order", "mau", "minta", "ambil", "tambah", "pengen", "ingin"}
_TANYA = {"berapa", "harga", "harganya", "stok", "stoknya", "cara", "caranya", "gimana", "bagaimana", "bisa", "beda",
          "bedanya", "kapan", "mana", "dimana", "apakah", "kenapa", "ongkir", "ongkirnya", "diskon", "diskonnya"}
_SELESAI = {"keranjang", "checkout", "selesai", "cukup", "udah", "sudah", "itu aja", "itu saja"}
_TAK_DIJUAL = {"nipis", "lemon", "purut", "bali", "sunkist"}
_BATAL = {"batal", "gajadi", "nggak jadi", "tidak jadi", "gak jadi"}


def _angka(kata: list[str]) -> int | None:
    """First whole number in the sentence: '4', '4kg', 'empat', 'dua belas', 'dua puluh lima'."""
    for i, k in enumerate(kata):
        if m := re.fullmatch(r"(\d{1,4})(kg|kilo)?", k):
            return int(m[1])
        if k in _ANGKA:
            n, sisa = _ANGKA[k], kata[i + 1:i + 3]
            if sisa[:1] == ["belas"]:
                return 10 + n
            if sisa[:1] == ["puluh"]:
                return n * 10 + (_ANGKA.get(sisa[1], 0) if len(sisa) > 1 else 0)
            return n
    return None


def _harga(p) -> str:
    return f"{p.nama} {services.rupiah(p.harga)} per kg" + ("" if p.stok > 0 else ", stoknya habis")


def _balas(jawab: str, konteks: dict | None = None, **lain) -> dict:
    # "dengar" tells the page to listen again after speaking, so the talk continues without tapping.
    return {"jawab": jawab, "konteks": konteks or {}, "dengar": True, **lain}


def _beli(db: Session, jenis: str, ukuran: str, kg: int | None) -> dict:
    konteks = {"beli": True, "jenis": jenis, "ukuran": ukuran, "kg": kg}
    semua = services.daftar_produk(db)
    if not jenis:
        pilihan = " atau ".join(dict.fromkeys(p.jenis for p in semua))
        return _balas(f"Siap! Mau {pilihan}?", konteks)
    cocok = [p for p in semua if p.jenis == jenis]
    if not ukuran:
        daftar = ", ".join(f"{p.ukuran.lower()} {services.rupiah(p.harga)}" for p in cocok if p.stok > 0)
        if not daftar:
            return _balas(f"Mohon maaf, {jenis} sedang habis. Mau jenis yang lain?", {"beli": True, "kg": kg})
        return _balas(f"{jenis} per kilonya: {daftar}. Mau ukuran yang mana?", konteks)
    p = next((p for p in cocok if p.ukuran == ukuran), None)
    if p is None or p.stok <= 0:
        return _balas(f"Mohon maaf, {jenis} {ukuran} sedang habis. Mau ukuran lain?", {**konteks, "ukuran": ""})
    if kg is None:
        return _balas(f"{p.nama} harganya {services.rupiah(p.harga)} per kg. Mau berapa kilo?", konteks)
    if kg < config.MIN_KG:
        return _balas(f"Minimal pembelian {config.MIN_KG} kg. Mau berapa kilo?", {**konteks, "kg": None})
    if kg > p.stok:
        return _balas(f"Mohon maaf, stok {p.nama} tinggal {p.stok} kg. Mau berapa kilo?", {**konteks, "kg": None})
    return _balas(f"Siap! {kg} kg {p.nama}, {services.rupiah(p.harga * kg)}, sudah masuk keranjang. "
                  "Mau tambah lagi? Kalau cukup, bilang selesai.", item={"id": p.id, "kg": kg})


def jawab(db: Session, teks: str, konteks: dict) -> dict:
    """`konteks` is what the previous reply returned, so "yang besar" or "empat kilo" can finish an order."""
    kalimat = teks.lower().strip()
    kata = re.findall(r"\w+", kalimat)
    himpun = set(kata)
    punya = lambda daftar: any((k in himpun) if " " not in k else (k in kalimat) for k in daftar)

    semua = services.daftar_produk(db)
    jenis = next((p.jenis for p in semua if p.jenis.lower().split()[-1] in himpun), "")
    ukuran = next((u for k, u in _UKURAN.items() if k in himpun), "")
    kg = _angka(kata)
    lanjutan = konteks.get("beli") is True
    bertanya = punya(_TANYA)
    if jenis and kg is not None and himpun & {"beli", "pesan", "order"}:
        bertanya = False  # "bisa pesan jeruk manis 2 kilo?" is an order

    if punya(_BATAL):
        return _balas("Baik, tidak apa-apa. Ada lagi yang mau ditanyakan?")
    if punya(_SELESAI) and not (jenis or ukuran or kg or bertanya):
        return {**_balas("Baik! Saya bukakan keranjangnya. Isi nama dan nomor WhatsApp, lalu tekan Kirim Pesanan."),
                "dengar": False, "buka": "/keranjang"}
    # "mau beli jeruk", "peras dua kilo", or the answer to the robot's own question
    if not bertanya and ((lanjutan and (jenis or ukuran or kg is not None))
                         or (jenis and kg is not None)
                         or (punya(_BELI) and (jenis or ukuran or kg is not None or "jeruk" in himpun
                                               or himpun & {"beli", "pesan", "order"}))):
        lama = konteks if lanjutan else {}
        jenis_sah = {p.jenis for p in semua}
        jenis = jenis or (lama.get("jenis") if lama.get("jenis") in jenis_sah else "")
        ukuran = ukuran or (lama.get("ukuran") if lama.get("ukuran") in _UKURAN.values() else "")
        if kg is None and type(lama.get("kg")) is int:
            kg = lama["kg"]
        if not jenis and himpun & _TAK_DIJUAL:
            pilihan = " dan ".join(dict.fromkeys(p.jenis for p in semua))
            return _balas(f"Mohon maaf, kami hanya menjual {pilihan}. Mau yang mana?", {"beli": True, "kg": kg})
        return _beli(db, jenis, ukuran, kg)
    if punya({"harga", "harganya", "stok", "stoknya"}) or ("berapa" in himpun and (jenis or ukuran)):
        cocok = [p for p in semua if (not jenis or p.jenis == jenis) and (not ukuran or p.ukuran == ukuran)] or semua
        isi = ", ".join(_harga(p) for p in cocok)
        if punya({"stok", "stoknya"}):
            isi = ", ".join(f"{p.nama} {p.stok} kg" if p.stok > 0 else f"{p.nama} habis" for p in cocok)
        services.catat(db, "web", "tanya_harga", f"Pengunjung bertanya ke {config.NAMA_ROBOT}: {teks[:150]}", isi)
        satu = cocok[0] if len(cocok) == 1 else None
        return _balas(f"{isi}. Mau pesan yang mana?" if not satu else f"{isi}. Mau pesan berapa kilo?",
                      {"beli": True, "jenis": jenis, "ukuran": ukuran, "kg": None})
    if himpun & {"jenis", "jenisnya", "macam", "macamnya"} or ("apa" in himpun and himpun & {"jual", "jualan", "dijual", "aja", "saja"}
                                                             and not himpun & {"bayar", "bayarnya", "pembayaran", "pembayarannya"}):
        isi = " dan ".join(dict.fromkeys(p.jenis for p in semua))
        services.catat(db, "web", "tanya_info", f"Pengunjung bertanya ke {config.NAMA_ROBOT}: {teks[:150]}", isi)
        return _balas(f"Ada {isi}. Masing-masing ada ukuran besar, sedang, dan kecil.", {"beli": True})
    # "ongkirnya berapa" must match the FAQ about "ongkir", not the one that shares only "berapa".
    inti = [re.sub(r"(?<=\w{3})nya$", "", k) for k in kata if k not in ("berapa", "bisa", "mau", "ada")]
    faq = services.cari_faq(db, " ".join(inti)) or services.cari_faq(db, teks)
    if faq:
        services.catat(db, "web", "tanya_info", f"Pengunjung bertanya ke {config.NAMA_ROBOT}: {teks[:150]}",
                       faq[0].pertanyaan)
        return _balas(faq[0].jawaban)
    if himpun & {"halo", "hallo", "hai", "hi", "assalamualaikum", "pagi", "siang", "sore", "malam"}:
        return _balas(f"Halo! Saya {config.NAMA_ROBOT}. Mau beli jeruk atau mau tanya dulu?")
    services.catat(db, "web", "tanya_tak_terjawab", f"Pengunjung bertanya ke {config.NAMA_ROBOT}: {teks[:150]}",
                   "Belum ada di FAQ - admin bisa tambahkan jawabannya di /admin/faq")
    return _balas("Maaf, saya belum mengerti. Coba bilang, mau beli jeruk, atau tanya harga. "
                  "Untuk hal lain, silakan chat WhatsApp kami.")
