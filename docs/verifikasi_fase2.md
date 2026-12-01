# Verifikasi Fase 2 — Extract dan Load Staging

## 1. Tujuan

Fase 2 bertujuan memindahkan sembilan dataset CSV Olist ke dalam PostgreSQL pada schema `staging`. Data dimuat dalam bentuk mentah tanpa perubahan tipe atau transformasi nilai sumber.

## 2. Implementasi

Proses ETL dibagi menjadi dua bagian, yaitu `extract_csv.py` untuk membaca dan memvalidasi file CSV serta menghasilkan manifest, kemudian `load_staging.py` untuk memuat data ke PostgreSQL menggunakan mekanisme COPY.

Validasi mencakup jumlah baris, ukuran file, jumlah kolom, struktur header, dan checksum SHA256. Proses loading dijalankan dalam transaksi database agar perubahan dapat dibatalkan apabila terjadi kegagalan.

Metadata sumber juga dicatat pada tabel `dwh.meta_katalog`.

## 3. Hasil Verifikasi

Sembilan file CSV berhasil dimuat dengan total 1.550.922 baris.

| Tabel staging | Jumlah baris |
|---|---:|
| olist_customers | 99.441 |
| olist_geolocation | 1.000.163 |
| olist_orders | 99.441 |
| olist_order_items | 112.650 |
| olist_order_payments | 103.886 |
| olist_order_reviews | 99.224 |
| olist_products | 32.951 |
| olist_sellers | 3.095 |
| product_category_name_translation | 71 |
| **Total** | **1.550.922** |

Seluruh jumlah baris pada tabel staging sesuai dengan jumlah baris pada file sumber. Status pemeriksaan untuk sembilan tabel adalah MATCH.

Pemeriksaan tambahan menunjukkan seluruh baris memiliki nilai `source_file` dan `loaded_at`. Sebanyak 52 kolom sumber juga tercatat dalam metadata katalog.

## 4. Bukti Pengujian

Bukti yang disimpan:
- `log/extract_manifest.json`
- `log/load_staging.log`
- `etl/extract_csv.py`
- `etl/load_staging.py`
- Hasil query perbandingan jumlah baris.
- Hasil query pemeriksaan kolom audit.

## 5. Kendala

Terdapat kendala autentikasi PostgreSQL akibat konfigurasi port dan password yang belum sesuai. Port Docker dipindahkan ke 5433 untuk menghindari konflik dengan PostgreSQL lokal Windows. Password role `eds_admin` kemudian diselaraskan dan koneksi Python berhasil diuji.

Proses loading setelah perbaikan berjalan sampai transaksi berhasil diselesaikan.

## 6. Status Fase

**SELESAI — 100%**

Seluruh sembilan file berhasil dimuat, jumlah baris sesuai dengan sumber, metadata katalog tercatat, dan kolom audit terisi pada seluruh baris.

Data mentah staging siap digunakan pada fase transformasi berikutnya.