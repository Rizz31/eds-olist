# 12 Pertanyaan Tersulit Dosen + Jawaban Berbasis Bukti

> Aturan menjawab: sebut angka, sebut file/tabel sumbernya, lalu sebut
> keterbatasannya. Jangan pernah mengklaim sebab-akibat.

---

### 1. "Data Brasil kok dipakai untuk organisasi Indonesia. Ini relevan?"

**Jawab:** Tidak secara langsung — dan saya menyatakannya sebagai **proxy**.
Alasannya: dataset pengiriman Indonesia yang terbuka, asli, dan bertanggal tidak
tersedia. Yang saya kontribusikan adalah **kerangka EDS yang dapat ditukar
datanya**: skema `staging`/`dwh`, 16 rule DQ, governance, dashboard, dan modul
BMKG yang terpisah. Modul BMKG membuktikan adaptasi ke sumber Indonesia
(6 wilayah adm4, polling per jam, atribusi BMKG).
**Bukti:** `README.md` bagian pernyataan jujur; `docs/verifikasi_fase0.md`;
`staging.bmkg_forecast_raw` 48 baris/12 kunci.

---

### 2. "Chi-square cuaca signifikan. Berarti cuaca menyebabkan keterlambatan?"

**Jawab:** Tidak. Uji chi-square dengan n = 96.284 hampir selalu signifikan.
Ukuran efeknya **Cramér's V = 0,2541** (lemah). Setelah dikontrol state SP,
V = 0,1851; setelah distratifikasi jarak, V = 0,1643–0,2749. Arah asosiasi tetap
ada (T3 15,80% vs T1 1,78%, selisih 14,02 poin persen), tetapi variabel pengganggu
(musim, jarak, kapasitas kurir, kebijakan estimasi) tidak dikontrol penuh.
**Bukti:** `data/export/hasil_analisis.csv` baris Q3_*; `docs/validitas_fase9.md`.

---

### 3. "Korelasi jarak vs delay_days negatif (−0,18), tapi jarak vs is_late positif (+0,07). Kontradiktif?"

**Jawab:** Tidak, karena variabelnya berbeda. `delay_days = tiba − estimasi`;
nilai negatif berarti lebih cepat dari estimasi. Estimasi untuk jarak jauh
dibuat lebih longgar, sehingga delay_days bisa lebih negatif. Sebaliknya
`is_late` (0/1) sedikit meningkat pada jarak jauh: dari 4,42% (<50 km) menjadi
10,44% (≥1000 km). Keduanya asosiasi lemah dan tidak saling membatalkan.
**Bukti:** `vw_q2_jarak_bins`, Q2_JARAK_DELAY_DAYS, Q2_JARAK_IS_LATE.

---

### 4. "Data quality-nya cuma laporan atau benar-benar mengubah data?"

**Jawab:** Hasil DQ tersimpan di `dwh.dq_hasil` (16 baris, 5 aspek) dan
menunjukkan tindakan. Contoh: C1 menemukan 8 tanggal tiba kosong (FAIL);
V2 menemukan 166 tanggal serah kurir lebih awal dari pembelian (FAIL). Baris
bermasalah **dikeluarkan dari analisis durasi**, bukan dihapus dari staging —
sehingga dapat diaudit. C2 (58.256 komentar kosong, 58,71%) adalah karakteristik
data, bukan kegagalan. U1 (ZIP ganda) turun dari 94,48% menjadi 0% setelah
deduplikasi dua tahap.
**Bukti:** `dwh.dq_hasil`, `docs/validitas_fase6.md`, `dq_sebelum_sesudah.csv`.

---

### 5. "Saya harus dapat hasil yang sama. Bagaimana jaminannya?"

**Jawab:** Tiga lapis: (1) dataset divalidasi SHA-256 terhadap `CHECKSUMS.txt`
dan manifest sebelum dimuat; (2) cuaca memakai snapshot beku dengan checksum
`7b3df245...` dan 0 request API; (3) analisis memakai seed 42 dan bootstrap
1000×, sehingga `hasil_analisis.csv` identik byte-per-byte saat dijalankan ulang.
Replikasi di container terpisah menghasilkan `content_sha256` yang sama
(`cd9b531d...`). **Keterbatasan jujur:** checksum mentah `dwh.dq_hasil` tidak
akan sama antar-run karena memuat `run_id` UUID, `checked_at`, dan pada rule T3
memuat waktu pengukuran (`latest_snapshot`, `age_hours`). Perbandingan memakai
hash stabil yang membuang field waktu itu; nilai mentahnya tetap dilaporkan.
Ini tercatat di `docs/validitas_fase10.md` dan `docs/audit_fase12.md`.
**Bukti:** `scripts/export_fingerprint.py`, `data/export/replication/fingerprint.json`,
`docs/validitas_fase10.md`.

---

### 6. "Kenapa hanya 96.470 dari 99.441 pesanan yang masuk fact?"

