"""Bahasa Minang for the web robot: recognise it, understand it, and answer in it.

The robot logic in jawab.py works in Indonesian. A Minang sentence is first turned into Indonesian words
(`ke_indonesia`) so prices, orders and FAQ matching keep working, and the Indonesian reply is then said in
Minang (`ke_minang`). Word lists, not a model, so nothing is invented and it costs nothing to run.
"""

import re

# Words that only Minang speakers use. Several hits, or one strong hit, means the customer speaks Minang.
_CIRI_MINANG = {
    "ambo", "indak", "ado", "apo", "baa", "bara", "barapo", "bilo", "dima", "dimano", "kama", "jo", "nan", "urang",
    "bali", "mambali", "pitih", "harago", "hargo", "hargonyo", "limau", "manih", "ciek", "saciek", "duo", "tigo",
    "ampek", "limo", "anam", "tujuah", "salapan", "sambilan", "sapuluah", "gadang", "ketek", "alun", "sabana",
    "bana", "rancak", "lamak", "nio", "ambiak", "isuak", "uda", "uni", "sajo", "juo", "iko", "caronyo", "caro",
    "lai", "sia", "siapo", "manjua", "dijua", "jinih", "sagar", "kadai", "cukuik", "habih", "tarimo", "bayia",
    "bukak", "tutuik", "antaan", "diantaan", "pasan", "mamasan", "mangapo", "manga", "baliak", "kini", "beko",
    "bisuak", "waang", "ang", "kau", "awak", "alah", "ndak", "tampek", "lamo", "paraih", "paras", "mintak",
    "untuak", "dek", "labiah", "pareh", "alek", "bijo", "babijo", "sadonyo", "raso", "aia", "kok", "mano", "tu", "ko", "ciyek",
}
# Indonesian grammar words. Only these count: speech recognition writes Minang words like "manih" or
# "gadang" with Indonesian spelling ("manis"), so product words prove nothing about the language.
_CIRI_INDONESIA = {
    "saya", "aku", "tidak", "nggak", "gak", "enggak", "berapa", "bagaimana", "gimana", "dimana", "mau", "pengen",
    "ingin", "sudah", "belum", "dengan", "yang", "saja", "aja", "juga", "kakak", "kak", "dong", "deh", "sih",
    "kalau", "apakah", "harganya", "terima", "kasih", "makasih", "punya", "jualan", "sekarang",
}
# Shared by both languages, so they prove nothing on their own.
_SAMA = {"kok", "bisa", "kilo", "jam", "hari"}

