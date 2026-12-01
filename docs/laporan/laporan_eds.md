# Laporan Enterprise Data System
## Analisis Risiko Keterlambatan Pengiriman E-Commerce Berbasis Data Transaksi, Ulasan Pelanggan, dan Cuaca (Studi Kasus Dataset Olist)

**Mata kuliah:** Enterprise Data System  
**Bentuk:** Laporan implementasi (8 bab) + artefak kode, dataset, dan panduan deployment  
**Tanggal eksekusi bukti:** 1–2 Desember 2026  
**Repositori:** `eds-olist` (lihat `README.md`)

> **Pernyataan batasan.** Dataset inti adalah Olist Brazilian E-Commerce dan
> dipakai sebagai **proxy** karena dataset pengiriman Indonesia yang terbuka,
> asli, dan bertanggal tidak ditemukan. Seluruh hasil bersifat **asosiasi, bukan
> sebab-akibat**. Simulasi disebut **near real-time / micro-batch**, bukan
> streaming. Nama organisasi dan mitra logistik bersifat ilustratif.

---

# Bab 1 — Pendahuluan

## 1.1 Latar Belakang

Keterlambatan pengiriman adalah persoalan operasional yang mahal bagi marketplace
e-commerce: ia menurunkan kepuasan pelanggan, memicu komplain, dan mengaburkan
prioritas intervensi logistik. Marketplace umumnya memiliki data transaksi yang
melimpah, tetapi data itu tersebar, kotor, dan tidak siap dianalisis. Nilai
bisnis tidak muncul dari data mentah, melainkan dari **sistem data enterprise**
yang mampu mengambil, memuat, mentransformasi, mengukur kualitas, mengatur akses,
dan menyajikan insight secara berulang.

Proyek ini membangun Enterprise Data System (EDS) untuk menjawab pertanyaan
operasional berikut:

- **Q1:** Berapa proporsi pesanan terlambat per wilayah, penjual, dan bulan?
- **Q2:** Apakah jarak penjual–pembeli berasosiasi dengan keterlambatan?
- **Q3:** Apakah cuaca di wilayah tujuan berasosiasi dengan keterlambatan?
- **Q4:** Berapa selisih skor ulasan antara pesanan tepat waktu dan terlambat?
- **Q5:** Berapa proporsi ulasan berisi keluhan pengiriman per wilayah?

Keputusan bisnis yang didukung: **wilayah, penjual, dan periode mana yang perlu
diprioritaskan untuk intervensi logistik**, serta apakah jarak dan cuaca perlu
masuk sebagai sinyal peringatan dini.

## 1.2 Rumusan Masalah

1. Bagaimana merancang EDS yang mengintegrasikan minimal dua sumber data berbeda
   (CSV transaksi dan API cuaca) dengan pola ELT?
2. Bagaimana menyimpan data mentah dan hasil transformasi pada repository
   relasional yang mendukung analitik (star schema)?
3. Bagaimana mengukur kualitas data pada minimal tiga aspek dan menyimpan bukti
   pengukurannya?
4. Bagaimana menerapkan governance: data owner, steward, hak akses, retensi, dan
   metadata?
5. Bagaimana menangani data hybrid (terstruktur + teks ulasan tidak terstruktur)
   tanpa mengklaim lebih dari yang dapat dibuktikan?
6. Bagaimana membangun prototipe yang mengambil, mentransformasi, menyimpan,
   menganalisis, dan menyajikan insight near real-time secara dapat direplikasi?

## 1.3 Tujuan

- Membangun pipeline **ELT** dari 9 CSV Olist + snapshot API cuaca ke PostgreSQL
  dengan skema `staging` dan `dwh`.
- Menyediakan **star schema** yang konsisten untuk analisis pengiriman.
- Menjalankan **16 rule data quality** pada 5 aspek: completeness, uniqueness,
  validity, consistency, timeliness.
- Menerapkan **governance** yang dapat diuji, bukan hanya dokumen.
- Menjawab Q1–Q5 dengan uji statistik yang jujur, interval kepercayaan
  bootstrap, koreksi uji berganda, dan peringatan variabel pengganggu.
- Menyediakan **dashboard** dan **modul Indonesia (BMKG)** sebagai nilai tambah.
- Menjamin **replikasi**: data beku, seed 42, checksum, Docker, dan panduan
  deployment langkah demi langkah.

## 1.4 Manfaat

**Manfaat operasional:** prioritas intervensi menjadi berbasis bukti, bukan
perasaan. Contoh dari hasil: state AL memiliki laju keterlambatan 21,41%
(n=397), jauh di atas SP 4,49%; periode 2018-03 mencapai 18,96% (n=7.003).

**Manfaat analitis:** tersedia definisi tunggal untuk "terlambat", jarak, cuaca
transit, dan keluhan, sehingga tim logistik, tim produk, dan manajemen melihat
angka yang sama.

**Manfaat tata kelola:** akses baca/tulis dipisahkan, metadata 182 kolom
terdokumentasi, dan hasil DQ tersimpan untuk audit.

**Manfaat akademik:** seluruh angka dapat direproduksi dari dataset publik dan
kode yang disertakan; keterbatasan dinyatakan terbuka.

## 1.5 Batasan dan Asumsi

| Batasan | Penjelasan |
|---|---|
| Data Brasil sebagai proxy | Tidak mewakili populasi Indonesia; digunakan karena keterbatasan data terbuka Indonesia. |
| Asosiasi, bukan kausalitas | Tidak ada klaim bahwa jarak/cuaca *menyebabkan* keterlambatan. |
| Variabel pengganggu | Musim, kapasitas kurir, kebijakan estimasi, dan faktor lokal tidak dikontrol penuh. |
| Teks ulasan | Diproses dengan aturan kata kunci terverifikasi (precision 100%, recall 26,32%), bukan model bahasa. |
| Near real-time | Micro-batch replay 100 baris/interval, bukan streaming. |
| Lisensi Olist | `[BELUM TERVERIFIKASI]`; sumber sekunder menyebut CC BY-NC-SA 4.0. |

## 1.6 Sistematika Laporan

Bab 2 menganalisis kebutuhan; Bab 3 merancang EDS; Bab 4 menjelaskan
implementasi; Bab 5 menyajikan hasil pengujian U1–U10; Bab 6 mengevaluasi
kualitas data; Bab 7 menganalisis manfaat bisnis; Bab 8 menyimpulkan.

---

# Bab 2 — Analisis Kebutuhan

## 2.1 Pemangku Kepentingan dan Kebutuhan

