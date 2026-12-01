# Penjelasan Fase 10 — Pengujian, Deployment, dan Replikasi

## Apa dan Mengapa

Fase 10 menjawab satu pertanyaan: **"Apakah proyek ini benar-benar bisa
dijalankan ulang dari nol dan hasilnya sama?"** Fase 1–9 sudah menghasilkan
sistem yang berjalan di satu mesin, tetapi "berjalan di mesin saya" bukan bukti.
Fase 10 menambahkan tiga lapis bukti: (1) **skrip orkestrasi** yang menyusun
pipeline dari database kosong, (2) **35 test otomatis** untuk U1–U5, U7, U8, dan
regresi freeze, serta (3) **replikasi nyata** di container, database, port, dan
direktori data yang berbeda, lalu membandingkan sidik jari hasil.

*Analoginya:* kalau Fase 1–9 adalah membangun rumah, Fase 10 adalah menghadirkan
inspektur: membongkar urutan pembangunan (tanpa membongkar rumah utama),
membangun rumah kedua di lahan terpisah dengan bahan yang sama, lalu
membandingkan denah, luas, dan hasil ukurannya.

## Cara Kerja Langkah demi Langkah

1. **Test otomatis (`tests/`).**
   - U1: 9 CSV ada, header benar, total 1.550.922 baris, checksum cocok.
   - U2: snapshot cuaca beku valid (20.898 baris, 27 state, 774 hari) tanpa satu
     pun panggilan API.
   - U3: staging berisi 9 tabel dengan jumlah baris sama dengan sumber.
   - U4: fact 96.470 baris, grain unik, 0 orphan, 6.534 terlambat.
   - U5: `dwh.dq_hasil` 16 baris pada 5 aspek, checksum baseline cocok.
   - U7: 7 halaman dashboard dirender lewat Streamlit `AppTest` tanpa exception.
   - U8: `analyst_ro` bisa SELECT tetapi INSERT/UPDATE/DELETE ditolak
     (`insufficient_privilege`), diuji dalam transaksi yang selalu rollback.
   - Freeze: `scripts/check_freeze.py` harus mencetak `LULUS`.
2. **Skrip deployment baru.**
   - `scripts/apply_sql.py` mengeksekusi file SQL berurutan tanpa bergantung
     pada binary `psql`.
   - `etl/seed_dims.py` membangun `dim_lokasi` 27 state (centroid dua tahap
     ZIP→state) dan `dim_tanggal` 774 hari (rentang snapshot cuaca). Ini
     prasyarat yang dulu dibuat manual dan tidak ada skripnya.
   - `etl/transform.py` menjalankan SQL beku Fase 4 dengan urutan benar
     (40 → 46 → 45 → 51) dan memverifikasi hasil akhir.
   - `etl/weather_snapshot.py` memvalidasi snapshot terhadap manifest, bukan
     terhadap lebar `dim_tanggal` (yang berubah 774 → 800 setelah transformasi).
   - `dq/run_dq_safe.py` mencegah `dwh.dq_hasil` berganda saat pipeline diulang.
3. **Makefile** menyediakan satu urutan: `make pipeline`
   (`init-db → roles → extract → load → seed-dims → weather → transform →
   dq-safe → views → analytics`).
4. **README.md** memuat panduan deployment dari nol, verifikasi checksum,
   mode REPRODUCIBLE vs LIVE, troubleshooting, dan catatan lisensi.
5. **Replikasi (U9).** Proyek disalin ke drive lain **tanpa** `.git`, `.venv`,
   dan `log`; `.env` memakai port 5434; container dijalankan dengan proyek
   Docker berbeda (`eds_replika`) dan bind mount data terpisah. Pipeline lengkap
   dijalankan dari database kosong. Volume proyek utama tidak disentuh.
6. **Perbandingan sidik jari.** `scripts/export_fingerprint.py` menghitung
   SHA-256 dari hasil analisis ternormalisasi, isi `dwh.dq_hasil` tanpa
   `run_id`/`checked_at`, jumlah baris 20 tabel, dan agregat fact. Dua eksekusi
   dianggap identik bila `content_sha256` sama.

## Perintah Demo yang Bisa Disalin

```powershell
# Pengujian otomatis
.\.venv\Scripts\python.exe -m pytest -v

# Regresi freeze
.\.venv\Scripts\python.exe scripts/check_freeze.py

# Sidik jari hasil
.\.venv\Scripts\python.exe scripts/export_fingerprint.py
```

**Keluaran yang diharapkan:**

- `35 passed`
- `LULUS ... 86 file beku identik ... dwh.dq_hasil=16 baris`
- `content_sha256 : <hash>` — harus sama antara eksekusi utama dan replika.

## 3 Pertanyaan yang Mungkin Diajukan Dosen

1. **"Apa bukti bahwa pipeline bisa jalan dari nol, bukan hanya di komputer Anda?"**
   - Jawaban: replikasi dijalankan pada salinan repo tanpa `.git`/`.venv`/`log`,
     container `eds_replika_postgres` di port 5434, bind mount data di drive
     berbeda. Database dimulai kosong, lalu `init-db → roles → extract → load →
     seed-dims → weather → transform → dq → views → analytics`.
     Bukti: `docs/validitas_fase10.md` (log per langkah) dan
     `data/export/replication/fingerprint.json`.

2. **"Kenapa checksum mentah `dq_sebelum_sesudah.csv` berbeda, tapi Anda bilang identik?"**
   - Jawaban: file itu memuat `run_id` UUID dan `checked_at` yang memang berubah
     setiap eksekusi. Karena itu kami **tidak** membandingkan checksum mentah.
     Kami membandingkan (a) `hasil_analisis.csv` yang deterministik, (b) isi
     `dwh.dq_hasil` tanpa dua kolom tersebut, dan (c) jumlah baris tabel.
     Perbedaan checksum mentah dinyatakan terbuka, bukan disembunyikan.

3. **"Bagaimana Anda tahu fase 1–7 tidak rusak saat menambah kode?"**
   - Jawaban: `scripts/check_freeze.py` membandingkan 86 file beku dengan
     hash di `docs/baseline_fase7.md` dan 21 tabel `staging`/`dwh` dengan
     baseline, termasuk `dwh.dq_hasil` 16 baris. Test `tests/test_freeze.py`
     menjalankan pemeriksaan itu otomatis; hasilnya `LULUS`.

## Rencana B jika Demo Gagal

- **Docker/port bentrok:** gunakan `docker compose -p <nama> -f
  deploy/docker-compose.replika.yml up -d --env-file .env` dan pastikan
  `POSTGRES_PORT` bebas. Jangan `down -v` pada proyek utama.
- **Transform lambat:** container replika hanya mendapat ~1 CPU; transformasi
  1,5 juta baris bisa memakan belasan menit. Ini normal; tunjukkan
  `pg_stat_activity` sebagai bukti proses aktif, bukan hang.
- **Test U5 gagal karena DQ berganda:** jangan menjalankan `python -m dq.run_dq`
  dua kali di database utama. Gunakan `dq/run_dq_safe.py`; bila terlanjur,
  pulihkan dari database replika.
- **Test dashboard gagal karena Streamlit versi berbeda:** `AppTest` tersedia
  sejak Streamlit 1.28; perbarui dependensi atau lewati test U7 dan gunakan
  bukti tangkapan layar manual.
- **BLAS error di Windows:** set `OPENBLAS_NUM_THREADS=1`, `OMP_NUM_THREADS=1`,
  `MKL_NUM_THREADS=1` (sudah ditangani di `etl/analyze_q1_q5.py`).
