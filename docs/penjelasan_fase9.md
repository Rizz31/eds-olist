# Penjelasan Fase 9 — Analisis Q1-Q5 & Dashboard

## Apa dan Mengapa
Fase 9 menjawab pertanyaan analitik proyek (Q1–Q5) dengan uji statistik yang jujur, lalu menampilkan semuanya ke dashboard interaktif. *Analoginya*: kita bukan sekadar "menaruh angka di tabel" — kita memeriksa apakah keterlambatan itu benar-benar berkaitan dengan wilayah, jarak, cuaca, dan ulasan, dengan alat statistik yang mengukur **asosiasi** (bukan sebab-akibat). Dashboard adalah "papan pemantau" yang membaca seluruh hasil.

## Cara Kerja Langkah demi Langkah (3-6 poin)
1. **Views read-only** (`sql/60_views.sql`): 12 view dibuat dengan `CREATE OR REPLACE` — 9 di skema `dwh` (ringkasan, Q1 bulanan/wilayah/penjual, Q2 jarak-bin, Q3 cuaca-tertile, Q4 skor-ulasan, Q5 keluhan-wilayah, ringkasan DQ) dan 3 di skema `live` (kesegaran data, ringkasan U4 BMKG, prakiraan terbaru). Tidak mengubah data.
2. **Analisis statistik** (`etl/analyze_q1_q5.py`): membaca `dwh.fact_pengiriman` (96.470 pesanan), menjalankan bootstrap CI 95% (1000x, seed=42), korelasi Spearman, chi-square dengan kontrol jarak & state, Mann-Whitney U, serta koreksi Holm-Bonferroni untuk uji berganda.
3. **Ekspor hasil**: `hasil_analisis.csv` (13 hasil) + `hasil_analisis_detail.json` (semua CI dan sub-analisis).
4. **Dashboard Streamlit** (`dashboard/app.py`): 7 halaman, setiap visual punya satu kalimat insight dengan angka dari hasil query.
5. **Verifikasi**: `make check-freeze` memastikan Fase 1-7 tidak berubah.

## Perintah Demo yang Bisa Disalin + Keluaran yang Diharapkan

### Menjalankan analisis
```bash
.venv\Scripts\python.exe -m etl.analyze_q1_q5
```
**Keluaran harapan (ringkas):** `Memuat dwh.fact_pengiriman: 96470 baris (seed=42)` lalu tabel 13 baris hasil dengan `kode_q`, `nilai_estimasi`, `p_value_holm`, `effect_size`. Contoh: `Q1_OVERALL ... 6.7731`, `Q3_CUACA_TERTILE ... 14.0214 ... 0.2541`.

### Menjalankan dashboard
```bash
streamlit run dashboard/app.py
```
**Keluaran harapan:** browser terbuka; halaman Ringkasan menampilkan Total Pesanan 96,470, Laju Keterlambatan 6.77%, Rata-rata Skor Ulasan 4.16, Keluhan 9.38%; halaman lain (Wilayah, Cuaca & Jarak, Ulasan, Kualitas Data, Modul Indonesia, Kesegaran Data) menampilkan chart dan tabel.

### Menjalankan check-freeze
```bash
make check-freeze
```
**Keluaran harapan:** `LULUS — 86 file beku identik, 21 tabel sesuai baseline`.

## 3 Pertanyaan yang Mungkin Diajukan Dosen Beserta Jawaban Berbasis Bukti

1. **Apakah cuaca terbukti menyebabkan keterlambatan?**
   - Jawaban: Tidak. Uji chi-square menunjukkan perbedaan laju telat antara tertile curah hujan (T3-T1 = 14.02 poin persen), tetapi **Cramér's V = 0.2541** (efek lemah) dan ini bersifat **asosiasi**, bukan kausal. Variabel pengganggu (jarak, wilayah, musim) ada. Kami juga menjalankan kontrol sederhana (state SP: V=0.1851; stratifikasi jarak: V 0.16-0.27) dan tetap memakai Holm-Bonferroni.

2. **Mengapa korelasi jarak vs delay negatif?**
   - Jawaban: Karena `delay_days = tanggal_tiba - tanggal_estimasi`. Banyak pesanan tiba *lebih cepat* dari estimasi (delay negatif), dan jarak jauh justru diberi estimasi lebih longgar, sehingga ρ(jarak vs delay_days) = **-0.18**. Sebaliknya ρ(jarak vs is_late) = **+0.07** menunjukkan keterlambatan (0/1) sedikit lebih tinggi pada jarak jauh — interpretasi harus hati-hati dan eksplisit tentang definisi variabel.

3. **Mengapa skor ulasan terlambat jauh lebih rendah?**
   - Jawaban: Rata-rata skor tepat waktu **4.29** (n=89.443) vs terlambat **2.27** (n=6.381), selisih **-2.02** poin; Mann-Whitney U signifikan dengan rank-biserial r = **-0.64** (efek besar). Ini mendukung Q4, tetapi tetap asosiasi — ulasan dipengaruhi faktor lain selain ketepatan waktu.

## Rencana B jika Demo Gagal
- Jika analisis Python gagal (mis. scipy belum terpasang): jalankan `pip install scipy numpy pandas` lalu ulangi; jika DB tidak terhubung, pastikan PostgreSQL aktif (port 5433) dan `psql`-nya dijalankan dari `sql/60_views.sql` terlebih dahulu.
- Jika dashboard gagal render: pastikan `plotly` dan `streamlit` ada (`pip install plotly streamlit`); jika view belum ada, apply `sql/60_views.sql` dulu. Debug cepat dengan Streamlit AppTest (menjalankan script di memori dan menampilkan elemen yang gagal).
- Jika check-freeze gagal: periksa `git diff --stat fase7-freeze`; pastikan hanya file yang diizinkan yang berubah (file baru + docs + Makefile), dan ulangi `git commit` tidak diperlukan untuk demo read-only.
