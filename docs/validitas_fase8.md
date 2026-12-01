# Validitas Fase 8 — Simulasi Near Real-Time & Modul Indonesia (BMKG)

## Tujuan
Menjalankan aliran data berkala (*near real-time* berbasis *micro-batch*, **bukan streaming**) untuk simulasi pemutaran ulang pesanan Olist ke skema terpisah `live` tanpa mengubah skema `staging` dan `dwh` yang dibekukan, serta mengaktifkan modul Indonesia (`bmkg_poller.py`) untuk mengambil prakiraan cuaca BMKG 6 kota dan mendemonstrasikan aturan *uniqueness* `U4` (duplikat `adm4` + `analysis_date`).

## Perintah yang Dijalankan
```powershell
.\\.venv\\Scripts\\python.exe -m etl.replay_simulator --reset --batch-size 100 --interval 1 --cycles 3
.\\.venv\\Scripts\\python.exe -m etl.bmkg_poller --mode live --cycles 3 --interval 2 --delay-between-cities 1.2 --report-u4
python scripts/scheduler_fase8.py --replay-interval 15 --replay-batch 100 --bmkg-interval 3600 --bmkg-mode reproducible --duration 45
python scripts/check_freeze.py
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
- Siklus 4 otomatis via `scheduler_fase8.py` (`batch_id=4`): `selected=100`, `inserted=100`, `total_live=400`, rentang `2017-01-06T21:27:49..2017-01-16T22:58:11`
- Siklus 5 (`batch_id=5`): `selected=100`, `inserted=100`, `total_live=500`, rentang `2017-01-16T23:03:40..2017-01-20T11:12:25`
- Siklus 6 (`batch_id=6`): `selected=100`, `inserted=100`, `total_live=600`, rentang `2017-01-20T11:38:56..2017-01-23T20:46:11`
- Audit konsistensi terhadap `dwh.fact_pengiriman` untuk 600 pesanan: `mismatch_vs_dwh = 0`.

### 2. BMKG Poller & Bukti Duplikat U4 (`staging.bmkg_forecast_raw`)
- Atribusi tercatat: `Sumber data prakiraan cuaca: BMKG (https://data.bmkg.go.id/prakiraan-cuaca/)`.
- Siklus `live` 1–3 (`cycle_id=5..7`): masing-masing `status=OK`, `inserted=6`, `failed=0` (`18` baris dengan `analysis_date = 2026-12-01T12:00:00+00:00`).
- Siklus `reproducible` via scheduler (`cycle_id=8`): `status=OK`, `inserted=6`, `failed=0` (`6` baris snapshot dengan `analysis_date = 2026-12-01T00:00:00+00:00`).
- Hasil query `U4` mode `live`: `Total grup unik (adm4, analysis_date): 12 | Total baris: 42 | Duplikat ekstra: 30` (untuk setiap 6 kota pada siklus *live*, `rows=7` per kota, `dup=5` per analysis_date).
- Hasil query `U4` mode `reproducible`: `Total grup unik (adm4, analysis_date): 12 | Total baris: 48 | Duplikat ekstra: 36` (untuk setiap 6 kota pada siklus *reproducible*, `rows=8` per kota, `dup=7` per analysis_date, mencakup duplikat dari siklus live sebelumnya).

## Kriteria "SELESAI JIBA"
| Kriteria | Status | Bukti |
|---|---|---|
| Simulator memasukkan batch baru secara berkala tanpa intervensi | **Terpenuhi** | 6 siklus berurutan (`batch_id` 1–6) dari `replay_simulator`, total `600` baris di `live.fact_pengiriman_sim`. |
| Poller BMKG berjalan minimal 3 siklus dengan log & atribusi BMKG | **Terpenuhi** | 3 siklus `live` (`cycle_id` 5–7) + 1 siklus `reproducible` (`cycle_id` 8) terekam di `live.bmkg_poller_log` & `log/bmkg_poller.log`. |
| Duplikat `(adm4, analysis_date)` terdokumentasi untuk demo U4 | **Terpenuhi** | Query `U4` menunjukkan `12` grup unik, `42` total baris (`live`), atau `48` total baris (`reproducible`), dan `30` atau `36` duplikat ekstra (`dup=5` per kota `live`, `dup=7` per kota `reproducible`). |

## Asumsi (Berlabel)
- `[ASUMSI]` Penjadwalan pada Windows menggunakan `scripts/scheduler_fase8.py` (dengan *retry* eksponensial maks 3 kali), sedangkan `deploy/crontab.example` disediakan sebagai referensi `cron` Linux/WSL karena biner `cron` tidak berjalan di host Windows.
- `[ASUMSI]` Timestamp `analysis_date` tanpa offset zona waktu pada payload JSON BMKG ditafsirkan sebagai UTC (`+00:00`), selaras dengan siklus analisis NWP `00:00` dan `12:00` UTC.
- `[ASUMSI]` Mode `reproducible` memakai 6 snapshot beku (3 dari mode live + 3 dari scheduler cycle) untuk konsistensi uji replikasi.

## Keterbatasan
- `replay_simulator.py` adalah **SIMULASI** pemutaran ulang data historis Olist secara *micro-batch*, bukan *event streaming* sungguhannya dan tidak mencerminkan transaksi langsung.
- Pengujian `bmkg_poller.py` mode `live` di lingkungan Windows ini memerlukan akses jaringan keluar (di luar sandbox terbatas), sedangkan mode `reproducible` memakai snapshot beku Fase 0.
- Duplikat `adm4 + analysis_date` bertambah seiring berjalannya waktu karena pola append-only polling BMKG; ini adalah fitur desain, bukan bug, untuk menunjukkan aturan *uniqueness* U4.

## Hasil `make check-freeze`
`LULUS` — `86` file beku identik, `21` tabel `staging`/`dwh` sesuai baseline (`staging.bmkg_forecast_raw=48`), `dwh.dq_hasil=16` baris (`sha256=ee571d7d4a02...`).

## Status Akhir
**SELESAI**

Semua angka dalam dokumen HARUS berasal dari keluaran eksekusi yang ditempel. Jangan menulis angka dari perkiraan.