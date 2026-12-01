-- FASE 4: AUDIT AWAL DATA WAREHOUSE
-- Pemeriksaan ini hanya membaca data, tidak mengubah tabel.

-- 1. Jumlah data seluruh tabel target
SELECT 'fact_pengiriman' AS table_name, COUNT(*) AS total_rows
FROM dwh.fact_pengiriman
UNION ALL
SELECT 'bridge_pengiriman_produk', COUNT(*)
FROM dwh.bridge_pengiriman_produk
UNION ALL
SELECT 'dim_pelanggan', COUNT(*)
FROM dwh.dim_pelanggan
UNION ALL
SELECT 'dim_penjual', COUNT(*)
FROM dwh.dim_penjual
UNION ALL
SELECT 'dim_produk', COUNT(*)
FROM dwh.dim_produk
UNION ALL
SELECT 'dim_lokasi', COUNT(*)
FROM dwh.dim_lokasi
UNION ALL
SELECT 'dim_tanggal', COUNT(*)
FROM dwh.dim_tanggal
ORDER BY table_name;


-- 2. Primary key, foreign key, unique constraint
SELECT
    tc.table_name,
    tc.constraint_type,
    tc.constraint_name,
    kcu.column_name,
    ccu.table_name AS referenced_table,
    ccu.column_name AS referenced_column
FROM information_schema.table_constraints tc
LEFT JOIN information_schema.key_column_usage kcu
    ON tc.constraint_name = kcu.constraint_name
    AND tc.table_schema = kcu.table_schema
LEFT JOIN information_schema.constraint_column_usage ccu
    ON tc.constraint_name = ccu.constraint_name
    AND tc.table_schema = ccu.table_schema
WHERE tc.table_schema = 'dwh'
AND tc.table_name IN (
    'dim_pelanggan',
    'dim_penjual',
    'dim_produk',
    'dim_lokasi',
    'dim_tanggal',
    'fact_pengiriman',
    'bridge_pengiriman_produk'
)
ORDER BY tc.table_name, tc.constraint_type, kcu.column_name;


-- 3. Struktur kolom staging dan DWH
SELECT
    table_schema,
    table_name,
    column_name,
    data_type,
    is_nullable
FROM information_schema.columns
WHERE table_schema IN ('staging', 'dwh')
AND table_name IN (
    'olist_orders',
    'olist_order_items',
    'olist_order_reviews',
    'olist_geolocation',
    'olist_customers',
    'olist_sellers',
    'olist_products',
    'dim_pelanggan',
    'dim_penjual',
    'dim_produk',
    'dim_lokasi',
    'dim_tanggal',
    'fact_pengiriman',
    'bridge_pengiriman_produk',
    'fact_cuaca_harian',
    'dq_hasil'
)
ORDER BY table_schema, table_name, ordinal_position;


-- 4. Jumlah data sumber utama
SELECT 'orders' AS source_table, COUNT(*) AS total_rows
FROM staging.olist_orders
UNION ALL
SELECT 'order_items', COUNT(*)
FROM staging.olist_order_items
UNION ALL
SELECT 'order_reviews', COUNT(*)
FROM staging.olist_order_reviews
UNION ALL
SELECT 'customers', COUNT(*)
FROM staging.olist_customers
UNION ALL
SELECT 'sellers', COUNT(*)
FROM staging.olist_sellers
UNION ALL
SELECT 'products', COUNT(*)
FROM staging.olist_products
UNION ALL
SELECT 'geolocation', COUNT(*)
FROM staging.olist_geolocation
ORDER BY source_table;


-- 5. Status pesanan
SELECT
    order_status,
    COUNT(*) AS total_orders
FROM staging.olist_orders
GROUP BY order_status
ORDER BY total_orders DESC;


-- 6. Pemeriksaan tanggal kosong
SELECT
    COUNT(*) AS total_orders,
    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(order_purchase_timestamp), '') IS NULL
    ) AS purchase_empty,
    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(order_delivered_customer_date), '') IS NULL
    ) AS delivery_empty,
    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(order_estimated_delivery_date), '') IS NULL
    ) AS estimate_empty
FROM staging.olist_orders;