**Jawab:** Fact hanya memuat pesanan `delivered` yang memiliki
`order_delivered_customer_date` **dan** `order_estimated_delivery_date`.
Sisanya 2.971 pesanan: status bukan delivered, dibatalkan, atau tanggal tiba
kosong. Ini keputusan definisi, bukan data hilang diam-diam; jumlahnya dapat
direkonsiliasi dari staging.
**Bukti:** query U4 di `tests/test_u4_transform.py`;
`dwh.fact_pengiriman` 96.470; `staging.olist_orders` 99.441.

---

### 7. "Ulasan Portugis dianalisis pakai model bahasa?"

**Jawab:** Tidak. Skor 1–5 adalah ukuran kepuasan utama. Teks hanya diproses
dengan aturan kata kunci Portugis yang saya verifikasi manual pada sampel:
precision 100%, recall 26,32% (konservatif — lebih baik melewatkan keluhan
daripada salah menuduh). Hasilnya 9,38% dari 38.948 komentar terklasifikasi
mengandung keluhan pengiriman. Tidak ada klaim model bahasa.
**Bukti:** `docs/verifikasi_fase5.md`, `hasil_evaluasi_keluhan.csv`,
`vw_q5_keluhan_wilayah`.

---

### 8. "Apa bedanya 'near real-time' di sini dengan streaming?"

**Jawab:** Ini **micro-batch replay**, bukan streaming. Simulator membaca
pesanan berurutan berdasarkan `order_purchase_timestamp`, mengambil 100 baris
per interval, dan menulis ke skema `live` (bukan `dwh`). Setiap baris diberi
`is_simulation = TRUE` dan `batch_id`. Demo 6 batch = 600 baris. Tidak ada
message broker, tidak ada exactly-once, tidak ada event time window.
**Bukti:** `live.replay_batch_log` (6 batch, 100 baris/batch), `log/replay_simulator.log`.

---

### 9. "Governance hanya dokumen, bukan implementasi?"

**Jawab:** Ada implementasi yang diuji: role `analyst_ro` hanya SELECT;
percobaan INSERT ditolak `permission denied` (U8, 5 pernyataan diuji). Metadata
`dwh.meta_katalog` 182 kolom; retensi diuji di database terpisah (dry-run 9 baris,
apply 9, apply kedua 0). Ada data owner/steward, klasifikasi, dan atribusi tiga
sumber.
**Bukti:** `sql/50_roles.sql`, `sql/55_grants_live.sql`, `tests/test_u8_akses.py`,
`docs/governance.md`.

---

### 10. "Apa kelemahan terbesar proyek ini?"

**Jawab:** (1) Data Brasil sebagai proxy — tidak bisa diklaim mewakili Indonesia;
(2) semua hasil asosiasi, bukan kausal; (3) efek cuaca lemah (V≈0,25);
(4) klasifikasi keluhan recall rendah (26,32%) sehingga proporsi 9,38% adalah
batas bawah; (5) DQ mentah tidak reproducible karena memuat `run_id`,
`checked_at`, dan waktu pengukuran T3; (6) pipeline dari nol sempat gagal karena
`etl/transform.py`, `seed_dims`, ekstensi `unaccent`, indeks staging, dan
langkah klasifikasi keluhan tidak ada — semuanya sudah ditambahkan dan diuji,
tetapi baru ditemukan pada Fase 10. Tidak ada klaim berlebihan pada laporan.
**Bukti:** `docs/audit_fase12.md` bagian risiko tersisa;
`docs/validitas_fase10.md` bagian 4.

---

### 11. "Kenapa proporsi keluhan 9,38%, padahal 58,71% ulasan tanpa komentar?"

**Jawab:** Dua denominator berbeda. C2 menghitung seluruh 99.224 ulasan
(58.256 tanpa komentar). Q5 hanya menghitung 38.948 komentar yang berhasil
diklasifikasikan sebagai keluhan/bukan. Jadi 9,38% = 3.655/38.948, bukan
3.655/99.224. Keduanya dilaporkan agar tidak menyesatkan.
**Bukti:** `vw_q5_keluhan_wilayah`, `vw_ringkasan_eksekutif`.

---

### 12. "Mengapa tidak ada aspek Accuracy pada DQ? Brief minta minimal 3 aspek."

**Jawab:** Brief meminta **minimal 3 dari 6**; proyek memakai 5 aspek:
completeness, uniqueness, validity, consistency, timeliness. Accuracy tidak
diklaim karena tidak ada ground truth independen untuk "tanggal tiba seharusnya";
mengklaim accuracy akan menyesatkan. Validitas format dan konsistensi tanggal
dipakai sebagai proksi yang dapat diaudit. Ini keputusan yang dinyatakan, bukan
kelalaian.
**Bukti:** `dq/rules.yml` (16 rule), `docs/validitas_fase6.md`.
