"""MCP tools the xiaozhi robot uses to serve customers of the orange shop.

Every call is written to the `aktivitas` table, so the website shows what the robot did.
Runs over stdio; normally started by mcp_bridge.py. Log to stderr only (stdout is MCP).
"""

import logging
import sys
from typing import Literal

from pydantic import BaseModel, Field

from mcp.server.mcpserver import MCPServer

from app import bahasa, config, ongkir, services
from app.db import SessionLocal, init_db

logging.basicConfig(stream=sys.stderr, level=logging.INFO)

mcp = MCPServer(
    name="toko-jeruk",
    instructions=(
        f"Kamu {config.NAMA_ROBOT}, robot pemandu belanja. Alat untuk melayani pelanggan {config.NAMA_TOKO} (jual jeruk manis dan jeruk peras). "
        "Saat pelanggan menyapa, bertanya kamu siapa, atau bertanya isi web, pakai kenalkan_toko. "
        "Untuk harga dan stok pakai cari_produk, untuk pertanyaan lain tentang toko pakai info_toko, "
        "untuk ongkir pakai cek_ongkir (dihitung dari jarak ke Pasar Pariaman), untuk memesan pakai buat_pesanan. Kalau pelanggan menyebutkan sendiri nomor WhatsApp-nya (misalnya "
        "bilang pernah pesan sebelumnya), pakai cek_pelanggan untuk tahu apakah ini pelanggan lama. "
        "Langsung jawab hal yang ditanya saja, 1 sampai 2 kalimat, santai dan hangat seperti penjual di pasar, "
        "bukan seperti membaca pengumuman; jangan mengulang kalimat yang sama persis. "
        "BAHASA: ikuti bahasa pelanggan. Kalau pelanggan bicara bahasa Minang (ambo, indak, ado, apo, bara, baa, "
        "nan, jo, nio, bali, limau, manih, gadang, ketek), seluruh jawaban pakai bahasa Minang dan panggil "
        "'uda jo uni'. Kalau bahasa Indonesia, jawab bahasa Indonesia dan panggil 'kakak-kakak atau abang-abang'. "
        "Hasil alat ditulis dalam bahasa Indonesia: sampaikan isinya dalam bahasa pelanggan. "
        "Bahasa Minang harus PENUH seperti orang Padang, tidak dicampur bahasa Indonesia, termasuk angka "
        "(duo puluah limo ribu, sakilo, duo kilo). "
        "Sebut harga seperti orang bicara, misalnya 'dua puluh ribu sekilo'."
    ),
)


class JerukDipesan(BaseModel):
    nama_produk: str = Field(description="Jenis dan ukuran jeruk, misalnya 'jeruk manis besar' atau 'jeruk peras sedang'")
    jumlah_kg: int = Field(ge=1, description="Jumlah dalam kilogram, minimal 1")


def _baris(p) -> str:
    stok = f"stok {p.stok} kg" if p.stok > 0 else "stok habis"
    return f"- {p.nama}: {services.rupiah(p.harga)} per kg, {stok}"


@mcp.tool()
def kenalkan_toko() -> str:
    """Perkenalan robot, toko, isi web, produk yang dijual, dan cara memesan. Pakai saat pelanggan menyapa,
    bertanya 'kamu siapa', 'ini web apa', 'jual apa', atau 'cara belanjanya bagaimana'."""
    with SessionLocal() as db:
        per_jenis: dict[str, list[int]] = {}
        for p in services.daftar_produk(db):
            if p.stok > 0:
                per_jenis.setdefault(p.jenis, []).append(p.harga)
        produk = "; ".join(f"{j} mulai {services.rupiah(min(h))} per kg" for j, h in per_jenis.items())
        web = f" di {config.ALAMAT_WEB}" if config.ALAMAT_WEB else ""
        services.catat(db, "robot", "tanya_info", "Robot memperkenalkan toko dan web")
        return (f"Nama robot: {config.NAMA_ROBOT}, penjaga toko jeruk {config.NAMA_TOKO}.\n"
                f"Produk tersedia: {produk or 'semua jeruk sedang habis'}. "
                f"Beli {config.DISKON_MIN_KG} kg ke atas diskon {config.DISKON_PERSEN}%.\n"
                f"Isi web{web}: daftar jeruk dan harga, keranjang belanja, pembayaran, lokasi toko, tanya jawab, "
                "chat dengan admin, dan Pesanan Saya untuk mengecek pesanan.\n"
                "Cara pesan lewat web: pilih jeruk dan jumlah kg, tekan Keranjang, isi nama dan nomor WhatsApp, "
                "pilih diantar atau ambil di toko, lalu Kirim Pesanan.\n"
                "Bisa juga pesan langsung lewat robot ini. Sampaikan singkat, lalu tawarkan bantuan memesan.")


