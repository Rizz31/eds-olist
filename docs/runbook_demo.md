# Runbook Demo — 12 Menit (8–15 menit)

Target audiens: dosen penguji. Tujuan: membuktikan pipeline ELT berjalan, hasil
Q1–Q5 nyata, DQ terukur, governance terbukti, near real-time dan modul Indonesia
bekerja, serta replikasi identik.

**Persiapan 10 menit sebelum demo (jangan ditampilkan):**

```powershell
docker compose up -d
.\.venv\Scripts\Activate.ps1
python scripts/check_freeze.py          # harus LULUS
python -m pytest -q                     # harus 35 passed
python -m streamlit run dashboard/app.py --server.port 8501
```

Buka tab: (1) terminal, (2) dashboard http://localhost:8501, (3) folder
`docs/laporan/`. Siapkan rekaman cadangan: tangkapan layar dashboard yang
disimpan sendiri di `docs/bukti/` (folder ini tidak di-commit) bila
jaringan/DB bermasalah.

---

## Menit 0:00–1:00 — Judul, konteks, dan kejujuran data

**Katakan:**
> "Proyek ini EDS untuk risiko keterlambatan pengiriman e-commerce. Dataset inti
> Olist Brasil saya pakai sebagai **proxy** karena data pengiriman Indonesia yang
> terbuka, asli, dan bertanggal tidak ditemukan. Semua hasil adalah **asosiasi**,
> bukan sebab-akibat. Simulasi disebut **near real-time / micro-batch**, bukan
> streaming."

**Tunjukkan:** `README.md` bagian pernyataan jujur + diagram arsitektur.

**Rencana B:** buka slide arsitektur.

---

## Menit 1:00–2:30 — Arsitektur dan alur ELT

**Perintah:**
```powershell
Get-Content README.md -TotalCount 40
```

**Katakan:**
> "Alurnya ELT: CSV dan snapshot cuaca dimuat mentah ke `staging` sebagai TEXT,
> lalu ditransformasi dengan SQL ke `dwh` star schema. Ada tiga skema: staging,
> dwh, dan live untuk simulasi. Data quality 16 rule, 5 aspek."

**Tunjukkan:** `docs/lineage.md`, `erd.md`.

**Rencana B:** gambar arsitektur di laporan Bab 3.

---

## Menit 2:30–4:00 — Extract + load (U1, U3)

**Perintah:**
```powershell
python -m etl.extract_csv
python -m etl.load_staging
```

**Keluaran yang diharapkan:**
- `Total baris sumber: 1550922`
- `LOADED | olist_orders | 99441 baris`
- `TRANSAKSI BERHASIL`

**Katakan:**
> "Sembilan CSV divalidasi header, jumlah kolom, jumlah baris, dan SHA-256
> terhadap manifest sebelum dimuat. Pemuatan memakai COPY dan tepat 1.550.922
> baris. Kalau checksum berubah, proses berhenti."

**Verifikasi cepat:**
```powershell
$env:PGPASSWORD='postgres'
psql -h localhost -p 5433 -U eds_admin -d eds_olist -c "select count(*) from staging.olist_orders;"
```
Harapan: `99441`.

**Rencana B:** tunjukkan `log/load_staging.log` dan tabel bukti U1/U3.

---

## Menit 4:00–5:15 — Transformasi ke star schema (U4)

**Perintah:**
```powershell
python -m etl.transform
```

**Keluaran yang diharapkan:**
```
dwh.fact_pengiriman           : 96470
dwh.bridge_pengiriman_produk  : 110189
dwh.dim_tanggal               : 800
dwh.meta_katalog              : 182
```

**Katakan:**
> "Hanya pesanan berstatus delivered yang punya tanggal tiba dan estimasi yang
> masuk fact: 96.470. Grain-nya satu baris per order_id. Delay dihitung dalam
> zona waktu Sao Paulo. Transformasi menghapus fact lama lalu mengisi ulang,
> jadi idempoten. Setelah itu `sql/60_apply_keluhan_fase5.sql` mengisi kolom
> keluhan dari teks ulasan — tanpa langkah ini Q5 akan kosong."

**Rencana B:** query `select count(*), count(distinct order_id) from dwh.fact_pengiriman;`.

---

## Menit 5:15–6:30 — Data quality (U5)

**Perintah:**
```powershell
python -m dq.run_dq_safe
psql -h localhost -p 5433 -U eds_admin -d eds_olist -c "select rule_code, details->>'aspect', status, records_failed from dwh.dq_hasil order by rule_code;"
```

**Katakan:**
> "Ada 16 rule dan 5 aspek: completeness, uniqueness, validity, consistency,
> timeliness. Contoh temuan: 58.256 dari 99.224 ulasan tidak punya komentar
> (58,71%) — itu wajar, bukan error. C1 dan V2 berstatus FAIL karena 8 tanggal
> tiba kosong dan 166 tanggal serah kurir lebih awal dari pembelian; baris itu
> dikeluarkan dari analisis durasi, bukan dihapus diam-diam."

**Angka yang disebut:** 16 rule, 5 aspek, 6.534 terlambat (6,77%).

**Rencana B:** tabel DQ di laporan Bab 6.

---

## Menit 6:30–7:30 — Governance dan hak akses (U8)

**Perintah:**
```powershell
psql -h localhost -p 5433 -U eds_admin -d eds_olist -c "set role analyst_ro; select count(*) from dwh.fact_pengiriman;"
psql -h localhost -p 5433 -U eds_admin -d eds_olist -c "set role analyst_ro; insert into dwh.fact_pengiriman(order_id) values('demo');"
```