-- 7. Pesanan dengan lebih dari satu seller
SELECT COUNT(*) AS multi_seller_orders
FROM (
    SELECT order_id
    FROM staging.olist_order_items
    GROUP BY order_id
    HAVING COUNT(DISTINCT seller_id) > 1
) s;


-- 8. Pesanan dengan lebih dari satu review
SELECT COUNT(*) AS multi_review_orders
FROM (
    SELECT order_id
    FROM staging.olist_order_reviews
    GROUP BY order_id
    HAVING COUNT(*) > 1
) r;


-- 9. Kelayakan pesanan untuk fact_pengiriman
SELECT
    order_status,
    COUNT(*) AS total,
    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(order_delivered_customer_date), '') IS NULL
    ) AS tanpa_tanggal_tiba,
    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(order_estimated_delivery_date), '') IS NULL
    ) AS tanpa_tanggal_estimasi,
    COUNT(*) FILTER (
        WHERE order_status = 'delivered'
        AND NULLIF(TRIM(order_delivered_customer_date), '') IS NOT NULL
        AND NULLIF(TRIM(order_estimated_delivery_date), '') IS NOT NULL
    ) AS kandidat_fact
FROM staging.olist_orders
GROUP BY order_status
ORDER BY order_status;


-- 10. Pemeriksaan format timestamp sumber
SELECT
    COUNT(*) AS total_orders,
    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(order_purchase_timestamp), '')
            !~ '^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}'
    ) AS purchase_format_invalid,
    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(order_delivered_customer_date), '') IS NOT NULL
        AND TRIM(order_delivered_customer_date)
            !~ '^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}'
    ) AS delivery_format_invalid,
    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(order_estimated_delivery_date), '') IS NOT NULL
        AND TRIM(order_estimated_delivery_date)
            !~ '^\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2}'
    ) AS estimate_format_invalid
FROM staging.olist_orders;


-- 11. Pemeriksaan nilai numerik item
SELECT
    COUNT(*) AS total_items,
    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(price), '') IS NULL
    ) AS price_empty,
    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(price), '') IS NOT NULL
        AND TRIM(price) !~ '^\d+(\.\d+)?$'
    ) AS price_invalid,
    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(freight_value), '') IS NULL
    ) AS freight_empty,
    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(freight_value), '') IS NOT NULL
        AND TRIM(freight_value) !~ '^\d+(\.\d+)?$'
    ) AS freight_invalid,
    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(order_item_id), '') IS NULL
        OR TRIM(order_item_id) !~ '^\d+$'
    ) AS item_id_invalid
FROM staging.olist_order_items;


-- 12. Pemeriksaan skor ulasan
SELECT
    COUNT(*) AS total_reviews,
    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(review_score), '') IS NULL
    ) AS score_empty,
    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(review_score), '') IS NOT NULL
        AND TRIM(review_score) !~ '^[1-5]$'
    ) AS score_invalid
FROM staging.olist_order_reviews;


-- 13. Pemeriksaan geolocation
SELECT
    COUNT(*) AS total_rows,
    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(geolocation_lat), '') IS NULL
        OR NULLIF(TRIM(geolocation_lng), '') IS NULL
    ) AS coordinate_empty,
    COUNT(*) FILTER (
        WHERE TRIM(geolocation_lat) !~ '^-?\d+(\.\d+)?$'
        OR TRIM(geolocation_lng) !~ '^-?\d+(\.\d+)?$'
    ) AS coordinate_format_invalid
FROM staging.olist_geolocation;

-- 14. Weather coverage
SELECT
    f.source_name,
    COUNT(*) AS total_rows,
    COUNT(DISTINCT f.location_key) AS total_locations,
    COUNT(DISTINCT f.date_key) AS total_dates,
    MIN(d.tanggal) AS tanggal_awal,
    MAX(d.tanggal) AS tanggal_akhir
FROM dwh.fact_cuaca_harian f
JOIN dwh.dim_tanggal d
    ON f.date_key = d.date_key
GROUP BY f.source_name
ORDER BY f.source_name;


