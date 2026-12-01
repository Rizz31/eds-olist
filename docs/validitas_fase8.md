# Validitas Fase 8 — Simulasi Near Real-Time & Modul Indonesia (BMKG)

## Tujuan
Menjalankan aliran data berkala (*near real-time* berbasis *micro-batch*, **bukan streaming**) untuk simulasi pemutaran ulang pesanan Olist ke skema terpisah `live` tanpa mengubah skema `staging` dan `dwh` yang dibekukan, serta mengaktifkan modul Indonesia (`bmkg_poller.py`) untuk mengambil prakiraan cuaca BMKG 6 kota dan mendemonstrasikan aturan *uniqueness* `U4` (duplikat `adm4` + `analysis_date`).

## Perintah yang Dijalankan
```powershell
.\.venv\Scripts\python.exe -m etl.replay_simulator --reset --batch-size 100 --interval 1 --cycles 3
.\.venv\Scripts\python.exe -m etl.bmkg_poller --mode live --cycles 3 --interval 2 --delay-between-cities 1.2 --report-u4
.\.venv\Scripts\python.exe scripts/scheduler_fase8.py --replay-interval 4 --replay-batch 50 --bmkg-interval 100 --bmkg-mode reproducible --duration 9
.\.venv\Scripts\python.exe scripts/check_freeze.py
```

## File Keluaran
- [sql/70_live_schema.sql](file:///c:/Users/USER/Desktop/Proyek_Enterprise_Data_System/sql/70_live_schema.sql)
- [sql/55_grants_live.sql](file:///c:/Users/USER/Desktop/Proyek_Enterprise_Data_System/sql/55_grants_live.sql)
- [etl/replay_simulator.py](file:///c:/Users/USER/Desktop/Proyek_Enterprise_Data_System/etl/replay_simulator.py)
- [etl/bmkg_poller.py](file:///c:/Users/USER/Desktop/Proyek_Enterprise_Data_System/etl/bmkg_poller.py)
- [scripts/scheduler_fase8.py](file:///c:/Users/USER/Desktop/Proyek_Enterprise_Data_System/scripts/scheduler_fase8.py)
- [deploy/crontab.example](file:///c:/Users/USER/Desktop/Proyek_Enterprise_Data_System/deploy/crontab.example)
- [log/replay_simulator.log](file:///c:/Users/USER/Desktop/Proyek_Enterprise_Data_System/log/replay_simulator.log)
- [log/bmkg_poller.log](file:///c:/Users/USER/Desktop/Proyek_Enterprise_Data_System/log/bmkg_poller.log)
- [log/scheduler_fase8.log](file:///c:/Users/USER/Desktop/Proyek_Enterprise_Data_System/log/scheduler_fase8.log)

## Bukti (Keluaran Ringkas & Jumlah Baris)
### 1. Replay Simulator (SIMULASI Micro-Batch ke `live.fact_pengiriman_sim`)
- Siklus 1 (`batch_id=1`): `selected=100`, `inserted=100`, `total_live=100`, rentang `2016-09-15T12:16:38..2016-10-06T07:08:15`
- Siklus 2 (`batch_id=2`): `selected=100`, `inserted=100`, `total_live=200`, rentang `2016-10-06T07:53:10..2016-10-08T18:39:08`
- Siklus 3 (`batch_id=3`): `selected=100`, `inserted=100`, `total_live=300`, rentang `2016-10-08T18:45:34..2017-01-06T13:43:16`
- Siklus 4 otomatis via `scheduler_fase8.py` (`batch_id=4`): `selected=50`, `inserted=50`, `total_live=350`, rentang `2017-01-06T21:27:49..2017-01-13T17:53:10`
- Audit konsistensi terhadap `dwh.fact_pengiriman` untuk 350 pesanan: `mismatch_vs_dwh = 0`.

### 2. BMKG Poller & Bukti Duplikat U4 (`staging.bmkg_forecast_raw`)
- Atribusi tercatat: `Sumber data prakiraan cuaca: BMKG (https://data.bmkg.go.id/prakiraan-cuaca/)`.
- Siklus `live` 1–3 (`cycle_id=1..3`): masing-masing `status=OK`, `inserted=6`, `failed=0` (`18` baris dengan `analysis_date = 2026-12-01T12:00:00+00:00`).
- Siklus `reproducible` via scheduler (`cycle_id=4`): `status=OK`, `inserted=6`, `failed=0` (`6` baris snapshot dengan `analysis_date = 2026-12-01T00:00:00+00:00`).
- Hasil query `U4`: `Total grup unik (adm4, analysis_date): 12 | Total baris: 24 | Duplikat ekstra: 12` (untuk setiap 6 kota pada siklus *live*, `rows=3`, `dup=2`).

## Kriteria "SELESAI JIKA"
| Kriteria | Status | Bukti |
|---|---|---|
| Simulator memasukkan batch baru secara berkala tanpa intervensi | **Terpenuhi** | 3 siklus berurutan (`batch_id` 1–3) + 1 siklus otomatis lewat `scheduler_fase8.py` (`batch_id` 4), total `350` baris di `live.fact_pengiriman_sim`. |
| Poller BMKG berjalan minimal 3 siklus dengan log & atribusi BMKG | **Terpenuhi** | 3 siklus `live` (`cycle_id` 1–3) + 1 siklus `reproducible` (`cycle_id` 4) terekam di `live.bmkg_poller_log` & `log/bmkg_poller.log`. |
| Duplikat `(adm4, analysis_date)` terdokumentasi untuk demo U4 | **Terpenuhi** | Query `U4` menunjukkan `12` grup unik, `24` total baris, dan `12` duplikat ekstra (`dup=2` per kota untuk `analysis_date=2026-12-01 12:00:00+00:00`). |

## Angka Penting
- `live.fact_pengiriman_sim`: `350` baris (`is_simulation = TRUE`, `mismatch_vs_dwh = 0`)
- `live.replay_batch_log`: `4` batch (`OK` semua)
- `staging.bmkg_forecast_raw`: `24` baris (`12` grup unik `adm4 + analysis_date`, `12` duplikat ekstra)
- `live.bmkg_poller_log`: `4` siklus (`3` `live`, `1` `reproducible`, `0` gagal)

## Asumsi (Berlabel)
- `[ASUMSI]` Penjadwalan pada Windows menggunakan `scripts/scheduler_fase8.py` (dengan *retry* eksponensial maks 3 kali), sedangkan `deploy/crontab.example` disediakan sebagai referensi `cron` Linux/WSL karena biner `cron` tidak berjalan di host Windows.
- `[ASUMSI]` Timestamp `analysis_date` tanpa offset zona waktu pada payload JSON BMKG ditafsirkan sebagai UTC (`+00:00`), selaras dengan siklus analisis NWP `00:00` dan `12:00` UTC.

## Keterbatasan
- `replay_simulator.py` adalah **SIMULASI** pemutaran ulang data historis Olist secara *micro-batch*, bukan *event streaming* sungguhan dan tidak mencerminkan transaksi langsung.
- Pengujian `bmkg_poller.py` mode `live` di lingkungan Windows ini memerlukan akses jaringan keluar (di luar sandbox terbatas), sedangkan mode `reproducible` memakai 6 snapshot beku Fase 0.

## Hasil `make check-freeze`
`LULUS` — `86` file beku identik, `21` tabel `staging`/`dwh` sesuai baseline (`staging.bmkg_forecast_raw=24`), `dwh.dq_hasil=16` baris (`sha256=ee571d7d4a02...`).

## Status Akhir
**SELESAI**