| Pemangku kepentingan | Kebutuhan utama | Wujud di sistem |
|---|---|---|
| Manajer logistik | Tahu wilayah/periode yang perlu intervensi | Dashboard Wilayah + Q1 |
| Analis operasi | Menguji hipotesis jarak dan cuaca | Halaman Cuaca & Jarak + Q2/Q3 |
| Manajer layanan pelanggan | Memahami dampak keterlambatan pada kepuasan | Halaman Ulasan + Q4/Q5 |
| Data steward | Menjaga definisi dan kualitas | `dq_hasil`, `meta_katalog`, `lineage.md` |
| Auditor/keamanan | Memastikan akses least privilege | Role `analyst_ro`, `etl_rw`, `admin` |
| Dosen penguji | Mereplikasi hasil | Snapshot, checksum, seed 42, README |

## 2.2 Kebutuhan Fungsional

| Kode | Kebutuhan | Bukti implementasi |
|---|---|---|
| F1 | Ekstraksi 9 CSV dengan validasi header, jumlah baris, dan SHA-256 | `etl/extract_csv.py`, `log/extract_manifest.json` |
| F2 | Ekstraksi cuaca historis dari API dan pembekuan snapshot | `etl/extract_weather.py`, `weather_daily.csv`, `weather_manifest.json` |
| F3 | Pemuatan mentah ke staging sebagai TEXT | `etl/load_staging.py`, 1.550.922 baris |
| F4 | Transformasi ke star schema | `sql/40_transform_fase4.sql`, 96.470 fact |
| F5 | Pemeriksaan kualitas data dan penyimpanan hasil | `dq/run_dq.py`, 16 baris `dwh.dq_hasil` |
| F6 | Analisis Q1–Q5 dengan uji statistik | `etl/analyze_q1_q5.py`, 13 hasil |
| F7 | Dashboard interaktif | `dashboard/app.py`, 7 halaman |
| F8 | Simulasi near real-time | `etl/replay_simulator.py`, skema `live` |
| F9 | Modul Indonesia BMKG | `etl/bmkg_poller.py`, 6 wilayah adm4 |
| F10 | Governance dan metadata | `sql/50_roles.sql`, `sql/51_metadata_catalog.sql` |
| F11 | Replikasi dan pengujian | `tests/`, `README.md`, Docker |

## 2.3 Kebutuhan Non-Fungsional

| Aspek | Target | Realisasi |
|---|---|---|
| Reproducibility | Hasil sama di lingkungan bersih | Snapshot beku, seed 42, checksum, Docker |
| Idempotensi | Dijalankan ulang tidak menggandakan data | `TRUNCATE`+`COPY`, `DELETE`+insert fact, wrapper DQ |
| Kinerja | Pipeline selesai dalam hitungan menit | Load ±1 menit, transformasi ±1–2 menit (lokal) |
| Keamanan | Least privilege | `analyst_ro` SELECT; tulis ditolak (U8) |
| Observability | Log dan audit | `log/*.log`, `replay_batch_log`, `bmkg_poller_log` |
| Portabilitas | Windows/Linux | Python + psycopg; tanpa ketergantungan `psql` |
| Maintainability | Nama snake_case, modul terpisah | Struktur `etl/`, `dq/`, `sql/`, `dashboard/` |

## 2.4 Sumber Data

| Sumber | Jenis | Peran | Status |
|---|---|---|---|
| Olist 9 CSV | Terstruktur | Transaksi, pelanggan, penjual, produk, ulasan, geolokasi | Inti |
| Open-Meteo Historical API | Semi-terstruktur (JSON) | Cuaca harian 27 state Brasil | Snapshot beku |
| Teks ulasan Portugis | Tidak terstruktur | Keluhan pengiriman (Q5) | Hybrid |
| BMKG per adm4 | JSON | Modul Indonesia, demo uniqueness | Terpisah |

Jumlah minimum dua sumber berbeda dipenuhi oleh **CSV + API**. Hybrid dipenuhi
oleh **teks ulasan**. Modul BMKG **tidak digabung** ke analisis Olist.

## 2.5 Keputusan Desain dan Alasannya

| Keputusan | Alternatif | Alasan |
|---|---|---|
| **ELT** (bukan ETL) | Transformasi sebelum load | PostgreSQL kuat untuk transformasi SQL; data mentah tetap auditabel |
| PostgreSQL + star schema | Data lake | Volume ±1,5 juta baris; SQL analitik memadai; transaksi dan governance matang |
| Staging semua TEXT | Parsing saat load | Mencegah kehilangan presisi dan memudahkan audit nilai asli |
| Snapshot API dibekukan | Panggil API setiap run | Menjamin replikasi; API historis bisa berubah/dibatasi |
| Dua mode REPRODUCIBLE/LIVE | Satu mode saja | Replikasi butuh beku; demo butuh kesegaran |
| Near real-time micro-batch | Streaming | Kompleksitas Kafka tidak sepadan untuk demonstrasi akademik |
| Kata kunci terverifikasi | Model bahasa | Dapat diaudit, tidak menimbulkan klaim berlebihan |

## 2.6 Kebutuhan Kualitas Data

Brief meminta minimal tiga aspek. Proyek memilih **lima** aspek dan 16 rule:

| Aspek | Contoh rule | Ambang |
|---|---|---|
| Completeness | C1 tanggal tiba kosong; C2 komentar kosong; C3 approval kosong | 0%; 60%; 1% |
| Uniqueness | U1 ZIP ganda; U2 order multi-ulasan; U3 order_id ganda; U4 duplikat BMKG | 0%; 0,55%; 0%; 0% |
| Validity | V1–V5 urutan tanggal, koordinat, skor ulasan | 0% |
| Consistency | K1 state pelanggan vs geolokasi | 0% |
| Timeliness | T1 laju telat; T2 cakupan bulanan; T3 umur snapshot | 20%; 0%; 24 jam |

**Accuracy tidak diklaim** karena tidak ada ground truth independen; klaim
accuracy akan menyesatkan. Ini keputusan yang dinyatakan, bukan kelalaian.

## 2.7 Kebutuhan Governance

1. **Data owner** (peran simulasi) menetapkan tujuan dan klasifikasi.
2. **Data steward** menjaga definisi, metadata, dan kualitas.
3. **Hak akses:** `analyst_ro` (SELECT), `etl_rw` (CRUD), `admin` (administratif,
   NOLOGIN), `eds_admin` (pemilik).
4. **Retensi:** staging 30 hari, DWH 2 tahun, metadata/DQ selama proyek aktif.
5. **Metadata:** 182 kolom pada `dwh.meta_katalog`.

## 2.8 Skenario Penggunaan

Tiga skenario utama yang harus didukung sistem:

1. **Skenario analis (harian).** Analis membuka dashboard, memfilter state dan
   bulan, lalu melihat laju keterlambatan, jarak, cuaca, dan skor ulasan.
   Sistem harus menjawab dalam hitungan detik tanpa menulis ke database.
