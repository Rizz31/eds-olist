# Verifikasi Fase 5 — Klasifikasi Keluhan Pengiriman

## Status
SELESAI — penerapan dan verifikasi database berhasil.

## Tujuan
Mengisi atribut `ada_keluhan_pengiriman` pada `dwh.fact_pengiriman` berdasarkan komentar pelanggan dari dataset Olist.

## Metode
Klasifikasi memakai kamus kata kunci bahasa Portugis yang telah dibekukan setelah evaluasi. Teks dinormalisasi dengan mengubah huruf menjadi lowercase, menghapus aksen menggunakan `unaccent`, dan merapikan spasi.

Kata kunci kuat mencakup keterlambatan, barang belum diterima, paket tertahan, pengiriman tidak lengkap, dan beberapa ekspresi ketidakpuasan terhadap pengiriman. Kata umum seperti `entrega` dan `prazo` hanya dicatat sebagai kata lemah dan tidak dipakai untuk menentukan label positif.

Komentar yang mengandung pola negasi tertentu, seperti tidak memiliki masalah dengan pengiriman, dikecualikan dari deteksi keluhan.

Untuk setiap order, komentar tidak kosong terbaru dipilih berdasarkan `review_creation_date`, dengan `review_id` sebagai pengurutan tambahan.

## Evaluasi independen
Pengujian dilakukan pada 100 komentar yang tidak tumpang tindih dengan sampel pengembangan.

| Metrik | Hasil |
|---|---:|
| TP | 5 |
| FP | 0 |
| FN | 14 |
| TN | 81 |
| Accuracy | 86,00% |
| Precision | 100,00% |
| Recall | 26,32% |
| F1-score | 41,67% |

Evaluasi menunjukkan bahwa kamus sangat konservatif: tidak ditemukan false positive pada sampel, tetapi 14 dari 19 keluhan tidak berhasil terdeteksi.

Label evaluasi dibuat dengan bantuan interpretasi AI terhadap komentar berbahasa Portugis. Validasi oleh penutur asli belum dilakukan. Hasil ini bersifat awal dan bukan ground truth yang tervalidasi secara independen oleh ahli bahasa.

Nilai 100% pada sampel pengembangan tidak digunakan sebagai ukuran performa independen karena sampel tersebut dipakai selama penyusunan kamus.

## Hasil penerapan pada DWH

Sumber klasifikasi menghasilkan 40.827 komentar terbaru yang tidak kosong. Dari jumlah tersebut, 38.948 order cocok dengan baris fact pengiriman.

| Atribut | Jumlah |
|---|---:|
| Total fact pengiriman | 96.470 |
| `TRUE` — terdeteksi keluhan | 3.655 |
| `FALSE` — tidak terdeteksi keluhan | 35.293 |
| `NULL` — tidak dapat dinilai | 57.522 |
| Total terklasifikasi | 38.948 |

`NULL` dipertahankan untuk order yang tidak memiliki komentar yang dapat dianalisis. Nilai `FALSE` berarti tidak ditemukan pola kata kunci kuat, bukan jaminan bahwa pelanggan tidak mengalami masalah pengiriman.

## Verifikasi
Pemeriksaan database menghasilkan:
- Total fact: 96.470.
- Order unik: 96.470.
- Total terklasifikasi: 38.948.
- Total `TRUE`, `FALSE`, dan `NULL` sama dengan total fact.
- Tidak ditemukan duplikasi order pada fact.
- Transaksi penerapan berhasil di-commit.

## File dan bukti
- `sql/60_apply_keluhan_fase5.sql`
- `etl/evaluate_keluhan.py`
- `etl/evaluate_keluhan_validasi.py`
- `data/export/sampel_label_100_annotated.csv`
- `data/export/sampel_validasi_100.csv`
- `data/export/hasil_evaluasi_validasi.csv`

## Keterbatasan
Kamus berbasis kata kunci memiliki recall rendah dan belum memahami konteks bahasa secara menyeluruh. Keluhan mengenai biaya kirim, kerusakan kemasan, barang kurang, serta pengambilan paket di kantor pos masih banyak terlewat.

Hasil klasifikasi tidak boleh dianggap sebagai jumlah keluhan aktual yang sudah dikonfirmasi. Atribut ini merupakan indikator berbasis aturan untuk analisis awal, bukan model NLP yang tervalidasi.

## Penutup fase
Fase 5 dinyatakan selesai dari sisi implementasi, penerapan database, dan audit jumlah data. Keterbatasan performa klasifikasi dicatat sebagai batasan analisis proyek.
