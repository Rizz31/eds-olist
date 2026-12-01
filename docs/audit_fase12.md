# Audit Kritis Fase 12 — Kepatuhan Brief, Konsistensi, dan Risiko

**Auditor:** AI reviewer (mode kritis, tanpa pelunakan)
**Tanggal:** 2 Desember 2026
**Objek:** seluruh repo `eds-olist` (Fase 1–11), database utama, replika
`eds_replika`, dan dokumen.
**Sikap:** temuan di bawah adalah **cacat yang harus dijawab**, bukan pujian.
Tidak ada nilai yang dinaikkan. Jika sebuah klaim tidak punya bukti, ditulis
`[BELUM TERVERIFIKASI]`.

---

## 0. Putusan Singkat

**Status: LAYAK DEMO, TIDAK LAYAK DIKLAIM SEBAGAI STUDI INDONESIA.**

Proyek ini secara teknis solid sebagai **kerangka EDS** dan berhasil
direplikasi. Namun ada tiga masalah yang tidak bisa ditutupi:
(1) data inti adalah Brasil (proxy), bukan Indonesia;
(2) seluruh hasil bersifat asosiatif dengan konfounder yang belum dikontrol
penuh, terutama pada Q3;
(3) beberapa bukti brief bersifat "ada filenya" tetapi tidak diuji pada
lingkungan bersih secara otomatis (U6, U9, U10, retensi).

Jika dosen bertanya "mana bukti ini berlaku untuk Indonesia?", jawaban jujur
adalah: **belum ada**, dan itu harus dikatakan.

---

## 1. Matriks Kepatuhan Brief

| # | Kebutuhan brief (interpretasi) | Bukti | Status | Catatan kritis |
|---|---|---|---|---|
| 1 | EDS end-to-end: ambil → simpan → transformasi → analisis → sajikan | pipeline + dashboard | **Terpenuhi** | dashboard hanya baca, tidak ada write-back |
| 2 | Minimal 2 sumber data berbeda | Olist CSV + Open-Meteo API | **Terpenuhi** | keduanya bukan data Indonesia |
| 3 | Pola ELT (bukan ETL) | staging TEXT → SQL transform | **Terpenuhi** | parsing berulang, performa bergantung indeks |
| 4 | Repository relasional + star schema | PostgreSQL 16, fact + 4 dim + bridge | **Terpenuhi** | bridge tanpa PK alami; hanya index |
| 5 | Data quality minimal 3 aspek | 16 rule, 5 aspek | **Terpenuhi** | aspek **accuracy** tidak ada (boleh, tapi lemah) |
| 6 | Hasil DQ tersimpan & dapat diaudit | `dwh.dq_hasil` 16 baris | **Terpenuhi** | baseline DQ dijalankan **sebelum** poller BMKG |
| 7 | Governance: owner, steward, akses, retensi, metadata | docs + role + 182 metadata | **Sebagian** | retensi hanya diuji 9 tabel staging, tidak otomatis; U8 via `SET ROLE`, bukan login nyata |
| 8 | Analisis 5 pertanyaan bisnis | Q1–Q5 + 13 hasil | **Terpenuhi** | Q3 paling rapuh (confounding musim) |
| 9 | Data tidak terstruktur (teks ulasan) | aturan kata kunci | **Terpenuhi** | recall 26,32%; Q5 adalah batas bawah |
| 10 | Near real-time / streaming | micro-batch 6×100 baris | **Sebagian** | bukan streaming; tidak ada exactly-once, retry, atau beban berkelanjutan |
| 11 | Modul Indonesia (BMKG) | 6 wilayah, 48 baris | **Sebagian** | **terpisah total** dari analisis Olist; hanya demo kesegaran |
| 12 | Deployment dari nol | replika `eds_replika` | **Terpenuhi** | menemukan 5 celah; sudah ditutup, tetapi bukti otomatisnya manual |
| 13 | Pengujian U1–U10 | 35 test + bukti manual | **Sebagian** | U1–U5 menguji **state DB**, bukan proses dari nol; U6/U9/U10 manual |
| 14 | Replikasi identik | `content_sha256` sama | **Terpenuhi** | hanya 1 replika, dataset sama, bukan uji independensi |
| 15 | Laporan 8 bab 20–30 halaman | 702 baris / 42 KB | **Sebagian** | jumlah halaman final `[BELUM TERVERIFIKASI]` |
| 16 | Demo 8–15 menit | runbook 12 menit | **Terpenuhi** | bergantung pada DB yang sudah terisi |
| 17 | Slide presentasi | outline 16 slide | **Sebagian** | tidak ada `.pptx` |
| 18 | Etika & atribusi | label proxy, atribusi 3 sumber | **Sebagian** | lisensi Olist `[BELUM TERVERIFIKASI]` |