2. **Skenario steward (mingguan).** Steward menjalankan DQ, memeriksa rule yang
   FAIL/WARN, dan mencatat tindakan. Sistem harus menyimpan hasil DQ beserta
   waktu pemeriksaan.
3. **Skenario demo (akademik).** Penguji menjalankan pipeline dari nol pada
   mesin bersih, membandingkan hasil dengan baseline, dan memastikan fase lama
   tidak berubah. Sistem harus deterministik dan memiliki checksum.

Kebutuhan non-fungsional diturunkan dari tiga skenario ini: responsivitas
dashboard, auditabilitas DQ, dan reproducibility.

---

# Bab 3 — Desain Enterprise Data System

## 3.1 Arsitektur Logis

```mermaid
flowchart LR
    A[9 CSV Olist] -->|extract + SHA256| B[data/raw]
    B -->|COPY TEXT| C[(staging.olist_*)]
    D[Open-Meteo snapshot] -->|checksum| E[(dwh.fact_cuaca_harian)]
    C -->|SQL transform| F[(dwh star schema)]
    E --> F
    A -->|ulasan Portugis| F
    F -->|DQ 16 rules| G[dwh.dq_hasil]
    F -->|views| H[dashboard Streamlit]
    I[BMKG API] -->|polling| J[(staging.bmkg_forecast_raw)]
    J --> K[live views]
    K --> H
    L[replay simulator] --> M[(live.fact_pengiriman_sim)]
    M --> H
```

## 3.2 Alur ELT

1. **Extract:** CSV divalidasi dan dicatat pada manifest (SHA-256, ukuran,
   jumlah baris). Cuaca diambil sekali dari API lalu dibekukan.
2. **Load:** seluruh kolom dimuat apa adanya ke `staging` sebagai TEXT, ditambah
   `loaded_at` dan `source_file`.
3. **Transform:** SQL membaca staging, melakukan parsing, deduplikasi, perhitungan
   Haversine, pemilihan seller utama, pemilihan ulasan terbaru, agregasi cuaca
   transit, lalu mengisi dimensi dan fact.
4. **Serve:** view analitik dan dashboard membaca `dwh`/`live` tanpa menulis.

## 3.3 Star Schema

```mermaid
erDiagram
    dim_pelanggan ||--o{ fact_pengiriman : customer_key
    dim_penjual ||--o{ fact_pengiriman : seller_key
    dim_lokasi ||--o{ fact_pengiriman : lokasi
    dim_tanggal ||--o{ fact_pengiriman : tanggal
    fact_pengiriman ||--o{ bridge_pengiriman_produk : order_id
    dim_produk ||--o{ bridge_pengiriman_produk : product_key

    fact_pengiriman {
        text order_id PK
        bigint customer_key FK
        bigint seller_key FK
        int delay_days
        boolean is_late
        numeric jarak_km
        numeric review_score
        boolean ada_keluhan_pengiriman
        numeric precip_transit_mm
    }
```

**Grain fact:** satu baris per `order_id` (pesanan delivered yang memiliki
tanggal tiba dan estimasi). **Bridge** menyimpan relasi banyak-produk per order.
**Dim tanggal** memakai `date_key` format YYYYMMDD dan diperluas ke 800 hari agar
mencakup tanggal estimasi.

## 3.4 Definisi Metrik Kunci

| Metrik | Definisi | Catatan |
|---|---|---|
| `delay_days` | tanggal tiba − tanggal estimasi (hari) | Negatif = lebih cepat |
| `is_late` | tanggal tiba > tanggal estimasi | Boolean |
| `jarak_km` | Haversine centroid ZIP pelanggan–penjual | Bukan rute jalan |
| `precip_transit_mm` | total curah hujan harian selama transit | Dari snapshot Open-Meteo |
| `review_score` | skor 1–5 (ulasan terbaru per order) | Ukuran kepuasan utama |
| `ada_keluhan_pengiriman` | aturan kata kunci Portugis | Precision 100%, recall 26,32% |

## 3.5 Desain Kualitas Data

16 rule dijalankan sekali per baseline dan hasilnya disimpan. Setiap rule
mencatat `records_checked`, `records_failed`, `status`, `severity`, dan
`details` (termasuk before/after). Rule U4 khusus mendeteksi duplikat BMKG
berdasarkan `(adm4, analysis_date)`.

## 3.6 Desain Governance

- Skema terpisah: `staging` (mentah), `dwh` (analitik), `live` (simulasi).
- Role terpisah dengan grant eksplisit dan default privileges.
- Metadata per kolom di `dwh.meta_katalog` (182 baris).
- Retensi diuji di database terpisah, bukan database utama.

## 3.7 Desain Near Real-Time

Simulator membaca pesanan berurutan berdasarkan `order_purchase_timestamp`,
mengambil N baris per interval, menulis ke `live.fact_pengiriman_sim`, dan
mencatat checkpoint serta batch log. Dashboard membaca `live.vw_kesegaran_data`.
Label `is_simulation = TRUE` mencegah kekeliruan dengan data produksi.

## 3.8 Desain Modul Indonesia (BMKG)

Poller memanggil `https://api.bmkg.go.id/publik/prakiraan-cuaca?adm4=...` untuk
6 wilayah terverifikasi, menyimpan payload utuh, `fetched_at`, dan
`analysis_date`. Karena BMKG memperbarui 2× sehari, polling per jam menghasilkan
duplikat yang memang diharapkan; rule U4 menghitungnya. Atribusi BMKG disimpan
pada setiap log dan dashboard.

## 3.9 Desain Deployment

Docker Compose menjalankan PostgreSQL 16. Pipeline dijalankan oleh Makefile atau
perintah Python langsung. Untuk replikasi, disediakan compose terpisah
(`deploy/docker-compose.replika.yml`) dengan nama proyek, container, port, dan
direktori data berbeda.

## 3.10 Keamanan, Privasi, dan Etika Data

Sistem tidak menyimpan data pribadi bernama: dataset Olist hanya memuat
`customer_id` pseudonim, ZIP prefix, kota, dan state. Tidak ada nama, alamat
lengkap, nomor telepon, atau dokumen identitas. Meskipun demikian, prinsip
minimalisasi tetap diterapkan:

1. **Akses baca terbatas** pada role `analyst_ro`; tidak ada akses tulis.
2. **Data mentah tidak diubah** di staging, sehingga audit dapat menelusuri
   nilai asli.
3. **Kredensial** disimpan di `.env` (tidak di-commit); `.env.example` hanya
   berisi placeholder.
4. **Teks ulasan** ditampilkan dalam dashboard sebagai agregat, bukan kutipan
   panjang yang berpotensi mengidentifikasi.
5. **Atribusi** Olist, Open-Meteo, dan BMKG dicantumkan; lisensi Olist masih
   `[BELUM TERVERIFIKASI]` dan tidak diklaim sebagai lisensi proyek.

