# Data Governance — Enterprise Data System

## 1. Tujuan

Dokumen ini menetapkan tata kelola data pada proyek **Enterprise Data System untuk Analisis Risiko Keterlambatan Pengiriman E-Commerce Berbasis Data Transaksi, Ulasan Pelanggan, dan Cuaca (Studi Kasus Dataset Olist)**.

Tata kelola mencakup kepemilikan data, pengelolaan metadata, pembatasan akses, retensi, serta atribusi sumber data.

## 2. Data Ownership dan Stewardship

| Peran | Penanggung Jawab | Tanggung Jawab |
|---|---|---|
| Data Owner | Project Data Owner (peran fiktif) | Menetapkan tujuan penggunaan, klasifikasi, dan kebijakan akses data |
| Data Steward | Pengembang proyek | Menjaga kualitas data, metadata, dokumentasi, dan konsistensi definisi |
| Database Administrator | `eds_admin` | Mengelola database, role, privilege, backup, dan keamanan PostgreSQL |
| ETL Operator | Role `etl_rw` | Menjalankan proses pemuatan dan transformasi data |

Data Owner dan Data Steward merupakan peran simulasi dalam proyek akademik ini. Data Steward dijalankan oleh pengembang proyek untuk menjaga konsistensi metadata, kualitas data, dan dokumentasi. Peran tersebut tidak merepresentasikan jabatan formal pada organisasi tertentu.

## 3. Access Control Matrix

Hak akses diberikan berdasarkan prinsip *least privilege*, yaitu setiap role hanya memperoleh hak yang diperlukan untuk menjalankan tugasnya.

| Role | Staging | DWH | Login |
|---|---|---|---|
| `analyst_ro` | Tidak ada akses | SELECT | Ya |
| `etl_rw` | SELECT, INSERT, UPDATE, DELETE | SELECT, INSERT, UPDATE, DELETE | Ya |
| `admin` | USAGE, CREATE, hak penuh pada tabel dan sequence | USAGE, CREATE, hak penuh pada tabel dan sequence | Tidak |
| `eds_admin` | Pemilik database/schema dan superuser | Pemilik database/schema dan superuser | Ya |

Role `admin` bukan PostgreSQL superuser. Role tersebut memiliki hak administratif pada schema dan objek yang diberikan, tetapi tidak memiliki atribut superuser. Role ini juga menggunakan atribut `NOLOGIN`, sehingga tidak dapat digunakan untuk login secara langsung.

Pengujian akses dilakukan menggunakan akun `analyst_ro`. Pembacaan tabel `dwh.fact_pengiriman` berhasil dengan hasil 96.470 record. Percobaan INSERT ditolak PostgreSQL dengan pesan:

```text
ERROR: permission denied for table fact_pengiriman
```

Pengujian tersebut membuktikan bahwa pembatasan akses tulis pada role analis berjalan sesuai rancangan. Tidak ada perubahan data yang tersimpan karena transaksi pengujian dibatalkan menggunakan `ROLLBACK`.

## 4. Data Classification

| Kategori | Contoh | Perlakuan |
|---|---|---|
| Raw Data | Tabel pada schema `staging` | Dipertahankan sebagai data sumber sebelum transformasi |
| Analytical Data | Tabel fakta dan dimensi pada schema `dwh` | Digunakan untuk analisis dan pelaporan |
| Metadata | `dwh.meta_katalog` | Menyimpan deskripsi, sumber, tipe data, dan aturan transformasi |
| Data Quality | `dwh.dq_hasil` | Menyimpan hasil pemeriksaan kualitas data |

Data pelanggan dari dataset Olist merupakan data historis yang tetap perlu diperlakukan secara hati-hati. Penggunaan data dibatasi pada kebutuhan analisis akademik dan tidak ditujukan untuk mengidentifikasi individu.

## 5. Metadata Management

Metadata disimpan pada tabel `dwh.meta_katalog`.

Katalog mencakup 20 tabel operasional, terdiri dari 11 tabel staging dan 9 tabel DWH, dengan total 182 kolom. Hasil pemeriksaan menunjukkan seluruh kolom operasional telah tercatat dalam katalog.

Atribut metadata meliputi `schema_name`, `table_name`, `column_name`, `data_type`, `description`, `source_name`, `transformation_rule`, dan `updated_at`.

Metadata digunakan untuk membantu penelusuran sumber data, pemahaman struktur tabel, dokumentasi transformasi, dan audit pipeline.

