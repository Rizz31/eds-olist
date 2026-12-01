# Kamus Data — Fase 1

**Proyek:** Enterprise Data System untuk Analisis Risiko Keterlambatan Pengiriman E-Commerce Berbasis Data Transaksi, Ulasan Pelanggan, dan Cuaca (Studi Kasus Dataset Olist)

**Status:** Rancangan DDL Fase 1. Tipe dan aturan di bawah adalah rancangan target; nilai aktual baru akan terisi pada fase load dan transform.

## 1. Konvensi

| Konvensi | Aturan |
|---|---|
| Staging CSV | Semua kolom sumber bertipe `TEXT`; ditambah `loaded_at` dan `source_file` |
| Staging API | Payload disimpan sebagai `JSONB`; waktu pengambilan disimpan pada `fetched_at` |
| Primary key dimensi | Surrogate key `BIGINT GENERATED ... AS IDENTITY` |
| Natural key | ID asli sumber dipertahankan, umumnya diberi constraint `UNIQUE` |
| Date key | Integer `YYYYMMDD`, berelasi ke `dim_tanggal.date_key` |
| Grain fact_pengiriman | Satu baris per `order_id` |
| Grain fact_cuaca_harian | Satu observasi cuaca untuk lokasi, tanggal, dan sumber |
| NULL | Dipertahankan bila sumber tidak menyediakan nilai; jangan otomatis diubah menjadi nol |

## 2. Schema staging

### 2.1 Tabel CSV

Semua tabel berikut menggunakan `loaded_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP` dan `source_file TEXT`.

| Tabel | Kolom sumber | Tipe staging | Sumber | Aturan |
|---|---|---|---|---|
| `staging.olist_customers` | `customer_id`, `customer_unique_id`, `customer_zip_code_prefix`, `customer_city`, `customer_state` | TEXT | Olist customers CSV | Simpan nilai asli |
| `staging.olist_geolocation` | `geolocation_zip_code_prefix`, `geolocation_lat`, `geolocation_lng`, `geolocation_city`, `geolocation_state` | TEXT | Olist geolocation CSV | Koordinat belum dikonversi |
| `staging.olist_order_items` | `order_id`, `order_item_id`, `product_id`, `seller_id`, `shipping_limit_date`, `price`, `freight_value` | TEXT | Olist order items CSV | Satu baris per item pesanan |
| `staging.olist_order_payments` | `order_id`, `payment_sequential`, `payment_type`, `payment_installments`, `payment_value` | TEXT | Olist payments CSV | Satu pesanan dapat memiliki beberapa pembayaran |
| `staging.olist_order_reviews` | `review_id`, `order_id`, `review_score`, `review_comment_title`, `review_comment_message`, `review_creation_date`, `review_answer_timestamp` | TEXT | Olist reviews CSV | Komentar dipertahankan dalam bahasa sumber |
| `staging.olist_orders` | `order_id`, `customer_id`, `order_status`, `order_purchase_timestamp`, `order_approved_at`, `order_delivered_carrier_date`, `order_delivered_customer_date`, `order_estimated_delivery_date` | TEXT | Olist orders CSV | Timestamp belum dikonversi |
| `staging.olist_products` | `product_id`, `product_category_name`, `product_name_lenght`, `product_description_lenght`, `product_photos_qty`, `product_weight_g`, `product_length_cm`, `product_height_cm`, `product_width_cm` | TEXT | Olist products CSV | Ejaan `lenght` mengikuti nama kolom sumber |
| `staging.olist_sellers` | `seller_id`, `seller_zip_code_prefix`, `seller_city`, `seller_state` | TEXT | Olist sellers CSV | Simpan nilai asli |
| `staging.product_category_name_translation` | `product_category_name`, `product_category_name_english` | TEXT | Olist category translation CSV | Pemetaan nama kategori |

### 2.2 Tabel API