Etika analisis: hasil tidak boleh dipakai untuk memberi label buruk pada
individu kurir atau pelanggan. Unit analisis adalah pesanan dan wilayah, bukan
orang. Klaim kausalitas dihindari karena data observasional tidak memiliki
kontrol eksperimental.

## 3.11 Lineage dan Traceability

Setiap angka pada laporan harus dapat ditelusuri ke sumbernya. Matriks lineage
ringkas:

| Angka laporan | Tabel/view | Sumber asal | Skrip |
|---|---|---|---|
| 1.550.922 baris staging | `staging.olist_*` | 9 CSV Olist | `etl/extract_csv.py`, `etl/load_staging.py` |
| 20.898 baris cuaca | `dwh.fact_cuaca_harian` | snapshot Open-Meteo | `etl/weather_snapshot.py` |
| 96.470 fact | `dwh.fact_pengiriman` | orders + reviews + items + geo | `sql/40_transform_fase4.sql` |
| 6.534 terlambat | `dwh.fact_pengiriman.is_late` | tanggal tiba vs estimasi | `sql/40_transform_fase4.sql` |
| 16 baris DQ | `dwh.dq_hasil` | 16 rule | `dq/run_dq.py` |
| 13 baris analisis | `data/export/hasil_analisis.csv` | fact + view | `etl/analyze_q1_q5.py` |
| 3.655 keluhan | `dwh.fact_pengiriman.ada_keluhan_pengiriman` | teks ulasan | `sql/60_apply_keluhan_fase5.sql` |

Lineage lengkap tersedia di `docs/lineage.md`. Prinsipnya: dashboard dan
laporan tidak boleh menghitung ulang definisi secara mandiri; keduanya membaca
view/tabel yang sama.

---

# Bab 4 — Implementasi

## 4.1 Lingkungan

| Komponen | Versi |
|---|---|
| Python | 3.11+ (diuji 3.14 pada venv proyek) |
| PostgreSQL | 16 (Docker) |
| pandas, numpy, scipy | untuk analisis statistik |
| Streamlit, Plotly | dashboard |
| pytest | pengujian |
| psycopg | koneksi database |

Kredensial dibaca dari `.env` (tidak di-commit). Seed tetap 42.

## 4.2 Struktur Repositori

```
sql/      00_schema, 10_staging, 30_dwh, 40_transform_fase4, 40_dq,
          45/46 dim_tanggal, 50_roles, 51_metadata, 55_grants_live,
          60_views, 70_live_schema
etl/      extract_csv, extract_weather, load_staging, load_weather,
          seed_dims, transform, weather_snapshot, analyze_q1_q5,
          replay_simulator, bmkg_poller
dq/       rules.yml, run_dq.py, run_dq_safe.py
dashboard/app.py
tests/    test_u1..u8, test_freeze, test_u7_dashboard
scripts/  check_freeze, apply_sql, export_fingerprint, scheduler_fase8
docs/     verifikasi fase 0–6, baseline fase 7, validitas fase 8–12,
          governance, kamus_data, lineage, runbook, qa, laporan
```

## 4.3 Ekstraksi CSV

`etl/extract_csv.py` memeriksa header persis, jumlah kolom setiap baris, jumlah
baris, ukuran file, dan SHA-256; hasilnya ditulis ke
`log/extract_manifest.json`. Total 9 file dan **1.550.922 baris**.

## 4.4 Ekstraksi dan Pembekuan Cuaca

`etl/extract_weather.py` memanggil Open-Meteo untuk 27 state (koordinat centroid
dua tahap Olist), mengambil `precipitation_sum`, `temperature_2m_mean`, dan
`wind_speed_10m_max`, lalu membekukan CSV + manifest. Hasil: **20.898 baris**
(27 × 774 hari), checksum `7b3df245...`, 0 request pada mode reproducible.

## 4.5 Pemuatan Staging

`etl/load_staging.py` memvalidasi manifest, mencocokkan header CSV dengan kolom
tabel, memastikan semua kolom sumber TEXT, lalu `TRUNCATE` + `COPY`. Jumlah baris
diverifikasi setelah COPY. Total staging = 1.550.922 baris.

## 4.6 Seed Dimensi Awal

`etl/seed_dims.py` membangun `dim_lokasi` 27 state (centroid dua tahap ZIP→state)
dan `dim_tanggal` 774 hari (rentang snapshot cuaca). Ini diperlukan karena
`load_weather.py` (frozen) mensyaratkan 27 lokasi dan 774 tanggal. Skrip
idempoten: tidak menimpa baris yang sudah ada.

## 4.7 Transformasi

`etl/transform.py` menjalankan SQL beku secara berurutan: 40 (dimensi+fact),
46 (perluas tanggal), 45 (sinkronisasi date key), 51 (metadata). Verifikasi
otomatis: fact 96.470, bridge 110.189, dim_tanggal 800, metadata 182.
Setelahnya `sql/60_apply_keluhan_fase5.sql` mengisi
`ada_keluhan_pengiriman` dari teks ulasan (38.948 terklasifikasi, 3.655
keluhan). Tanpa langkah ini, Q5 tidak dapat dihitung — celah ini ditemukan dan
ditutup pada Fase 10.

Catatan zona waktu: timestamp lokal Sao Paulo disimpan sebagai `TIMESTAMPTZ`
dengan session UTC; konsistensi diverifikasi memakai
`AT TIME ZONE 'America/Sao_Paulo'`.

## 4.8 Data Quality

`dq/run_dq.py` menjalankan `sql/40_dq.sql`, memetakan hasil ke `dq/rules.yml`,
dan menyimpan 16 baris ke `dwh.dq_hasil`. Wrapper `dq/run_dq_safe.py` mencegah
penggandaan baseline saat pipeline dijalankan ulang.

## 4.9 Analisis Q1–Q5

`etl/analyze_q1_q5.py` membaca `dwh.fact_pengiriman` (read-only), menghitung:

- proporsi telat + bootstrap CI 95% (1.000 resample, seed 42);
- Spearman untuk jarak vs delay dan jarak vs is_late;
- chi-square 3 tertile curah hujan + kontrol state SP + stratifikasi jarak;
- Mann-Whitney U + rank-biserial untuk skor ulasan;
- proporsi keluhan per state;
- koreksi Holm-Bonferroni untuk uji berganda.

Hasil ditulis ke `data/export/hasil_analisis.csv` (13 baris) dan detail JSON.
Eksekusi ulang menghasilkan checksum identik.

## 4.10 View dan Dashboard

`sql/60_views.sql` membuat 12 view (`CREATE OR REPLACE`): 9 di `dwh` dan 3 di
`live`. Dashboard Streamlit memiliki 7 halaman dan hanya membaca database.
Setiap visual memiliki kalimat insight dengan angka dari hasil query.

## 4.11 Simulasi Near Real-Time

