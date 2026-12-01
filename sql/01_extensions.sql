-- Ekstensi PostgreSQL yang dibutuhkan pipeline.
--
-- `unaccent` dipakai oleh `sql/60_apply_keluhan_fase5.sql` (dibekukan) untuk
-- menormalkan teks ulasan Portugis. Ekstensi ini TIDAK tercantum di
-- `sql/00_schema.sql` (fase beku) sehingga database baru gagal pada langkah
-- klasifikasi keluhan. File baru ini menutup celah deployment tersebut.
--
-- Aman dijalankan berulang kali. Hanya metadata ekstensi, tidak mengubah data.

CREATE EXTENSION IF NOT EXISTS unaccent;