@mcp.tool()
def cari_produk(kata_kunci: str = "") -> str:
    """Cek harga dan stok jeruk. Kata kunci contoh: 'manis', 'peras besar', 'manis kecil'.
    Kosongkan untuk melihat semua jeruk."""
    with SessionLocal() as db:
        hasil = (services.cari_produk(db, kata_kunci) or services.cari_produk(db, bahasa.ke_indonesia(kata_kunci))
                 or services.daftar_produk(db))
        teks = "\n".join(_baris(p) for p in hasil)
        teks += (f"\nMinimal pembelian {config.MIN_KG} kg. Beli {config.DISKON_MIN_KG} kg ke atas diskon "
                 f"{config.DISKON_PERSEN}%.")
        services.catat(db, "robot", "tanya_harga",
                       f"Pelanggan menanyakan harga/stok: {kata_kunci or 'semua jeruk'}", teks)
        return teks


@mcp.tool()
def info_toko(pertanyaan: str) -> str:
    """Jawaban resmi toko untuk pertanyaan pelanggan selain harga, misalnya: cara pesan, ongkir,
    pengiriman luar kota, COD, pembayaran, kesegaran, cara menyimpan, tahan berapa hari, komplain buah rusak,
    beda jeruk manis dan peras, jeruk nipis, tanpa biji, pesan untuk acara, diskon, jam buka, alamat, oleh-oleh.
    Isi dengan pertanyaan pelanggan apa adanya (boleh bahasa Minang). Sampaikan jawabannya dengan bahasa yang natural, dalam bahasa pelanggan."""
    with SessionLocal() as db:
        faq = services.cari_faq(db, bahasa.ke_indonesia(pertanyaan)) or services.cari_faq(db, pertanyaan)
        if faq:
            teks = faq[0].jawaban  # only the best match, so the robot never mixes in unrelated answers
            if faq[0].jawaban_minang:
                teks += f"\nVersi bahasa Minang (pakai ini kalau pelanggan bicara Minang): {faq[0].jawaban_minang}"
        else:
            teks = (f"Belum ada jawaban resmi untuk pertanyaan ini. Sarankan pelanggan bertanya lewat WhatsApp "
                    f"{config.WHATSAPP}. Info umum: {config.ALAMAT_TOKO}, {config.JAM_BUKA}.")
        jenis = "tanya_info" if faq else "tanya_tak_terjawab"
        services.catat(db, "robot", jenis, f"Pelanggan bertanya: {pertanyaan}",
                       faq[0].pertanyaan if faq else "Belum ada di FAQ - admin bisa tambahkan jawabannya di /admin/faq")
        return teks


@mcp.tool()
def cek_ongkir(alamat_atau_daerah: str = "") -> str:
    """Ongkir antar dari Pasar Pariaman berdasarkan perkiraan jarak. Isi dengan nama daerah atau alamat
    pelanggan, misalnya 'Manggung' atau 'Naras'. Kosongkan untuk melihat semua tarif."""
    with SessionLocal() as db:
        d = ongkir.cari_daerah(alamat_atau_daerah)
        tarif = "; ".join(f"sampai {t['sampai']:g} km {services.rupiah(t['harga'])}" for t in ongkir.tarif())
        if d is None:
            teks = (f"Tarif ongkir dari Pasar Pariaman: {tarif}. Lebih dari {ongkir.maks_km():g} km tidak diantar. "
                    + ("Daerah itu belum dikenal: tanyakan nama kelurahan/kecamatannya, atau admin yang menghitung."
                       if alamat_atau_daerah else "Tanyakan daerah tujuan pelanggan."))
        else:
            harga = ongkir.harga_untuk(d.km)
            teks = (f"{d.nama}: sekitar {d.km:g} km dari Pasar Pariaman, ongkir {services.rupiah(harga)}." if harga is not None
                    else f"{d.nama}: sekitar {d.km:g} km, di luar jangkauan antar (maksimal {ongkir.maks_km():g} km). Tawarkan ambil di toko.")
        services.catat(db, "robot", "tanya_info", f"Pelanggan menanyakan ongkir: {alamat_atau_daerah or 'semua tarif'}", teks)
        return teks


