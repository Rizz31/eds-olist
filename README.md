# EDS Olist — Analisis Risiko Keterlambatan Pengiriman E-Commerce

Enterprise Data System (ELT) untuk menjawab Q1–Q5 tentang keterlambatan pengiriman
menggunakan **Olist Brazilian E-Commerce** (proxy), **Open-Meteo** (snapshot cuaca
beku), dan **ulasan pelanggan berbahasa Portugis** (data tidak terstruktur).
Modul Indonesia (BMKG) disediakan terpisah sebagai bukti kesiapan adaptasi.

> **Pernyataan jujur.** Dataset inti adalah data Brasil dan dipakai sebagai
> **PROXY** karena dataset pengiriman Indonesia yang terbuka, asli, dan bertanggal
> tidak ditemukan. Semua hasil bersifat **asosiasi, bukan sebab-akibat**.
> Simulasi near real-time adalah **micro-batch replay**, **bukan streaming**.
> Nama organisasi/mitra logistik bersifat ilustratif.

---

## 1. Arsitektur Singkat

```
CSV Olist (9 file) â”€â”€â”
                     â”œâ”€ ELT â”€â†’ staging.* (TEXT apa adanya) â”€â†’ SQL transform â”€â†’ dwh.* (star schema)
Open-Meteo snapshot â”€â”˜                                                   â”‚
                                                                         â”œâ”€ DQ 16 rules (5 aspek)
BMKG API (modul ID) â”€â†’ staging.bmkg_forecast_raw â”€â†’ live.* (near real-time) â””â”€ dashboard Streamlit
```

- **Pola integrasi:** ELT (load mentah â†’ transformasi SQL di warehouse).
- **Repository:** PostgreSQL 16, skema `staging`, `dwh`, dan `live`.
- **Hybrid:** transaksi terstruktur + teks ulasan tidak terstruktur (aturan kata kunci terverifikasi).
- **Dua mode:** `REPRODUCIBLE` (snapshot beku, seed 42, checksum, tanpa API) dan
  `LIVE` (panggilan API hanya untuk demo).

## 2. Prasyarat

| Kebutuhan | Versi | Catatan |
|---|---|---|
| Docker Desktop + Compose | terbaru | menjalankan PostgreSQL 16 |
| Python | 3.11+ | diuji pada 3.14 (venv proyek) |
| Git | terbaru | opsional untuk demo |
| Make | opsional | semua target Make punya padanan perintah langsung |

## 3. Quick Start (dari nol)

```powershell
git clone <URL_REPO> eds-olist
cd eds-olist

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

Copy-Item .env.example .env
# Sesuaikan POSTGRES_PORT bila 5432 sudah dipakai (contoh proyek ini: 5433)

docker compose up -d
docker compose ps          # tunggu status healthy

make init-db               # 01 (unaccent), 00, 10, 11 (indeks), 30, 70
make roles                 # 50, 55
make extract               # validasi 9 CSV + tulis log/extract_manifest.json
make load                  # COPY ke staging (1.550.922 baris)
make seed-dims             # dim_lokasi 27 + dim_tanggal 774
make weather               # validasi checksum snapshot + 20.898 baris cuaca
make transform             # fact_pengiriman 96.470 + bridge 110.189 + metadata 182
make keluhan               # isi ada_keluhan_pengiriman (teks ulasan)
make dq-safe               # 16 rule DQ (5 aspek), idempoten
make views                 # 12 view analitik
make analytics             # hasil_analisis.csv + detail JSON
make test                  # 35 test
```

Tanpa `make`, jalankan padanannya:

```powershell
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
```

> `sql/01_extensions.sql` (`CREATE EXTENSION unaccent`) sudah termasuk di
> `make init-db`; ekstensi ini dibutuhkan langkah klasifikasi keluhan.

## 4. Dataset dan Verifikasi Checksum

Sembilan CSV **tidak** disimpan di Git (total ±120 MB). Unduh dari:

- https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

Letakkan persis dengan nama berikut di `data/raw/`:

```
olist_customers_dataset.csv          olist_order_reviews_dataset.csv
olist_geolocation_dataset.csv        olist_products_dataset.csv
olist_orders_dataset.csv             olist_sellers_dataset.csv
olist_order_items_dataset.csv        product_category_name_translation.csv
olist_order_payments_dataset.csv
```

Verifikasi (wajib, agar hasil sama):

```powershell
Get-Content data\raw\CHECKSUMS.txt | ForEach-Object {
  $hash, $file = $_ -split '\s+', 2
  $actual = (Get-FileHash "data\raw\$file" -Algorithm SHA256).Hash
  if ($actual -eq $hash) { "OK   $file" } else { "FAIL $file" }
}
```

Snapshot cuaca beku (`data/snapshots/open_meteo/weather_daily.csv`) dan manifest
checksum-nya sudah ikut repo, sehingga mode REPRODUCIBLE tidak memanggil API.
Atribusi: **Weather data by Open-Meteo.com (CC BY 4.0)**.