`etl/replay_simulator.py` menulis ke `live.fact_pengiriman_sim` dan mencatat
`live.replay_batch_log` serta checkpoint. Demo 6 batch × 100 baris = 600 baris.
Tidak ada penulisan ke `dwh.fact_pengiriman`.

## 4.12 Poller BMKG

`etl/bmkg_poller.py` memanggil 6 wilayah adm4, menghormati batas 60 request/menit
dengan jeda 1,2 detik antar-kota, dan menyimpan payload. Log mencatat atribusi
BMKG. Demo 3 siklus live + 1 siklus reproducible menghasilkan 48 baris dan
12 kunci unik (36 duplikat).

## 4.13 Penjadwalan

`scripts/scheduler_fase8.py` dan `deploy/crontab.example` menjalankan replay dan
poller secara berkala dengan retry dan log. Mode default adalah demonstrasi
durasi terbatas, bukan layanan produksi.

## 4.14 Reproducibility

- Snapshot beku + checksum.
- Seed 42.
- `TRUNCATE`/`DELETE` sebelum isi ulang.
- Docker Compose.
- `scripts/check_freeze.py` membandingkan 86 file dan 21 tabel dengan baseline.
- `scripts/export_fingerprint.py` membandingkan hasil utama vs replika.

## 4.15 Peta Implementasi Kebutuhan → Bukti

| Kode | Kebutuhan | File utama | Bukti eksekusi |
|---|---|---|---|
| F1 | Ekstraksi CSV tervalidasi | `etl/extract_csv.py` | 9 file, 1.550.922 baris, manifest SHA-256 |
| F2 | Ekstraksi/pembekuan cuaca | `etl/extract_weather.py`, `weather_snapshot.py` | 20.898 baris, 0 API pada mode reproducible |
| F3 | Pemuatan staging | `etl/load_staging.py` | 9 tabel, 1.550.922 baris |
| F4 | Transformasi star schema | `sql/40_transform_fase4.sql`, `etl/transform.py` | 96.470 fact, 110.189 bridge |
| F5 | Klasifikasi keluhan | `sql/60_apply_keluhan_fase5.sql` | 38.948 terklasifikasi, 3.655 keluhan |
| F6 | DQ 16 rule | `dq/rules.yml`, `dq/run_dq.py` | 16 baris, 5 aspek |
| F7 | Analisis Q1–Q5 | `etl/analyze_q1_q5.py` | 13 baris, hash deterministik |
| F8 | Dashboard | `dashboard/app.py` | 7 halaman, 0 exception |
| F9 | Near real-time | `etl/replay_simulator.py` | 6 batch, 600 baris |
| F10 | Modul BMKG | `etl/bmkg_poller.py` | 6 wilayah, 48 baris, 12 kunci |
| F11 | Governance | `sql/50_roles.sql`, `sql/51_metadata_catalog.sql` | 182 metadata, U8 lulus |
| F12 | Reproducibility | `tests/`, `README.md`, Docker | 35 test, freeze LULUS, replikasi identik |

## 4.16 Keputusan Teknis dan Trade-off

| Keputusan | Keuntungan | Biaya/risiko | Mitigasi |
|---|---|---|---|
| ELT, bukan ETL | data mentah auditabel; transformasi fleksibel | butuh SQL yang benar dan diuji | 35 test + DQ |
| Semua staging TEXT | tidak kehilangan presisi | parsing berulang, query lebih lambat | indeks + transformasi sekali |
| Snapshot cuaca beku | replikasi pasti | tidak mencerminkan cuaca terbaru | mode LIVE terpisah |
| Dua mode REPRODUCIBLE/LIVE | akademik + demo | pengguna bisa bingung | label jelas di README/dashboard |
| Micro-batch, bukan streaming | sederhana, cukup untuk demo | bukan exactly-once | label SIMULASI + batch log |
| Kata kunci, bukan model bahasa | auditabel, tidak butuh GPU | recall rendah (26,32%) | dinyatakan sebagai batas bawah |
| Approx. Haversine | cukup untuk prioritas wilayah | bukan jarak rute | dijelaskan di kamus data |
| DQ sekali simpan | baseline stabil | tidak otomatis tiap hari | `dq-safe` + saran penjadwalan |

---

# Bab 5 — Hasil Pengujian

*(Bagian ini diisi dari eksekusi aktual; lihat `docs/validitas_fase10.md` untuk
keluaran mentah dan `data/export/replication/fingerprint.json`.)*

## 5.1 Ringkasan U1–U10

| ID | Skenario | Kriteria | Hasil aktual | Status |
|---|---|---|---|---|
| U1 | Extract CSV | 9 file, 1.550.922 baris, checksum cocok | 9 file valid; total 1.550.922 | Terpenuhi |
| U2 | Extract API | Snapshot + log, checksum, 0 API di mode reproducible | 20.898 baris; sha256 7b3df245…; 0 request | Terpenuhi |
| U3 | Load | Jumlah staging = sumber | 9 tabel; total 1.550.922 | Terpenuhi |
| U4 | Transform | Integritas kunci, jumlah pesanan | 96.470 fact; 0 orphan; 0 PK ganda; 6.534 telat | Terpenuhi |
| U5 | DQ | Hasil tersimpan, ≥3 aspek | 16 rule; 5 aspek; checksum baseline cocok | Terpenuhi |
| U6 | Near real-time | Batch bertambah tanpa intervensi | 6 batch; 100 baris/batch; total live 600 | Terpenuhi |
| U7 | Dashboard | Semua visual terisi | 7 halaman render tanpa exception | Terpenuhi |
| U8 | Hak akses | analyst_ro menulis ditolak | 5 pernyataan tulis ditolak | Terpenuhi |
| U9 | Replikasi | Hasil sama dari lingkungan bersih | Fingerprint konten identik (lihat 5.3) | Terpenuhi |
| U10 | Modul BMKG | Respons sukses, atribusi tampil | 6 wilayah; 3 siklus live OK; atribusi di log/dashboard | Terpenuhi |

## 5.2 Pengujian Otomatis

```
...................................                                      [100%]
35 passed in 8.37s
```

Mencakup U1–U5, U7 (AppTest), U8, dan regresi freeze. U6, U9, U10 adalah
prosedur manual dengan bukti log/tangkapan pada `docs/validitas_fase10.md`.
Perincian: U1 3 test, U2 3, U3 5, U4 6, U5 4, U7 7, U8 6, freeze 1.

## 5.3 Replikasi

Replikasi dijalankan pada salinan repo tanpa `.git`/`.venv`/`log`, container
`eds_replika_postgres` (proyek `eds_replika`, port 5434, bind mount
`R:/eds_replika_pgdata`), dari database kosong. Hasil:

