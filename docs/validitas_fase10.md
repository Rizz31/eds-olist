# Validitas Fase 10 — Pengujian, Deployment, dan Replikasi

**Tanggal eksekusi:** 2 Desember 2026
**Lingkungan utama:** Windows, Python 3.14 (venv proyek), Docker Desktop,
PostgreSQL 16 (`eds_olist_postgres`, port 5433).
**Lingkungan replika:** salinan repo di `R:\eds_replika` (tanpa `.git`, `.venv`,
`log`), container `eds_replika_postgres`, proyek Compose `eds_replika`,
port 5434, bind mount `R:/eds_replika_pgdata`.

> Semua angka di bawah berasal dari keluaran perintah yang benar-benar
> dijalankan. Bagian yang belum dapat dibuktikan ditandai
> `[BELUM TERVERIFIKASI]`.

---

## 1. Ringkasan Hasil

| Item | Target | Hasil aktual | Status |
|---|---|---|---|
| Test otomatis | semua lulus | **35 passed in 8.37s** | LULUS |
| Regresi freeze | `LULUS` | `LULUS`, 86 file, 21 tabel, DQ 16 baris | LULUS |
| Deployment dari nol | pipeline berjalan | berhasil di replika, semua tabel terisi | LULUS |
| U9 replikasi | hasil sama | `content_sha256` **identik** | LULUS |
| U6 near real-time | batch bertambah | 6 batch, 600 baris di `live` | LULUS |
| U7 dashboard | 7 halaman render | 7 halaman, 0 exception | LULUS |
| U10 BMKG | respons sukses + atribusi | 48 baris, 12 kunci, atribusi di log | LULUS |

---

## 2. Pengujian Otomatis (U1–U5, U7, U8, freeze)

Perintah:

```powershell
$env:OPENBLAS_NUM_THREADS='1'; $env:OMP_NUM_THREADS='1'
.\.venv\Scripts\python.exe -m pytest -q
```

Keluaran aktual:

```
...................................                                      [100%]
35 passed in 8.37s
```

Cakupan file uji:

| File | Yang diuji | Jumlah test |
|---|---|---:|
| `tests/test_u1_extract_csv.py` | 9 CSV ada, header benar, 1.550.922 baris, checksum | 3 |
| `tests/test_u2_extract_api.py` | snapshot 20.898 baris, 27 state, 774 hari, 0 API, 6 snapshot BMKG | 3 |
| `tests/test_u3_load.py` | 9 tabel staging, jumlah baris = sumber, kolom TEXT, order unik | 5 |
| `tests/test_u4_transform.py` | fact 96.470, grain unik, 0 orphan, 6.534 telat, review valid | 6 |
| `tests/test_u5_dq.py` | 16 rule, 5 aspek, status/severity valid, checksum baseline | 4 |
| `tests/test_u7_dashboard.py` | 7 halaman Streamlit tanpa exception | 7 (1 per halaman) |
| `tests/test_u8_akses.py` | `analyst_ro` SELECT boleh, 5 tulis ditolak | 6 |
| `tests/test_freeze.py` | `check_freeze.py` mencetak `LULUS` | 1 |

Catatan penting: U8 diuji dengan `SET LOCAL ROLE analyst_ro` di dalam transaksi
yang selalu rollback. Tidak ada baris yang benar-benar ditulis. Pernyataan tulis
yang diuji: INSERT/UPDATE/DELETE `dwh.fact_pengiriman`, INSERT
`live.fact_pengiriman_sim`, dan INSERT `staging.bmkg_forecast_raw`; semuanya
menghasilkan `psycopg.errors.InsufficientPrivilege`.

---

## 3. Regresi Freeze

```powershell
.\.venv\Scripts\python.exe scripts/check_freeze.py
```

Keluaran aktual:

```
LULUS
Terverifikasi: 86 file beku identik, 21 tabel staging/dwh sesuai baseline
(staging.bmkg_forecast_raw=48), dwh.dq_hasil=16 baris (sha256=ee571d7d4a02...).
```

`git diff --stat fase7-freeze` hanya memuat file baru, dokumentasi, README, dan
penambahan target Makefile; tidak ada file beku Fase 1–7 yang diubah.

---

## 4. Deployment dari Nol — Celah yang Ditemukan dan Diperbaiki

Replikasi membuktikan bahwa "sudah jalan di komputer pengembang" tidak otomatis
berarti "dapat di-deploy". Empat celah nyata ditemukan:

