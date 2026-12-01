## Pembuatan Skema Staging dan Star Schema

**Nama Proyek:** Enterprise Data System untuk Analisis Risiko Keterlambatan Pengiriman E-Commerce Berbasis Data Transaksi, Ulasan Pelanggan, dan Cuaca (Studi Kasus Dataset Olist)

**Tanggal Pelaksanaan:** 1 Desember 2026  
**Database Pengujian:** `eds_olist_fase1_test`  
**DBMS:** PostgreSQL 16  
**Lingkungan:** Docker Desktop pada Windows

---

## 1. Tujuan

Fase 1 bertujuan membangun struktur awal Data Warehouse yang akan digunakan untuk menampung, mengintegrasikan, dan mengolah data transaksi Olist, data cuaca Open-Meteo, serta data prakiraan BMKG.

Pekerjaan pada fase ini mencakup pembuatan schema staging, tabel penampungan data mentah, tabel dimensi, tabel fakta, relasi antartabel, ERD, dan kamus data.

Pengujian dilakukan pada database terpisah bernama `eds_olist_fase1_test` agar tidak mengganggu database utama proyek.

## 2. Implementasi

### 2.1 Pembuatan Schema

File: `sql/00_schema.sql`

Dua schema berhasil dibuat:

|Schema|Fungsi|
|---|---|
|staging|Menampung data mentah dari CSV dan API|
|dwh|Menyimpan data terstruktur untuk analisis|

Hasil eksekusi:

```
CREATE SCHEMA
CREATE SCHEMA
```

### 2.2 Pembuatan Tabel Staging

File: `sql/10_staging.sql`

Sebanyak 11 tabel berhasil dibuat.

Sembilan tabel berasal dari dataset CSV Olist, yaitu `olist_customers`, `olist_geolocation`, `olist_orders`, `olist_order_items`, `olist_order_payments`, `olist_order_reviews`, `olist_products`, `olist_sellers`, dan `product_category_name_translation`.

Dua tabel lainnya digunakan untuk integrasi API, yaitu `weather_raw` dan `bmkg_forecast_raw`.

Hasil verifikasi PostgreSQL:

|Schema|Jumlah tabel|
|---|---|
|staging|11|

Tabel API telah diperiksa secara langsung melalui `information_schema.columns`.

Hasilnya:

- `weather_raw.payload` bertipe `jsonb`.
    
- `bmkg_forecast_raw.payload` bertipe `jsonb`.
    
- Koordinat Open-Meteo menggunakan tipe `numeric`.
    
- Tanggal pengamatan menggunakan tipe `date`.
    
- Waktu pengambilan data menggunakan `timestamp with time zone`.
    

### 2.3 Pembuatan Star Schema

File: `sql/30_dwh.sql`

Sebanyak 10 tabel berhasil dibuat.

|Tabel|Fungsi|
|---|---|
|dim_pelanggan|Menyimpan informasi pelanggan|
|dim_penjual|Menyimpan informasi penjual|
|dim_produk|Menyimpan informasi produk|
|dim_tanggal|Menyimpan informasi dimensi waktu|
|dim_lokasi|Menyimpan informasi lokasi|
|fact_pengiriman|Menyimpan fakta pengiriman pesanan|
|fact_cuaca_harian|Menyimpan fakta cuaca harian|
|bridge_pengiriman_produk|Menghubungkan pesanan dengan produk|
|dq_hasil|Menyimpan hasil pemeriksaan kualitas data|
|meta_katalog|Menyimpan metadata katalog data|

Grain `fact_pengiriman` ditetapkan satu baris untuk setiap `order_id`.

Tabel `bridge_pengiriman_produk` disediakan karena satu pesanan dapat berisi beberapa produk.

Pemilihan penjual utama berdasarkan item dengan harga tertinggi merupakan asumsi desain yang perlu diterapkan secara konsisten pada proses transformasi ETL.

## 3. Hasil Verifikasi Database

### 3.1 Jumlah Tabel

Query terhadap `information_schema.tables` menghasilkan:

|Schema|Jumlah tabel|
|---|---|
|staging|11|
|dwh|10|
|**Total**|**21**|

### 3.2 Foreign Key

Pemeriksaan terhadap constraint PostgreSQL menemukan 14 foreign key pada schema DWH.

Relasi tersebut menghubungkan tabel fakta pengiriman dengan dimensi pelanggan, penjual, lokasi, dan tanggal. Tabel fakta cuaca terhubung dengan dimensi tanggal dan lokasi. Tabel bridge juga terhubung dengan fakta pengiriman dan dimensi produk.