| Pemeriksaan | Utama | Replika |
|---|---|---|
| fact / bridge / dim_tanggal | 96.470 / 110.189 / 800 | 96.470 / 110.189 / 800 |
| staging total | 1.550.922 | 1.550.922 |
| cuaca | 20.898 | 20.898 |
| `hasil_analisis_sha256` | `72245be5...` | `72245be5...` |
| `dq_db_stable_sha256` | `2476fe0c...` | `2476fe0c...` |
| `content_sha256` | `cd9b531d...` | `cd9b531d...` |

Perbedaan hanya pada rule T3 (`latest_snapshot`, `age_hours`) yang mengukur
waktu eksekusi; 15/16 rule lain identik. Transformasi memerlukan
`sql/11_indexes_staging.sql` agar selesai dalam 45 detik, bukan puluhan menit.
Rincian dan lima celah deployment yang ditemukan ada di
`docs/validitas_fase10.md`.

## 5.4 Regresi Freeze

```
LULUS
Terverifikasi: 86 file beku identik, 21 tabel staging/dwh sesuai baseline
(staging.bmkg_forecast_raw=48), dwh.dq_hasil=16 baris (sha256=ee571d7d4a02...).
```

---

# Bab 6 — Evaluasi Kualitas Data

## 6.1 Hasil 16 Rule

| Rule | Aspek | Severity | Status | Checked | Failed | Before % | After % |
|---|---|---|---:|---:|---:|---:|---:|
| C1 | Completeness | ERROR | FAIL | 96.478 | 8 | 0,01 | 0,00 |
| C2 | Completeness | WARN | PASS | 99.224 | 58.256 | 58,71 | 0,00 |
| C3 | Completeness | WARN | PASS | 99.441 | 160 | 0,16 | 0,16 |
| K1 | Consistency | WARN | PASS | 99.089 | 0 | 0,00 | 0,00 |
| T1 | Timeliness | WARN | PASS | 96.470 | 6.534 | 6,77 | 6,77 |
| T2 | Timeliness | WARN | WARN | 24 | 3 | 12,50 | 12,50 |
| T3 | Timeliness | WARN | PASS | 1 | 0 | 0,00 | 0,00 |
| U1 | Uniqueness | WARN | WARN | 19.023 | 17.972 | 94,48 | 0,00 |
| U2 | Uniqueness | WARN | WARN | 98.673 | 547 | 0,55 | 0,00 |
| U3 | Uniqueness | ERROR | PASS | 99.441 | 0 | 0,00 | 0,00 |
| U4 | Uniqueness | WARN | WARN | 0 | 0 | — | — |
| V1 | Validity | ERROR | PASS | 96.476 | 0 | 0,00 | 0,00 |
| V2 | Validity | ERROR | FAIL | 97.658 | 166 | 0,17 | 0,17 |
| V3 | Validity | WARN | WARN | 19.023 | 10 | 0,05 | 0,05 |
| V4 | Validity | ERROR | PASS | 99.224 | 0 | 0,00 | 0,00 |
| V5 | Validity | ERROR | PASS | 99.441 | 0 | 0,00 | 0,00 |

## 6.2 Interpretasi per Aspek

**Completeness.** C2 menunjukkan 58,71% ulasan tanpa komentar — karakteristik
data, bukan error. C1 (8 tanggal tiba kosong) dan C3 (160 approval kosong)
mengungkap keterbatasan sumber. C1 berstatus FAIL karena ambang 0%.

**Uniqueness.** U1 menunjukkan 94,48% ZIP prefix memiliki lebih dari satu baris
geolokasi; setelah deduplikasi dua tahap, dampaknya 0% pada dimensi. U2
menemukan 547 order dengan lebih dari satu ulasan; transformasi memilih ulasan
terbaru. U3 memastikan `order_id` unik. U4 belum dapat dinilai pada baseline
karena tabel BMKG masih kosong saat DQ dijalankan; demo terpisah menunjukkan
48 baris/12 kunci (36 duplikat) setelah polling.

**Validity.** V2 menemukan 166 tanggal serah kurir lebih awal daripada pembelian
(0,17%). Baris ini tidak dipakai untuk analisis durasi. V3 menemukan 10
koordinat di luar kotak batas Brasil. V1, V4, V5 bersih.

**Consistency.** K1 membandingkan state pelanggan dengan geolokasi untuk ZIP
unik; tidak ada konflik.

**Timeliness.** T1 melaporkan laju telat 6,77% (di bawah ambang peringatan 20%).
T2 menandai 3 bulan dengan cakupan di bawah 100 pesanan. T3 memastikan umur
snapshot ≤24 jam pada saat baseline.

## 6.3 Dampak ke Analisis

- 96.470 pesanan memenuhi syarat analisis durasi.
- 21 pesanan tanpa data cuaca transit dikeluarkan dari Q3 (n=96.284).
- 547 order multi-ulasan tidak menggandakan fact.
- 58.256 ulasan tanpa komentar tidak masuk denominator Q5; Q5 memakai 38.948
  komentar terklasifikasi.

## 6.4 Keterbatasan DQ

1. **Accuracy tidak diukur** karena tidak ada ground truth.
2. **U4 pada baseline 0** karena DQ dijalankan sebelum poller; bukti duplikat
   disajikan terpisah.
3. **Checksum DQ mentah tidak reproducible** karena memuat `run_id` dan
   `checked_at`; perbandingan replikasi memakai versi ternormalisasi.
4. **Retensi API** (`weather_raw`, `bmkg_forecast_raw`) belum diimplementasikan
   otomatis; baru diuji untuk 9 tabel staging Olist.

## 6.5 Prosedur Audit DQ

Agar hasil DQ dapat dipercaya, prosedur berikut dijalankan dan dapat diulang:

1. Jalankan `python -m dq.run_dq_safe` (idempoten). Jika `dwh.dq_hasil` sudah
   berisi 16 baris, proses dilewati; jika berisi jumlah lain, proses berhenti
   dan meminta `--force` pada database sekali pakai.
2. Bandingkan `rule_code`, `severity`, `status`, `records_checked`, dan
   `records_failed` dengan baseline di `docs/baseline_fase7.md`.
3. Untuk rule yang FAIL/WARN, baca `details` dan `action`; pastikan tindakan
   yang dicatat sesuai dengan transformasi (mis. 8 tanggal tiba kosong
   dikeluarkan dari fact).
4. Periksa bahwa tidak ada perubahan pada tabel staging (kecuali
   `staging.bmkg_forecast_raw` yang memang append oleh poller).
5. Simpan `run_id` dan `checked_at` sebagai jejak audit; jangan membandingkan
   checksum mentah yang memuat waktu.

## 6.6 Matriks Dampak DQ ke Analisis

