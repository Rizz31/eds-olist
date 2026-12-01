RINGKASAN STATUS
- Fase selesai: Fase 9 — Analisis Q1-Q5, views, dan dashboard
- File yang sudah ada (nama pasti): sql/60_views.sql, etl/analyze_q1_q5.py, dashboard/app.py, dashboard/__init__.py, data/export/hasil_analisis.csv, data/export/hasil_analisis_detail.json, docs/validitas_fase9.md, docs/ringkasan_status_fase9.md, docs/penjelasan_fase9.md
- Keputusan/asumsi baru (dengan label): [ASUMSI] Ulasan keluhan pakai aturan kata kunci Fase 5 (recall 26%, precision 100%); [ASUMSI] 96.470 pesanan dipakai sebagai populasi analisis
- Angka penting dari eksekusi (jumlah baris, hasil DQ): 96.470 pesanan; laju telat 6.77%; puncak 2018-03 (18.96%); state paling telat AL (21.41%); ρ(jarak vs delay)=-0.18, ρ(jarak vs is_late)=+0.07; cuaca Cramér V=0.2541 (efek lemah); Q4 selisih skor = -2.02 poin (r=-0.64); keluhan 9.38% dari 38.948 komentar terklasifikasi; 12 view terisi; dashboard 7 halaman render tanpa error
- Yang masih [BELUM TERVERIFIKASI]: Lisensi Olist Kaggle (CC BY-NC-SA 4.0 vs klaim lain); kombinasi Olist+cuaca sudah dibuat orang lain?
- Masalah terbuka: Efek cuaca lemah (V≈0.25); korelasi jarak tidak monoton; perlu dokumentasi di laporan bahwa asosiasi bukan kausal
- Hasil check-freeze (LULUS/GAGAL + daftar perbedaan): LULUS — 86 file beku identik, 21 tabel staging/dwh sesuai baseline
- Langkah berikutnya: Lanjut ke Fase 10 (uji U1-U10, pytest, replikasi identik)