**Skor kasar kepatuhan: 10 terpenuhi, 7 sebagian, 1 tidak ada (halaman final
belum dirender).** Tidak ada kebutuhan yang benar-benar "tidak dikerjakan",
tetapi tujuh "sebagian" itu adalah tempat dosen akan menyerang.

---

## 2. Temuan Kritis (diurutkan berdasarkan dampak)

### K-01 — Data Brasil sebagai proxy adalah kelemahan fundamental (Severity: TINGGI)

**Bukti:** seluruh fact berasal dari Olist; tidak ada satu pun transaksi
Indonesia. Modul BMKG hanya menyimpan prakiraan, tidak join ke transaksi.
**Dampak:** klaim "analisis risiko keterlambatan e-commerce Indonesia" tidak
dapat dipertahankan. Yang benar: "kerangka EDS yang diuji pada data Brasil".
**Perbaikan:** ganti dataset inti dengan data Indonesia yang sah (butuh akses
mitra), atau ubah judul/luaran menjadi "rancangan dan prototipe EDS" secara
eksplisit. Jangan menambah kata "Indonesia" pada hasil Q1–Q5.

### K-02 — Q3 (cuaca) belum mengontrol musim/bulan (Severity: TINGGI)

**Bukti:** T3 15,80% vs T1 1,78% (selisih 14,02 pp) tetapi Cramér's V hanya
0,2541. Kontrol yang ada: state SP (V=0,1851) dan stratifikasi jarak
(V=0,1643–0,2749). **Tidak ada kontrol bulan/tahun.**
**Dampak:** lonjakan 2018-03 (18,96%, n=7.003) bertepatan dengan curah hujan
tinggi; bisa jadi hubungan cuaca sebenarnya adalah efek periode. Tanpa month
fixed effect, klaim "cuaca berasosiasi" tetap bisa dipertahankan, tetapi
"cuaca menjelaskan keterlambatan" tidak.
**Perbaikan:** jalankan regresi logistik dengan dummy bulan/tahun, atau
stratifikasi per bulan; laporkan perubahan V. Ini pekerjaan 1–2 hari dan
seharusnya sudah ada sebelum sidang.

### K-03 — Recall klasifikasi keluhan 26,32% (Severity: TINGGI)

**Bukti:** `docs/verifikasi_fase5.md`, `hasil_evaluasi_keluhan.csv`.
**Dampak:** Q5 9,38% adalah **batas bawah**, bukan estimasi. Jika dosen
bertanya "berapa sebenarnya?", jawabannya tidak diketahui. Precision 100%
hanya berarti tidak ada false positive pada sampel, bukan akurasi populasi.
**Perbaikan:** perluas kamus kata kunci atau anotasi 300–500 ulasan, lalu
hitung ulang precision/recall dengan interval kepercayaan.

### K-04 — Baseline DQ tidak mencakup BMKG, lalu bukti U4 diambil terpisah (Severity: SEDANG–TINGGI)

**Bukti:** `dwh.dq_hasil` U4 = 0 baris karena DQ dijalankan sebelum poller;
setelah polling, `staging.bmkg_forecast_raw` 48 baris / 12 kunci / 36 duplikat.
**Dampak:** baseline freeze dan bukti U4 berasal dari waktu berbeda. Ini bukan
manipulasi, tetapi **tidak konsisten secara metodologis**.
**Perbaikan:** jalankan DQ ulang pada database sekali pakai setelah poller,
simpan sebagai baseline kedua (`dq_hasil_bmkg`), dan jelaskan perbedaannya.

### K-05 — Uji U1–U5 menguji keadaan, bukan proses (Severity: SEDANG–TINGGI)

**Bukti:** `tests/test_u*.py` membaca tabel yang sudah terisi di database
utama. Tidak ada test yang menjalankan `extract → load → transform` dari nol.
**Dampak:** jika logika ekstraksi/transformasi rusak tetapi data lama masih
benar, test tetap lulus. Replikasi U9 menutup sebagian celah ini, tetapi
dijalankan manual, bukan `pytest`.
**Perbaikan:** jadikan pipeline replika sebagai test bertanda (`@pytest.mark.slow`)
yang membuat database sementara; atau minimal skrip `scripts/verify_clean.py`
yang membandingkan hasil pipeline baru dengan fingerprint.