| Temuan DQ | Baris terdampak | Perlakuan | Dampak ke Q1–Q5 |
|---|---:|---|---|
| C1 tanggal tiba kosong | 8 | dikeluarkan dari fact | tidak masuk denominator |
| C2 komentar kosong | 58.256 | tetap NULL di fact | Q5 memakai 38.948 komentar |
| U1 ZIP ganda | 17.972 | deduplikasi dua tahap | jarak memakai centroid |
| U2 order multi-ulasan | 547 | pilih ulasan terbaru | tidak menggandakan fact |
| V2 tanggal serah kurir invalid | 166 | tidak dipakai untuk durasi transit | Q3 memakai subset valid |
| V3 koordinat di luar Brasil | 10 | tetap disimpan, ditandai | pengaruh kecil pada jarak |

---

# Bab 7 — Analisis Manfaat Bisnis

## 7.1 Temuan Q1: Prioritas Wilayah dan Periode

Laju keterlambatan keseluruhan **6,77%** (6.534/96.470; CI95 6,62–6,95).
State dengan laju tertinggi (n≥100): **AL 21,41%** (85/397; CI95 17,38–25,44),
**MA 17,43%** (125/717), **SE 15,22%** (51/335). SP hanya **4,49%**.
Bulan terburuk: **2018-03 18,96%** (1.328/7.003); terendah 2016-10 0,75%.
Pola ini menunjukkan intervensi sebaiknya menyasar state AL/MA/SE dan periode
November 2017–Maret 2018, bukan merata secara nasional.

## 7.2 Temuan Q2: Jarak

ρ(jarak, delay_days) = **−0,1795** (CI95 −0,1855…−0,1732); ρ(jarak, is_late) =
**+0,0697** (CI95 0,0635…0,0756; p_holm 6,11×10⁻¹⁰³). Laju telat naik dari
4,42% (<50 km) menjadi 10,44% (≥1000 km). Asosiasi positif lemah: jarak bukan
satu-satunya penentu, tetapi konsisten sebagai sinyal prioritas.

## 7.3 Temuan Q3: Cuaca

Tertile curah hujan transit: T1 1,78%, T2 2,77%, T3 15,80%; selisih T3−T1
**14,02 poin persen** (CI95 13,60–14,46). Namun Cramér's V = **0,2541** (lemah).
Kontrol state SP: V=0,1851; stratifikasi jarak: V=0,1643–0,2749. Arah asosiasi
bertahan, tetapi variabel pengganggu belum terkontrol penuh. **Jangan jadikan
cuaca satu-satunya dasar keputusan.**

## 7.4 Temuan Q4: Kepuasan

Skor tepat waktu **4,290** (n=89.443) vs terlambat **2,271** (n=6.381); selisih
**−2,019** (CI95 −2,061…−1,981); Mann-Whitney p≈0; rank-biserial r = **−0,638**
(efek besar). Secara bisnis, keterlambatan bukan hanya biaya logistik, tetapi
juga penurunan kepuasan yang besar.

## 7.5 Temuan Q5: Keluhan

Dari 38.948 komentar terklasifikasi, **9,38%** (3.655) mengandung keluhan
pengiriman (CI95 9,09–9,65). State dengan proporsi tertinggi (n≥100): **AL
19,05%**. Karena recall kata kunci 26,32%, angka ini adalah **batas bawah**.

## 7.6 Kuantifikasi Manfaat (dengan asumsi berlabel)

`[ASUMSI]` Jika intervensi menurunkan laju telat state AL dari 21,41% ke laju
nasional 6,77%, maka dari 397 pesanan AL sekitar 58 pesanan terlambat dapat
dicegah (0,2141−0,0677 = 0,1464 × 397 ≈ 58). `[ASUMSI]` Nilai rupiah tidak
dihitung karena tidak ada data biaya; yang disajikan adalah jumlah pesanan dan
poin kepuasan.

`[ASUMSI]` Jika skor ulasan terlambat dapat dinaikkan setengah dari selisih
(−2,019 → −1,01), rata-rata skor nasional berpotensi naik sekitar 0,07 poin
(0,5 × 2,019 × 6.381/96.470). Ini ilustrasi aritmetika, bukan prediksi kausal.

## 7.7 Rekomendasi Operasional Berbasis Temuan

| Prioritas | Segmen | Tindakan yang disarankan | Dasar bukti |
|---|---|---|---|
| 1 | State AL, MA, SE | audit kurir lokal, tambah buffer estimasi, komunikasi proaktif | laju telat 21,41% / 17,43% / 15,22% |
| 2 | Periode Nov 2017–Mar 2018 | kesiapan kapasitas musiman, pemantauan harian | puncak 18,96% pada 2018-03 |
| 3 | Jarak ≥1000 km | opsi gudang regional atau mitigasi keterlambatan | laju 10,44% vs 4,42% (<50 km) |
| 4 | Curah hujan tinggi (T3) | peringatan dini, bukan penjadwalan ulang otomatis | asosiasi +14,02 pp, V=0,25 (lemah) |
| 5 | Pesanan terlambat | prioritas layanan pelanggan dan kompensasi | skor ulasan −2,02 poin |

Rekomendasi ini adalah **hipotesis operasional** yang harus diuji dengan
eksperimen terkontrol (mis. uji A/B kebijakan estimasi) sebelum dijadikan
kebijakan tetap. Ini konsisten dengan status asosiasi, bukan kausalitas.

## 7.8 Keterbatasan Manfaat

- Data Brasil (proxy) tidak otomatis berlaku untuk Indonesia.
- Asosiasi tidak membuktikan intervensi akan menghasilkan efek.
- Efek cuaca lemah; jarak dan wilayah lebih menonjol.
- Klaim keluhan adalah batas bawah karena recall rendah.
- Tidak ada data biaya, sehingga manfaat moneter tidak dihitung.

---

# Bab 8 — Kesimpulan

## 8.1 Kesimpulan

1. EDS berhasil dibangun dengan pola **ELT**: 9 CSV (1.550.922 baris) dan
   snapshot cuaca (20.898 baris) dimuat ke `staging`, lalu ditransformasi ke
   star schema dengan **96.470 fact** pengiriman.
2. Kualitas data diukur pada **5 aspek, 16 rule**, dan hasilnya tersimpan.
   Temuan utama: 58,71% ulasan tanpa komentar, 8 tanggal tiba kosong, 166
   tanggal serah kurir tidak valid, 547 order multi-ulasan.
3. Governance diterapkan dan diuji: `analyst_ro` ditolak menulis, metadata 182
   kolom, retensi diuji di database terpisah.
4. Q1–Q5 terjawab dengan asosiasi yang jujur: wilayah AL/MA/SE dan periode
   2018-03 paling berisiko; jarak berasosiasi lemah positif; cuaca berasosiasi
   lemah (V≈0,25); keterlambatan menurunkan skor ulasan 2,02 poin; keluhan
   pengiriman 9,38% dari komentar terklasifikasi.
