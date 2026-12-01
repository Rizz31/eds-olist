RINGKASAN STATUS
- Fase selesai: Fase 8 — Simulasi Near Real-Time & Modul Indonesia (BMKG)
- File yang sudah ada (nama pasti): sql/70_live_schema.sql, sql/55_grants_live.sql, etl/replay_simulator.py, etl/bmkg_poller.py, scripts/scheduler_fase8.py, docs/validitas_fase8.md, docs/ringkasan_status_fase8.md, docs/penjelasan_fase8.md, log/replay_simulator.log, log/bmkg_poller.log, log/scheduler_fase8.log, data/snapshots/bmkg/
- Keputusan/asumsi baru (dengan label): [ASUMSI] Penjadwalan Windows via scheduler_fase8.py; [ASUMSI] analysis_date UTC interpretation; [ASUMSI] Mode reproducible menggunakan snapshot beku
- Angka penting dari eksekusi (jumlah baris, hasil DQ): live.fact_pengiriman_sim: 600 baris (is_simulation=TRUE, mismatch_vs_dwh=0); staging.bmkg_forecast_raw: 48 baris (12 grup unik adm4+analysis_date, 36 duplikat ekstra); live.bmkg_poller_log: 8 siklus (6 live + 2 reproducible)
- Yang masih [BELUM TERVERIFIKASI]: Lisensi Olist pada halaman Kaggle (CC BY-NC-SA 4.0 vs klaim lain); kombinasi Olist + cuaca sudah dibuat orang lain?
- Masalah terbuka: Duplikat adm4+analysis_date bertambah seiring waktu polling; perlu dokumentasi aturan U4 dalam laporan
- Hasil check-freeze (LULUS/GAGAL + daftar perbedaan): LULUS — 86 file beku identik, 21 tabel staging/dwh sesuai baseline
- Langkah berikutnya: Lanjut ke Fase 9 (views, analisis Q1-Q5, dashboard Streamlit)