Seluruh 14 relasi telah ditampilkan melalui query `information_schema` dan hasilnya sesuai dengan rancangan tabel.

### 3.3 Struktur Fact Pengiriman

Pemeriksaan menggunakan perintah `\d+ dwh.fact_pengiriman` menunjukkan bahwa kolom-kolom utama tersedia.

Atribut yang telah diperiksa meliputi `order_id`, `customer_id`, `seller_id`, tanggal pembelian, serah kurir, tiba, dan estimasi, `delay_days`, `is_late`, `jarak_km`, `review_score`, `ada_keluhan_pengiriman`, serta atribut cuaca selama periode transit.

`order_id` ditetapkan sebagai primary key.

Tabel juga memiliki index untuk beberapa kolom yang relevan dengan kebutuhan analisis, seperti customer, seller, tanggal pembelian, dan status keterlambatan.

### 3.4 Tipe Data Payload API

Pemeriksaan `information_schema.columns` menunjukkan:

|Tabel|Kolom|Tipe data|
|---|---|---|
|weather_raw|payload|jsonb|
|bmkg_forecast_raw|payload|jsonb|

Hasil ini sesuai dengan rancangan penyimpanan payload API.

## 4. Pengujian Idempotensi

Ketiga file SQL dijalankan kembali setelah eksekusi awal.

File yang diuji:

- `00_schema.sql`
    
- `10_staging.sql`
    
- `30_dwh.sql`
    

Hasil pengujian menunjukkan perintah SQL dapat dijalankan ulang tanpa error.

PostgreSQL memberikan pesan seperti:

```
NOTICE: relation already exists, skipping
NOTICE: schema already exists, skipping
```

Pesan tersebut merupakan pemberitahuan bahwa objek database sudah tersedia dan tidak dibuat ulang.

Pengujian ini membuktikan bahwa DDL yang digunakan bersifat idempotent untuk skenario pembuatan ulang struktur yang sudah ada. Pengujian ini tidak dimaksudkan untuk memvalidasi migrasi perubahan struktur tabel di masa mendatang.

## 5. Dokumentasi Pendukung

Dokumen yang tersedia:

|File|Keterangan|
|---|---|
|`docs/erd.md`|Entity Relationship Diagram|
|`docs/kamus_data.md`|Kamus data dan definisi kolom|
|`docs/verifikasi_fase0.md`|Laporan verifikasi sumber data Fase 0|
|`docs/verifikasi_fase1.md`|Laporan verifikasi struktur database Fase 1|

## 6. Batasan dan Pekerjaan yang Belum Diverifikasi

Beberapa aturan transformasi belum ditetapkan secara final karena baru diperlukan pada fase ETL.

Hal tersebut meliputi metode penghitungan jarak pelanggan dan penjual, definisi periode transit untuk agregasi cuaca, ambang batas hari hujan, agregasi beberapa ulasan pada satu pesanan, serta validasi kata kunci keluhan pengiriman dalam bahasa Portugis.

Pemeriksaan khusus terhadap tipe seluruh kolom sumber CSV staging, serta keberadaan kolom `loaded_at` dan `source_file` pada kesembilan tabel, masih menunggu hasil audit terakhir.

Tidak ada data transaksi yang dimuat ke staging atau DWH selama pengujian Fase 1 ini. Pengujian berfokus pada struktur database dan constraint.

## 7. Kesimpulan Status

Berdasarkan hasil implementasi dan seluruh pemeriksaan yang telah dilakukan, pembuatan schema staging dan Data Warehouse berhasil diselesaikan sesuai ruang lingkup Fase 1.

Audit terhadap sembilan tabel CSV staging menunjukkan seluruh 52 kolom sumber bertipe `TEXT`. Tidak ditemukan kolom sumber dengan tipe data yang tidak sesuai. Seluruh tabel juga memiliki kolom `loaded_at` dan `source_file`.

Sebanyak 11 tabel staging, 10 tabel DWH, dan 14 foreign key telah berhasil diverifikasi. Pengujian idempotensi juga berhasil dijalankan tanpa error.

**Status Fase 1: SELESAI — 100%**

**Total tabel:** 21  
**Total foreign key DWH:** 14  
**Tabel CSV staging terverifikasi:** 9 dari 9  
**Kolom sumber bertipe TEXT:** 52 dari 52  
**Pengujian idempotensi:** Berhasil  
**Pemuatan data:** Belum dilakukan  
**ETL:** Belum dimulai