_KE_INDONESIA = {
    "ambo": "saya", "awak": "saya", "indak": "tidak", "ndak": "tidak", "lai": "ada", "ado": "ada", "apo": "apa",
    "baa": "bagaimana", "baapo": "berapa", "bara": "berapa", "barapo": "berapa", "bilo": "kapan", "dima": "dimana",
    "dimano": "dimana", "kama": "kemana", "jo": "dengan", "nan": "yang", "urang": "orang", "bali": "beli",
    "mambali": "membeli", "babali": "beli", "pitih": "uang", "harago": "harga", "hargo": "harga", "arago": "harga",
    "hargonyo": "harganya", "haragonyo": "harganya", "limau": "jeruk", "jeruak": "jeruk", "manih": "manis",
    "paras": "peras", "paraih": "peras", "pareh": "peras", "alek": "acara", "bijo": "biji", "babijo": "biji", "pasa": "pasar", "kaba": "kabar", "ciek": "satu", "ciyek": "satu", "saciek": "satu", "duo": "dua",
    "tigo": "tiga", "ampek": "empat", "limo": "lima", "anam": "enam", "tujuah": "tujuh", "salapan": "delapan",
    "sambilan": "sembilan", "sapuluah": "sepuluh", "baleh": "belas", "puluah": "puluh", "sakilo": "sekilo",
    "gadang": "besar", "ketek": "kecil", "sadang": "sedang", "alah": "sudah", "alun": "belum", "nio": "mau",
    "ambiak": "ambil", "antaan": "antar", "diantaan": "diantar", "bayia": "bayar", "bayie": "bayar",
    "bukak": "buka", "tutuik": "tutup", "kok": "kalau", "sakarang": "sekarang", "kini": "sekarang",
    "isuak": "besok", "bisuak": "besok", "cukuik": "cukup", "sajo": "saja", "juo": "juga", "iko": "ini",
    "ko": "ini", "tu": "itu", "caro": "cara", "caronyo": "caranya", "tarimo": "terima", "lamo": "lama",
    "busuak": "busuk", "tampek": "tempat", "alamaik": "alamat", "kadai": "toko", "mano": "mana", "ma": "mana",
    "sia": "siapa", "siapo": "siapa", "manjua": "menjual", "jua": "jual", "dijua": "dijual", "jinih": "jenis",
    "sagar": "segar", "aia": "air", "habih": "habis", "pasan": "pesan", "mamasan": "memesan", "mangapo": "kenapa",
    "manga": "kenapa", "mintak": "minta", "untuak": "untuk", "dek": "karena", "labiah": "lebih",
    "sadonyo": "semua", "raso": "rasa", "lamak": "enak", "rancak": "bagus", "sabana": "sangat", "bana": "sekali",
    "karanjang": "keranjang", "salasai": "selesai", "baliak": "kembali", "waang": "kamu", "ang": "kamu",
    "kau": "kamu", "uda": "abang", "uni": "kakak", "ongkosnyo": "ongkosnya",
}

# Longest first, so "kakak-kakak atau abang-abang" goes before "kakak".
_FRASA_MINANG = [
    ("kakak-kakak atau abang-abang", "uda jo uni"), ("kakak-kakak dan abang-abang", "uda jo uni"),
    ("tidak apa-apa", "indak baa doh"), ("terima kasih", "tarimo kasih"), ("selamat datang", "salamaik datang"),
    ("sama-sama", "samo-samo"), ("di mana", "dima"), ("yang mana", "nan ma"), ("mohon maaf", "maaf bana"),
    ("bilang selesai", "sabuik se salasai"), ("belum mengerti", "alun mangarati"),
]
_KE_MINANG = {
    "saya": "ambo", "aku": "ambo", "kita": "awak", "tidak": "indak", "nggak": "indak", "belum": "alun",
    "sudah": "alah", "ada": "ado", "apa": "apo", "berapa": "bara", "bagaimana": "baa", "gimana": "baa",
    "kapan": "bilo", "dimana": "dima", "ke": "ka", "dengan": "jo", "dan": "jo", "yang": "nan", "orang": "urang",
    "beli": "bali", "membeli": "mambali", "pesan": "pasan", "memesan": "mamasan", "pesanan": "pasanan",
    "harga": "harago", "harganya": "hargonyo", "jeruk": "limau", "manis": "manih", "besar": "gadang",
    "kecil": "ketek", "sedang": "sadang", "satu": "ciek", "dua": "duo", "tiga": "tigo", "empat": "ampek",
    "lima": "limo", "enam": "anam", "tujuh": "tujuah", "delapan": "salapan", "sembilan": "sambilan",
    "sepuluh": "sapuluah", "mau": "nio", "ambil": "ambiak", "antar": "antaan", "diantar": "diantaan",
    "bayar": "bayia", "pembayaran": "pambayaran", "buka": "bukak", "tutup": "tutuik", "kalau": "kok",
    "sekarang": "kini", "besok": "isuak", "cukup": "cukuik", "saja": "sajo", "aja": "sajo", "juga": "juo",
    "ini": "iko", "lagi": "lai", "siapa": "sia", "jual": "jua", "menjual": "manjua", "dijual": "dijua",
    "jenis": "jinih", "segar": "sagar", "air": "aia", "lama": "lamo", "busuk": "busuak", "tempat": "tampek",
    "toko": "kadai", "habis": "habih", "nanti": "beko", "hitung": "hituang", "hitungkan": "hituangkan",
    "ya": "yo", "dong": "lah", "banget": "bana", "untuk": "untuak", "buat": "untuak", "supaya": "supayo",
    "agar": "supayo", "karena": "dek", "langsung": "langsuang", "kebun": "kabun", "sendiri": "surang",
    "pilih": "piliah", "sebelum": "sabalun", "sekitar": "sakitar", "lebih": "labiah", "biasanya": "biasonyo",
    "semua": "sadonyo", "rasanya": "rasonyo", "rasa": "raso", "enak": "lamak", "masuk": "masuak",
    "keranjang": "karanjang", "selesai": "salasai", "sebutkan": "sabuikan", "tanya": "tanyo",
    "ditanyakan": "ditanyoan", "nama": "namo", "tekan": "takan", "mengerti": "mangarati", "coba": "cubo",
    "masing-masing": "masiang-masiang", "tinggal": "tingga", "benar": "bana", "minta": "mintak",
    "baik": "jadih", "setiap": "satiap", "datang": "datang", "dulu": "dulu", "sekali": "bana",
    "kirim": "kirim", "alamat": "alamaik", "tahan": "tahan", "sebentar": "sabanta", "kabari": "agiah kaba",
    "boleh": "buliah", "apakah": "apo", "banyak": "banyak", "dari": "dari", "pagi": "pagi", "terus": "taruih",
    "silakan": "silakan", "mulai": "mulai", "per": "sa", "kg": "kilo", "kilonya": "kilonyo", "gampang": "murah sajo",
    "siap": "siap", "oke": "jadih", "halo": "halo", "jadi": "jadi", "lain": "lain", "dulunya": "dulunyo",
    "mohon": "mohon", "maaf": "maaf", "tapi": "tapi", "atau": "atau", "di": "di", "kami": "kami",
    "kamu": "awak", "seperti": "saroman", "sama": "samo", "pasti": "pasti", "kemas": "kameh",
    "sudahkah": "alahkoh",
}


