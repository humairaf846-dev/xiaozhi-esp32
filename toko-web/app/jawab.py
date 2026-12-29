"""Answers a visitor who talks to the guide robot on the website.

Rule-based on purpose: prices, stock and FAQ answers come straight from the database, so the robot cannot
invent them. The physical robot uses the same data through mcp_server.py.
"""

import random
import re

from sqlalchemy.orm import Session

from . import bahasa, config, ongkir, services

_ANGKA = {"satu": 1, "dua": 2, "tiga": 3, "empat": 4, "lima": 5, "enam": 6, "tujuh": 7, "delapan": 8,
          "sembilan": 9, "sepuluh": 10, "sebelas": 11, "sekilo": 1, "sekilogram": 1}
_UKURAN = {"besar": "Besar", "gede": "Besar", "sedang": "Sedang", "kecil": "Kecil"}
_BELI = {"beli", "membeli", "pesan", "memesan", "order", "mau", "minta", "ambil", "tambah", "pengen", "ingin"}
_TANYA = {"berapa", "harga", "harganya", "stok", "stoknya", "cara", "caranya", "gimana", "bagaimana", "bisa", "beda",
          "bedanya", "kapan", "mana", "dimana", "apakah", "kenapa", "nggak", "gak", "enggak", "tidak", "indak", "ongkir", "ongkirnya", "diskon", "diskonnya"}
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


_UKURAN_MIN = {"Besar": "gadang", "Sedang": "sadang", "Kecil": "ketek"}


def _jenis(jenis: str, m: bool) -> str:
    """'Jeruk Manis' -> 'jeruk manis', or in Minang 'limau manih'."""
    if not m:
        return jenis.lower()
    return jenis.lower().replace("jeruk", "limau").replace("manis", "manih").replace("peras", "pareh")


def _nama(p, m: bool) -> str:
    """'jeruk manis besar', or in Minang 'limau manih nan gadang'."""
    if not m:
        return p.nama.lower()
    return f"{_jenis(p.jenis, True)} nan {_UKURAN_MIN.get(p.ukuran, p.ukuran.lower())}"


def _ukuran(p, m: bool) -> str:
    return f"nan {_UKURAN_MIN.get(p.ukuran, p.ukuran.lower())}" if m else p.ukuran.lower()


def _daftar_harga(produk, m: bool) -> str:
    """Prices grouped by kind, the way a seller says them: 'jeruk manis besar Rp25.000, sedang Rp20.000 ...'."""
    bagian = []
    for jenis in dict.fromkeys(p.jenis for p in produk):
        isi = []
        for p in (p for p in produk if p.jenis == jenis):
            harga = services.rupiah(p.harga) if p.stok > 0 else ("habih" if m else "habis")
            isi.append(f"{_ukuran(p, m)} {harga}")
        bagian.append(f"{_jenis(jenis, m)} {', '.join(isi)}")
    return "; ".join(bagian) + (" sakilo" if m else " per kilo")


def _daftar_stok(produk, m: bool) -> str:
    isi = [f"{_nama(p, m)} {p.stok} kilo" if p.stok > 0 else f"{_nama(p, m)} {'habih' if m else 'habis'}" for p in produk]
    return ("Stok kini: " if m else "Stok sekarang: ") + ", ".join(isi)


def _pilih(*kalimat: str) -> str:
    """Several ways to say the same thing, so the robot does not sound like a recording."""
    return random.choice(kalimat)


def _k(m: bool, indonesia: str | tuple, minang: str | tuple) -> str:
    """The reply in the customer's language; a tuple means 'pick one of these'."""
    pilihan = minang if m else indonesia
    return _pilih(*pilihan) if isinstance(pilihan, tuple) else pilihan


def _balas(jawab: str, konteks: dict | None = None, **lain) -> dict:
    # "dengar" tells the page to listen again after speaking, so the talk continues without tapping.
    return {"jawab": jawab, "konteks": konteks or {}, "dengar": True, **lain}