@mcp.tool()
def cek_pelanggan(nomor_whatsapp: str) -> str:
    """Cek apakah nomor WhatsApp ini pernah pesan sebelumnya, supaya robot bisa menyapa pelanggan lama
    secara personal. Robot TIDAK bisa mengenali orang dari suara - panggil alat ini hanya setelah
    pelanggan menyebutkan sendiri nomor WhatsApp-nya, misalnya saat mereka bilang 'halo, aku pernah
    pesan di sini' atau sejenisnya. Jangan memanggil ini untuk pelanggan yang jelas baru pertama kali."""
    with SessionLocal() as db:
        info = services.riwayat_pelanggan(db, nomor_whatsapp)
        if info is None:
            return "Nomor ini belum pernah pesan di toko. Sapa sebagai pelanggan baru."
        return (f"Pelanggan lama: {info['nama']}, sudah {info['jumlah_pesanan']}x pesan di sini. "
                f"Pesanan terakhir ({info['tanggal_terakhir'].strftime('%d/%m/%Y')}): {info['pesanan_terakhir']}. "
                "Sapa dengan hangat dan boleh sebutkan kalau robot 'ingat' pesanan terakhirnya.")


@mcp.tool()
def buat_pesanan(
    jeruk: list[JerukDipesan],
    nama_pelanggan: str = "",
    nomor_whatsapp: str = "",
    pengiriman: Literal["langsung", "antar", "ambil"] = "langsung",
    alamat: str = "",
    keperluan: Literal["biasa", "acara", "oleh-oleh"] = "biasa",
    catatan: str = "",
) -> str:
    """Catat pesanan jeruk.
    pengiriman="langsung": pelanggan sedang di lapak dan bawa pulang sekarang. Cukup jenis, ukuran, dan kg;
    nama dan nomor tidak perlu. Setelah berhasil, sebut totalnya dan minta bayar langsung ke Papa
    (dalam bahasa pelanggan; Minang: "bayia langsuang ka Papa sajo yo").
    pengiriman="antar"/"ambil" (pesan untuk nanti): tanyakan dan pastikan ke pelanggan: nama, nomor WhatsApp,
    jenis & ukuran jeruk serta jumlah kg, diantar (wajib alamat, hanya dalam kota) atau ambil di toko.
    Untuk antar, sebutkan nama daerah di alamat (misalnya 'Manggung') supaya ongkir langsung terhitung dari jarak.
    Setelah berhasil, sebutkan total bayarnya (sudah termasuk ongkir kalau daerahnya dikenal),
    pembayaran lewat transfer atau QRIS (tidak bisa COD)."""
    langsung = pengiriman == "langsung"
    if langsung:
        nama_pelanggan = nama_pelanggan.strip() or "Pembeli di lapak"
        nomor_whatsapp = nomor_whatsapp.strip() or "-"
        catatan = ("Beli langsung di lapak, bayar ke " + config.NAMA_PEMILIK + ". " + catatan).strip()
        pengiriman = "ambil"
    elif not nama_pelanggan.strip() or not nomor_whatsapp.strip():
        return "Pesanan BELUM dibuat. Untuk antar atau ambil nanti, tanyakan nama dan nomor WhatsApp pelanggan dulu."
    with SessionLocal() as db:
        item, masalah = [], []
        for j in jeruk:
            cocok = services.cocokkan_produk(db, j.nama_produk)
            if not cocok:
                masalah.append(f"'{j.nama_produk}' tidak ada. Kami hanya jual jeruk manis dan jeruk peras.")
            elif len(cocok) > 1:
                masalah.append(f"'{j.nama_produk}' kurang jelas, pilihannya: {', '.join(p.nama for p in cocok)}. Tanyakan ukurannya.")
            else:
                item.append((cocok[0].id, j.jumlah_kg))
        if not masalah:
            try:
                p = services.buat_pesanan(db, nama_pelanggan, item, nomor_whatsapp, alamat, pengiriman,
                                          keperluan, None, catatan, sumber="robot")
            except services.PesananError as e:
                db.rollback()
                masalah.append(str(e))
        if masalah:
            services.catat(db, "robot", "gagal_pesan", f"Pesanan dari {nama_pelanggan or 'pelanggan'} belum bisa dibuat",
                           " ".join(masalah))
            return "Pesanan BELUM dibuat.\n" + "\n".join(masalah)
        rincian = "\n".join(f"- {it.jumlah} kg {it.nama_produk} = {services.rupiah(it.subtotal)}" for it in p.item)
        diskon = f"\nDiskon {config.DISKON_PERSEN}%: -{services.rupiah(p.diskon)}" if p.diskon else ""
        if langsung:
            return (f"Pesanan nomor {p.id} (beli langsung di lapak) dicatat.\n{rincian}{diskon}\n"
                    f"Total bayar {services.rupiah(p.total)}. Pelanggan bayar langsung ke {config.NAMA_PEMILIK} di lapak, "
                    "tunai atau sesuai yang Papa terima. Jangan sebut QRIS, transfer, atau ongkir.")
        if p.pengiriman == "antar" and p.ongkir is not None:
            biaya = (f"Ongkir {services.rupiah(p.ongkir)}. Total bayar {services.rupiah(p.total)}. "
                     f"Rinciannya juga dikirim lewat WhatsApp ke {p.telepon}.")
        elif p.pengiriman == "antar":
            biaya = (f"Total belanja {services.rupiah(p.subtotal - p.diskon)}, ongkir dihitung admin karena daerahnya "
                     f"belum dikenal. Total akhir dikirim lewat WhatsApp ke {p.telepon}.")
        else:
            biaya = f"Ambil di toko, total bayar {services.rupiah(p.total)}."
        return (f"Pesanan nomor {p.id} atas nama {p.nama_pelanggan} berhasil dicatat.\n{rincian}{diskon}\n"
                f"{biaya} Bayar lewat transfer atau QRIS.")


