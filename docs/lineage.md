# Data Lineage Ã¢â‚¬â€ Enterprise Data System

## 1. Tujuan

Dokumen ini menjelaskan aliran data dari sumber eksternal hingga menjadi data yang siap digunakan untuk analisis risiko keterlambatan pengiriman e-commerce.

Lineage menggambarkan proses ekstraksi, validasi, pemuatan staging, transformasi ke Data Warehouse, pengayaan data cuaca, serta pemeriksaan kualitas data.

Dokumentasi disusun berdasarkan implementasi ETL dan SQL yang tersedia dalam proyek.

## 2. Arsitektur Aliran Data

```mermaid
flowchart TD
    A["Olist Dataset<br/>9 file CSV"]
    B["Open-Meteo Historical API"]
    C["BMKG Forecast API<br/>Integrasi belum diimplementasikan"]

    A --> D["etl/extract_csv.py<br/>Ekstraksi dan manifest"]
    D --> E["etl/load_staging.py<br/>Validasi file dan COPY"]
    E --> F["PostgreSQL Staging<br/>9 tabel Olist"]

    B --> G["etl/extract_weather.py<br/>Live / Reproducible"]
    G --> H["weather_daily.csv<br/>Snapshot dan manifest"]
    H --> I["etl/load_weather.py<br/>Verifikasi SHA256 dan data"]
    I --> J["staging.weather_raw"]
    I --> K["dwh.fact_cuaca_harian"]

    C -.-> L["staging.bmkg_forecast_raw"]
    L -.-> M["DQ: U4<br/>Pemeriksaan duplikasi polling"]

    F --> N["sql/40_transform_fase4.sql"]
    K --> N

    N --> O["DWH Dimensions"]
    N --> P["dwh.fact_pengiriman"]
    N --> Q["dwh.bridge_pengiriman_produk"]

    R["sql/45_fix_dim_tanggal_fase4.sql<br/>sql/46_extend_dim_tanggal_source_fase4.sql"]
    R --> S["Pembaruan dim_tanggal<br/>dan fact_pengiriman"]

    O --> S
    P --> S
    Q --> T["Analytical Queries"]
    S --> T

    K --> U["sql/40_dq.sql"]
    F --> U
    S --> U

    U --> V["dq/run_dq.py<br/>16 aturan DQ"]
    W["dq/rules.yml"] --> V
    V --> X["dwh.dq_hasil"]
    V --> Y["data/export/dq_sebelum_sesudah.csv"]
    V --> Z["log/dq_run.log"]

    AA["sql/51_metadata_catalog.sql"] --> AB["dwh.meta_katalog"]
    E --> AB

    T --> AC["Analisis dan Pelaporan"]
```

## 3. Sumber Data

### 3.1 Olist Dataset

Sumber utama berupa sembilan file CSV dari Brazilian E-Commerce Public Dataset by Olist.

File diekstrak melalui `etl/extract_csv.py`. Hasil ekstraksi dilengkapi manifest yang mencatat informasi file, ukuran, jumlah baris, jumlah kolom, header, dan SHA256.

Proses pemuatan dilakukan oleh `etl/load_staging.py`. Skrip memvalidasi kesesuaian file dengan manifest dan struktur tabel, kemudian memuat data ke PostgreSQL menggunakan COPY.

Data sumber disimpan dalam sembilan tabel staging dengan tipe kolom mentah TEXT.

### 3.2 Open-Meteo Historical API

Data cuaca historis diperoleh dari Open-Meteo melalui `etl/extract_weather.py`.

Proyek memiliki dua mode ekstraksi, yaitu REPRODUCIBLE untuk menggunakan snapshot yang sudah dibekukan dan diverifikasi, serta LIVE untuk mengambil data API dan membentuk snapshot baru.

Hasil ekstraksi disimpan dalam `weather_daily.csv` beserta manifest dan checksum SHA256.

`etl/load_weather.py` memvalidasi snapshot, cakupan lokasi dan tanggal, serta jumlah baris. Data kemudian dimuat ke `staging.weather_raw` dan `dwh.fact_cuaca_harian`.

### 3.3 BMKG Forecast API

Struktur `staging.bmkg_forecast_raw` telah disediakan untuk menyimpan payload data prakiraan BMKG.

Namun, berdasarkan pemeriksaan kode ETL dan SQL, belum ditemukan implementasi ekstraksi maupun pemuatan data BMKG. Saat ini BMKG belum menjadi sumber data yang terintegrasi ke proses analisis keterlambatan pengiriman.

Aturan DQ U4 telah disiapkan untuk memeriksa potensi duplikasi polling berdasarkan kombinasi `adm4` dan `analysis_date`. Pemeriksaan tidak dapat memberikan penilaian substantif apabila tabel belum berisi data.

## 4. Proses Staging

Staging berfungsi sebagai lapisan penyimpanan data mentah sebelum transformasi.

Tabel Olist mempertahankan nilai sumber dalam bentuk TEXT. Pendekatan ini menjaga data awal tetap tersedia untuk proses validasi dan transformasi berikutnya.

