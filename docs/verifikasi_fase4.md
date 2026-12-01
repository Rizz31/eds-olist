# Verifikasi Fase 4 - Transformasi Data Warehouse

**Tanggal:** 1 Desember 2026  
**Status:** SELESAI

## 1. Tujuan

Fase 4 bertujuan mentransformasikan data staging Olist menjadi dimensi dan fact pengiriman yang siap digunakan untuk analisis risiko keterlambatan pengiriman.

Transformasi dilakukan menggunakan SQL PostgreSQL, sedangkan Python digunakan untuk orkestrasi dan pencatatan proses.

## 2. Alur Transformasi Data

Diagram berikut menggambarkan alur pengolahan data dari staging hingga menjadi Data Warehouse.

```mermaid
flowchart TD
    A["Data Staging Olist"] --> B["Validasi dan Parsing Timestamp"]
    B --> C["Pembersihan dan Deduplikasi Data"]
    C --> D["Pembentukan Dimension Tables"]
    C --> E["Perhitungan Fitur Pengiriman"]
    D --> F["Data Warehouse"]
    E --> F
    F --> G["fact_pengiriman"]
    F --> H["bridge_pengiriman_produk"]
    G --> I["Audit dan Verifikasi"]
    H --> I
```

## 3. Pekerjaan yang Dilakukan

- Parsing timestamp dari data staging.
- Pemeriksaan format tanggal dan pencatatan nilai tidak valid.
- Pembentukan dimensi pelanggan, penjual, dan produk.
- Deduplikasi geolocation berdasarkan state dan ZIP prefix.
- Perhitungan jarak menggunakan formula Haversine.
- Pemilihan satu review terbaru untuk setiap order.
- Pemilihan seller utama berdasarkan harga item tertinggi.
- Perhitungan `delay_days` dan `is_late`.
- Agregasi cuaca selama periode transit.
- Pengisian `fact_pengiriman` dan `bridge_pengiriman_produk`.
- Perluasan `dim_tanggal` berdasarkan rentang tanggal sumber.
- Audit integritas dan rekonsiliasi hasil transformasi.

## 4. Hasil Transformasi

| Tabel | Jumlah Baris |
|---|---:|
| dim_pelanggan | 99.441 |
| dim_penjual | 3.095 |
| dim_produk | 32.951 |
| dim_lokasi | 27 |
| dim_tanggal | 800 |
| fact_pengiriman | 96.470 |
| bridge_pengiriman_produk | 110.189 |

### Visualisasi jumlah data

```mermaid
xychart-beta
    title "Jumlah Baris Tabel Data Warehouse"
    x-axis ["Pelanggan", "Penjual", "Produk", "Lokasi", "Tanggal", "Fact", "Bridge"]
    y-axis "Jumlah baris" 0 --> 120000
    bar [99441, 3095, 32951, 27, 800, 96470, 110189]
```

Catatan: Grafik memakai skala yang sama. Jumlah pada tabel tetap menjadi acuan untuk tabel berdimensi kecil.

## 5. Hasil Verifikasi

| Pemeriksaan | Hasil |
|---|---:|
| Delivered dari staging | 96.478 |
| Fact pengiriman | 96.470 |
| Duplikasi order | 0 |
| Missing foreign key | 0 |
| Incorrect delay lokal | 0 |
| Incorrect late flag | 0 |
| Missing delay | 0 |
| Missing estimasi date key | 0 |
| Duplikasi order-item | 0 |
| Expected bridge rows | 110.189 |
| Invalid review | 0 |
| Invalid rain days | 0 |
| Jarak negatif | 0 |

Delapan order berstatus delivered tidak masuk fact karena tidak memiliki tanggal delivered customer yang valid untuk analisis delay.

Perhitungan delay menggunakan tanggal lokal `America/Sao_Paulo`. Audit berbasis UTC sebelumnya menghasilkan false positive, sehingga pemeriksaan final menggunakan tanggal lokal.

## 6. Distribusi Keterlambatan Pengiriman

Hasil transformasi menghasilkan tiga kategori pengiriman.

| Kategori | Jumlah |
|---|---:|
| Lebih cepat | 88.644 |
| Terlambat | 6.534 |
| Tepat pada estimasi | 1.292 |
| **Total** | **96.470** |

### Grafik distribusi kategori pengiriman

```mermaid
pie showData
    title Distribusi Status Pengiriman
    "Lebih cepat" : 88644
    "Terlambat" : 6534
    "Tepat pada estimasi" : 1292
```

Grafik menunjukkan bahwa sebagian besar pesanan tiba lebih cepat daripada estimasi. Sebanyak 6.534 pesanan tercatat terlambat, sedangkan 1.292 pesanan tiba tepat pada tanggal estimasi.

## 7. Data yang Tidak Tersedia

| Atribut | Jumlah NULL |
|---|---:|
| jarak_km | 1.041 |
| review_score | 646 |
| precip_transit_mm | 21 |
| hari_hujan_transit | 21 |
| angin_maks_transit | 21 |

Nilai yang tidak tersedia dipertahankan sebagai `NULL` agar tidak menimbulkan asumsi nilai nol.

### Grafik jumlah nilai NULL

```mermaid
xychart-beta
    title "Jumlah Nilai NULL pada Fitur Fact"
    x-axis ["Jarak", "Review", "Curah Hujan", "Hari Hujan", "Angin"]
    y-axis "Jumlah NULL" 0 --> 1200
    bar [1041, 646, 21, 21, 21]
```

## 8. Asumsi dan Batasan

- Satu fact mewakili satu order.
- Bridge menyimpan seluruh item pada order yang masuk fact.
- Seller utama ditentukan dari item dengan harga tertinggi.
- Review yang dipilih adalah review terbaru berdasarkan `review_creation_date`.
- Geolocation diringkas berdasarkan state dan ZIP prefix.
- Batas koordinat digunakan sebagai pemeriksaan kualitas perkiraan, bukan batas resmi wilayah Brasil.
- Jarak Haversine merupakan jarak garis lurus, bukan jarak perjalanan aktual.
- Data cuaca historis digunakan untuk analisis retrospektif, bukan sebagai fitur prediksi bebas leakage pada waktu pembelian.
- `ada_keluhan_pengiriman` belum diklasifikasikan dan tetap `NULL`.

## 9. Bukti yang Disimpan

- `sql/20_audit_fase4.sql`
- `sql/40_transform_fase4.sql`
- `sql/45_fix_dim_tanggal_fase4.sql`
- `sql/46_extend_dim_tanggal_source_fase4.sql`
- `sql/50_verify_fase4.sql`
- `sql/50_verify_fase4_backup.sql`
- `log/transform.log` (jika tersedia)

## 10. Status Fase

Transformasi utama berhasil dijalankan. Perbaikan dimensi tanggal berhasil dilakukan. Audit verifikasi utama berhasil tanpa error.

**Status Fase 4: SELESAI**

Status ini didasarkan pada hasil verifikasi aktual tanggal 1 Desember 2026.