def _beli(db: Session, jenis: str, ukuran: str, kg: int | None, m: bool) -> dict:
    konteks = {"beli": True, "jenis": jenis, "ukuran": ukuran, "kg": kg}
    semua = services.daftar_produk(db)
    if not jenis:
        jenis_ada = list(dict.fromkeys(p.jenis for p in semua))
        pilihan = " atau ".join(_jenis(j, m) for j in jenis_ada)
        return _balas(_k(m, (f"Siap! Mau {pilihan}?", f"Boleh, mau {pilihan}?", f"Wah, asyik. Pilih {pilihan}?"),
                         (f"Jadi, Da, Ni! Nio {pilihan}?", f"Buliah! Nio {pilihan}?", f"Iyo, nio {pilihan}?")), konteks)
    cocok = [p for p in semua if p.jenis == jenis]
    j = _jenis(jenis, m)
    if not ukuran:
        tersedia = [p for p in cocok if p.stok > 0]
        if not tersedia:
            return _balas(_k(m, f"Mohon maaf, {j} sedang habis. Mau jenis yang lain?",
                             f"Mintak maaf, {j} lah habih kini. Nio jinih nan lain?"), {"beli": True, "kg": kg})
        daftar = ", ".join(f"{_ukuran(p, m)} {services.rupiah(p.harga)}" for p in tersedia)
        return _balas(_k(m, (f"{j.capitalize()} ada yang {daftar}, per kilo. Mau ukuran yang mana?",
                             f"Untuk {j}: {daftar} sekilo. Pilih yang mana?"),
                         (f"{j.capitalize()} ado {daftar} sakilo. Nio nan ma?",
                          f"Untuak {j}: {daftar} sakilo. Piliah nan ma, Da, Ni?")), konteks)
    p = next((p for p in cocok if p.ukuran == ukuran), None)
    if p is None or p.stok <= 0:
        nama = f"{j} {_UKURAN_MIN.get(ukuran, ukuran.lower()) if m else ukuran.lower()}"
        return _balas(_k(m, f"Mohon maaf, {nama} sedang habis. Mau ukuran lain?",
                         f"Mintak maaf, {j} nan {_UKURAN_MIN.get(ukuran, ukuran.lower())} lah habih. Nio ukuran lain?"),
                      {**konteks, "ukuran": ""})
    n, harga = _nama(p, m), services.rupiah(p.harga)
    if kg is None:
        return _balas(_k(m, (f"{n.capitalize()} harganya {harga} sekilo. Mau berapa kilo?", f"Oke, {n}, {harga} sekilo. Berapa kilo?"),
                         (f"{n.capitalize()} hargonyo {harga} sakilo. Nio bara kilo?", f"Jadi, {n}, {harga} sakilo. Bara kilo, Da, Ni?")),
                      konteks)
    if kg < config.MIN_KG:
        return _balas(_k(m, f"Minimal pembelian {config.MIN_KG} kilo. Mau berapa kilo?",
                         f"Paliang saketek {config.MIN_KG} kilo yo. Nio bara kilo?"), {**konteks, "kg": None})
    if kg > p.stok:
        return _balas(_k(m, f"Mohon maaf, stok {n} tinggal {p.stok} kilo. Mau berapa kilo?",
                         f"Mintak maaf, {n} tingga {p.stok} kilo sajo. Nio bara kilo?"), {**konteks, "kg": None})
    total = services.rupiah(p.harga * kg)
    return _balas(_k(m, (f"Siap! {kg} kilo {n}, {total}, sudah masuk keranjang. Mau tambah lagi? Kalau cukup, bilang selesai.",
                         f"Sip, {kg} kilo {n} sudah masuk keranjang, jadi {total}. Ada lagi? Kalau cukup, bilang selesai."),
                     (f"Jadi! {kg} kilo {n}, {total}, alah masuak ka karanjang. Ado nan nio ditambah lai? Kok alah cukuik, bilang sajo salasai.",
                      f"Sip, {kg} kilo {n} alah ambo masuakan ka karanjang, jadi {total}. Ado lai? Kok cukuik, bilang salasai.")),
                  item={"id": p.id, "kg": kg})


def _km(km: float) -> str:
    return f"{km:g}".replace(".", ",")