| # | Celah | Bukti | Perbaikan (file baru, bukan file beku) |
|---|---|---|---|
| 1 | `Makefile` memanggil `python -m etl.transform`, tetapi `etl/transform.py` tidak ada | `ModuleNotFoundError` saat replikasi | `etl/transform.py` menjalankan SQL 40 → 46 → 45 → 51 dan memverifikasi hasil |
| 2 | `dwh.dim_lokasi` 27 state dan `dwh.dim_tanggal` 774 hari dulu dibuat manual | `load_weather.py` menolak jika dimensi belum 27/774 | `etl/seed_dims.py` (centroid dua tahap ZIP→state, rentang snapshot) |
| 3 | `unaccent` tidak dibuat oleh SQL fase beku | `UndefinedFunction: function unaccent(text) does not exist` saat `60_apply_keluhan_fase5.sql` | `sql/01_extensions.sql` (`CREATE EXTENSION IF NOT EXISTS unaccent`) |
| 4 | Langkah klasifikasi keluhan tidak ada di pipeline | `ada_keluhan_pengiriman` seluruhnya NULL (96.470 baris), analitik Q5 gagal `IndexError` | target `make keluhan` → `sql/60_apply_keluhan_fase5.sql` |
| 5 | Tidak ada indeks pada `staging.olist_customers.customer_id` | transformasi pertama berjalan **>12 menit** tanpa selesai (nested loop ±9,6 miliar pembanding), lalu dibatalkan | `sql/11_indexes_staging.sql`; setelah indeks, transformasi **45,0 detik** |

Kelimanya adalah temuan jujur, bukan kegagalan yang disembunyikan. Perbaikan
memakai **file baru** sehingga file beku Fase 1–7 tetap utuh.

### Urutan pipeline final

```
init-db → roles → extract → load → seed-dims → weather → transform →
keluhan → dq-safe → views → analytics
```

`make pipeline` menjalankan urutan tersebut. Di replika, `make` tidak tersedia
di Windows, sehingga setiap perintah dijalankan satu per satu dengan urutan yang
sama; hasilnya diverifikasi di bawah.

---

## 5. U9 — Replikasi di Lingkungan Terpisah

### 5.1 Prosedur

1. Salin proyek tanpa `.git`, `.venv`, `log`, `__pycache__`, `.pytest_cache`
   (robocopy, 145 file, ±136 MB).
2. `.env` replika: `POSTGRES_PORT=5434`, `REPLIKA_DATA_DIR=R:/eds_replika_pgdata`.
3. `docker compose --env-file .env -p eds_replika -f deploy/docker-compose.replika.yml up -d`
   → container `eds_replika_postgres`, status **Up (healthy)**, port 5434.
4. Database dimulai kosong; jalankan seluruh pipeline.
5. `scripts/export_fingerprint.py` di kedua lingkungan; bandingkan.

Volume dan container proyek utama **tidak disentuh**. Tidak ada
`docker compose down -v`.

### 5.2 Keluaran tiap langkah (replika)

| Langkah | Keluaran aktual |
|---|---|
| Schema + roles | `OK: 4 file SQL`, `OK: 2 file SQL` |
| Extract | `Total baris sumber: 1550922` |
| Load | `TRANSAKSI BERHASIL`, `Total baris: 1550922` (9 file) |
| Seed dimensi | `dim_lokasi: 27 baris`, `dim_tanggal: 774 baris` |
| Cuaca | checksum `7b3df2459f80089741454233cb6ea0e6531db3f5be5174e929c652247e302efd`, `API request: 0`, `fact_cuaca_harian: 20898 baris` |
| Transformasi | 40: **45,0 detik**; 46: 3,7 detik; 45: 0,0 detik; 51: 0,1 detik |
| Verifikasi transformasi | fact 96.470; bridge 110.189; dim_tanggal 800; metadata 182 |
| Keluhan | `ada_keluhan_pengiriman` terisi: 38.948 terklasifikasi, 3.655 keluhan, 57.522 NULL |
| DQ | 16 baris, 5 aspek |
| Views | `OK: 1 file SQL` (12 view) |
| Analitik | 13 baris hasil, nilai Q1–Q5 sama |

Jumlah baris replika (query langsung):

```
orders | fact  | bridge | dim_tgl | cuaca | dq | meta
99441  | 96470 | 110189 | 800     | 20898 | 16 | 182
```

### 5.3 Perbandingan sidik jari

`data/export/replication/fingerprint.json` (utama dan replika):

| Field | Utama | Replika | Sama? |
|---|---|---|---|
| `counts` (20 tabel) | semua | semua | **Ya** |
| `fact_aggregate` total/late/sum_delay | 96.470 / 6.534 / −1.145.667 | 96.470 / 6.534 / −1.145.667 | **Ya** |
| `with_review` / `with_complaint` | 95.824 / 3.655 | 95.824 / 3.655 | **Ya** |
| `hasil_analisis_sha256` | `72245be56fef...` | `72245be56fef...` | **Ya** |
| `dq_db_stable_sha256` | `2476fe0c5f30...` | `2476fe0c5f30...` | **Ya** |
| `dq_db_raw_sha256` | `21e0a50ae85a...` | `1e755bf8f4a1...` | Tidak (lihat 5.4) |
| **`content_sha256`** | **`cd9b531d9f1b59c9...`** | **`cd9b531d9f1b59c9...`** | **Ya** |