def _kata(teks: str) -> list[str]:
    return re.findall(r"[a-z]+", teks.lower())


def kenali(teks: str, sebelumnya: str = "min") -> str:
    """'min' or 'id'. Minang is the default (the shop is in Pariaman). Indonesian only when the sentence has
    no Minang word and clearly uses Indonesian grammar words: two of them, or one when already speaking it."""
    kata = _kata(teks)
    minang = sum(1 for k in kata if k in _CIRI_MINANG and k not in _SAMA)
    indo = sum(1 for k in kata if k in _CIRI_INDONESIA and k not in _CIRI_MINANG)
    sebelumnya = sebelumnya if sebelumnya in ("id", "min") else "min"
    if minang:
        return "min"
    if indo >= 2 or (indo and sebelumnya == "id"):
        return "id"
    return sebelumnya


def ke_indonesia(teks: str) -> str:
    """Minang words to Indonesian, so the shop logic can read the sentence."""
    def ganti(m: re.Match) -> str:
        k = m[0].lower()
        if k in _KE_INDONESIA:
            return _KE_INDONESIA[k]
        if k.endswith("nyo") and len(k) > 5:
            akar = k[:-3]
            return _KE_INDONESIA.get(akar, akar) + "nya"
        return m[0]
    return re.sub(r"[A-Za-z]+", ganti, teks)


def _sama_huruf(asal: str, baru: str) -> str:
    if asal.isupper() and len(asal) > 1:
        return baru.upper()
    if asal[:1].isupper():
        return baru[:1].upper() + baru[1:]
    return baru


# Button and menu names on the web stay as written, so the customer can find them on screen.
_TETAP = ["Kirim Pesanan", "Pesanan Saya", "Langsung belanja"]


def ke_minang(teks: str) -> str:
    """Say an Indonesian reply in Minang. Prices, numbers, WhatsApp numbers and button names are untouched."""
    simpan = {}
    for i, t in enumerate(_TETAP):
        if t in teks:
            simpan[f"\x00{i}\x00"] = t
            teks = teks.replace(t, f"\x00{i}\x00")
    teks = _ke_minang(teks)
    for kode, t in simpan.items():
        teks = teks.replace(kode, t)
    return teks


