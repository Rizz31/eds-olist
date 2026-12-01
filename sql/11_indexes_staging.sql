-- Indeks bantu untuk tahap transformasi ELT.
--
-- Latar belakang: `sql/40_transform_fase4.sql` (dibekukan) memakai subquery
-- berkorelasi `staging.olist_customers.customer_id` saat agregasi cuaca
-- transit. Tanpa indeks, PostgreSQL memilih nested loop dan memindai 99.441
-- baris pelanggan untuk setiap 96.470 pesanan (≈9,6 miliar pembanding) —
-- di container 1 CPU proses dapat berjalan belasan menit tanpa selesai.
--
-- File ini TIDAK mengubah data, hanya menambah indeks. Aman dijalankan
-- berulang kali (`IF NOT EXISTS`). Tidak termasuk file beku Fase 1-7.
--
-- Dibuat untuk deployment bersih (Fase 10). Database utama yang sudah
-- dibekukan tidak perlu diubah.

CREATE INDEX IF NOT EXISTS ix_stg_customers_customer_id
    ON staging.olist_customers (customer_id);

CREATE INDEX IF NOT EXISTS ix_stg_customers_zip
    ON staging.olist_customers (customer_zip_code_prefix);

CREATE INDEX IF NOT EXISTS ix_stg_sellers_seller_id
    ON staging.olist_sellers (seller_id);

CREATE INDEX IF NOT EXISTS ix_stg_products_product_id
    ON staging.olist_products (product_id);
