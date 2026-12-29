"""Shipping cost from the estimated road distance between Pasar Pariaman and the buyer's area.

No map service needed: each area below has an estimated distance in km, and the price comes from the
distance band (ONGKIR_TARIF in .env). Areas further than the last band are not delivered to.
Distances are estimates; fix them here if a route turns out longer or shorter.
"""

import re
from dataclasses import dataclass

from . import config


@dataclass(frozen=True)
class Daerah:
    nama: str
    km: float
    kata: tuple[str, ...] = ()  # other ways people write it in an address


# Estimated road distance from Pasar Pariaman (depan stasiun), nearest first.
DAERAH: list[Daerah] = [
    Daerah("Kampung Pondok / Pasar Pariaman", 0.5, ("kampung pondok", "kp pondok", "pasar pariaman", "stasiun pariaman")),
    Daerah("Jawi-Jawi / Kampung Perak", 1, ("jawi jawi", "jawi-jawi", "kampung perak", "kp perak")),
    Daerah("Karan Aur / Pasir / Taratak", 1.5, ("karan aur", "pasir pariaman", "taratak", "kampung jawa")),
    Daerah("Alai Gelombang / Lohong", 2, ("alai gelombang", "alai", "lohong")),
    Daerah("Pauh / Pondok II / Cimparuh", 2.5, ("pauh barat", "pauh timur", "pauh", "cimparuh", "pondok ii", "pondok 2")),
    Daerah("Rawang / Kampung Baru", 3, ("rawang", "kampung baru", "kp baru")),
    Daerah("Talago Sariak / Sungai Rambai", 3.5, ("talago sariak", "sungai rambai", "sei rambai")),
    Daerah("Manggung", 4, ("manggung",)),
    Daerah("Kurai Taji", 4.5, ("kurai taji",)),
    Daerah("Marunggi / Tungkal", 5, ("marunggi", "tungkal")),
    Daerah("Naras / Sikapak", 6.5, ("naras", "sikapak")),
    Daerah("Sungai Sirah / Kampung Gadang", 7, ("sungai sirah", "sei sirah")),
    Daerah("Sunur / Nan Sabaris", 9, ("sunur", "nan sabaris", "pauh kambar")),
    Daerah("Sintuk Toboh Gadang", 11, ("sintuk", "toboh gadang")),
    Daerah("Ulakan / Tapakis", 12, ("ulakan", "tapakis")),
    Daerah("VII Koto Sungai Sariak", 15, ("sungai sariak", "vii koto", "7 koto")),
    Daerah("Kampung Dalam", 17, ("kampung dalam",)),
    Daerah("Sungai Limau", 19, ("sungai limau",)),
    Daerah("Sicincin / 2x11 Enam Lingkung", 22, ("sicincin", "enam lingkung", "2x11")),
    Daerah("Lubuk Alung", 25, ("lubuk alung", "lubuak aluang")),
    Daerah("Kayu Tanam", 35, ("kayu tanam", "kayutanam")),
    Daerah("Tiku", 36, ("tiku",)),
    Daerah("Batang Anai / Ketaping", 38, ("batang anai", "ketaping", "bandara bim")),
    Daerah("Kota Padang", 56, ("kota padang", "padang")),
    Daerah("Bukittinggi", 85, ("bukittinggi", "bukit tinggi")),
]


def _tarif() -> list[tuple[float, int]]:
    """'2:5000,5:10000,...' from .env -> [(2.0, 5000), (5.0, 10000), ...]: up to N km costs Rp X."""
    pita = []
    for bagian in config.ONGKIR_TARIF.split(","):
        if ":" in bagian:
            km, harga = bagian.split(":", 1)
            pita.append((float(km), int(harga)))
    return sorted(pita)


def tarif() -> list[dict]:
    """The bands for display: [{'dari': 0, 'sampai': 2, 'harga': 5000}, ...]."""
    hasil, dari = [], 0.0
    for sampai, harga in _tarif():
        hasil.append({"dari": dari, "sampai": sampai, "harga": harga})
        dari = sampai
    return hasil


def maks_km() -> float:
    pita = _tarif()
    return pita[-1][0] if pita else 0


def harga_untuk(km: float) -> int | None:
    """Price for a distance, or None when it is further than the shop delivers."""
    for sampai, harga in _tarif():
        if km <= sampai:
            return harga
    return None


def cari_daerah(teks: str) -> Daerah | None:
    """The area named in an address or question. The longest matching name wins, so "pauh kambar"
    beats "pauh", and "Padang Pariaman" (the regency) is never read as the city of Padang."""
    t = " " + re.sub(r"[^a-z0-9x ]+", " ", (teks or "").lower()) + " "
    t = re.sub(r"\s+", " ", t).replace(" padang pariaman ", " ")
    terbaik, panjang = None, 0
    for d in DAERAH:
        for kata in (d.nama.lower(), *d.kata):
            for bagian in kata.split(" / "):
                bagian = re.sub(r"[^a-z0-9x ]+", " ", bagian).strip()
                if bagian and f" {bagian} " in t and len(bagian) > panjang:
                    terbaik, panjang = d, len(bagian)
    return terbaik


def daerah_by_nama(nama: str) -> Daerah | None:
    return next((d for d in DAERAH if d.nama == nama), None)


@dataclass(frozen=True)
class Hitungan:
    daerah: Daerah | None
    harga: int | None      # None: area unknown (admin decides) or too far
    terlalu_jauh: bool = False


def hitung(alamat: str, nama_daerah: str = "") -> Hitungan:
    """Shipping for an order: the area picked at checkout, else the one found in the address text."""
    d = daerah_by_nama(nama_daerah) or cari_daerah(alamat)
    if d is None:
        return Hitungan(None, None)
    harga = harga_untuk(d.km)
    return Hitungan(d, harga, terlalu_jauh=harga is None)


def daftar_untuk_pilihan() -> list[dict]:
    """Areas the shop delivers to, with their price, for the checkout drop-down."""
    hasil = []
    for d in DAERAH:
        harga = harga_untuk(d.km)
        if harga is not None:
            hasil.append({"nama": d.nama, "km": d.km, "harga": harga})
    return hasil