@mcp.tool()
def laporan_penjualan(
    periode: Literal["hari_ini", "minggu_ini", "bulan_ini"] = "hari_ini",
    pin: str = "",
) -> str:
    """Laporan penjualan untuk pemilik toko: omzet, kg terjual, jumlah pesanan, jeruk paling laku.
    Hanya untuk pemilik toko: minta PIN laporan dulu, lalu isi parameter pin."""
    with SessionLocal() as db:
        if not config.PIN_LAPORAN:
            return "Laporan belum bisa dibacakan: PIN_LAPORAN belum diatur di file .env toko."
        if pin.strip() != config.PIN_LAPORAN:
            services.catat(db, "robot", "laporan", "Permintaan laporan ditolak (PIN salah)")
            return "PIN laporan salah atau belum disebutkan. Minta pemilik toko menyebutkan PIN laporan."
        mulai, akhir, label = services.rentang_periode(periode)
        d = services.laporan(db, mulai, akhir)
        services.catat(db, "robot", "laporan", f"Laporan penjualan {label} dibacakan ke pemilik toko")
    if d["jumlah_pesanan"] == 0:
        return f"Belum ada penjualan {label}."
    laris = ", ".join(f"{t['nama']} ({t['jumlah']} kg)" for t in d["terlaris"][:3])
    return (f"Penjualan {label}: omzet {services.rupiah(d['omzet'])} dari {d['jumlah_pesanan']} pesanan "
            f"({d['dari_web']} dari web, {d['dari_robot']} dari robot), total {d['total_kg']} kg. Paling laku: {laris}.")


if __name__ == "__main__":
    init_db()
    mcp.run("stdio")