### K-06 — `check_freeze` hanya memeriksa jumlah baris untuk 20 tabel (Severity: SEDANG)

**Bukti:** `scripts/check_freeze.py` menghitung hash 86 file dan isi
`dwh.dq_hasil`, tetapi untuk tabel lain hanya `COUNT(*)`.
**Dampak:** data bisa diubah dengan jumlah baris sama dan freeze tetap
`LULUS`. Ini melemahkan klaim "fase 1–7 tidak berubah".
**Perbaikan:** tambahkan checksum agregat per tabel (mis. `md5(string_agg(...))`
atau hash kolom kunci) ke baseline. Perlu keputusan desain karena biayanya
besar pada 1,5 juta baris.

### K-07 — U8 tidak menguji autentikasi nyata (Severity: SEDANG)

**Bukti:** test memakai `SET LOCAL ROLE analyst_ro` dari koneksi `eds_admin`.
Role `analyst_ro` memang `rolcanlogin = true`, tetapi kata sandinya tidak diuji.
**Dampak:** izin objek terbukti, autentikasi tidak. Jika password salah/lemah,
governance tetap gagal dalam praktik.
**Perbaikan:** buat test koneksi terpisah dengan user `analyst_ro` dan password
dari secret; pastikan `pg_hba` mendukung `scram-sha-256`.

### K-08 — Simulasi near real-time terlalu kecil untuk disebut prototipe operasional (Severity: SEDANG)

**Bukti:** 6 batch × 100 baris = 600 baris; tidak ada kegagalan, retry,
backpressure, atau jadwal berkelanjutan yang diuji.
**Dampak:** ini **demo** micro-batch, bukan sistem near real-time. Label
"SIMULASI" sudah benar, tetapi judul bab bisa menyesatkan.
**Perbaikan:** tambahkan skenario kegagalan (DB mati saat batch), uji retry,
dan jalankan minimal 1 jam dengan 3.600 baris; ukur lag.

### K-09 — Modul BMKG tidak terintegrasi ke analisis (Severity: SEDANG)

**Bukti:** `staging.bmkg_forecast_raw` tidak dipakai Q1–Q5; tidak ada fact
Indonesia.
**Dampak:** nilai tambah "adaptasi Indonesia" hanya sebatas ingestion. Dosen
bisa mengatakan ini "tempelan".
**Perbaikan:** buat satu analisis kecil (mis. kesegaran prakiraan vs jadwal
pengiriman fiktif) atau nyatakan jelas sebagai "bukti kelayakan ingestion",
bukan analisis.

### K-10 — Metadata 182 kolom belum tentu lengkap dan akurat (Severity: SEDANG)

**Bukti:** `dwh.meta_katalog` 182 baris dihasilkan `sql/51_metadata_catalog.sql`.
**Dampak:** metadata yang salah lebih berbahaya daripada tidak ada. Belum ada
test yang memastikan setiap kolom `dwh.*` punya entri dan deskripsinya cocok.
**Perbaikan:** tambahkan test: `count(kolom dwh) = count(meta_katalog)` dan
validasi tipe/deskripsi tidak kosong.

### K-11 — Timezone: timestamp São Paulo disimpan seolah UTC (Severity: SEDANG)

**Bukti:** ringkasan pengujian menyebut 254/15.795 ketidakcocokan bila memakai
`::date` biasa; perbandingan harus `AT TIME ZONE 'America/Sao_Paulo'`.
**Dampak:** definisi tanggal rawan salah untuk analis berikutnya. Ini adalah
**utang teknis** yang bisa menghasilkan angka berbeda di query baru.
**Perbaikan:** simpan UTC sebenarnya + kolom zona, atau dokumentasikan helper
`tanggal_lokal()` dan larang `::date` langsung di view.

### K-12 — Retensi dan klasifikasi baru di atas kertas (Severity: SEDANG)

**Bukti:** retensi diuji pada 9 tabel staging Olist di database terpisah;
tidak ada job otomatis; `weather_raw` dan `bmkg_forecast_raw` tidak diuji.
**Dampak:** brief governance "retensi" hanya terpenuhi secara prosedur manual.
**Perbaikan:** buat `scripts/retensi.py` idempoten + jadwal; uji di replika.

