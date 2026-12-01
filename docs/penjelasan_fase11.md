# Penjelasan Fase 11 — Laporan, Runbook Demo, QA, dan Slide

## Apa dan Mengapa

Fase 11 mengubah tumpukan kode dan angka menjadi **bahan komunikasi** yang bisa
diuji dosen: laporan 8 bab, skenario demo 12 menit, daftar pertanyaan tersulit
beserta jawaban, dan outline presentasi. *Analoginya:* kalau Fase 1–10 adalah
membangun dan menguji pabrik, Fase 11 adalah menulis manual operasi, menyiapkan
tur pabrik, dan melatih juru bicara agar tidak panik saat ditanya.

Tujuannya bukan "terlihat bagus", melainkan **tidak ada klaim tanpa bukti**.
Setiap angka di laporan harus bisa ditelusuri ke tabel/view/skrip; setiap
jawaban QA harus menyebut file bukti; setiap slide harus punya satu pesan.

## Isi Artefak

1. **`docs/laporan/laporan_eds.md` — laporan 8 bab.**
   - Bab 1 pendahuluan (latar belakang, rumusan, tujuan, batasan).
   - Bab 2 analisis kebutuhan (stakeholder, fungsional, non-fungsional, sumber
     data, keputusan desain, kebutuhan DQ dan governance).
   - Bab 3 desain (arsitektur, alur ELT, star schema, metrik, DQ, governance,
     near real-time, BMKG, deployment, keamanan, lineage).
   - Bab 4 implementasi (lingkungan, struktur repo, setiap modul, reproducibility).
   - Bab 5 pengujian U1–U10, test otomatis, replikasi, freeze.
   - Bab 6 evaluasi DQ (16 rule, interpretasi per aspek, prosedur audit,
     matriks dampak).
   - Bab 7 manfaat bisnis Q1–Q5 + kuantifikasi berlabel `[ASUMSI]`.
   - Bab 8 kesimpulan, keterbatasan, saran, rencana lanjutan.
   - Daftar pustaka + 4 lampiran (perintah, jumlah baris, kamus metrik, risiko).
2. **`docs/runbook_demo.md` — demo 12 menit.**
   - Persiapan 10 menit, 10 segmen dengan perintah dan keluaran yang
     diharapkan, rencana B untuk setiap segmen, daftar perintah salin-tempel.
3. **`docs/qa_dosen.md` — 12 pertanyaan tersulit.**
   - Mulai dari "data Brasil kok dipakai?" sampai "apa kelemahan terbesar?".
   - Setiap jawaban menyebut angka dan file bukti.
4. **`docs/outline_slide.md` — 16 slide + 4 cadangan.**
   - Setiap slide satu pesan dan satu angka; tabel waktu 15 menit.

## Cara Memakai (Demo)

1. Sebelum demo, jalankan persiapan di awal `runbook_demo.md`: container hidup,
   `check_freeze` LULUS, `pytest` 35 passed, dashboard terbuka.
2. Ikuti segmen menit demi menit; jangan melompat ke hasil sebelum menunjukkan
   pipeline.
3. Saat menjawab pertanyaan, gunakan `qa_dosen.md`; sebut angka lalu sebut
   keterbatasannya.
4. Saat presentasi, pakai `outline_slide.md`; sisakan 45 detik untuk penutup.

## 3 Pertanyaan yang Mungkin Diajukan Dosen (tentang dokumennya)

1. **"Apakah laporan ini hanya menyalin angka dari dashboard?"**
   - Tidak. Setiap angka ditelusuri ke tabel/view/skrip di Bab 3.11; angka
     dashboard berasal dari view yang sama, sehingga konsisten. Perbedaan
     pembulatan dijelaskan (4 desimal di tabel, 2 desimal di narasi).

2. **"Kalau demo gagal di tengah jalan, apa rencananya?"**
   - Setiap segmen runbook punya **Rencana B**: log, tabel bukti, test AppTest,
     atau berkas ekspor. Tidak ada segmen yang bergantung pada satu perintah
     saja.

3. **"Kenapa QA berisi 12 pertanyaan, bukan 10?"**
   - Brief meminta 10 pertanyaan tersulit; kami menambahkan dua (denominator
     keluhan dan aspek accuracy) karena keduanya paling mungkin menjebak.
     Lebih baik menyiapkan jawaban daripada terkejut.

## Rencana B jika Artefak Tidak Siap

- Jika laporan belum dirender ke PDF: tunjukkan Markdown dan daftar isi; sebut
  perkiraan halaman.
- Jika dashboard tidak bisa dibuka: gunakan `pytest tests/test_u7_dashboard.py`
  dan `data/export/replication/fingerprint.json`.
- Jika waktu demo mepet: lewati segmen U1/U3 (2,5 menit) dan langsung ke
  transformasi + hasil; sisa segmen tetap berurutan.