| Tabel | Kolom | Tipe | Sumber | Aturan |
|---|---|---|---|---|
| `staging.weather_raw` | `weather_raw_id` | BIGINT identity PK | Internal | Kunci teknis |
| | `state` | TEXT | Parameter lokasi Open-Meteo | Nama state/wilayah sesuai pemetaan proyek |
| | `lat`, `lng` | NUMERIC(10,7) | Open-Meteo | Koordinat titik cuaca |
| | `tanggal` | DATE | Open-Meteo | Tanggal lokal yang diminta |
| | `payload` | JSONB | Open-Meteo | Respons harian disimpan sebagai payload |
| | `fetched_at` | TIMESTAMPTZ | Sistem | Waktu snapshot diambil |
| `staging.bmkg_forecast_raw` | `bmkg_raw_id` | BIGINT identity PK | Internal | Kunci teknis |
| | `adm4` | TEXT | BMKG | Kode wilayah administrasi tingkat IV |
| | `analysis_date` | TIMESTAMPTZ | BMKG | Waktu analisis yang tersedia pada respons |
| | `payload` | JSONB | BMKG | Respons JSON utuh; array cuaca belum diratakan |
| | `fetched_at` | TIMESTAMPTZ | Sistem | Waktu snapshot diambil |

## 3. Schema dwh

### 3.1 `dwh.dim_pelanggan`

| Kolom | Tipe | Deskripsi | Sumber | Aturan |
|---|---|---|---|---|
| `customer_key` | BIGINT identity PK | Kunci surrogate pelanggan | DWH | Dibuat database |
| `customer_id` | TEXT UNIQUE | ID pelanggan pada pesanan | Olist customers | Natural key |
| `customer_unique_id` | TEXT | ID unik pelanggan lintas pesanan | Olist customers | Tidak menggantikan customer_id |
| `zip_code_prefix` | TEXT | Awalan kode pos | Olist customers | Pertahankan sebagai teks |
| `city` | TEXT | Kota pelanggan | Olist customers | Nilai sumber |
| `state` | TEXT | Negara bagian pelanggan | Olist customers | Nilai sumber |
| `location_key` | BIGINT FK | Referensi lokasi pelanggan | DWH dim_lokasi | Diisi setelah pemetaan lokasi |
| `source_system` | TEXT | Sistem asal | Konstanta `olist` | Default `olist` |

### 3.2 `dwh.dim_penjual`

| Kolom | Tipe | Deskripsi | Sumber | Aturan |
|---|---|---|---|---|
| `seller_key` | BIGINT identity PK | Kunci surrogate penjual | DWH | Dibuat database |
| `seller_id` | TEXT UNIQUE | ID penjual | Olist sellers | Natural key |
| `zip_code_prefix` | TEXT | Awalan kode pos penjual | Olist sellers | Teks |
| `city` | TEXT | Kota penjual | Olist sellers | Nilai sumber |
| `state` | TEXT | Negara bagian penjual | Olist sellers | Nilai sumber |
| `location_key` | BIGINT FK | Referensi lokasi penjual | DWH dim_lokasi | Diisi setelah pemetaan |
| `source_system` | TEXT | Sistem asal | Konstanta `olist` | Default `olist` |

### 3.3 `dwh.dim_produk`

| Kolom | Tipe | Deskripsi | Sumber | Aturan |
|---|---|---|---|---|
| `product_key` | BIGINT identity PK | Kunci surrogate produk | DWH | Dibuat database |
| `product_id` | TEXT UNIQUE | ID produk | Olist products | Natural key |
| `category_name` | TEXT | Nama kategori asli | Olist products | Nilai sumber |
| `category_name_english` | TEXT | Terjemahan kategori | Category translation | LEFT JOIN saat transform |
| `name_length` | INTEGER | Panjang nama produk | Olist products | Konversi dari TEXT |
| `description_length` | INTEGER | Panjang deskripsi | Olist products | Konversi dari TEXT |
| `photos_qty` | INTEGER | Jumlah foto | Olist products | Konversi dari TEXT |
| `weight_g` | NUMERIC(12,2) | Berat gram | Olist products | Konversi numerik |
| `length_cm` | NUMERIC(10,2) | Panjang cm | Olist products | Konversi numerik |
| `height_cm` | NUMERIC(10,2) | Tinggi cm | Olist products | Konversi numerik |
| `width_cm` | NUMERIC(10,2) | Lebar cm | Olist products | Konversi numerik |

### 3.4 `dwh.dim_tanggal`