**Keluaran yang diharapkan:**
- SELECT berhasil: `96470`
- INSERT gagal: `ERROR: permission denied for table fact_pengiriman`

**Katakan:**
> "Least privilege: analyst_ro hanya SELECT. Ada data owner, steward, retensi,
> klasifikasi, metadata 182 kolom, dan atribusi Olist/Open-Meteo/BMKG."

**Rencana B:** `docs/governance.md` + keluaran pytest U8.

---

## Menit 7:30–9:00 — Dashboard Q1–Q5

**Tunjukkan dashboard (bukan terminal):**
1. **Ringkasan** — 96.470 pesanan, 6.534 terlambat (6,77%), skor 4,16, delay −11,88 hari.
2. **Wilayah** — AL 21,41% tertinggi; SP 4,49%.
3. **Cuaca & Jarak** — T3 15,80% vs T1 1,78% (+14,02 poin persen), Cramér V 0,2541 (lemah); ρ jarak vs is_late +0,0697.
4. **Ulasan** — skor tepat waktu 4,29 vs terlambat 2,27; selisih −2,02; r = −0,64.
5. **Kualitas Data** — 16 rule.

**Katakan:**
> "Setiap grafik punya satu kalimat insight yang angkanya persis dari view/tabel
> hasil. Saya tidak menyimpulkan kausalitas. Efek cuaca lemah walau chi-square
> signifikan karena n besar."

**Rencana B:** jalankan `.\.venv\Scripts\python.exe -m pytest tests/test_u7_dashboard.py -q`
(bukti 7 halaman render) atau tampilkan tangkapan layar yang sudah disiapkan.

---

## Menit 9:00–10:15 — Near real-time + modul Indonesia (U6, U10)

**Perintah:**
```powershell
python -m etl.replay_simulator --batch-size 100 --interval 5 --cycles 3
python -m etl.bmkg_poller --mode reproducible --cycles 1 --report-u4
```

**Keluaran yang diharapkan:**
- `[SIMULASI] Siklus 3 | batch_id=... | inserted=100 | total_live=900`
- `Siklus BMKG 1/1 selesai | status=OK | inserted=6`
- Laporan U4: 48 baris, 12 kunci unik, 36 duplikat.

**Katakan:**
> "Simulator menulis ke skema live, bukan dwh, dan diberi label SIMULASI.
> Poller BMKG menyimpan payload utuh plus fetched_at dan analysis_date; karena
> BMKG update 2x sehari, duplikat adm4+analysis_date memang diharapkan dan
> dihitung sebagai U4."

**Verifikasi:**
```powershell
psql -h localhost -p 5433 -U eds_admin -d eds_olist -c "select count(*), count(distinct (adm4, analysis_date)) from staging.bmkg_forecast_raw;"
```
Harapan saat demo: bertambah; 12 kunci unik, sisanya duplikat.

**Rencana B:** log `log/replay_simulator.log` dan `log/bmkg_poller.log`.

---

## Menit 10:15–11:15 — Replikasi dan pengujian (U9)

**Perintah:**
```powershell
python -m pytest -q
python scripts/check_freeze.py
python scripts/export_fingerprint.py
```

**Keluaran yang diharapkan:**
- `35 passed`
- `LULUS ... 86 file beku identik ... dwh.dq_hasil=16 baris`
- `content_sha256 : cd9b531d9f1b...` (sama dengan replika)

**Katakan:**
> "Replikasi dijalankan di container dan database terpisah (`eds_replika`,
> port 5434, bind mount di drive lain). Volume utama tidak disentuh. Checksum
> konten sama; checksum mentah DQ berbeda hanya karena `run_id`, `checked_at`,
> dan waktu pengukuran T3 (`latest_snapshot`, `age_hours`), jadi saya
> bandingkan versi stabil — ini keterbatasan yang saya nyatakan terbuka."

**Rencana B:** `data/export/replication/fingerprint.json` + tabel U9.

---

## Menit 11:15–12:00 — Manfaat, keterbatasan, penutup

**Katakan:**
> "Manfaat: prioritas intervensi ada pada state AL/MA/SE dan periode Nov 2017–
> Mar 2018; jarak jauh dan curah hujan tinggi berasosiasi dengan keterlambatan;
> ulasan terlambat turun 2,02 poin. Keterbatasan: data Brasil (proxy), asosiasi
> bukan kausal, efek cuaca lemah, ulasan Portugis diproses dengan kata kunci
> (recall 26,32%, precision 100%), dan DQ checksum baseline memuat timestamp
> sehingga tidak identik mentah antar-run."

**Tutup:** tunjukkan `docs/qa_dosen.md` dan `docs/audit_fase12.md` sebagai bukti
kesiapan menjawab.

---

## Daftar perintah ringkas (salin-tempel)

```powershell
docker compose up -d
.\.venv\Scripts\Activate.ps1
python scripts/check_freeze.py
python -m pytest -q
python -m etl.extract_csv
python -m etl.load_staging
python -m etl.transform
python scripts/apply_sql.py sql/60_apply_keluhan_fase5.sql
python -m dq.run_dq_safe
python -m etl.replay_simulator --batch-size 100 --interval 5 --cycles 3
python -m etl.bmkg_poller --mode reproducible --cycles 1 --report-u4
python -m etl.analyze_q1_q5
python -m streamlit run dashboard/app.py --server.port 8501
```
