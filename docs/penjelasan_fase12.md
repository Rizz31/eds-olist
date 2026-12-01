# Penjelasan Fase 12 — Audit Kritis

## Apa dan Mengapa

Fase 12 adalah **audit**, bukan pembangunan fitur. Tujuannya mencari titik
lemah sebelum dosen menemukannya. *Analoginya:* sebelum menyerahkan bangunan,
kita memanggil inspektur yang dibayar untuk mencari retak — bukan yang dibayar
untuk memuji.

Audit ini sengaja keras. Jika sesuatu hanya "ada filenya" tetapi tidak diuji,
ditulis **sebagian**. Jika angka tidak dapat dibuktikan, ditulis
`[BELUM TERVERIFIKASI]`. Jika klaim tidak layak, dikatakan tidak layak.

## Cara Audit Dijalankan

1. **Kepatuhan brief** — 18 kebutuhan dipetakan: 10 terpenuhi, 7 sebagian,
   1 belum dirender.
2. **Konsistensi angka** — 9 angka utama dibandingkan laporan vs database;
   semuanya konsisten (dengan pembulatan).
3. **Kualitas bukti** — dipisahkan bukti kuat (test, checksum, replikasi) dan
   bukti lemah (manual, state-only, tanpa kontrol musim).
4. **Temuan** — 18 temuan (K-01…K-18) dengan bukti, dampak, dan perbaikan.
5. **Prioritas** — P0 (1–2 hari), P1 (3–5 hari), P2 (1–2 minggu).

## Tiga Temuan Terbesar

1. **Data Brasil (K-01).** Ini bukan studi Indonesia; ini kerangka EDS yang
   diuji pada data Brasil. Jangan menulis "Indonesia" pada hasil Q1–Q5.
2. **Q3 tanpa kontrol musim (K-02).** Selisih 14,02 pp terlihat besar, tetapi
   V hanya 0,2541 dan lonjakan 2018-03 bertepatan dengan hujan tinggi. Tanpa
   dummy bulan, klaim sebab-akibat tidak boleh.
3. **Recall keluhan 26,32% (K-03).** Q5 9,38% adalah batas bawah, bukan angka
   sebenarnya. Katakan itu sebelum ditanya.

## Perintah untuk Memverifikasi Sendiri

```powershell
# Angka utama
psql -h localhost -p 5433 -U eds_admin -d eds_olist -c "select * from dwh.vw_ringkasan_eksekutif;"
psql -h localhost -p 5433 -U eds_admin -d eds_olist -c "select * from dwh.vw_q3_cuaca_tertile;"

# Apa yang benar-benar dicek freeze
Get-Content scripts/check_freeze.py

# Role
psql -h localhost -p 5433 -U eds_admin -d eds_olist -c "select rolname, rolcanlogin from pg_roles;"
```

## Rencana B jika Waktu Sidang MePet

Kerjakan hanya P0: (1) ubah framing menjadi proxy, (2) turunkan klaim Q3 atau
sebut "tanpa kontrol musim", (3) sebut Q5 batas bawah, (4) render PDF. Empat
langkah ini menjaga kredibilitas; P1/P2 bisa disebut sebagai "rencana lanjutan".

## Kesimpulan

Audit tidak mencari pujian. Hasilnya: proyek layak demo, tetapi harus jujur
soal proxy, asosiasi, dan recall. Dengan empat perbaikan P0, nilai dan
kredibilitasnya jauh lebih aman.