| Kolom | Tipe | Deskripsi | Sumber | Aturan |
|---|---|---|---|---|
| `date_key` | INTEGER PK | Kunci tanggal format YYYYMMDD | Hasil transformasi | Contoh 20180131 |
| `tanggal` | DATE UNIQUE | Tanggal kalender | Timestamp Olist/Open-Meteo | Tanggal tanpa jam |
| `tahun` | SMALLINT | Tahun | `tanggal` | Ekstraksi kalender |
| `kuartal` | SMALLINT | Kuartal 1–4 | `tanggal` | Ekstraksi kalender |
| `bulan` | SMALLINT | Bulan 1–12 | `tanggal` | Ekstraksi kalender |
| `nama_bulan` | TEXT | Nama bulan | `tanggal` | Konsisten dengan locale proyek |
| `minggu` | SMALLINT | Minggu dalam tahun | `tanggal` | Aturan kalender PostgreSQL |
| `hari` | SMALLINT | Hari dalam bulan | `tanggal` | 1–31 |
| `nama_hari` | TEXT | Nama hari | `tanggal` | Konsisten dengan locale proyek |
| `akhir_pekan` | BOOLEAN | Penanda akhir pekan | `tanggal` | TRUE untuk Sabtu/Minggu |

### 3.5 `dwh.dim_lokasi`

| Kolom | Tipe | Deskripsi | Sumber | Aturan |
|---|---|---|---|---|
| `location_key` | BIGINT identity PK | Kunci surrogate lokasi | DWH | Dibuat database |
| `location_code` | TEXT UNIQUE | Kode natural lokasi yang dibentuk saat transformasi | Olist/geolocation | Harus deterministik dan terdokumentasi |
| `zip_code_prefix` | TEXT | Awalan kode pos | Olist | Teks |
| `city` | TEXT | Kota | Olist/geolocation | Normalisasi dapat dilakukan di transform |
| `state` | TEXT | Negara bagian | Olist/geolocation | Nilai sumber |
| `latitude` | NUMERIC(10,7) | Lintang | Olist geolocation | Hasil pemilihan/agregasi koordinat |
| `longitude` | NUMERIC(10,7) | Bujur | Olist geolocation | Hasil pemilihan/agregasi koordinat |
| `source_system` | TEXT | Sistem asal | Olist | Default `olist` |

### 3.6 `dwh.fact_pengiriman`

**Grain:** satu baris untuk satu `order_id`.

| Kolom | Tipe | Deskripsi | Sumber | Aturan |
|---|---|---|---|---|
| `order_id` | TEXT PK | ID pesanan | Olist orders | Satu baris per pesanan |
| `customer_key` | BIGINT FK | Kunci dimensi pelanggan | dim_pelanggan | Lookup customer_id |
| `seller_key` | BIGINT FK | Kunci dimensi penjual utama | dim_penjual | Lookup seller_id terpilih |
| `tanggal_beli_key` | INTEGER FK | Tanggal pembelian | orders | Lookup dim_tanggal |
| `tanggal_serah_kurir_key` | INTEGER FK | Tanggal serah kurir | orders | Lookup dim_tanggal |
| `tanggal_tiba_key` | INTEGER FK | Tanggal diterima | orders | Lookup dim_tanggal |
| `tanggal_estimasi_key` | INTEGER FK | Tanggal estimasi | orders | Lookup dim_tanggal |
| `lokasi_pelanggan_key` | BIGINT FK | Lokasi tujuan | dim_lokasi | Lookup lokasi pelanggan |
| `lokasi_penjual_key` | BIGINT FK | Lokasi asal | dim_lokasi | Lookup lokasi penjual |
| `customer_id` | TEXT | ID pelanggan sumber | orders | Dipertahankan untuk lineage |
| `seller_id` | TEXT | ID penjual utama | order_items/sellers | Penjual item dengan `price` tertinggi [ASUMSI] |
| `tanggal_beli` | TIMESTAMPTZ | Timestamp pembelian | orders | Parse timestamp sumber |
| `tanggal_serah_kurir` | TIMESTAMPTZ | Timestamp serah kurir | orders | NULL bila tidak tersedia |
| `tanggal_tiba` | TIMESTAMPTZ | Timestamp diterima pelanggan | orders | NULL bila tidak tersedia |
| `tanggal_estimasi` | TIMESTAMPTZ | Estimasi penerimaan | orders | Parse timestamp sumber |
| `delay_days` | INTEGER | Selisih hari aktual terhadap estimasi | orders | Tanggal tiba dikurangi tanggal estimasi; negatif berarti lebih awal |
| `is_late` | BOOLEAN | Penanda terlambat | Hasil transformasi | TRUE jika tanggal tiba > estimasi; NULL bila tanggal tiba tidak tersedia |
| `jarak_km` | NUMERIC(12,3) | Estimasi jarak lokasi penjual ke pelanggan | geolocation | Dihitung dari koordinat; metode dicatat |
| `review_score` | NUMERIC(2,1) | Skor ulasan 1–5 | order_reviews | Agregasi/aturan pemilihan review harus ditetapkan saat transform |
| `ada_keluhan_pengiriman` | BOOLEAN | Indikator komentar keluhan pengiriman | order_reviews | Hasil pencocokan kata kunci yang diverifikasi manual |
| `state_pelanggan` | TEXT | Negara bagian tujuan | customers | Nilai sumber |
| `state_penjual` | TEXT | Negara bagian asal | sellers | Nilai sumber |
| `precip_transit_mm` | NUMERIC(12,3) | Akumulasi curah hujan selama periode transit | Open-Meteo | Definisi tanggal transit ditetapkan saat transform |
| `hari_hujan_transit` | INTEGER | Jumlah hari hujan selama transit | Open-Meteo | Ambang hujan harus ditetapkan dan didokumentasikan |
| `angin_maks_transit` | NUMERIC(12,3) | Kecepatan angin maksimum selama transit | Open-Meteo | Maksimum pada periode transit |
| `order_status` | TEXT | Status pesanan sumber | orders | Nilai sumber |
| `loaded_at` | TIMESTAMPTZ | Waktu baris dimuat ke fakta | Sistem | Default waktu insert |