Data cuaca Open-Meteo disimpan dalam `staging.weather_raw` sebagai payload JSONB.

Tabel `staging.bmkg_forecast_raw` sudah tersedia sebagai persiapan integrasi BMKG, tetapi belum terbukti menerima data melalui ETL.

## 5. Transformasi Data Warehouse

Transformasi utama dijalankan melalui `sql/40_transform_fase4.sql`.

Proses tersebut membentuk tabel dimensi `dim_pelanggan`, `dim_penjual`, `dim_produk`, `dim_tanggal`, dan `dim_lokasi`.

Tabel fakta utama adalah `dwh.fact_pengiriman`, dengan grain satu baris per order. Informasi yang dibentuk mencakup tanggal pembelian, tanggal serah ke kurir, tanggal tiba, durasi keterlambatan, status keterlambatan, jarak, skor ulasan, dan atribut pengayaan cuaca.

Relasi pengiriman dengan produk disimpan pada `dwh.bridge_pengiriman_produk`.

Data cuaca Open-Meteo dari `dwh.fact_cuaca_harian` digunakan untuk membentuk agregasi cuaca selama periode transit pengiriman. Atribut yang dihitung meliputi total curah hujan, jumlah hari hujan, dan kecepatan angin maksimum selama transit.

Pembaruan kalender dan tanggal dilakukan melalui `sql/45_fix_dim_tanggal_fase4.sql` dan `sql/46_extend_dim_tanggal_source_fase4.sql`.

Pengayaan informasi keluhan pelanggan dilakukan melalui `sql/60_apply_keluhan_fase5.sql`, yang memperbarui atribut terkait keluhan pada `dwh.fact_pengiriman`.

## 6. Data Quality

Pemeriksaan kualitas data dijalankan melalui `dq/run_dq.py`, dengan konfigurasi aturan pada `dq/rules.yml` dan query pemeriksaan pada `sql/40_dq.sql`.

Terdapat 16 aturan pemeriksaan yang mencakup kelengkapan data, keunikan, validitas nilai, konsistensi, serta ketepatan waktu snapshot cuaca.

Hasil query dibandingkan antara kondisi sebelum dan sesudah transformasi. Program menghitung persentase kegagalan dan menentukan status PASS, WARN, atau FAIL berdasarkan ambang batas dan severity yang dikonfigurasi.

Hasil setiap eksekusi memiliki `run_id` dan disimpan ke:

- `dwh.dq_hasil` untuk riwayat pemeriksaan dalam PostgreSQL.
- `data/export/dq_sebelum_sesudah.csv` untuk laporan yang dapat dibuka secara terpisah.
- `log/dq_run.log` untuk catatan aktivitas eksekusi.

## 7. Metadata Catalog

Metadata disimpan pada `dwh.meta_katalog`.

Pengisian metadata dilakukan melalui `etl/load_staging.py` dan `sql/51_metadata_catalog.sql`.

Metadata mencatat nama schema, tabel, kolom, tipe data, deskripsi, sumber data, serta aturan transformasi apabila tersedia.

Berdasarkan verifikasi terakhir, katalog telah mencakup 20 tabel dan 182 kolom pada schema staging dan dwh, dengan tidak ditemukan kolom yang belum tercatat dalam pemeriksaan tersebut.

## 8. Lapisan Analitik

Data Warehouse menjadi lapisan penyedia data untuk analytical queries dan pelaporan risiko keterlambatan pengiriman.

Tabel utama untuk analisis adalah `dwh.fact_pengiriman`, dengan dukungan dimensi, bridge pengiriman-produk, serta `dwh.fact_cuaca_harian`.

Dokumen ini tidak menyatakan bahwa dashboard visual telah selesai dibuat. Dashboard merupakan konsumen lanjutan dari data Warehouse, bukan komponen ETL yang sudah dibuktikan implementasinya.

## 9. Catatan Batas Implementasi

Implementasi yang telah dibuktikan mencakup pemuatan sembilan sumber CSV Olist, ekstraksi dan pemuatan data historis Open-Meteo, transformasi Data Warehouse, pengayaan data cuaca dan keluhan pelanggan, serta pemeriksaan kualitas data.

Beberapa batas implementasi yang perlu diperhatikan:

- Integrasi BMKG belum memiliki extractor, loader, dan transformasi ke Data Warehouse.
- Retensi data masih berupa skrip pengujian manual pada database terpisah dan belum dijadwalkan pada database utama.
- Dashboard visual belum termasuk dalam implementasi yang telah dibuktikan.
- Data Quality telah memiliki 16 aturan pemeriksaan, tetapi status setiap aturan tetap bergantung pada hasil eksekusi dan ambang batas yang ditentukan.

Dokumentasi lineage ini menggambarkan implementasi yang telah tersedia dan membedakannya dari komponen yang masih berupa persiapan atau rencana pengembangan.

---

**Status dokumen:** Dokumentasi data lineage berdasarkan implementasi aktual proyek.