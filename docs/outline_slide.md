# Outline Slide Presentasi — 15 Menit

**Judul:** Enterprise Data System untuk Analisis Risiko Keterlambatan Pengiriman
E-Commerce (Studi Kasus Olist + Open-Meteo + BMKG)

**Aturan:** 16 slide, ±55 detik/slide. Setiap slide punya satu pesan utama dan
satu angka yang bisa dipertanggungjawabkan. Siapkan 1 slide cadangan untuk
pertanyaan.

---

## Slide 1 — Judul dan Identitas (0:00–0:40)

- Judul proyek, nama, mata kuliah, tanggal.
- Satu baris: "ELT end-to-end: 1,5 juta baris, 5 pertanyaan bisnis, 16 rule DQ."
- **Pesan:** ini proyek implementasi, bukan proposal.

## Slide 2 — Masalah Bisnis (0:40–1:30)

- Keterlambatan menurunkan kepuasan dan memicu komplain.
- Pertanyaan manajemen: wilayah/periode mana yang diprioritaskan?
- Q1–Q5 dalam bentuk ikon (wilayah, jarak, cuaca, ulasan, keluhan).
- **Pesan:** ada 5 pertanyaan yang harus dijawab dengan data, bukan opini.

## Slide 3 — Kejujuran Data (1:30–2:30)

- Olist Brasil = **proxy**; alasan tidak ada dataset Indonesia terbuka.
- Asosiasi ≠ kausalitas.
- Near real-time = micro-batch, bukan streaming.
- BMKG = modul kesiapan Indonesia, terpisah dari analisis inti.
- **Pesan:** batasan dinyatakan di depan, bukan disembunyikan.

## Slide 4 — Arsitektur (2:30–3:45)

- Diagram: CSV + snapshot cuaca → `staging` → SQL transform → `dwh` →
  view/dashboard; `live` untuk simulasi; BMKG terpisah.
- Tiga skema, satu PostgreSQL 16.
- **Pesan:** pola ELT dengan pemisahan mentah–analitik–simulasi.

## Slide 5 — Star Schema (3:45–5:00)

- Fact 96.470 (grain: 1 order), 4 dimensi, 1 bridge, 1 fact cuaca.
- Definisi `delay_days`, `is_late`, `jarak_km`, `precip_transit_mm`.
- **Pesan:** satu definisi metrik untuk semua tim.

## Slide 6 — Pipeline dan Replikasi (5:00–6:15)

- Perintah `make pipeline` (init → extract → load → seed → weather → transform →
  DQ → views → analytics).
- Snapshot beku + SHA-256 + seed 42.
- **Pesan:** dari database kosong ke dashboard dalam satu urutan perintah.

## Slide 7 — Kualitas Data (6:15–7:30)

- 16 rule, 5 aspek (completeness, uniqueness, validity, consistency, timeliness).
- Temuan: 58.256 ulasan tanpa komentar (wajar), 8 tanggal tiba kosong,
  166 tanggal serah kurir tidak valid, 547 order multi-ulasan.
- **Pesan:** DQ mengubah data secara terukur dan hasilnya diaudit.

## Slide 8 — Governance dan Hak Akses (7:30–8:30)

- Role `analyst_ro` hanya SELECT; INSERT ditolak (`permission denied`).
- Metadata 182 kolom; data owner/steward; retensi.
- **Pesan:** governance diuji, bukan hanya dokumen.

## Slide 9 — Q1: Wilayah dan Periode (8:30–9:30)

- Laju telat 6,77% (6.534/96.470).
- AL 21,41%, MA 17,43%, SE 15,22%; SP 4,49%.
- Puncak 2018-03: 18,96%.
- **Pesan:** intervensi tidak merata — fokus AL/MA/SE dan Nov 2017–Mar 2018.

## Slide 10 — Q2: Jarak (9:30–10:15)

- ρ(jarak, is_late) = +0,0697; laju telat 4,42% (<50 km) → 10,44% (≥1000 km).
- ρ(jarak, delay_days) = −0,1795 (estimasi longgar untuk jarak jauh).
- **Pesan:** jarak sinyal lemah tapi konsisten.

## Slide 11 — Q3: Cuaca (10:15–11:15)

- T1 1,78% vs T3 15,80%; selisih 14,02 poin persen.
- Cramér's V = 0,2541 (lemah); kontrol SP 0,1851.
- **Pesan:** signifikan secara statistik, lemah secara praktis — jangan jadikan
  satu-satunya dasar keputusan.

## Slide 12 — Q4 dan Q5: Ulasan (11:15–12:15)

- Skor tepat waktu 4,29 vs terlambat 2,27; selisih −2,02; r = −0,64.
- Keluhan pengiriman 9,38% dari 38.948 komentar terklasifikasi (batas bawah,
  recall 26,32%).
- **Pesan:** keterlambatan berdampak besar pada persepsi pelanggan.

## Slide 13 — Near Real-Time dan BMKG (12:15–13:15)

- Replay 6 batch × 100 baris ke skema `live` (label SIMULASI).
- Poller BMKG 6 wilayah adm4; 48 baris, 12 kunci unik, 36 duplikat (U4).
- **Pesan:** prototipe kesegaran data dan adaptasi sumber Indonesia berjalan.

## Slide 14 — Pengujian dan Replikasi (13:15–14:15)

- `pytest`: 35 passed (U1–U5, U7, U8, freeze).
- `check-freeze`: LULUS, 86 file identik, 21 tabel sesuai baseline.
- Replikasi container terpisah (`eds_replika`, port 5434): `content_sha256`
  identik.
- **Pesan:** hasil dapat direproduksi dan fase lama tidak rusak.

## Slide 15 — Keterbatasan (14:15–14:45)

- Data Brasil (proxy), asosiasi bukan kausal, efek cuaca lemah, recall keluhan
  rendah, checksum DQ mentah memuat timestamp.
- **Pesan:** kami tahu dan menyatakan batasannya.

## Slide 16 — Penutup dan Manfaat (14:45–15:00)

- Prioritas: AL/MA/SE + Nov 2017–Mar 2018; jarak jauh; curah hujan tinggi.
- Tiga kalimat: apa yang dibangun, apa yang ditemukan, apa langkah berikutnya.
- **Pesan:** EDS siap dipakai dan dapat direplikasi.

---

## Slide Cadangan (tidak ditampilkan kecuali ditanya)

- **Cadangan A — Detail statistik:** rumus delay, bootstrap CI, Holm-Bonferroni,
  uji stratifikasi.
- **Cadangan B — Tabel 16 rule DQ** lengkap dengan before/after.
- **Cadangan C — Perbandingan fingerprint utama vs replika.**
- **Cadangan D — Struktur repo dan perintah deployment.**

## Catatan Waktu

| Segmen | Slide | Durasi |
|---|---|---:|
| Pembuka & masalah | 1–3 | 2:30 |
| Desain | 4–6 | 3:45 |
| Kualitas & governance | 7–8 | 2:15 |
| Hasil Q1–Q5 | 9–12 | 3:45 |
| Operasional & bukti | 13–14 | 2:00 |
| Penutup | 15–16 | 0:45 |
| **Total** | **16** | **15:00** |