**Aturan penting:**
- `is_late` tidak boleh diisi FALSE jika `tanggal_tiba` NULL.
- `delay_days` harus NULL jika tanggal tiba atau tanggal estimasi tidak tersedia.
- `review_score` memerlukan aturan jika terdapat lebih dari satu record ulasan untuk satu pesanan.
- `seller_id` utama dipilih dari item dengan `price` tertinggi. Jika ada nilai tertinggi yang sama, tie-breaker harus deterministik, misalnya `seller_id` lalu `order_item_id`.
- `hari_hujan_transit` memerlukan ambang curah hujan yang ditetapkan sebelum implementasi; jangan mengarang ambang setelah melihat hasil.

### 3.7 `dwh.bridge_pengiriman_produk`

Tabel tambahan untuk menjaga hubungan satu pesanan dengan banyak produk tanpa mengubah grain `fact_pengiriman`.

| Kolom | Tipe | Deskripsi | Sumber | Aturan |
|---|---|---|---|---|
| `order_id` | TEXT FK | Pesanan | fact_pengiriman | Bagian PK gabungan |
| `product_key` | BIGINT FK | Produk | dim_produk | Bagian PK gabungan |
| `seller_id` | TEXT | Penjual item | order_items | ID sumber |
| `order_item_id` | INTEGER | Nomor item dalam pesanan | order_items | Bagian PK gabungan |
| `quantity` | INTEGER | Jumlah item | order_items | Default 1 karena sumber merepresentasikan baris item |
| `price` | NUMERIC(12,2) | Harga item | order_items | Konversi numerik |
| `freight_value` | NUMERIC(12,2) | Biaya pengiriman item | order_items | Konversi numerik |

### 3.8 `dwh.fact_cuaca_harian`

| Kolom | Tipe | Deskripsi | Sumber | Aturan |
|---|---|---|---|---|
| `weather_key` | BIGINT identity PK | Kunci observasi cuaca | DWH | Dibuat database |
| `location_key` | BIGINT FK | Lokasi cuaca | dim_lokasi | Lookup lokasi |
| `date_key` | INTEGER FK | Tanggal cuaca | dim_tanggal | Lookup tanggal |
| `source_name` | TEXT | Nama sumber | Open-Meteo/BMKG | Isi sesuai sumber |
| `precipitation_mm` | NUMERIC(12,3) | Curah hujan | API cuaca | Satuan mm |
| `temperature_mean_c` | NUMERIC(8,3) | Temperatur rata-rata | Open-Meteo | Satuan °C |
| `wind_speed_max_kmh` | NUMERIC(10,3) | Kecepatan angin maksimum | Open-Meteo | Satuan km/h |
| `fetched_at` | TIMESTAMPTZ | Waktu pengambilan | Snapshot API | Mempertahankan provenance |
| `source_payload` | JSONB | Payload sumber | API cuaca | Opsional untuk audit |
| `created_at` | TIMESTAMPTZ | Waktu insert DWH | Sistem | Default waktu insert |

### 3.9 `dwh.dq_hasil`