### 5.4 Perbedaan yang dinyatakan terbuka

Perbedaan **hanya** pada rule **T3 (Timeliness)**, yaitu dua field yang memang
mengukur waktu eksekusi:

| Field T3 | Utama | Replika |
|---|---|---|
| `latest_snapshot` | `2026-12-01T07:49:46.734825+00:00` | `2026-12-01T20:28:03.672777+00:00` |
| `age_hours` | 7,32 | 0,26 |

Kedua nilai berbeda karena DQ dijalankan pada jam berbeda dan `load_weather`
mencatat waktu muat yang berbeda. Dua belas field lain pada T3 dan **15 dari 16
rule lainnya identik**. Karena itu:

- `dq_db_raw_sha256` **tidak** dipakai sebagai dasar kesamaan;
- `dq_db_stable_sha256` menghitung ulang isi DQ tanpa `latest_snapshot` dan
  `age_hours`, dan nilainya **sama**;
- `content_sha256` memakai hash stabil tersebut.

Ini konsisten dengan pernyataan di laporan: checksum mentah yang memuat waktu
tidak dapat identik, dan hal itu tidak disembunyikan.

---

## 6. Bukti Manual U6, U7, U10

### U6 — Near real-time (micro-batch)

```
select count(*) batches, sum(rows_inserted) inserted from live.replay_batch_log;
→ 6 | 600

select count(*) total_live, count(distinct batch_id) batches
from live.fact_pengiriman_sim;
→ 600 | 6
```

Log `log/replay_simulator.log` mencatat 6 siklus, 100 baris/siklus, label
`[SIMULASI]`. Tidak ada penulisan ke `dwh.fact_pengiriman`.

### U7 — Dashboard

`tests/test_u7_dashboard.py` merender ketujuh halaman memakai Streamlit
`AppTest`: Ringkasan, Wilayah, Cuaca & Jarak, Ulasan, Kualitas Data, Modul
Indonesia, Kesegaran Data. Semua lulus tanpa `exception`. Bukti visual manual
tetap disarankan pada saat demo (`docs/runbook_demo.md`).

### U10 — Modul BMKG

```
select count(*) rows, count(distinct (adm4, analysis_date)) keys,
       count(*) - count(distinct (adm4, analysis_date)) dup
from staging.bmkg_forecast_raw;
→ 48 | 12 | 36
```

Log `log/bmkg_poller.log` mencatat 6 wilayah adm4, siklus live `status=OK`,
`inserted=6`, dan atribusi
`Sumber data prakiraan cuaca: BMKG (https://data.bmkg.go.id/prakiraan-cuaca/)`.
Duplikat 36 baris adalah perilaku yang diharapkan (BMKG memperbarui 2× sehari,
poller berjalan tiap jam) dan diukur oleh rule U4.

---

## 7. Keterbatasan Fase 10

1. **`make` tidak tersedia** di lingkungan Windows pengujian; perintah
   ekuivalen dijalankan manual. Makefile tetap disediakan untuk Linux/macOS.
2. **Replika memakai dataset Olist yang sama** dari `data/raw/`; yang diuji
   adalah reproducibility pipeline, bukan independensi sumber data.
3. **Seed data Olist tidak di-commit** (ukurannya ±126 MB). Dosen harus
   mengunduh dari Kaggle dan mencocokkan `data/raw/CHECKSUMS.txt`.
4. **Lisensi Olist** masih `[BELUM TERVERIFIKASI]`; sumber sekunder menyebut
   CC BY-NC-SA 4.0. Ini bukan lisensi yang diklaim proyek.
5. **U9 tidak menguji kegagalan** (mis. disk penuh, API down). Retry dan
   idempotensi diuji secara fungsional, bukan chaos testing.
6. **Waktu transformasi sangat bergantung** pada indeks baru; tanpa
   `sql/11_indexes_staging.sql`, pipeline bisa tampak "hang" puluhan menit.
7. **`dq_sebelum_sesudah.csv`** adalah artefak ekspor Fase 6 dan tidak
   diregenerasi otomatis oleh `dq/run_dq_safe.py`; perbandingan resmi memakai
   isi `dwh.dq_hasil` dari database.

---

## 8. Kesimpulan Validitas

Pipeline dapat dibangun dari database kosong dan menghasilkan **angka yang sama**
dengan eksekusi utama: 96.470 fact, 6.534 terlambat, 13 baris analisis dengan
hash identik, dan isi DQ identik pada 15/16 rule (T3 hanya berbeda pada waktu
pengukuran). Fase 1–7 tetap beku. Deployment kini membutuhkan lima tambahan
yang terdokumentasi dan tersedia di repo, sehingga klaim "bisa di-deploy" dapat
dipertanggungjawabkan.