5. Prototipe near real-time (micro-batch) dan modul BMKG berjalan, dengan
   duplikat polling terdokumentasi sebagai bahan uniqueness.
6. Replikasi didukung snapshot beku, seed 42, checksum, Docker, dan panduan
   deployment; pengujian otomatis 35 test lulus dan freeze Fase 1–7 LULUS.

## 8.2 Keterbatasan

Data Brasil sebagai proxy; hasil asosiatif; efek cuaca lemah; recall keluhan
rendah; checksum DQ mentah tidak reproducible; retensi API belum otomatis.

## 8.3 Saran Pengembangan

1. Ganti data Olist dengan data pengiriman Indonesia yang sah dan bertanggal.
2. Tambahkan data kapasitas kurir, hari libur, dan rute aktual untuk mengurangi
   confounding.
3. Tingkatkan klasifikasi keluhan dengan anotasi manusia yang lebih besar atau
   model yang divalidasi ketat.
4. Jadwalkan DQ dan retensi sebagai job produksi dengan alert.
5. Normalisasi checksum DQ (keluarkan `run_id`/`checked_at`) agar replikasi
   byte-identik.
6. Tambahkan monitoring SLA dan dashboard operasional per kurir.

## 8.4 Rencana Kerja Lanjutan

| Prioritas | Kegiatan | Keluaran | Perkiraan |
|---|---|---|---|
| Tinggi | Ganti proxy dengan data pengiriman Indonesia yang sah | dataset baru + kamus data | 4–6 minggu |
| Tinggi | Tambah variabel kapasitas kurir, hari libur, rute aktual | model asosiasi lebih kaya | 3–4 minggu |
| Sedang | Validasi klasifikasi keluhan dengan anotasi lebih besar | precision/recall lebih stabil | 2–3 minggu |
| Sedang | Jadwalkan DQ + retensi otomatis dengan alert | job harian + dashboard kesehatan | 2 minggu |
| Rendah | Normalisasi checksum DQ agar byte-identik | baseline baru | 1 minggu |
| Rendah | Dashboard operasional per kurir | halaman tambahan | 2 minggu |

---

# Daftar Pustaka

1. Olist. *Brazilian E-Commerce Public Dataset by Olist*. Kaggle.
   https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce
2. Open-Meteo. *Historical Weather API Documentation*.
   https://open-meteo.com/en/docs/historical-weather-api
3. BMKG. *Prakiraan Cuaca*.
   https://data.bmkg.go.id/prakiraan-cuaca/
4. PostgreSQL Global Development Group. *PostgreSQL 16 Documentation*.
   https://www.postgresql.org/docs/16/
5. Streamlit. *Streamlit Documentation*. https://docs.streamlit.io/
6. SciPy. *SciPy Statistical Functions*. https://docs.scipy.org/

---

# Lampiran A — Perintah Eksekusi

```powershell
docker compose up -d
python scripts/apply_sql.py sql/01_extensions.sql sql/00_schema.sql sql/10_staging.sql sql/11_indexes_staging.sql sql/30_dwh.sql sql/70_live_schema.sql
python scripts/apply_sql.py sql/50_roles.sql sql/55_grants_live.sql
python -m etl.extract_csv
python -m etl.load_staging
python -m etl.seed_dims
python -m etl.weather_snapshot
python -m etl.transform
python scripts/apply_sql.py sql/60_apply_keluhan_fase5.sql
python -m dq.run_dq_safe
python scripts/apply_sql.py sql/60_views.sql
python -m etl.analyze_q1_q5
python -m pytest -v
python scripts/check_freeze.py
python scripts/export_fingerprint.py
```

# Lampiran B — Jumlah Baris

| Tabel | Baris |
|---|---:|
| staging.olist_customers | 99.441 |
| staging.olist_geolocation | 1.000.163 |
| staging.olist_orders | 99.441 |
| staging.olist_order_items | 112.650 |
| staging.olist_order_payments | 103.886 |
| staging.olist_order_reviews | 99.224 |
| staging.olist_products | 32.951 |
| staging.olist_sellers | 3.095 |
| staging.product_category_name_translation | 71 |
| dwh.dim_pelanggan | 99.441 |
| dwh.dim_penjual | 3.095 |
| dwh.dim_produk | 32.951 |
| dwh.dim_lokasi | 27 |
| dwh.dim_tanggal | 800 |
| dwh.fact_pengiriman | 96.470 |
| dwh.bridge_pengiriman_produk | 110.189 |
| dwh.fact_cuaca_harian | 20.898 |
| dwh.dq_hasil | 16 |
| dwh.meta_katalog | 182 |

# Lampiran C — Kamus Metrik Ringkas

| Metrik | Tipe | Definisi operasional | Null diperbolehkan | Sumber |
|---|---|---|---|---|
| `order_id` | TEXT | kunci pesanan, unik di fact | tidak | orders |
| `delay_days` | INTEGER | `delivered_date − estimated_date` dalam hari | tidak (fact terfilter) | orders |
| `is_late` | BOOLEAN | `delay_days > 0` | tidak | turunan |
| `jarak_km` | NUMERIC | Haversine centroid ZIP pelanggan–penjual | ya (ZIP tidak dikenal) | geolocation |
| `precip_transit_mm` | NUMERIC | total curah hujan harian dari serah kurir s.d. tiba | ya (21 order tanpa cuaca) | Open-Meteo |
| `review_score` | NUMERIC | skor 1–5 ulasan terbaru | ya | reviews |
| `ada_keluhan_pengiriman` | BOOLEAN | aturan kata kunci Portugis | ya (tanpa komentar) | reviews |
| `is_simulation` | BOOLEAN | penanda baris skema `live` | tidak | simulator |
| `batch_id` | INTEGER | urutan batch simulasi | tidak | simulator |

# Lampiran D — Register Risiko

| Risiko | Dampak | Kemungkinan | Mitigasi saat ini | Sisa risiko |
|---|---|---|---|---|
| Data Brasil tidak mewakili Indonesia | tinggi | tinggi | label proxy di semua dokumen | tinggi |
| Konfounder tidak terkontrol | tinggi | tinggi | uji stratifikasi + bahasa asosiasi | sedang |
| Recall keluhan rendah | sedang | tinggi | dilaporkan sebagai batas bawah | sedang |
| DQ mentah tidak byte-identik | rendah | tinggi | hash stabil + penjelasan terbuka | rendah |
| Pipeline bergantung indeks | rendah | sedang | `sql/11_indexes_staging.sql` | rendah |
| Lisensi Olist belum jelas | sedang | sedang | tidak mengklaim lisensi | sedang |
| API BMKG berubah | rendah | rendah | payload mentah disimpan | rendah |
| Volume data tumbuh | rendah | rendah | PostgreSQL + indeks, belum partisi | rendah |