| Kolom | Tipe | Deskripsi | Sumber | Aturan |
|---|---|---|---|---|
| `dq_id` | BIGINT identity PK | ID hasil pemeriksaan | Sistem | Dibuat database |
| `run_id` | TEXT | ID eksekusi pemeriksaan | Pipeline DQ | Satu identitas per run |
| `checked_at` | TIMESTAMPTZ | Waktu pemeriksaan | Sistem | Default waktu saat ini |
| `schema_name` | TEXT | Schema yang diperiksa | Konfigurasi DQ | Nama schema |
| `table_name` | TEXT | Tabel yang diperiksa | Konfigurasi DQ | Nama tabel |
| `rule_code` | TEXT | Kode aturan DQ | Konfigurasi DQ | Stabil antar-run |
| `rule_description` | TEXT | Deskripsi aturan | Konfigurasi DQ | Penjelasan aturan |
| `severity` | TEXT | Tingkat dampak | Konfigurasi DQ | INFO/WARN/ERROR |
| `status` | TEXT | Hasil pemeriksaan | Eksekusi DQ | PASS/FAIL/WARN |
| `records_checked` | BIGINT | Jumlah record diperiksa | Eksekusi DQ | Bilangan nonnegatif |
| `records_failed` | BIGINT | Jumlah record gagal | Eksekusi DQ | Bilangan nonnegatif |
| `details` | JSONB | Detail hasil | Eksekusi DQ | Struktur fleksibel |

### 3.10 `dwh.meta_katalog`

| Kolom | Tipe | Deskripsi | Sumber | Aturan |
|---|---|---|---|---|
| `catalog_id` | BIGINT identity PK | ID metadata | Sistem | Dibuat database |
| `schema_name` | TEXT | Nama schema | Metadata DWH | Wajib |
| `table_name` | TEXT | Nama tabel | Metadata DWH | Wajib |
| `column_name` | TEXT | Nama kolom | Metadata DWH | NULL untuk metadata tingkat tabel |
| `data_type` | TEXT | Tipe data | Metadata DWH | Tipe target |
| `description` | TEXT | Deskripsi bisnis/teknis | Dokumentasi | Ditulis dan dipelihara |
| `source_name` | TEXT | Asal data | Olist/API/hasil transformasi | Cantumkan sumber |
| `transformation_rule` | TEXT | Aturan transformasi | Desain ETL/ELT | Catat rumus atau join |
| `updated_at` | TIMESTAMPTZ | Waktu pembaruan metadata | Sistem | Default waktu saat ini |

## 4. Relasi dan grain

- `fact_pengiriman` adalah fakta utama dengan grain satu pesanan.
- `dim_pelanggan`, `dim_penjual`, `dim_tanggal`, dan `dim_lokasi` terhubung ke fakta pengiriman.
- `dim_tanggal` berperan sebagai role-playing dimension untuk empat tanggal pengiriman.
- `bridge_pengiriman_produk` menyimpan banyak item produk dalam satu pesanan.
- `fact_cuaca_harian` menyimpan observasi cuaca berdasarkan lokasi dan tanggal.
- `dq_hasil` menyimpan hasil pemeriksaan kualitas data.
- `meta_katalog` menyimpan metadata teknis dan bisnis.

## 5. Keputusan yang masih harus ditetapkan sebelum transformasi

| Topik | Keputusan yang dibutuhkan |
|---|---|
| Penjual utama | Item dengan `price` tertinggi; tie-breaker deterministik |
| Banyak review per order | Tentukan aturan agregasi atau pemilihan |
| Koordinat per kode pos | Tentukan metode agregasi/pemilihan koordinat |
| Jarak | Gunakan jarak garis lurus Haversine atau sumber jarak jalan; jangan menyebutnya jarak perjalanan jika hanya Haversine |
| Hari hujan | Tentukan ambang curah hujan sebelum menghitung |
| Periode transit cuaca | Tetapkan apakah mulai dari tanggal pembelian atau tanggal serah kurir |
| Zona waktu | Tentukan kebijakan konversi timestamp dan tanggal kalender |
| Komentar keluhan | Tetapkan kamus kata Portugis dan validasi manual |
| Status pesanan | Tentukan perlakuan pesanan batal/tidak terkirim |

Dokumen ini adalah rancangan struktur Fase 1, bukan klaim bahwa seluruh kolom sudah terisi atau seluruh aturan analisis sudah diimplementasikan.
