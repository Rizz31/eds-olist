# Verifikasi Fase 6 — Data Quality

## 1. Tujuan

Fase 6 bertujuan mengevaluasi kualitas data pada sistem Enterprise Data System melalui lima aspek, yaitu Completeness, Uniqueness, Validity, Timeliness, dan Consistency.

Pemeriksaan dilakukan menggunakan SQL dan dikendalikan oleh konfigurasi `dq/rules.yml`. Hasil evaluasi disimpan ke tabel `dwh.dq_hasil` dan diekspor ke CSV.

## 2. Implementasi

File yang digunakan:

- `sql/40_dq.sql`
- `dq/rules.yml`
- `dq/run_dq.py`
- `data/export/dq_sebelum_sesudah.csv`
- `log/dq_run.log`

Jumlah aturan yang dievaluasi: 16.

Run ID:
`bcc9a86f-37f9-40ac-8030-6d73d023eaa3`

## 3. Hasil Eksekusi

Hasil verifikasi database menunjukkan 16 aturan berhasil disimpan ke `dwh.dq_hasil`.

| Status | Jumlah |
|---|---:|
| PASS | 9 |
| FAIL | 2 |
| WARN | 5 |
| Total | 16 |

CSV hasil evaluasi berhasil dibuat dan berisi 16 baris data.

## 4. Hasil Pemeriksaan Sebelum dan Sesudah

### Completeness

| Kode | Pemeriksaan | Sebelum diperiksa | Gagal sebelum | Sesudah diperiksa | Gagal sesudah |
|---|---|---:|---:|---:|---:|
| C1 | Tanggal tiba kosong pada order delivered | 96.478 | 8 | 96.470 | 0 |
| C2 | Komentar ulasan kosong | 99.224 | 58.256 | 40.968 | 0 |
| C3 | Tanggal persetujuan order kosong | 99.441 | 160 | 99.441 | 160 |

Tindakan:
- C1: Delapan order delivered tanpa tanggal tiba tidak dimasukkan ke fact pengiriman.
- C2: Komentar kosong tidak digunakan dalam analisis teks. Data sumber tetap dipertahankan.
- C3: Nilai tanggal persetujuan yang kosong dipertahankan karena tidak tersedia sumber untuk merekonstruksinya.

### Uniqueness

| Kode | Pemeriksaan | Sebelum diperiksa | Gagal sebelum | Sesudah diperiksa | Gagal sesudah |
|---|---|---:|---:|---:|---:|
| U1 | Kelompok ZIP-state dengan lebih dari satu baris geolokasi | 19.023 | 17.972 | 19.023 | 0 |
| U2 | Order dengan lebih dari satu ulasan | 98.673 | 547 | 98.673 | 0 |
| U3 | Duplikasi order_id pada orders | 99.441 | 0 | 96.470 | 0 |
| U4 | Duplikasi polling BMKG | 0 | 0 | 0 | 0 |

Tindakan:
- U1: Koordinat diagregasi menggunakan rata-rata latitude dan longitude berdasarkan pasangan ZIP prefix dan state. Data mentah tetap dipertahankan.
- U2: Ulasan terbaru dipilih berdasarkan review_creation_date. Jika tanggal sama, review_id digunakan sebagai tie-break.
- U3: Grain fact_pengiriman dijaga satu baris untuk setiap order_id.
- U4: Belum dapat dinilai karena staging.bmkg_forecast_raw belum memiliki data.

Catatan: Duplikasi observasi geolokasi bukan otomatis berarti data sumber rusak. Pengulangan tersebut ditangani melalui agregasi pada granularitas ZIP-state.

### Validity

| Kode | Pemeriksaan | Sebelum diperiksa | Gagal sebelum | Sesudah diperiksa | Gagal sesudah |
|---|---|---:|---:|---:|---:|
| V1 | Tanggal tiba lebih awal daripada pembelian | 96.476 | 0 | 96.470 | 0 |
| V2 | Tanggal serah kurir lebih awal daripada pembelian | 97.658 | 166 | 96.470 | 165 |
| V3 | Koordinat di luar bounding box | 19.023 | 10 | 19.023 | 10 |
| V4 | Review score di luar rentang 1–5 | 99.224 | 0 | 95.824 | 0 |
| V5 | Tanggal estimasi lebih awal daripada pembelian | 99.441 | 0 | 96.470 | 0 |