def _jawab_ongkir(db: Session, teks: str, m: bool) -> dict:
    """Shipping by estimated distance from Pasar Pariaman: a named area gets its price, else the bands."""
    d = ongkir.cari_daerah(teks)
    jauh = f"{ongkir.maks_km():g}"
    services.catat(db, "web", "tanya_info", f"Pengunjung bertanya ongkir ke {config.NAMA_ROBOT}: {teks[:150]}",
                   d.nama if d else "tarif ongkir")
    if d is not None:
        harga = ongkir.harga_untuk(d.km)
        if harga is None:
            return _balas(_k(m, f"{d.nama} sekitar {_km(d.km)} km dari Pasar Pariaman, mohon maaf di luar jangkauan antar kami. "
                                f"Kami antar sampai {jauh} km, tapi bisa ambil langsung di toko.",
                             f"{d.nama} sakitar {_km(d.km)} kilo dari Pasa Pariaman, mintak maaf alun tajangkau dek kami. "
                             f"Kami antaan sampai {jauh} kilo sajo, tapi bisa diambiak langsuang ka kadai."))
        return _balas(_k(m, (f"Ke {d.nama} sekitar {_km(d.km)} km dari Pasar Pariaman, ongkirnya {services.rupiah(harga)}.",
                             f"Ongkir ke {d.nama} {services.rupiah(harga)}, jaraknya sekitar {_km(d.km)} km dari toko."),
                         (f"Ka {d.nama} sakitar {_km(d.km)} kilo dari Pasa Pariaman, ongkirnyo {services.rupiah(harga)}.",
                          f"Ongkir ka {d.nama} {services.rupiah(harga)}, Da, Ni. Jaraknyo sakitar {_km(d.km)} kilo dari kadai.")),
                      {"beli": True})
    pita = ongkir.tarif()
    contoh = ", ".join(f"sampai {t['sampai']:g} km {services.rupiah(t['harga'])}" for t in pita[:3])
    return _balas(_k(m, f"Ongkir dihitung dari jarak ke Pasar Pariaman: {contoh}, paling jauh {jauh} km "
                        f"{services.rupiah(pita[-1]['harga'])}. Mau diantar ke daerah mana?",
                     f"Ongkir dihituang dari jarak ka Pasa Pariaman: {contoh.replace(' km', ' kilo')}, "
                     f"paliang jauah {jauh} kilo {services.rupiah(pita[-1]['harga'])}. Nio diantaan ka ma, Da, Ni?"))


def jawab(db: Session, teks: str, konteks: dict) -> dict:
    """Answers in the customer's own language: Minang gets a Minang reply, Indonesian an Indonesian one."""
    # A language picked with the page's button is kept; otherwise it follows how the customer talks.
    lidah = konteks.get("bahasa") if konteks.get("kunci") and konteks.get("bahasa") in ("id", "min") \
        else bahasa.kenali(teks, konteks.get("bahasa", "min"))
    hasil = _jawab(db, bahasa.ke_indonesia(teks) if lidah == "min" else teks, konteks, lidah == "min")
    if lidah == "min":
        hasil["jawab"] = bahasa.angka_jadi_kata(hasil["jawab"])
    hasil["konteks"] = {**hasil.get("konteks", {}), "bahasa": lidah}
    hasil["bahasa"] = lidah
    return hasil


