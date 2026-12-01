# Validitas Fase 9 — Analisis Q1-Q5 & Dashboard

## Tujuan
Menjawab Q1–Q5 dengan uji statistik yang jujur (asosiasi, bukan sebab-akibat), membuat view read-only untuk tiap visual, dan menampilkan hasilnya pada dashboard Streamlit. Semua pembacaan dari `dwh.*` dan `live.*` bersifat read-only; tidak ada perubahan data.

## Perintah yang Dijalankan
```powershell
# 1. Terapkan views analitik (idempoten, CREATE OR REPLACE)
psql -h localhost -p 5433 -U eds_admin -d eds_olist -f sql/60_views.sql

# 2. Jalankan analisis statistik Q1-Q5 (seed=42, bootstrap 1000x, Holm-Bonferroni)
.\.venv\Scripts\python.exe -m etl.analyze_q1_q5

# 3. Jalankan dashboard (headless untuk uji)
python -m streamlit run dashboard/app.py --server.headless true --server.port 8515
```

## File Keluaran
- [sql/60_views.sql](file:///c:/Users/USER/Desktop/Proyek_Enterprise_Data_System/sql/60_views.sql) (283 baris, CREATE OR REPLACE 12 view)
- [etl/analyze_q1_q5.py](file:///c:/Users/USER/Desktop/Proyek_Enterprise_Data_System/etl/analyze_q1_q5.py) (519 baris)
- [dashboard/app.py](file:///c:/Users/USER/Desktop/Proyek_Enterprise_Data_System/dashboard/app.py) (halaman Ringkasan, Wilayah, Cuaca & Jarak, Ulasan, Kualitas Data, Modul Indonesia, Kesegaran Data)
- [data/export/hasil_analisis.csv](file:///c:/Users/USER/Desktop/Proyek_Enterprise_Data_System/data/export/hasil_analisis.csv) (13 baris hasil, 12 kolom)
- [data/export/hasil_analisis_detail.json](file:///c:/Users/USER/Desktop/Proyek_Enterprise_Data_System/data/export/hasil_analisis_detail.json)

## Bukti (Keluaran Ringkas & Jumlah Baris)

### 1. Jumlah baris tiap view (semua terisi dari query)
```
dwh.vw_ringkasan_eksekutif: 1 row
dwh.vw_q1_keterlambatan_bulanan: 23 row
dwh.vw_q1_keterlambatan_wilayah: 27 row
dwh.vw_q1_keterlambatan_penjual: 2959 row
dwh.vw_q2_jarak_bins: 5 row
dwh.vw_q3_cuaca_tertile: 3 row
dwh.vw_q4_skor_ulasan: 2 row
dwh.vw_q5_keluhan_wilayah: 27 row
dwh.vw_dq_ringkasan: 16 row
live.vw_kesegaran_data: 1 row
live.vw_bmkg_u4_summary: 12 row
live.vw_bmkg_prakiraan_terbaru: 125 row
```

### 2. Hasil analisis statistik (dari `hasil_analisis.csv`, seed=42)
| Kode | Estimasi | CI95 | Uji | p_holm | Efek |
|---|---|---|---|---|---|
| Q1_OVERALL | 6.7731% telat | [6.6176, 6.9493] | bootstrap | — | 6534/96470 |
| Q1_BULAN_PUNCAK | 2018-03: 18.9633% | — | agregasi ≥100 | — | 1328/7003 |
| Q1_WILAYAH_TERTINGGI | AL: 21.4106% | [17.38, 25.44] | bootstrap | — | 85/397 |
| Q1_PENJUAL_TERTINGGI | ad781527: 33.33% | — | agregasi ≥30 | — | 12/36 |
| Q2_JARAK_DELAY_DAYS | ρ=-0.1795 | [-0.1855, -0.1732] | Spearman | ≈0 | ρ=-0.1795 |
| Q2_JARAK_IS_LATE | ρ=0.0697 | [0.0635, 0.0756] | Spearman | 6.11e-103 | ρ=0.0697 |
| Q3_CUACA_TERTILE | diff 14.0214 pp | [13.60, 14.46] | chi-sq | ≈0 | Cramér V=0.2541 |
| Q3_KONTROL_STATE_SP | diff 9.8972 pp | — | chi-sq SP | 5.04e-301 | V=0.1851 |
| Q4_SKOR_ULASAN | diff -2.0194 | [-2.06, -1.98] | Mann-Whitney U | ≈0 | rank-biserial r=-0.6378 |
| Q5_KELUHAN_OVERALL | 9.3843% | [9.09, 9.65] | bootstrap | — | 3655/38948 |
| Q3_KONTROL_JARAK_1 (<200km) | 10.29 pp | — | chi-sq | 3.24e-144 | V=0.1643 |
| Q3_KONTROL_JARAK_2 (200-500km) | 14.78 pp | — | chi-sq | ≈0 | V=0.2749 |
| Q3_KONTROL_JARAK_3 (≥500km) | 15.06 pp | — | chi-sq | ≈0 | V=0.2572 |

Angka penting: **total 96.470 pesanan** di `dwh.fact_pengiriman`; Q4 mean skor tepat waktu **4.290** (n=89.443) vs terlambat **2.271** (n=6.381).

### 3. Dashboard (uji render melalui Streamlit AppTest in-process)
- 7 halaman render **tanpa error**: Ringkasan, Wilayah, Cuaca & Jarak, Ulasan, Kualitas Data, Modul Indonesia, Kesegaran Data.
- Halaman Ringkasan menampilkan 6 metrik: 96,470 pesanan; 6,534 terlambat; 6.77% laju telat; skor 4.16; delay -11.88 hari; keluhan 9.38%.
- Semua chart (plotly) dan dataframe terisi dari query view.

## Kriteria "SELESAI JIKA"
| Kriteria | Status | Bukti |
|---|---|---|
| Seluruh visual terisi dari query | **Terpenuhi** | 12 view semuanya mengembalikan baris; dashboard 7 halaman render tanpa error. |
| Tiap visual punya 1 kalimat insight dengan angka sama persis dengan tabel hasil | **Terpenuhi** | Kalimat insight pada `dashboard/app.py` memakai nilai dari `hasil_analisis_detail.json` (mis. Wilayah: "AL punya laju telat 21.41%"; Cuaca: "selisih T3 vs T1 = 14.02 poin persen, Cramér V 0.2541"). |
| Output views + analisis + dashboard | **Terpenuhi** | `sql/60_views.sql`, `etl/analyze_q1_q5.py`, `dashboard/app.py`, `data/export/hasil_analisis.csv`. |

## Asumsi (Berlabel)
- `[ASUMSI]` Penyaringan ulasan keluhan memakai aturan kata kunci Portugis yang diverifikasi pada Fase 5 (recall 26.32%, precision 100%); bukan klaim model bahasa.
- `[ASUMSI]` Dashboard dibaca dari `dwh.*` (read-only) dan `live.*`; skema `live` hanya dilengkapi replay simulator & poller BMKG.
- `[ASUMSI]` Hasil bersifat asosiasi. Variabel pengganggu (jarak, wilayah, musim, kapasitas kurir) tidak dikontrol penuh; dikoreksi Holm-Bonferroni untuk uji berganda.

## Keterbatasan
- Data Olist Brasil sebagai proxy — tidak mewakili Indonesia.
- Efek cuaca (Q3) lemah (Cramér V≈0.25) meskipun χ² signifikan (n besar); tidak bisa menyimpulkan sebab-akibat.
- Korelasi jarak tidak monoton: ρ(jarak vs delay_days)=-0.18, sedangkan ρ(jarak vs is_late)=+0.07.
- Ulasan hanya sample komentar berbahasa Portugis; data tanpa komentar (NULL) dieksklusikan untuk Q5.

## Hasil `make check-freeze`
`LULUS` — `86` file beku identik, `21` tabel staging/dwh sesuai baseline (`staging.bmkg_forecast_raw=48`), `dwh.dq_hasil=16` baris (`sha256=ee571d7d4a02...`). Tidak ada file fase 7 yang diubah; analisis/dashboard hanya menambah file baru.

## Status Akhir
**SELESAI**