## 6. Retention Policy

Kebijakan retensi berikut merupakan usulan untuk simulasi tata kelola proyek, bukan kebijakan resmi organisasi.

| Area | Usulan Retensi | Perlakuan |
|---|---|---|
| Staging Olist | 30 hari | Batch lama dapat dihapus setelah validasi dan backup |
| Staging API | 30 hari | Evaluasi berdasarkan kebutuhan snapshot dan audit |
| DWH | 2 tahun | Data analitik dipertahankan untuk kebutuhan tren |
| Metadata Catalog | Selama proyek aktif | Dipertahankan untuk dokumentasi dan audit |
| Data Quality Results | Selama proyek aktif | Dipertahankan untuk evaluasi kualitas data |

Penghapusan data harus mempertimbangkan ketergantungan pipeline, kebutuhan audit, dan ketersediaan backup. Implementasi demonstrasi retensi dijalankan pada database atau salinan tabel pengujian, bukan database utama `eds_olist`. Proses penghapusan menyediakan mode simulasi (*dry-run*) sebelum eksekusi aktual.

Untuk tabel CSV Olist, umur batch ditentukan melalui kolom `loaded_at`. Tabel API memiliki kolom `fetched_at` dan memerlukan aturan retensi tersendiri.

### Hasil Pengujian Implementasi Retensi

Pengujian dilakukan pada database terpisah `eds_retention_test`, menggunakan sembilan tabel staging Olist.

Sebanyak satu baris lama disiapkan pada setiap tabel dengan umur 31 hari. Hasil pengujian menunjukkan:

- DRY-RUN mendeteksi 9 baris tanpa mengubah data.
- APPLY pertama berhasil menghapus 9 baris.
- APPLY kedua menghasilkan 0 penghapusan karena data yang memenuhi kriteria sudah tidak tersedia.
- Jumlah akhir setiap tabel sesuai dengan jumlah awal dikurangi satu baris.

Pengujian membuktikan proses retensi berjalan sesuai kriteria dan tidak mengubah database utama `eds_olist`.

Pengujian implementasi saat ini hanya mencakup sembilan tabel staging Olist yang memiliki kolom `loaded_at`. Tabel API `weather_raw` dan `bmkg_forecast_raw` belum termasuk dalam implementasi penghapusan karena menggunakan kolom `fetched_at` dan memerlukan aturan retensi terpisah.

Implementasi ini masih berupa skrip pengujian manual dan belum dijadwalkan sebagai proses retensi otomatis pada database utama.

Skrip pengujian: `etl/retention_test.py`.

## 7. Data Source Attribution dan Licensing

### Olist Brazilian E-Commerce Public Dataset

Sumber: https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce

Lisensi yang tercantum pada dataset: Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International (CC BY-NC-SA 4.0).

Penggunaan data harus mencantumkan atribusi kepada Olist, memperhatikan batasan penggunaan nonkomersial, serta ketentuan ShareAlike jika melakukan distribusi adaptasi dataset.

### Open-Meteo

Sumber: https://open-meteo.com/

Atribusi yang digunakan:

"Weather data by Open-Meteo.com"

Data cuaca yang telah diolah atau digabungkan dengan data transaksi perlu dijelaskan sebagai hasil pemrosesan dalam proyek ini. Ketentuan lisensi dan atribusi perlu diperiksa sesuai endpoint dan dataset yang digunakan.

### BMKG

Sumber: https://www.bmkg.go.id/

Data prakiraan cuaca diperoleh dari layanan BMKG. Sumber dan waktu pengambilan data perlu disimpan untuk keperluan penelusuran.

Penggunaan dan distribusi data mengikuti ketentuan resmi BMKG yang berlaku. Dokumen ini tidak mengasumsikan bahwa seluruh data BMKG memiliki lisensi terbuka yang sama.

## 8. Governance Review

Evaluasi tata kelola dilakukan dengan memeriksa role dan privilege PostgreSQL, kelengkapan metadata catalog, konsistensi sumber data, serta pelaksanaan retensi.

Setiap perubahan role, hak akses, struktur tabel, atau aturan transformasi perlu diperbarui pada dokumentasi proyek agar dapat ditelusuri kembali.



---

**Status dokumen:** Draft implementasi akademik. Kebijakan retensi dan klasifikasi perlu ditinjau sebelum diterapkan pada lingkungan produksi.