### K-13 — Lisensi Olist belum terverifikasi (Severity: SEDANG)

**Bukti:** README/laporan menandai `[BELUM TERVERIFIKASI]`; sumber sekunder
menyebut CC BY-NC-SA 4.0.
**Dampak:** jika proyek dipublikasikan, status lisensi harus jelas. Untuk
tugas akademik biasanya aman, tetapi jangan mengklaim lisensi.
**Perbaikan:** verifikasi halaman Kaggle saat sidang dan cantumkan kutipan.

### K-14 — Repo bergantung pada dataset yang tidak di-commit (Severity: RENDAH–SEDANG)

**Bukti:** `.gitignore` mengecualikan 9 CSV (±126 MB); README meminta unduh
manual.
**Dampak:** replikasi gagal jika Kaggle berubah atau tidak tersedia. Checksum
membantu mendeteksi, bukan mencegah.
**Perbaikan:** sediakan mirror internal atau lampirkan dataset pada media
terpisah untuk dosen.

### K-15 — Dokumen dan artefak mengandung klaim yang mudah basi (Severity: RENDAH)

**Bukti:** README menulis "35 test", runbook menulis hash tertentu, laporan
menulis "8.37s". Jika kode berubah, angka ini usang.
**Dampak:** dosen bisa menemukan ketidakcocokan kecil yang merusak kredibilitas.
**Perbaikan:** ganti angka hardcode dengan rujukan ke file hasil
(`docs/validitas_fase10.md`) atau hasilkan otomatis.

### K-16 — Tidak ada `.pptx` dan tangkapan layar (Severity: RENDAH)

**Bukti:** `docs/outline_slide.md` hanya outline; `docs/bukti/` tidak ada.
**Dampak:** presentasi harus dibuat ulang; risiko waktu.
**Perbaikan:** buat 16 slide dari outline dan simpan tangkapan layar dashboard.

### K-17 — `dq_sebelum_sesudah.csv` tidak diregenerasi otomatis (Severity: RENDAH)

**Bukti:** file adalah artefak Fase 6; `dq/run_dq_safe.py` hanya menulis tabel.
**Dampak:** pembaca bisa mengira file itu hasil run terbaru.
**Perbaikan:** tambahkan ekspor CSV di `run_dq_safe` atau beri nama bertanggal.

### K-18 — Klaim "near real-time" pada judul brief berpotensi disalahartikan (Severity: RENDAH)

**Bukti:** tidak ada streaming, broker, atau event time.
**Dampak:** sudah dimitigasi dengan label micro-batch/simulasi, tetapi judul
tetap bisa memicu pertanyaan.
**Perbaikan:** pertahankan istilah "near real-time (micro-batch)" di semua
dokumen; jangan pernah menulis "streaming".

---

## 3. Audit Konsistensi Angka

Angka diuji silang antara laporan, dashboard, dan ekspor:

| Angka | Laporan | DB/ekspor | Status |
|---|---:|---:|---|
| Fact | 96.470 | 96.470 | Konsisten |
| Terlambat | 6.534 (6,77%) | 6.534 (6,7731%) | Konsisten (pembulatan) |
| AL | 21,41% | 21,4106% | Konsisten |
| Puncak 2018-03 | 18,96% | 18,9633% | Konsisten |
| Q3 selisih | 14,02 pp | 14,0214 | Konsisten |
| Cramér V | 0,2541 | 0,2541 | Konsisten |
| Q4 selisih | −2,02 | −2,0194 | Konsisten |
| Q5 | 9,38% | 9,3843% | Konsisten |
| Ulasan tanpa komentar | 58,71% | 58.256/99.224 | Konsisten |

**Tidak ditemukan** angka yang berbeda antara laporan dan database. Namun
laporan membulatkan tanpa always menyebut jumlah desimal; ini bisa dianggap
ketidaktepatan kecil. Rekomendasi: tambahkan catatan pembulatan di awal Bab 5.

---

## 4. Audit Bukti (Kuat vs Lemah)

### Bukti kuat
- 35 test otomatis lulus, termasuk regresi freeze.
- Checksum dataset dan snapshot cuaca.
- Replikasi container terpisah dengan `content_sha256` identik.
- DQ tersimpan dan dapat di-query ulang.
- Dashboard 7 halaman dirender tanpa exception (AppTest).

