# Silimau: Robot Penjaga Toko Jeruk

Toko jeruk online **Yufasya Family** (Pasar Pariaman) dengan robot pemandu bernama **Silimau**.
Pengunjung tidak perlu banyak membaca: Silimau memperkenalkan toko, menjawab pertanyaan, dan memandu pemesanan.

![Ekspresi wajah robot](ekspresi-robot.png)

## Fitur

- **Robot di halaman depan web**: memperkenalkan toko dan bisa diajak bicara, misalnya "jeruk jenis apa aja?" atau "mau beli jeruk".
- **Belanja**: katalog, keranjang, dan pemesanan.
- **Admin**: kelola produk, stok, pesanan, FAQ, dan laporan penjualan.
- **Robot fisik ESP32-S3**: mengecek harga dan stok, menjawab pertanyaan toko, dan mencatat pesanan lewat suara.

## Isi repo

| Folder | Isi |
|---|---|
| [`toko-web`](toko-web) | Web toko (Python, FastAPI, SQL) dan penghubung ke robot (MCP) |
| [`xiaozhi-esp32-main`](xiaozhi-esp32-main) | Firmware robot (C++, ESP-IDF), dikembangkan dari proyek open source [xiaozhi-esp32](https://github.com/78/xiaozhi-esp32) |

## Menjalankan web

```bash
cd toko-web
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
cp .env.example .env        # lalu isi nilainya
.venv/bin/uvicorn app.main:app --port 8000
```

Buka http://localhost:8000. Untuk bicara dengan Silimau, pakai Google Chrome dan izinkan mikrofon.

## Menyambungkan robot fisik

1. Salin isi [`toko-web/PERAN-ROBOT.txt`](toko-web/PERAN-ROBOT.txt) ke bagian Role di Xiaozhi Console.
2. Salin MCP endpoint dari Console ke `MCP_ENDPOINT` di file `.env`, lalu jalankan ulang web.

Endpoint itu rahasia, jadi jangan diunggah ke GitHub. Panduan lengkap ada di [`toko-web/README.md`](toko-web/README.md).
