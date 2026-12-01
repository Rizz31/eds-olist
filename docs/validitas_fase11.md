# Validitas Fase 11 — Laporan, Runbook, QA, dan Slide

**Tanggal:** 2 Desember 2026
**Artefak:** `docs/laporan/laporan_eds.md`, `docs/runbook_demo.md`,
`docs/qa_dosen.md`, `docs/outline_slide.md`.

## 1. Kelengkapan Artefak

| Artefak | Target brief | Hasil | Status |
|---|---|---|---|
| Laporan | 8 bab, 20–30 halaman | 8 bab + daftar pustaka + 4 lampiran, 42 KB / 702 baris (≈20–24 halaman A4) | Terpenuhi |
| Runbook demo | 8–15 menit | 12 menit, 10 segmen + daftar perintah | Terpenuhi |
| QA dosen | 10 pertanyaan tersulit | 12 pertanyaan + jawaban berbasis bukti | Terpenuhi |
| Outline slide | presentasi 15 menit | 16 slide + 4 slide cadangan + tabel waktu | Terpenuhi |

## 2. Konsistensi Angka Laporan vs Eksekusi

Angka pada laporan diambil dari `data/export/hasil_analisis.csv` dan view
`dwh.vw_*`. Pemeriksaan silang yang dilakukan:

| Angka | Laporan | Sumber eksekusi | Cocok |
|---|---:|---|---|
| Total fact | 96.470 | `dwh.fact_pengiriman` | Ya |
| Pesanan terlambat | 6.534 (6,77%) | Q1_OVERALL = 6,7731 | Ya |
| Puncak bulanan | 2018-03 18,96% | `vw_q1_keterlambatan_bulanan` | Ya |
| State tertinggi (n≥100) | AL 21,41% | `vw_q1_keterlambatan_wilayah` | Ya |
| ρ(jarak, is_late) | +0,0697 | Q2_JARAK_IS_LATE | Ya |
| Selisih cuaca T3−T1 | 14,02 pp | Q3_CUACA_TERTILE | Ya |
| Cramér's V cuaca | 0,2541 | Q3_CUACA_TERTILE | Ya |
| Selisih skor ulasan | −2,019 (dibulatkan −2,02) | Q4_SKOR_ULASAN | Ya |
| Keluhan | 9,38% (3.655/38.948) | Q5_KELUHAN_OVERALL | Ya |

Catatan pembulatan: laporan memakai 2 desimal untuk narasi dan 4 desimal pada
tabel hasil. Tidak ada angka yang dinaikkan atau “diperbagus”.

## 3. Pemeriksaan Isi

- **Bab 1–8 lengkap.** Bab 1 pendahuluan, 2 kebutuhan, 3 desain, 4 implementasi,
  5 pengujian, 6 kualitas data, 7 manfaat, 8 kesimpulan.
- **Pernyataan batasan** muncul di halaman judul, Bab 1.5, Bab 7.7, dan
  kesimpulan: proxy, asosiasi bukan kausal, micro-batch bukan streaming.
- **Setiap angka penting punya rujukan** tabel/view/skrip (lihat Bab 3.11).
- **Lima celah deployment** Fase 10 dinyatakan terbuka di Bab 5.3 dan
  `docs/validitas_fase10.md`, tidak disembunyikan.
- **Tidak ada klaim lisensi** yang belum terverifikasi; Olist ditandai
  `[BELUM TERVERIFIKASI]`.

## 4. Keterbatasan Fase 11

1. Jumlah halaman bergantung pada format ekspor (Markdown → PDF/Word); angka
   “≈20–24 halaman A4” adalah perkiraan, bukan hasil render final.
   `[BELUM TERVERIFIKASI]` bila dosen meminta format Word dengan margin khusus.
2. Tangkapan layar dashboard tidak disertakan di repo; runbook meminta penguji
   menyiapkannya saat demo atau memakai test AppTest sebagai bukti.
3. Slide berupa **outline**, bukan file `.pptx`; desain visual harus dibuat
   sendiri oleh mahasiswa.
4. QA dosen berisi 12 pertanyaan (melebihi minimum 10), tetapi pertanyaan dosen
   sebenarnya bisa berbeda; jawaban harus disesuaikan dengan bukti.

## 5. Kesimpulan

Fase 11 memenuhi brief secara struktural dan isi: laporan 8 bab dengan angka
yang dapat ditelusuri, runbook 12 menit, 12 QA, dan outline 16 slide. Semua
klaim yang belum dapat dibuktikan diberi label.
