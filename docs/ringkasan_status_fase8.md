RINGKASAN STATUS
- Fase selesai: Fase 8 (Simulasi Near Real-Time & Modul Indonesia BMKG)
- File yang sudah ada (nama pasti): `sql/70_live_schema.sql`, `sql/55_grants_live.sql`, `etl/replay_simulator.py`, `etl/bmkg_poller.py`, `scripts/scheduler_fase8.py`, `deploy/crontab.example`, `docs/baseline_fase7.md`, `scripts/check_freeze.py`, `docs/validitas_fase8.md`, `docs/penjelasan_fase8.md`, `Makefile`, `requirements.txt`
- Keputusan/asumsi baru (dengan label): `[ASUMSI]` penjadwal memakai `scripts/scheduler_fase8.py` di Windows + `deploy/crontab.example` untuk Linux; `[ASUMSI]` `analysis_date` BMKG dinormalisasi ke UTC (`+00:00`); skema `live` terpisah dari `dwh.fact_pengiriman`.
- Angka penting dari eksekusi (jumlah baris, hasil DQ): `live.fact_pengiriman_sim=350` (4 batch, `mismatch_vs_dwh=0`); `staging.bmkg_forecast_raw=24` (3 siklus live + 1 reproducible; `12` grup unik `adm4+analysis_date`, `12` duplikat U4).
- Yang masih [BELUM TERVERIFIKASI]: view dashboard & uji statistik Q1–Q5 (Fase 9), pytest U1–U5/U8 & replikasi bersih (Fase 10).
- Masalah terbuka: biner `make` belum terpasang di PATH Windows sehingga perintah dijalankan via `.venv\Scripts\python.exe`.
- Langkah berikutnya: Fase 9 (view SQL, analisis statistik Q1–Q5, dan dashboard Streamlit).
- Hasil check-freeze (LULUS/GAGAL + daftar perbedaan): LULUS (`86` file identik, `21` tabel sesuai baseline, `dwh.dq_hasil=16` baris).