-- 15. Validitas aktual timestamp
SELECT
    COUNT(*) AS total_orders,

    COUNT(*) FILTER (
        WHERE NOT pg_input_is_valid(
            TRIM(order_purchase_timestamp),
            'timestamp'
        )
    ) AS purchase_invalid,

    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(order_approved_at), '') IS NOT NULL
          AND NOT pg_input_is_valid(
              TRIM(order_approved_at), 'timestamp'
          )
    ) AS approved_invalid,

    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(order_delivered_carrier_date), '') IS NOT NULL
          AND NOT pg_input_is_valid(
              TRIM(order_delivered_carrier_date), 'timestamp'
          )
    ) AS carrier_invalid,

    COUNT(*) FILTER (
        WHERE NULLIF(TRIM(order_delivered_customer_date), '') IS NOT NULL
          AND NOT pg_input_is_valid(
              TRIM(order_delivered_customer_date), 'timestamp'
          )
    ) AS delivery_invalid,

    COUNT(*) FILTER (
        WHERE NOT pg_input_is_valid(
            TRIM(order_estimated_delivery_date), 'timestamp'
        )
    ) AS estimate_invalid

FROM staging.olist_orders;


-- 16. Kualitas koordinat geolocation
WITH geo AS (
    SELECT
        TRIM(geolocation_zip_code_prefix) AS zip_code,
        TRIM(geolocation_state) AS state,
        TRIM(geolocation_lat)::numeric AS lat,
        TRIM(geolocation_lng)::numeric AS lng
    FROM staging.olist_geolocation
)
SELECT
    COUNT(*) AS total_rows,

    COUNT(*) FILTER (
        WHERE lat NOT BETWEEN -34 AND 6
           OR lng NOT BETWEEN -74 AND -34
    ) AS outside_brazil_bbox,

    COUNT(DISTINCT zip_code) AS unique_zip_prefix,

    COUNT(DISTINCT state) AS unique_states,

    COUNT(*) FILTER (
        WHERE zip_code !~ '^\d{5}$'
    ) AS invalid_zip_format

FROM geo;


-- 17. ZIP prefix yang muncul di lebih dari satu state
SELECT
    geolocation_zip_code_prefix AS zip_code,
    COUNT(DISTINCT geolocation_state) AS state_count,
    STRING_AGG(
        DISTINCT geolocation_state,
        ', ' ORDER BY geolocation_state
    ) AS states
FROM staging.olist_geolocation
GROUP BY geolocation_zip_code_prefix
HAVING COUNT(DISTINCT geolocation_state) > 1
ORDER BY state_count DESC, zip_code
LIMIT 20;


-- 18. Pemeriksaan relasi sumber
SELECT
    'customer_not_found' AS issue,
    COUNT(*) AS total
FROM staging.olist_orders o
LEFT JOIN staging.olist_customers c
    ON o.customer_id = c.customer_id
WHERE c.customer_id IS NULL

UNION ALL

SELECT
    'product_not_found',
    COUNT(*)
FROM staging.olist_order_items i
LEFT JOIN staging.olist_products p
    ON i.product_id = p.product_id
WHERE p.product_id IS NULL

UNION ALL

SELECT
    'seller_not_found',
    COUNT(*)
FROM staging.olist_order_items i
LEFT JOIN staging.olist_sellers s
    ON i.seller_id = s.seller_id
WHERE s.seller_id IS NULL

UNION ALL

SELECT
    'order_not_found',
    COUNT(*)
FROM staging.olist_order_items i
LEFT JOIN staging.olist_orders o
    ON i.order_id = o.order_id
WHERE o.order_id IS NULL;


-- 19. Detail koordinat di luar perkiraan bounding box Brasil
SELECT
    geolocation_zip_code_prefix AS zip_code,
    geolocation_state AS state,
    geolocation_lat AS latitude,
    geolocation_lng AS longitude
FROM staging.olist_geolocation
WHERE
    NOT pg_input_is_valid(TRIM(geolocation_lat), 'numeric')
    OR NOT pg_input_is_valid(TRIM(geolocation_lng), 'numeric')
    OR TRIM(geolocation_lat)::numeric NOT BETWEEN -34 AND 6
    OR TRIM(geolocation_lng)::numeric NOT BETWEEN -74 AND -34
ORDER BY geolocation_state, geolocation_zip_code_prefix
LIMIT 50;