def _jawab(db: Session, teks: str, konteks: dict, m: bool) -> dict:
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
        return _balas(_k(m, ("Baik, tidak apa-apa. Ada lagi yang mau ditanyakan?", "Oke, tidak apa-apa. Mau tanya yang lain?"),
                         ("Indak baa doh. Ado lai nan nio ditanyoan?", "Jadi, indak baa. Nio batanyo nan lain?")))
    if punya(_SELESAI) and not (jenis or ukuran or kg or bertanya):
        return {**_balas(_k(m, "Baik! Saya bukakan keranjangnya. Isi nama dan nomor WhatsApp, lalu tekan Kirim Pesanan.",
                            "Jadi! Ambo bukakan karanjangnyo yo. Isi namo jo nomor WhatsApp, sudah tu takan Kirim Pesanan.")),
                "dengar": False, "buka": "/keranjang"}
    # "mau beli jeruk", "peras dua kilo", or the answer to the robot's own question
    if not bertanya and ((lanjutan and (jenis or ukuran or kg is not None))
                         or (jenis and kg is not None)
                         or (jenis and len(kata) <= 5)  # just naming an orange ("limau manih gadang") means wanting it
                         or (punya(_BELI) and (jenis or ukuran or kg is not None or "jeruk" in himpun
                                               or himpun & {"beli", "pesan", "order"}))):
        lama = konteks if lanjutan else {}
        jenis_sah = {p.jenis for p in semua}
        jenis = jenis or (lama.get("jenis") if lama.get("jenis") in jenis_sah else "")
        ukuran = ukuran or (lama.get("ukuran") if lama.get("ukuran") in _UKURAN.values() else "")
        if kg is None and type(lama.get("kg")) is int:
            kg = lama["kg"]
        if not jenis and himpun & _TAK_DIJUAL:
            pilihan = (" jo " if m else " dan ").join(_jenis(j, m) for j in dict.fromkeys(p.jenis for p in semua))
            return _balas(_k(m, f"Mohon maaf, kami hanya menjual {pilihan}. Mau yang mana?",
                             f"Mintak maaf, kami cuma manjua {pilihan}. Nio nan ma?"), {"beli": True, "kg": kg})
        return _beli(db, jenis, ukuran, kg, m)
    if punya({"harga", "harganya", "stok", "stoknya"}) or ("berapa" in himpun and (jenis or ukuran)):
        cocok = [p for p in semua if (not jenis or p.jenis == jenis) and (not ukuran or p.ukuran == ukuran)] or semua
        isi = _daftar_stok(cocok, m) if punya({"stok", "stoknya"}) else _daftar_harga(cocok, m)
        isi = isi[:1].upper() + isi[1:]
        services.catat(db, "web", "tanya_harga", f"Pengunjung bertanya ke {config.NAMA_ROBOT}: {teks[:150]}", isi)
        if len(cocok) == 1:
            tanya = _k(m, ("Mau pesan berapa kilo?", "Mau ambil berapa kilo?"), ("Nio bara kilo?", "Nio ambiak bara kilo, Da, Ni?"))
        else:
            tanya = _k(m, ("Mau pesan yang mana?", "Mau yang mana?"), ("Nio nan ma?", "Nio pasan nan ma, Da, Ni?"))
        return _balas(f"{isi}. {tanya}", {"beli": True, "jenis": jenis, "ukuran": ukuran, "kg": None})
    if himpun & {"jenis", "jenisnya", "macam", "macamnya"} or ("apa" in himpun and himpun & {"jual", "jualan", "dijual", "aja", "saja"}
                                                             and not himpun & {"bayar", "bayarnya", "pembayaran", "pembayarannya"}):
        isi = (" jo " if m else " dan ").join(_jenis(j, m) for j in dict.fromkeys(p.jenis for p in semua))
        services.catat(db, "web", "tanya_info", f"Pengunjung bertanya ke {config.NAMA_ROBOT}: {teks[:150]}", isi)
        return _balas(_k(m, f"Ada {isi}. Masing-masing ada ukuran besar, sedang, dan kecil.",
                         f"Ado {isi}, Da, Ni. Masiang-masiang ado nan gadang, sadang, jo ketek."), {"beli": True})
    if punya({"ongkir", "ongkirnya", "ongkos", "ongkosnya", "antar", "diantar", "kirim", "dikirim"}) and not jenis:
        return _jawab_ongkir(db, teks, m)
    # "ongkirnya berapa" must match the FAQ about "ongkir", not the one that shares only "berapa".
    inti = [re.sub(r"(?<=\w{3})nya$", "", k) for k in kata if k not in ("berapa", "bisa", "mau", "ada")]
    faq = services.cari_faq(db, " ".join(inti)) or services.cari_faq(db, teks)
    if faq:
        services.catat(db, "web", "tanya_info", f"Pengunjung bertanya ke {config.NAMA_ROBOT}: {teks[:150]}",
                       faq[0].pertanyaan)
        if not m:
            return _balas(faq[0].jawaban)
        return _balas(faq[0].jawaban_minang or bahasa.ke_minang(faq[0].jawaban))
    if himpun & {"terima", "makasih", "thanks"} and len(kata) <= 6:
        return _balas(_k(m, ("Sama-sama! Senang bisa bantu.", "Sama-sama, semoga jeruknya cocok ya!"),
                         ("Samo-samo, Da, Ni! Sanang bana ambo bisa mambantu.", "Samo-samo! Mudah-mudahan limaunyo cocok yo.")),
                      dengar=False)
    if himpun & {"halo", "hallo", "hai", "hi", "assalamualaikum", "pagi", "siang", "sore", "malam"}:
        salam = ("Waalaikumsalam! " if "assalamualaikum" in himpun else "")
        return _balas(salam + _k(m, (f"Halo! Saya {config.NAMA_ROBOT}. Mau beli jeruk atau mau tanya dulu?",
                                     "Halo juga! Senang ketemu. Mau langsung pesan jeruk, atau tanya-tanya dulu?"),
                                 (f"Halo, Uda jo Uni! Ambo {config.NAMA_ROBOT}. Nio bali limau, atau nio batanyo-tanyo dulu?",
                                  "Halo! Sanang batamu. Nio langsuang pasan limau, atau batanyo dulu?")))
    services.catat(db, "web", "tanya_tak_terjawab", f"Pengunjung bertanya ke {config.NAMA_ROBOT}: {teks[:150]}",
                   "Belum ada di FAQ - admin bisa tambahkan jawabannya di /admin/faq")
    return _balas(_k(m, "Maaf, saya belum mengerti. Coba bilang, mau beli jeruk, atau tanya harga. "
                        "Untuk hal lain, silakan chat WhatsApp kami.",
                     "Mintak maaf, ambo alun mangarati. Cubo bilang nio bali limau, atau tanyo hargonyo. "
                     "Kok untuak hal lain, chat sajo kami di WhatsApp."))