def _ke_minang(teks: str) -> str:
    for asal, baru in _FRASA_MINANG:
        teks = re.sub(rf"\b{re.escape(asal)}\b", lambda m, b=baru: _sama_huruf(m[0], b), teks, flags=re.I)

    def ganti(m: re.Match) -> str:
        k = m[0].lower()
        if k in _KE_MINANG:
            return _sama_huruf(m[0], _KE_MINANG[k])
        if k.endswith("nya") and len(k) > 5:
            akar = k[:-3]
            return _sama_huruf(m[0], _KE_MINANG.get(akar, akar) + "nyo")
        return m[0]
    # Skips "Rp20.000/kg", URLs and words already handled above (they contain no Indonesian left to change).
    return re.sub(r"(?<![\w/.])[A-Za-z]+(?:-[A-Za-z]+)?(?![\w/.]*\.\w)", ganti, teks)


# ---------------------------------------------------------------- numbers, said the Minang way
_SATUAN = ["", "ciek", "duo", "tigo", "ampek", "limo", "anam", "tujuah", "salapan", "sambilan"]


def _ratusan(n: int) -> str:
    """1..999 in Minang words: 25 -> 'duo puluah limo', 118 -> 'saratuih salapan baleh'."""
    kata = []
    ratus, sisa = divmod(n, 100)
    if ratus:
        kata.append("saratuih" if ratus == 1 else f"{_SATUAN[ratus]} ratuih")
    if sisa == 10:
        kata.append("sapuluah")
    elif sisa == 11:
        kata.append("sabaleh")
    elif 12 <= sisa <= 19:
        kata.append(f"{_SATUAN[sisa - 10]} baleh")
    elif sisa >= 20:
        puluh, satu = divmod(sisa, 10)
        kata.append(f"{_SATUAN[puluh]} puluah")
        if satu:
            kata.append(_SATUAN[satu])
    elif sisa:
        kata.append(_SATUAN[sisa])
    return " ".join(kata)


def angka_minang(n: int) -> str:
    """Whole number in Minang words: 25000 -> 'duo puluah limo ribu', 1000 -> 'saribu'."""
    if n == 0:
        return "nol"
    kata = []
    juta, n = divmod(n, 1_000_000)
    ribu, n = divmod(n, 1000)
    if juta:
        kata.append("sajuta" if juta == 1 else f"{_ratusan(juta)} juta")
    if ribu:
        kata.append("saribu" if ribu == 1 else f"{_ratusan(ribu)} ribu")
    if n:
        kata.append(_ratusan(n))
    return " ".join(kata)


def angka_jadi_kata(teks: str) -> str:
    """Prices, amounts and percentages in a Minang sentence written as Minang words, so the voice never
    switches to Indonesian numbers mid-sentence. Phone numbers (7+ digits) are left as they are."""
    def rupiah(m: re.Match) -> str:
        return angka_minang(int(m[1].replace(".", "")))
    teks = re.sub(r"Rp\s?(\d{1,3}(?:\.\d{3})+|\d+)(?:\s?/\s?kg)?", rupiah, teks)
    teks = re.sub(r"\b(\d+),5\b", lambda m: f"{angka_minang(int(m[1]))} satangah" if m[1] != "0" else "satangah", teks)
    teks = re.sub(r"\b(\d{1,6})\s?%", lambda m: f"{angka_minang(int(m[1]))} persen", teks)
    teks = re.sub(r"(?<![\d.])(\d{1,6})(?![\d.])", lambda m: angka_minang(int(m[1])), teks)
    teks = re.sub(r"\bkg\b", "kilo", teks)
    teks = re.sub(r"\bciek (kilo|hari|minggu|kotak)\b", r"sa\1", teks)  # "sakilo", "sahari", not "ciek kilo"
    return re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m[1] + m[2].upper(), teks)