### Bukti lemah / mudah dipatahkan
- U6, U9, U10 adalah prosedur manual, bukan test otomatis.
- U1–U5 menguji keadaan DB, bukan pipeline dari nol.
- Q3 tanpa kontrol musim.
- Q5 dengan recall 26%.
- Retensi dan klasifikasi sebagian di atas kertas.
- Tidak ada bukti visual dashboard di repo.
- Lisensi Olist belum jelas.

---

## 5. Prioritas Perbaikan

### P0 — wajib sebelum sidang (maksimal 1–2 hari)
1. **Perbaiki framing judul/laporan**: tegaskan "kerangka EDS diuji pada data
   Brasil (proxy)", bukan "analisis Indonesia". (K-01)
2. **Tambahkan kontrol bulan pada Q3** atau turunkan klaim menjadi "asosiasi
   tanpa kontrol musim". (K-02)
3. **Siapkan jawaban jujur** untuk recall 26,32% dan arti "batas bawah". (K-03)
4. **Render laporan ke PDF** dan cek jumlah halaman 20–30. (K-15)

### P1 — wajib untuk nilai tinggi (3–5 hari)
5. Jadikan U9 sebagai skrip yang dapat dijalankan ulang + catat waktu.
6. Tambahkan checksum agregat beberapa tabel inti ke `check_freeze` (K-06).
7. Uji login nyata `analyst_ro` + password (K-07).
8. Buat `scripts/retensi.py` dan uji di replika (K-12).
9. Regenerasi `dq_sebelum_sesudah.csv` atau beri label tanggal (K-17).

### P2 — nilai tambah (1–2 minggu)
10. Integrasikan BMKG ke satu analisis kecil atau nyatakan sebagai ingestion
    proof (K-09).
11. Perluas anotasi keluhan 300–500 baris (K-03).
12. Uji simulasi 1 jam + skenario kegagalan (K-08).
13. Buat `.pptx` dan tangkapan layar (K-16).
14. Verifikasi lisensi Olist (K-13).

---

## 6. Pertanyaan Sidang yang Paling Berbahaya (dan Jawaban Jujur)

1. **"Di mana analisis untuk Indonesia?"**
   → Tidak ada. Yang ada adalah kerangka EDS + ingestion BMKG. Data inti Brasil
   adalah proxy. Jangan mengelak.
2. **"Kenapa Q3 percaya pada cuaca padahal V hanya 0,25?"**
   → Kami tidak mengklaim kausalitas; kami melaporkan asosiasi lemah. Kontrol
   musim belum dilakukan — ini keterbatasan yang kami akui.
3. **"Kalau recall 26%, kenapa Q5 9,38%?"**
   → Itu batas bawah dari kata kunci konservatif; angka sebenarnya lebih tinggi,
   tetapi tidak diketahui tanpa anotasi lebih besar.
4. **"Apakah freeze benar-benar menjaga data?"**
   → File dan DQ di-hash; 20 tabel lain hanya dicek jumlah barisnya. Ini
   keterbatasan yang kami ketahui (K-06).
5. **"Apa yang terjadi jika DB mati saat batch?"**
   → Simulator belum menguji itu; hanya demo 6 batch. Retry belum diuji (K-08).

---

## 7. Kesimpulan Audit

Proyek ini **bukan tipuan**: pipeline berjalan, angka konsisten, replikasi
identik, dan batasan ditulis. Tetapi ia **belum layak disebut studi kasus
Indonesia** dan **belum cukup kuat untuk klaim kausal**. Nilai tertinggi akan
didapat jika mahasiswa:
(a) berhenti menonjolkan "Indonesia" pada hasil,
(b) menambahkan kontrol musim pada Q3,
(c) mengakui recall Q5 sebagai batas bawah,
(d) merender laporan dan menyiapkan slide.

Tanpa (a)–(d), dosen yang kritis akan berhenti di pertanyaan pertama dan seluruh
kredibilitas angka lain ikut dipertanyakan. Dengan (a)–(d), proyek ini adalah
**kerangka EDS yang jujur, teruji, dan dapat direplikasi** — dan itu sudah
cukup kuat untuk nilai yang baik.

**Putusan akhir: LULUS BERSYARAT.** Syarat: P0 dikerjakan dan klaim
"Indonesia" pada hasil dicabut atau diberi label proxy yang sangat jelas.