Tindakan:
- V1: Tidak ditemukan urutan tanggal tiba yang lebih awal daripada tanggal pembelian pada data yang diperiksa.
- V2: Order dengan urutan tanggal serah kurir tidak valid dikecualikan dari analisis durasi transit. Data fact historis tetap dipertahankan.
- V3: Sepuluh kelompok ZIP-state ditandai untuk investigasi. Koordinat tidak dihapus.
- V4: Tidak ditemukan review score di luar rentang 1–5 pada pemeriksaan ini.
- V5: Tidak ditemukan tanggal estimasi yang lebih awal daripada tanggal pembelian.

Bounding box yang digunakan adalah latitude -34 sampai 6 dan longitude -74 sampai -32. Batas ini merupakan heuristik pemeriksaan wilayah Brasil, bukan batas administratif resmi.

### Timeliness

| Kode | Pemeriksaan | Sebelum diperiksa | Gagal sebelum | Sesudah diperiksa | Gagal sesudah |
|---|---|---:|---:|---:|---:|
| T1 | Proporsi pesanan terlambat | 96.470 | 6.534 | 96.470 | 6.534 |
| T2 | Bulan dengan order di bawah ambang minimum | 24 | 3 | 24 | 3 |
| T3 | Umur snapshot cuaca Open-Meteo | 1 | 0 | 1 | 0 |

Temuan:
- T1: 6.534 order terlambat dari 96.470 order yang dianalisis, dengan tingkat keterlambatan 6,77%. Nilai ini masih di bawah ambang peringatan 20%.
- T2: Tiga bulan berada di bawah ambang minimum 100 order, yaitu November 2016 (0 order), Desember 2016 (1 order), dan September 2018 (16 order).
- September 2016 dan Oktober 2018 dikeluarkan dari evaluasi bulanan karena merupakan bulan batas dengan periode observasi parsial.
- T3: Snapshot Open-Meteo berumur sekitar 7,25 jam ketika pemeriksaan dilakukan. Ambang maksimum yang digunakan adalah 24 jam.

### Consistency

| Kode | Pemeriksaan | Sebelum diperiksa | Gagal sebelum | Sesudah diperiksa | Gagal sesudah |
|---|---|---:|---:|---:|---:|
| K1 | State customer tidak cocok dengan geolokasi ZIP yang tidak ambigu | 99.089 | 0 | 99.089 | 0 |

Tindakan:
- ZIP prefix yang memiliki lebih dari satu state tidak digunakan dalam perbandingan.
- Terdapat 8 ZIP prefix ambigu dan 74 customer dikecualikan dari pemeriksaan ini.
- Tidak ditemukan ketidakcocokan state pada 99.089 customer yang dapat dibandingkan.

## 5. Ringkasan Status

| Aspek | Jumlah aturan | Temuan |
|---|---:|---|
| Completeness | 3 | 1 FAIL, 2 PASS |
| Uniqueness | 4 | 3 WARN, 1 PASS |
| Validity | 5 | 2 FAIL, 2 PASS, 1 WARN |
| Timeliness | 3 | 1 WARN, 2 PASS |
| Consistency | 1 | 1 PASS |

Secara keseluruhan terdapat 9 PASS, 2 FAIL, dan 5 WARN.

Status FAIL pada C1 dan V2 menunjukkan pelanggaran terhadap aturan dengan severity ERROR. Status WARN pada U1, U2, U4, T2, dan V3 menunjukkan temuan yang memerlukan perlakuan atau investigasi, bukan otomatis penghapusan data.

## 6. Bukti Verifikasi

Bukti yang disimpan:
- Output eksekusi `python -m dq.run_dq`.
- Query jumlah hasil pada `dwh.dq_hasil`.
- Query detail 16 aturan.
- File `data/export/dq_sebelum_sesudah.csv`.
- File log `log/dq_run.log`.
- Screenshot hasil eksekusi dan tabel `dwh.dq_hasil`.

## 7. RINGKASAN STATUS

Status implementasi Fase 6: SELESAI.

Lima aspek Data Quality telah dievaluasi menggunakan 16 aturan. Hasil berhasil disimpan ke `dwh.dq_hasil` dan diekspor ke CSV.

Temuan yang belum diperbaiki tetap dipertahankan dan diberi tindakan yang sesuai. Data BMKG belum dapat dievaluasi karena staging masih kosong.

Fase 6 dinyatakan selesai dari sisi implementasi, eksekusi, dan penyimpanan hasil evaluasi. Temuan kualitas data tetap menjadi catatan untuk fase analisis berikutnya.