## 5. Mode REPRODUCIBLE vs LIVE

| Aspek | REPRODUCIBLE (default) | LIVE (demo) |
|---|---|---|
| Data cuaca | snapshot beku + checksum | `python -m etl.extract_weather --live` |
| Open-Meteo | 0 request | 27 request (1 per state) |
| BMKG | snapshot 6 wilayah | `python -m etl.bmkg_poller --mode live` |
| Hasil | deterministik, seed 42 | dapat berbeda (data berubah) |
| Dipakai untuk | replikasi dosen, laporan | demo kesegaran data |

```powershell
# Snapshot beku (aman diulang)
python -m etl.weather_snapshot

# Poller BMKG: 6 kota, maks 60 request/menit/IP, atribusi BMKG
python -m etl.bmkg_poller --mode live --cycles 3 --interval 60

# Simulasi near real-time (menulis ke skema live, bukan dwh)
python -m etl.replay_simulator --batch-size 100 --interval 5 --cycles 3
```

> `etl/extract_weather.py --reproducible` (frozen Fase 3) hanya berlaku sebelum
> transformasi karena menghitung lebar tanggal dari `dwh.dim_tanggal` (774 â†’ 800).
> Gunakan `etl.weather_snapshot` yang memvalidasi terhadap manifest.

## 6. Dashboard

```powershell
make dashboard
# atau
python -m streamlit run dashboard/app.py --server.port 8501
```

Buka http://localhost:8501. Halaman: Ringkasan, Wilayah, Cuaca & Jarak, Ulasan,
Kualitas Data, Modul Indonesia, Kesegaran Data. Dashboard hanya membaca
`dwh.*` dan `live.*` (read-only).

Angka acuan setelah pipeline selesai:

| Metrik | Nilai |
|---|---:|
| Pesanan dalam fact | 96.470 |
| Pesanan terlambat | 6.534 (6,77%) |
| Skor ulasan rata-rata | 4,16 |
| Selisih skor telat vs tepat waktu | âˆ’2,02 poin |
| Jarak vs is_late (Spearman Ï) | +0,0697 |
| Cuaca T3 vs T1 | +14,02 poin persen (Cramér V 0,2541) |
| Keluhan pengiriman | 9,38% dari 38.948 komentar terklasifikasi |

## 7. Pengujian (Fase 10)

```powershell
python -m pytest -v
python scripts/check_freeze.py
```

Cakupan otomatis: U1 extract CSV, U2 snapshot API, U3 load staging, U4 transform,
U5 DQ, U7 render 7 halaman dashboard, U8 hak akses `analyst_ro`, dan regresi
`check-freeze`. U6 (near real-time), U9 (replikasi), U10 (BMKG live) adalah
prosedur manual dengan bukti pada `docs/validitas_fase10.md`.

**Baseline yang harus tetap:** `make check-freeze` â†’ `LULUS`, 86 file beku identik,
21 tabel `staging`/`dwh` sesuai baseline, `dwh.dq_hasil` 16 baris.

## 8. Uji Replikasi (U9)

Gunakan **proyek Docker dan port berbeda**; jangan menghapus volume proyek utama.

```powershell
# 1. Salin proyek TANPA .git/.venv/log (ke drive dengan ruang kosong)
robocopy . R:\eds_replika /E /XD .git .venv log __pycache__ .pytest_cache

# 2. Di folder salinan: buat .env
#    POSTGRES_PORT=5434
#    REPLIKA_DATA_DIR=R:/eds_replika_pgdata

# 3. Jalankan container dengan proyek & compose berbeda (jangan pakai compose utama)
cd R:\eds_replika
docker compose --env-file .env -p eds_replika -f deploy/docker-compose.replika.yml up -d
docker compose -p eds_replika -f deploy/docker-compose.replika.yml ps

# 4. Pipeline lengkap (Linux/macOS: make pipeline). Windows tanpa make:
$py = "C:\path\ke\eds-olist\.venv\Scripts\python.exe"
& $py scripts/apply_sql.py sql/01_extensions.sql sql/00_schema.sql sql/10_staging.sql sql/11_indexes_staging.sql sql/30_dwh.sql sql/70_live_schema.sql
& $py scripts/apply_sql.py sql/50_roles.sql sql/55_grants_live.sql
& $py -m etl.extract_csv
& $py -m etl.load_staging
& $py -m etl.seed_dims
& $py -m etl.weather_snapshot
& $py -m etl.transform
& $py scripts/apply_sql.py sql/60_apply_keluhan_fase5.sql
& $py -m dq.run_dq_safe
& $py scripts/apply_sql.py sql/60_views.sql
& $py -m etl.analyze_q1_q5
& $py scripts/export_fingerprint.py

# 5. Bandingkan fingerprint dengan eksekusi utama
Get-Content data\export\replication\fingerprint.json
```

