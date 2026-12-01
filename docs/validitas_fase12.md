# Validitas Fase 12 — Audit Kritis

**Tanggal:** 2 Desember 2026
**Artefak utama:** `docs/audit_fase12.md`.

## 1. Metode Audit

Audit dilakukan dengan memeriksa, bukan menerima klaim:

1. Membaca ulang seluruh artefak Fase 1–11 dan mencocokkan dengan kebutuhan brief.
2. Menjalankan query langsung ke database untuk memverifikasi angka laporan
   (fact, late, state, Q3, Q4, Q5).
3. Memeriksa isi `scripts/check_freeze.py` untuk mengetahui **apa yang benar-benar
   diverifikasi** (file + isi DQ + jumlah baris 20 tabel).
4. Memeriksa role PostgreSQL (`rolcanlogin`) untuk menilai uji U8.
5. Menilai bukti mana yang otomatis vs manual.

## 2. Hasil

| Kategori | Jumlah | Rincian |
|---|---:|---|
| Temuan kritis | 18 | K-01 s.d. K-18 di `audit_fase12.md` |
| Severity TINGGI | 3 | data Brasil/proxy, Q3 tanpa kontrol musim, recall keluhan 26,32% |
| Severity SEDANG–TINGGI | 2 | baseline DQ BMKG terpisah, U1–U5 menguji state bukan proses |
| Severity SEDANG | 7 | freeze parsial, U8 auth, simulasi kecil, BMKG tidak terintegrasi, metadata, timezone, retensi |
| Severity RENDAH | 6 | lisensi, dataset tidak di-commit, angka hardcode, tidak ada pptx, CSV DQ, istilah |

**Tidak ditemukan** ketidakcocokan angka antara laporan dan database. Semua
angka utama (96.470; 6.534; AL 21,41%; Q3 14,02 pp/V 0,2541; Q4 −2,02; Q5
9,38%) konsisten.

## 3. Putusan

**LULUS BERSYARAT.** Proyek layak didemokan sebagai kerangka EDS yang jujur dan
tereplikasi, tetapi **tidak layak** diklaim sebagai studi kasus Indonesia atau
sebagai bukti kausal. Syarat P0:

1. Framing "proxy Brasil" ditegaskan pada judul/abstrak/hasil.
2. Q3 diberi kontrol bulan **atau** klaim diturunkan.
3. Q5 dinyatakan sebagai batas bawah (recall 26,32%).
4. Laporan dirender ke PDF dan dicek 20–30 halaman.

## 4. Keterbatasan Audit

1. Audit dilakukan oleh AI, bukan dosen manusia; prioritas bisa berbeda.
2. Tidak ada pengujian beban/chaos, sehingga temuan K-08 bersifat desain.
3. Jumlah halaman final belum dirender; statusnya `[BELUM TERVERIFIKASI]`.
4. Lisensi Olist tidak diverifikasi ke sumber primer.
5. Audit menilai repo dan dokumen, bukan kualitas presentasi lisan.

## 5. Kesimpulan

Audit menemukan 18 cacat dengan bukti. Tidak ada yang disembunyikan. Perbaikan
P0 dapat diselesaikan dalam 1–2 hari; P1 dalam 3–5 hari. Dengan P0 selesai,
proyek berada pada posisi yang dapat dipertanggungjawabkan secara akademik.
