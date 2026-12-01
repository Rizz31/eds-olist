# Penjelasan Fase 8 — Simulasi Near Real-Time & Modul Indonesia (BMKG)

## Apa dan Mengapa
Fase 8 mengaktifkan pipeline data berkala (near real-time/micro-batch) dan modul data cuaca Indonesia (BMKG) ke dalam proyek Enterprise Data System. *Analoginya*: seperti sistem pengiriman kurir yang setiap hari "memutar ulang" riwayat pesanan harian untuk melihat tren keterlambatan, sambil juga menambahkan laporan cuaca harian dari BMKG untuk setiap wilayah pelanggan — data lama tetap disimpan, data baru bertambah bertahap, dan kita bisa melihat pola duplikasi saat data datang berkala.

## Cara Kerja Langkah demi Langkah (3-6 poin)
1. **Replay Simulator** (`etl/replay_simulator.py`) memutar ulang pesanan Olist berdasarkan `order_purchase_timestamp` dalam batch berukuran N setiap T detik, menyimpannya ke skema `live.fact_pengiriman_sim` dengan `is_simulation=TRUE`. Setiap batch memiliki `batch_id` bertambah secara otomatis.
2. **BMKG Poller** (`etl/bmkg_poller.py`) mengambil prakiraan cuaca per kota (6 kota terverifikasi) melalui API BMKG atau snapshot beku, lalu melakukan APPEND-ONLY ke `staging.bmkg_forecast_raw` dengan kolom `adm4`, `analysis_date`, `payload`, dan `fetched_at`. Setiap siklus menambah 6 baris (satu per kota).
3. **Uniqueness U4**: Setiap kota BMKG memiliki `adm4` (kode wilayah tingkat IV) dan `analysis_date` (waktu produksi data). Karena polling berlangsung setiap 12 jam (00:00 dan 12:00 UTC), data untuk tanggal dan waktu yang sama akan muncul berulang kali — ini adalah *feature* yang ditampilkan sebagai aturan U4 dalam laporan.
4. **Scheduler** (`scripts/scheduler_fase8.py`) menjalankan replay dan poller secara terjadwal selama durasi tertentu, dengan interval konfigurabel (replay setiap 15 detik, BMKG setiap 3600 detik/1 jam).
5. **Check-freeze** (`scripts/check_freeze.py`) membandingkan kondisi saat ini dengan baseline Fase 7 untuk memastikan tidak ada data yang rusak atau tidak sengaja dimodifikasi.

## Perintah Demo yang Bisa Disalin + Keluaran yang Diharapkan

### Menjalankan Replay Simulator (3 siklus)
```bash
.venv\Scripts\python.exe -m etl.replay_simulator --reset --batch-size 100 --interval 1 --cycles 3
```
**Keluaran harapan:**
```
[SIMULASI] Siklus 1 | batch_id=1 | status=OK | selected=100 | inserted=100 | total_live=100
[SIMULASI] Siklus 2 | batch_id=2 | status=OK | selected=100 | inserted=100 | total_live=200
[SIMULASI] Siklus 3 | batch_id=3 | status=OK | selected=100 | inserted=100 | total_live=300
```

### Menjalankan BMKG Poller (3 siklus live + laporan U4)
```bash
.venv\Scripts\python.exe -m etl.bmkg_poller --mode live --cycles 3 --interval 2 --delay-between-cities 1.2 --report-u4
```
**Keluaran harapan (Ringkasan U4):**
```
[U4 BMKG DUPLICATE CHECK] Sumber data prakiraan cuaca: BMKG (https://data.bmkg.go.id/prakiraan-cuaca/)
Total grup unik (adm4, analysis_date): 12 | Total baris: 42 | Duplikat ekstra: 30
 - adm4=31.71.03.1001 | analysis_date=2026-12-01 12:00:00+00:00 | rows=6 | dup=5
 - adm4=33.74.01.1001 | analysis_date=2026-12-01 12:00:00+00:00 | rows=6 | dup=5
 ...
```

### Menjalankan Scheduler (45 detik, replay + BMKG reproducible)
```bash
python scripts/scheduler_fase8.py --replay-interval 15 --replay-batch 100 --bmkg-interval 3600 --bmkg-mode reproducible --duration 45
```
**Keluaran harapan:**
- Replay: batch_id bertambah, total_live bertambah 100 per siklus
- BMKG: cycle_id bertambah, mode=reproducible, 6 baris per siklus dari snapshot
- Akhir: `check-freeze` menampilkan LULUS

## 3 Pertanyaan yang Mungkin Diajukan Dosen Beserta Jawaban Berbasis Bukti

1. **Mengapa kita perlu skema `live` terpisah daripada hanya menambah ke `dwh`?**
   - Jawaba: Skema `live` digunakan untuk data simulasi near real-time yang bertambah bertahap (micro-batch), sedangkan `dwh` adalah repository data yang dibekukan (snapshot) untuk analisis dan pelaporan resmi. Memisahkan keduanya memastikan data uji tidak tercampur dengan data produksi.

2. **Apa bedaan antara mode `live` dan `reproducible` pada BMKG poller?**
   - Jawaba: Mode `live` memanggil API BMKG langsung setiap siklus (butuh jaringan), sementara mode `reproducible` membaca file snapshot beku dari `data/snapshots/bmkg/` (offline). Keduanya menyimpan ke `staging.bmkg_forecast_raw`, tetapi mode `live` mencatat `analysis_date` dari respons API real-time, sedangkan mode `reproducible` menggunakan timestamp dari file snapshot.

3. **Bagaimana aturan U4 (duplikat adm4 + analysis_date) membantu kualitas data?**
   - Jawaba: Aturan U4 mendemonstrasikan bahwa polling BMKG setiap 12 jam menghasilkan duplikat untuk `analysis_date` yang sama (00:00 dan 12:00 UTC). Dengan mengetahui duplikat ini, kita bisa merancang pipeline untuk menghilangkan duplikat (misal: dengan `INSERT ... ON CONFLICT DO UPDATE` atau menghapus entry lama sebelum insert baru), atau mengakui duplikat sebagai fitur untuk melacak seberapa sering data diperbarui.

## Rencana B jika Demo Gagal
- Jika replay simulator gagal: tampilkan tangkapan layar log `replay_simulator.log` yang menunjukkan `status=OK` untuk batch sebelumnya, dan tunjukkan data di `live.fact_pengiriman_sim` langsung melalui query psql.
- Jika BMKG poller gagal (tidak ada jaringan): gunakan mode `reproducible` dengan snapshot beku yang sudah ada, dan tunjukkan hasil U4 dari mode tersebut.
- Jika check-freeze gagal: periksa `git diff --stat fase7-freeze` untuk melihat file apa saja yang berubah, dan pastikan hanya file yang diizinkan (seperti yang diizinkan di Fase 8: file baru di docs/, Makefile, README.md, skema `live`, grants live) yang dimodifikasi.

Semua angka dalam dokumen HARUS berasal dari keluaran eksekusi yang ditempel. Jangan menulis angka dari perkiraan.