Bandingkan `content_sha256` milik utama dan replika. Nilai yang tercatat pada
eksekusi 2 Desember 2026: **`cd9b531d9f1b59c9fa4aef34ed5e4dbaff6006898aa85aa04410cb385f673860`**
(identik pada kedua lingkungan).

Catatan kejujuran: checksum mentah `dwh.dq_hasil` **tidak** sama karena memuat
`run_id` UUID, `checked_at`, dan pada rule T3 memuat `latest_snapshot` +
`age_hours` (waktu pengukuran). Karena itu `content_sha256` memakai
`dq_db_stable_sha256` yang membuang field waktu tersebut; nilai mentahnya tetap
dilaporkan (`dq_db_raw_sha256`, `dq_t3_volatile`). Rincian ada di
`docs/validitas_fase10.md`.

## 9. Governance dan Hak Akses

| Role | Hak |
|---|---|
| `eds_admin` | pemilik objek, superuser lokal Docker (hanya pengembangan) |
| `etl_rw` | SELECT/INSERT/UPDATE/DELETE `staging`, `dwh`, `live` |
| `analyst_ro` | SELECT `dwh`, `live`; **ditolak** menulis (diuji U8) |

Data owner/steward, retensi, klasifikasi, dan metadata ada di
`docs/governance.md`, `docs/kamus_data.md`, dan `sql/51_metadata_catalog.sql`.

## 10. Struktur Repo

```
sql/         01 extensions, 00 schema, 10 staging, 11 indeks staging, 30 dwh,
             40 transform, 40 dq, 45/46 dim_tanggal, 50 roles, 51 metadata,
             55 grants live, 60_apply_keluhan_fase5, 60 views, 70 live schema
etl/         extract_csv, extract_weather, load_staging, load_weather,
             seed_dims, transform, weather_snapshot, analyze_q1_q5,
             replay_simulator, bmkg_poller
dq/          rules.yml, run_dq.py, run_dq_safe.py
dashboard/   app.py
tests/       test_u1..u8, test_freeze, test_u7_dashboard
docs/        verifikasi_fase0-6, baseline_fase7, validitas/penjelasan/ringkasan fase8-12,
             governance, kamus_data, lineage, runbook_demo, qa_dosen, laporan/
scripts/     check_freeze.py, apply_sql.py, export_fingerprint.py, scheduler_fase8.py
data/        raw (tidak di-commit), snapshots (CSV+manifest di-commit), export
deploy/      docker-compose.replika.yml (container/port/volume terpisah)
```

## 11. Troubleshooting

| Gejala | Penyebab | Solusi |
|---|---|---|
| `psycopg.OperationalError` | container belum healthy / port salah | `docker compose ps`; cek `POSTGRES_PORT` di `.env` |
| `resolve host` / container name bentrok | proyek lain memakai nama sama | pakai `docker compose -p <nama> up -d` |
| `OpenBLAS error: Memory allocation` | thread BLAS terlalu banyak | sudah ditangani `etl/analyze_q1_q5.py`; set `OPENBLAS_NUM_THREADS=1` |
| `fact_cuaca_harian belum 20.898` | urutan pipeline salah | jalankan `make seed-dims` lalu `make weather` sebelum `make transform` |
| `dwh.dq_hasil berisi 32 baris` | `dq/run_dq.py` dijalankan dua kali | gunakan `make dq-safe` (wrapper idempoten) atau `--force` di DB sekali pakai |
| `function unaccent(text) does not exist` | ekstensi belum dibuat | jalankan `python scripts/apply_sql.py sql/01_extensions.sql` (sudah termasuk `make init-db`) |
| `ada_keluhan_pengiriman` semua NULL / Q5 gagal | langkah klasifikasi keluhan terlewat | jalankan `make keluhan` setelah `make transform`, sebelum `make analytics` |
| Transformasi tampak hang >10 menit | tidak ada indeks `staging.olist_customers.customer_id` | jalankan `python scripts/apply_sql.py sql/11_indexes_staging.sql` lalu ulangi `make transform` |
| `check-freeze GAGAL` | file/tabel beku berubah | `git diff --stat fase7-freeze`; jangan mengubah file fase 1-7 |

## 12. Atribusi dan Lisensi

- Olist: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce —
  lisensi Kaggle **[BELUM TERVERIFIKASI]** (sumber sekunder menyebut CC BY-NC-SA 4.0).
- Open-Meteo Historical API: https://open-meteo.com/en/docs/historical-weather-api —
  CC BY 4.0, atribusi "Weather data by Open-Meteo.com".
- BMKG: https://data.bmkg.go.id/prakiraan-cuaca/ — wajib mencantumkan BMKG.

Dokumen hasil lengkap: `docs/laporan/laporan_eds.md`,
`docs/runbook_demo.md`, `docs/qa_dosen.md`, `docs/audit_fase12.md`.

