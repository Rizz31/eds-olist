
-- FASE 7.4: METADATA CATALOG
-- Mengisi metadata untuk seluruh kolom staging dan DWH
-- Metadata lama dipertahankan, hanya kolom yang belum tercatat ditambahkan

BEGIN;

INSERT INTO dwh.meta_katalog (
    schema_name,
    table_name,
    column_name,
    data_type,
    description,
    source_name,
    transformation_rule
)
SELECT
    c.table_schema,
    c.table_name,
    c.column_name,
    c.data_type,

    CASE
        WHEN c.table_schema = 'staging' THEN
            CASE
                WHEN c.column_name = 'loaded_at' THEN
                    'Waktu data dimuat ke staging dalam format timestamp with time zone.'
                WHEN c.column_name = 'source_file' THEN
                    'Nama file sumber yang digunakan saat proses ekstraksi dan pemuatan data.'
                WHEN c.column_name = 'fetched_at' THEN
                    'Waktu data API diambil dan disimpan ke staging.'
                WHEN c.column_name = 'payload' THEN
                    'Payload JSON asli dari sumber API yang dipertahankan untuk kebutuhan audit dan pemrosesan ulang.'
                WHEN c.column_name LIKE '%_raw_id' THEN
                    'Primary identifier untuk record hasil ekstraksi API.'
                ELSE
                    'Kolom data mentah ' || c.column_name ||
                    ' dari tabel ' || c.table_name || '.'
            END

        WHEN c.table_name = 'fact_pengiriman' THEN
            CASE
                WHEN c.column_name = 'delay_days' THEN
                    'Selisih hari antara tanggal estimasi dan tanggal aktual kedatangan pengiriman.'
                WHEN c.column_name = 'is_late' THEN
                    'Indikator apakah pengiriman melewati tanggal estimasi.'
                WHEN c.column_name = 'jarak_km' THEN
                    'Estimasi jarak geografis antara lokasi pelanggan dan lokasi penjual dalam kilometer.'
                WHEN c.column_name IN (
                    'precip_transit_mm',
                    'hari_hujan_transit',
                    'angin_maks_transit'
                ) THEN
                    'Atribut cuaca selama periode perjalanan pengiriman.'
                WHEN c.column_name LIKE '%_key' THEN
                    'Foreign key yang menghubungkan fakta pengiriman dengan tabel dimensi.'
                WHEN c.column_name LIKE 'tanggal_%' THEN
                    'Atribut waktu yang berkaitan dengan tahapan proses pengiriman.'
                WHEN c.column_name = 'ada_keluhan_pengiriman' THEN
                    'Indikator keberadaan keluhan pelanggan terkait pengiriman.'
                ELSE
                    'Atribut fakta pengiriman untuk analisis performa dan risiko keterlambatan.'
            END

        WHEN c.table_name = 'fact_cuaca_harian' THEN
            'Atribut fakta cuaca harian berdasarkan lokasi, tanggal, dan sumber data cuaca.'

        WHEN c.table_name = 'bridge_pengiriman_produk' THEN
            'Atribut penghubung antara transaksi pengiriman dan produk yang dipesan.'

        WHEN c.table_name = 'dim_lokasi' THEN
            'Atribut dimensi lokasi yang menyimpan kode pos, wilayah administratif, dan koordinat geografis.'

        WHEN c.table_name = 'dim_pelanggan' THEN
            'Atribut dimensi pelanggan untuk analisis transaksi dan karakteristik lokasi pelanggan.'

        WHEN c.table_name = 'dim_penjual' THEN
            'Atribut dimensi penjual untuk analisis transaksi dan karakteristik lokasi penjual.'

        WHEN c.table_name = 'dim_produk' THEN
            'Atribut dimensi produk untuk analisis kategori dan karakteristik produk.'

        WHEN c.table_name = 'dim_tanggal' THEN
            'Atribut kalender untuk analisis transaksi dan pengiriman berdasarkan periode waktu.'

        WHEN c.table_name = 'dq_hasil' THEN
            'Atribut hasil pemeriksaan kualitas data, termasuk aturan, tingkat keparahan, status, dan jumlah record bermasalah.'

        ELSE
            'Atribut ' || c.column_name || ' pada tabel ' || c.table_name || '.'
    END AS description,

    CASE
        WHEN c.table_name = 'olist_customers'
            THEN 'Olist - olist_customers_dataset.csv'
        WHEN c.table_name = 'olist_geolocation'
            THEN 'Olist - olist_geolocation_dataset.csv'
        WHEN c.table_name = 'olist_order_items'
            THEN 'Olist - olist_order_items_dataset.csv'
        WHEN c.table_name = 'olist_order_payments'
            THEN 'Olist - olist_order_payments_dataset.csv'
        WHEN c.table_name = 'olist_order_reviews'
            THEN 'Olist - olist_order_reviews_dataset.csv'
        WHEN c.table_name = 'olist_orders'
            THEN 'Olist - olist_orders_dataset.csv'
        WHEN c.table_name = 'olist_products'
            THEN 'Olist - olist_products_dataset.csv'
        WHEN c.table_name = 'olist_sellers'
            THEN 'Olist - olist_sellers_dataset.csv'
        WHEN c.table_name = 'product_category_name_translation'
            THEN 'Olist - product_category_name_translation.csv'
        WHEN c.table_name = 'weather_raw'
            THEN 'Open-Meteo Historical Weather API'
        WHEN c.table_name = 'bmkg_forecast_raw'
            THEN 'BMKG Weather Forecast API'
        WHEN c.table_name = 'dim_pelanggan'
            THEN 'Olist - customers dan geolocation'
        WHEN c.table_name = 'dim_penjual'
            THEN 'Olist - sellers dan geolocation'
        WHEN c.table_name = 'dim_lokasi'
            THEN 'Olist - geolocation'
        WHEN c.table_name = 'dim_produk'
            THEN 'Olist - products dan category translation'
        WHEN c.table_name = 'dim_tanggal'
            THEN 'Generated calendar dimension'
        WHEN c.table_name = 'bridge_pengiriman_produk'
            THEN 'Olist - order items'
        WHEN c.table_name = 'fact_pengiriman'
            THEN 'Olist - orders, customers, sellers, order items, reviews; Open-Meteo'
        WHEN c.table_name = 'fact_cuaca_harian'
            THEN 'Open-Meteo Historical Weather API'
        WHEN c.table_name = 'dq_hasil'
            THEN 'Internal Data Quality Pipeline'
        ELSE
            'Internal Data Warehouse'
    END AS source_name,

    CASE
        WHEN c.table_schema = 'staging' THEN
            'Raw ingestion. Data sumber dipertahankan sebelum transformasi ELT.'

        WHEN c.table_name = 'dim_tanggal' THEN
            'Dibentuk melalui proses generasi kalender dan atribut tanggal.'

        WHEN c.table_name = 'dq_hasil' THEN
            'Dihasilkan oleh proses pemeriksaan kualitas data.'

        WHEN c.table_name = 'fact_pengiriman' THEN
            'Transformasi ELT dari data transaksi, pelanggan, penjual, produk, ulasan, lokasi, dan cuaca.'

        WHEN c.table_name = 'fact_cuaca_harian' THEN
            'Transformasi dan pemetaan data cuaca API berdasarkan lokasi dan tanggal.'

        WHEN c.table_name LIKE 'dim_%' THEN
            'Transformasi ELT untuk membentuk dimensi analitik dari data staging.'

        WHEN c.table_name = 'bridge_pengiriman_produk' THEN
            'Transformasi ELT untuk menghubungkan transaksi dengan produk yang dipesan.'

        ELSE
            'Dibentuk melalui proses transformasi ELT dari sumber terkait.'
    END AS transformation_rule

FROM information_schema.columns c

WHERE c.table_schema IN ('staging', 'dwh')
  AND c.table_name <> 'meta_katalog'

  AND NOT EXISTS (
      SELECT 1
      FROM dwh.meta_katalog m
      WHERE m.schema_name = c.table_schema
        AND m.table_name = c.table_name
        AND m.column_name = c.column_name
  );

COMMIT;
