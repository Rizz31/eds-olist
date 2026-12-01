# Penjelasan Fase 8 — Bahan Demo & Presentasi

## 1. Apa dan Mengapa (Dengan Analogi)
Fase 8 membangun dua jalur data berkala: **simulator *micro-batch* Olist** di skema `live` dan **poller prakiraan cuaca BMKG** untuk 6 kota Indonesia.

**Analogi:** Bayangkan gudang arsip (`dwh`) yang sudah disegel untuk laporan resmi. Untuk simulasi arus paket masuk, kita tidak membongkar gudang arsip, melainkan menyiapkan **etalase uji terpisah** (`live`) yang diisi sedikit demi sedikit tiap beberapa detik, sambil memantau papan cuaca BMKG tiap jam di layar terpisah.

## 2. Cara Kerja Langkah demi Langkah
1. `live.replay_checkpoint` mencatat posisi pesanan terakhir (`last_purchase_ts`, `last_order_id`) yang sudah diputar ulang.
2. `etl/replay_simulator.py` mengambil batch `N` pesanan berikutnya dari `staging.olist_orders`, menghitung keterlambatan, jarak, cuaca transit, dan kata kunci keluhan (aturan Fase 4–5), lalu menulis secara idempoten (`ON CONFLICT DO NOTHING`) ke `live.fact_pengiriman_sim`.
3. `etl/bmkg_poller.py` memanggil API BMKG untuk 6 kode `adm4` terverifikasi dengan jeda `1,2` detik antarkota (`<= 50` req/menit, di bawah batas `60` req/menit/IP) dan melakukan *append* ke `staging.bmkg_forecast_raw`.
4. `scripts/scheduler_fase8.py` menjadwalkan kedua proses berkala dengan *retry* otomatis hingga 3 kali dan mencatat log ke folder `log/`.

## 3. Perintah Demo & Keluaran yang Diharapkan
```powershell
.\.venv\Scripts\python.exe -m etl.replay_simulator --batch-size 50 --interval 2 --cycles 2
.\.venv\Scripts\python.exe -m etl.bmkg_poller --mode live --cycles 1 --report-u4
.\.venv\Scripts\python.exe scripts/check_freeze.py
```
Keluaran yang diharapkan: `replay_simulator` menambah `100` baris ke `live.fact_pengiriman_sim`, `bmkg_poller` menambah `6` baris (`status=OK`) beserta ringkasan duplikat `U4` dan atribusi BMKG, dan `check_freeze.py` mencetak `LULUS`.

## 4. Tiga Pertanyaan Dosen + Jawaban Berbasis Bukti
1. **Mengapa tidak langsung menulis ke `dwh.fact_pengiriman`?**
   Agar data historis Fase 1–7 tetap beku dan *reproducible*; terbukti `check_freeze.py` mencetak `LULUS` (`dwh.fact_pengiriman` tetap `96.470` baris) sementara `live.fact_pengiriman_sim` bertambah ke `350` baris dengan `mismatch_vs_dwh = 0`.
2. **Apakah ini *streaming* sungguhan?**
   Bukan. Ini adalah **simulasi *near real-time* berbasis *micro-batch*** yang memutar ulang data historis Olist per interval `T` dan ditandai `is_simulation = TRUE` pada setiap baris.
3. **Mengapa tabel BMKG punya baris duplikat `(adm4, analysis_date)`? Apakah itu bug?**
   Bukan bug, justru perilaku yang diharapkan untuk mendemonstrasikan aturan DQ `U4`. BMKG memperbarui analisis 2 kali sehari, sehingga 3 siklus polling menghasilkan `18` baris dengan `12` duplikat ekstra (`dup=2` per kota) yang dibedakan oleh `fetched_at`.

## 5. Rencana B Jika Demo Live Gagal
Jika jaringan internet terputus saat presentasi sehingga panggilan API BMKG gagal, jalankan mode offline terbekukan:
`.\.venv\Scripts\python.exe -m etl.bmkg_poller --mode reproducible --cycles 1 --report-u4`
atau tampilkan isi log tersimpan di `log/bmkg_poller.log`, `log/replay_simulator.log`, serta tabel `live.replay_batch_log` dan `live.bmkg_poller_log` di PostgreSQL.
