
BEGIN;

SET LOCAL TIME ZONE 'UTC';

-- =========================================================
-- 1. PARSE TIMESTAMP DARI STAGING
-- =========================================================

DROP TABLE IF EXISTS tmp_orders_parsed;
DROP TABLE IF EXISTS tmp_geo_centroid;
DROP TABLE IF EXISTS tmp_main_seller;
DROP TABLE IF EXISTS tmp_review_latest;
DROP TABLE IF EXISTS tmp_weather_transit;
DROP TABLE IF EXISTS tmp_eligible_orders;
DROP TABLE IF EXISTS tmp_fact_source;
DROP TABLE IF EXISTS tmp_parse_errors;

CREATE TEMP TABLE tmp_orders_parsed ON COMMIT DROP AS
SELECT
    order_id,
    customer_id,
    order_status,

    CASE
        WHEN NULLIF(TRIM(order_purchase_timestamp), '') IS NOT NULL
         AND pg_input_is_valid(
             TRIM(order_purchase_timestamp),
             'timestamp without time zone'
         )
        THEN TRIM(order_purchase_timestamp)::timestamp
    END AS purchase_ts,

    CASE
        WHEN NULLIF(TRIM(order_delivered_carrier_date), '') IS NOT NULL
         AND pg_input_is_valid(
             TRIM(order_delivered_carrier_date),
             'timestamp without time zone'
         )
        THEN TRIM(order_delivered_carrier_date)::timestamp
    END AS carrier_ts,

    CASE
        WHEN NULLIF(TRIM(order_delivered_customer_date), '') IS NOT NULL
         AND pg_input_is_valid(
             TRIM(order_delivered_customer_date),
             'timestamp without time zone'
         )
        THEN TRIM(order_delivered_customer_date)::timestamp
    END AS delivered_ts,

    CASE
        WHEN NULLIF(TRIM(order_estimated_delivery_date), '') IS NOT NULL
         AND pg_input_is_valid(
             TRIM(order_estimated_delivery_date),
             'timestamp without time zone'
         )
        THEN TRIM(order_estimated_delivery_date)::timestamp
    END AS estimated_ts

FROM staging.olist_orders;


-- =========================================================
-- 2. CATAT TIMESTAMP YANG GAGAL DIPARSING
-- =========================================================

CREATE TEMP TABLE tmp_parse_errors ON COMMIT DROP AS

SELECT
    'orders'::text AS source_table,
    order_id::text AS record_id,
    'order_purchase_timestamp'::text AS column_name,
    order_purchase_timestamp::text AS raw_value
FROM staging.olist_orders
WHERE NULLIF(TRIM(order_purchase_timestamp), '') IS NOT NULL
  AND NOT pg_input_is_valid(
      TRIM(order_purchase_timestamp),
      'timestamp without time zone'
  )

UNION ALL

SELECT
    'orders',
    order_id,
    'order_delivered_carrier_date',
    order_delivered_carrier_date
FROM staging.olist_orders
WHERE NULLIF(TRIM(order_delivered_carrier_date), '') IS NOT NULL
  AND NOT pg_input_is_valid(
      TRIM(order_delivered_carrier_date),
      'timestamp without time zone'
  )

UNION ALL

SELECT
    'orders',
    order_id,
    'order_delivered_customer_date',
    order_delivered_customer_date
FROM staging.olist_orders
WHERE NULLIF(TRIM(order_delivered_customer_date), '') IS NOT NULL
  AND NOT pg_input_is_valid(
      TRIM(order_delivered_customer_date),
      'timestamp without time zone'
  )

UNION ALL

SELECT
    'orders',
    order_id,
    'order_estimated_delivery_date',
    order_estimated_delivery_date
FROM staging.olist_orders
WHERE NULLIF(TRIM(order_estimated_delivery_date), '') IS NOT NULL
  AND NOT pg_input_is_valid(
      TRIM(order_estimated_delivery_date),
      'timestamp without time zone'
  )

UNION ALL

SELECT
    'order_reviews',
    review_id,
    'review_creation_date',
    review_creation_date
FROM staging.olist_order_reviews
WHERE NULLIF(TRIM(review_creation_date), '') IS NOT NULL
  AND NOT pg_input_is_valid(
      TRIM(review_creation_date),
      'timestamp without time zone'
  )

UNION ALL

SELECT
    'order_reviews',
    review_id,
    'review_answer_timestamp',
    review_answer_timestamp
FROM staging.olist_order_reviews
WHERE NULLIF(TRIM(review_answer_timestamp), '') IS NOT NULL
  AND NOT pg_input_is_valid(
      TRIM(review_answer_timestamp),
      'timestamp without time zone'
  )

UNION ALL

SELECT
    'order_items',
    order_id || ':' || order_item_id,
    'shipping_limit_date',
    shipping_limit_date
FROM staging.olist_order_items
WHERE NULLIF(TRIM(shipping_limit_date), '') IS NOT NULL
  AND NOT pg_input_is_valid(
      TRIM(shipping_limit_date),
      'timestamp without time zone'
  );


-- =========================================================
-- 3. CENTROID GEOLOCATION PER STATE + ZIP
-- =========================================================

CREATE TEMP TABLE tmp_geo_centroid ON COMMIT DROP AS
SELECT
    TRIM(geolocation_state) AS state,
    TRIM(geolocation_zip_code_prefix) AS zip_code_prefix,
    AVG(TRIM(geolocation_lat)::numeric) AS latitude,
    AVG(TRIM(geolocation_lng)::numeric) AS longitude,
    COUNT(*) AS source_rows

FROM staging.olist_geolocation

WHERE NULLIF(TRIM(geolocation_state), '') IS NOT NULL
  AND NULLIF(TRIM(geolocation_zip_code_prefix), '') IS NOT NULL
  AND pg_input_is_valid(TRIM(geolocation_lat), 'numeric')
  AND pg_input_is_valid(TRIM(geolocation_lng), 'numeric')
  AND TRIM(geolocation_lat)::numeric BETWEEN -34 AND 6
  AND TRIM(geolocation_lng)::numeric BETWEEN -74 AND -32

GROUP BY
    TRIM(geolocation_state),
    TRIM(geolocation_zip_code_prefix);


-- =========================================================
-- 4. SELLER UTAMA: HARGA ITEM TERTINGGI
-- =========================================================

CREATE TEMP TABLE tmp_main_seller ON COMMIT DROP AS
SELECT DISTINCT ON (order_id)
    order_id,
    seller_id,
    order_item_id,
    TRIM(price)::numeric AS item_price

FROM staging.olist_order_items

WHERE pg_input_is_valid(TRIM(price), 'numeric')
  AND pg_input_is_valid(TRIM(order_item_id), 'integer')

ORDER BY
    order_id,
    TRIM(price)::numeric DESC,
    TRIM(order_item_id)::integer ASC,
    seller_id ASC;


-- =========================================================
-- 5. REVIEW TERBARU PER ORDER
-- =========================================================

CREATE TEMP TABLE tmp_review_latest ON COMMIT DROP AS
SELECT DISTINCT ON (order_id)
    order_id,
    review_id,
    CASE
        WHEN pg_input_is_valid(TRIM(review_score), 'numeric')
        THEN TRIM(review_score)::numeric
    END AS review_score,
    TRIM(review_creation_date)::timestamp AS review_created_at

FROM staging.olist_order_reviews

WHERE NULLIF(TRIM(review_creation_date), '') IS NOT NULL
  AND pg_input_is_valid(
      TRIM(review_creation_date),
      'timestamp without time zone'
  )

ORDER BY
    order_id,
    TRIM(review_creation_date)::timestamp DESC,
    review_id DESC;


-- =========================================================
-- 6. PESANAN YANG MEMENUHI SYARAT FACT
-- =========================================================

CREATE TEMP TABLE tmp_eligible_orders ON COMMIT DROP AS
SELECT *
FROM tmp_orders_parsed
WHERE LOWER(TRIM(order_status)) = 'delivered'
  AND delivered_ts IS NOT NULL
  AND estimated_ts IS NOT NULL;


-- =========================================================
-- 7. AGREGASI CUACA SELAMA TRANSIT
--    Periode: serah kurir sampai barang diterima
-- =========================================================

CREATE TEMP TABLE tmp_weather_transit ON COMMIT DROP AS
SELECT
    o.order_id,

    SUM(w.precipitation_mm) AS precip_transit_mm,

    COUNT(*) FILTER (
        WHERE w.precipitation_mm >= 1
    )::integer AS hari_hujan_transit,

    MAX(w.wind_speed_max_kmh) AS angin_maks_transit

FROM tmp_eligible_orders o

JOIN dwh.dim_lokasi loc
    ON loc.location_code = 'STATE-' || (
        SELECT TRIM(c.customer_state)
        FROM staging.olist_customers c
        WHERE c.customer_id = o.customer_id
    )
   AND loc.source_system = 'olist'

JOIN dwh.fact_cuaca_harian w
    ON w.location_key = loc.location_key
   AND w.source_name = 'open-meteo'

JOIN dwh.dim_tanggal dt
    ON dt.date_key = w.date_key
   AND dt.tanggal BETWEEN o.carrier_ts::date
                      AND o.delivered_ts::date

WHERE o.carrier_ts IS NOT NULL

GROUP BY o.order_id;


-- =========================================================
-- 8. POPULASI DIMENSI PELANGGAN
-- =========================================================

INSERT INTO dwh.dim_pelanggan (
    customer_id,
    customer_unique_id,
    zip_code_prefix,
    city,
    state,
    location_key,
    source_system
)
SELECT
    c.customer_id,
    c.customer_unique_id,
    c.customer_zip_code_prefix,
    c.customer_city,
    c.customer_state,
    loc.location_key,
    'olist'

FROM staging.olist_customers c

LEFT JOIN dwh.dim_lokasi loc
    ON loc.location_code = 'STATE-' || TRIM(c.customer_state)
   AND loc.source_system = 'olist'

ON CONFLICT (customer_id)
DO UPDATE SET
    customer_unique_id = EXCLUDED.customer_unique_id,
    zip_code_prefix = EXCLUDED.zip_code_prefix,
    city = EXCLUDED.city,
    state = EXCLUDED.state,
    location_key = EXCLUDED.location_key,
    source_system = EXCLUDED.source_system;


-- =========================================================
-- 9. POPULASI DIMENSI PENJUAL
-- =========================================================

INSERT INTO dwh.dim_penjual (
    seller_id,
    zip_code_prefix,
    city,
    state,
    location_key,
    source_system
)
SELECT
    s.seller_id,
    s.seller_zip_code_prefix,
    s.seller_city,
    s.seller_state,
    loc.location_key,
    'olist'

FROM staging.olist_sellers s

LEFT JOIN dwh.dim_lokasi loc
    ON loc.location_code = 'STATE-' || TRIM(s.seller_state)
   AND loc.source_system = 'olist'

ON CONFLICT (seller_id)
DO UPDATE SET
    zip_code_prefix = EXCLUDED.zip_code_prefix,
    city = EXCLUDED.city,
    state = EXCLUDED.state,
    location_key = EXCLUDED.location_key,
    source_system = EXCLUDED.source_system;


-- =========================================================
-- 10. POPULASI DIMENSI PRODUK
-- =========================================================

INSERT INTO dwh.dim_produk (
    product_id,
    category_name,
    category_name_english,
    name_length,
    description_length,
    photos_qty,
    weight_g,
    length_cm,
    height_cm,
    width_cm
)
SELECT
    p.product_id,
    p.product_category_name,
    tr.product_category_name_english,

    CASE
        WHEN pg_input_is_valid(TRIM(p.product_name_lenght), 'integer')
        THEN TRIM(p.product_name_lenght)::integer
    END,

    CASE
        WHEN pg_input_is_valid(TRIM(p.product_description_lenght), 'integer')
        THEN TRIM(p.product_description_lenght)::integer
    END,

    CASE
        WHEN pg_input_is_valid(TRIM(p.product_photos_qty), 'integer')
        THEN TRIM(p.product_photos_qty)::integer
    END,

    CASE
        WHEN pg_input_is_valid(TRIM(p.product_weight_g), 'numeric')
        THEN TRIM(p.product_weight_g)::numeric
    END,

    CASE
        WHEN pg_input_is_valid(TRIM(p.product_length_cm), 'numeric')
        THEN TRIM(p.product_length_cm)::numeric
    END,

    CASE
        WHEN pg_input_is_valid(TRIM(p.product_height_cm), 'numeric')
        THEN TRIM(p.product_height_cm)::numeric
    END,

    CASE
        WHEN pg_input_is_valid(TRIM(p.product_width_cm), 'numeric')
        THEN TRIM(p.product_width_cm)::numeric
    END

FROM staging.olist_products p

LEFT JOIN staging.product_category_name_translation tr
    ON tr.product_category_name = p.product_category_name

ON CONFLICT (product_id)
DO UPDATE SET
    category_name = EXCLUDED.category_name,
    category_name_english = EXCLUDED.category_name_english,
    name_length = EXCLUDED.name_length,
    description_length = EXCLUDED.description_length,
    photos_qty = EXCLUDED.photos_qty,
    weight_g = EXCLUDED.weight_g,
    length_cm = EXCLUDED.length_cm,
    height_cm = EXCLUDED.height_cm,
    width_cm = EXCLUDED.width_cm;


-- =========================================================
-- 11. BERSIHKAN FACT DAN BRIDGE LAMA
-- =========================================================

DELETE FROM dwh.bridge_pengiriman_produk;
DELETE FROM dwh.fact_pengiriman;


-- =========================================================
-- 12. SIAPKAN SUMBER FACT PENGIRIMAN
-- =========================================================

CREATE TEMP TABLE tmp_fact_source ON COMMIT DROP AS
SELECT
    o.order_id,

    dc.customer_key,
    ds.seller_key,

    db.date_key AS tanggal_beli_key,
    dh.date_key AS tanggal_serah_kurir_key,
    dt.date_key AS tanggal_tiba_key,
    de.date_key AS tanggal_estimasi_key,

    lc.location_key AS lokasi_pelanggan_key,
    ls.location_key AS lokasi_penjual_key,

    o.customer_id,
    ms.seller_id,

    o.purchase_ts AT TIME ZONE 'America/Sao_Paulo'
        AS tanggal_beli,

    o.carrier_ts AT TIME ZONE 'America/Sao_Paulo'
        AS tanggal_serah_kurir,

    o.delivered_ts AT TIME ZONE 'America/Sao_Paulo'
        AS tanggal_tiba,

    o.estimated_ts AT TIME ZONE 'America/Sao_Paulo'
        AS tanggal_estimasi,

    (o.delivered_ts::date - o.estimated_ts::date)::integer
        AS delay_days,

    (o.delivered_ts::date > o.estimated_ts::date)
        AS is_late,

    CASE
        WHEN gc.latitude IS NOT NULL
         AND gs.latitude IS NOT NULL
        THEN
            2 * 6371 * ASIN(
                SQRT(
                    LEAST(
                        1.0,
                        GREATEST(
                            0.0,
                            POWER(
                                SIN(RADIANS(
                                    gc.latitude - gs.latitude
                                ) / 2),
                                2
                            )
                            +
                            COS(RADIANS(gc.latitude))
                            * COS(RADIANS(gs.latitude))
                            * POWER(
                                SIN(RADIANS(
                                    gc.longitude - gs.longitude
                                ) / 2),
                                2
                            )
                        )
                    )
                )
            )::numeric
    END AS jarak_km,

    rv.review_score,

    NULL::boolean AS ada_keluhan_pengiriman,

    c.customer_state AS state_pelanggan,
    s.seller_state AS state_penjual,

    wt.precip_transit_mm,
    wt.hari_hujan_transit,
    wt.angin_maks_transit,

    o.order_status

FROM tmp_eligible_orders o

JOIN staging.olist_customers c
    ON c.customer_id = o.customer_id

JOIN dwh.dim_pelanggan dc
    ON dc.customer_id = o.customer_id

LEFT JOIN tmp_main_seller ms
    ON ms.order_id = o.order_id

LEFT JOIN staging.olist_sellers s
    ON s.seller_id = ms.seller_id

LEFT JOIN dwh.dim_penjual ds
    ON ds.seller_id = ms.seller_id

LEFT JOIN dwh.dim_lokasi lc
    ON lc.location_code = 'STATE-' || TRIM(c.customer_state)
   AND lc.source_system = 'olist'

LEFT JOIN dwh.dim_lokasi ls
    ON ls.location_code = 'STATE-' || TRIM(s.seller_state)
   AND ls.source_system = 'olist'

LEFT JOIN tmp_geo_centroid gc
    ON gc.state = TRIM(c.customer_state)
   AND gc.zip_code_prefix = TRIM(c.customer_zip_code_prefix)

LEFT JOIN tmp_geo_centroid gs
    ON gs.state = TRIM(s.seller_state)
   AND gs.zip_code_prefix = TRIM(s.seller_zip_code_prefix)

LEFT JOIN dwh.dim_tanggal db
    ON db.tanggal = o.purchase_ts::date

LEFT JOIN dwh.dim_tanggal dh
    ON dh.tanggal = o.carrier_ts::date

LEFT JOIN dwh.dim_tanggal dt
    ON dt.tanggal = o.delivered_ts::date

LEFT JOIN dwh.dim_tanggal de
    ON de.tanggal = o.estimated_ts::date

LEFT JOIN tmp_review_latest rv
    ON rv.order_id = o.order_id

LEFT JOIN tmp_weather_transit wt
    ON wt.order_id = o.order_id;


-- =========================================================
-- 13. ISI FACT PENGIRIMAN
-- =========================================================

INSERT INTO dwh.fact_pengiriman (
    order_id,
    customer_key,
    seller_key,
    tanggal_beli_key,
    tanggal_serah_kurir_key,
    tanggal_tiba_key,
    tanggal_estimasi_key,
    lokasi_pelanggan_key,
    lokasi_penjual_key,
    customer_id,
    seller_id,
    tanggal_beli,
    tanggal_serah_kurir,
    tanggal_tiba,
    tanggal_estimasi,
    delay_days,
    is_late,
    jarak_km,
    review_score,
    ada_keluhan_pengiriman,
    state_pelanggan,
    state_penjual,
    precip_transit_mm,
    hari_hujan_transit,
    angin_maks_transit,
    order_status,
    loaded_at
)
SELECT
    order_id,
    customer_key,
    seller_key,
    tanggal_beli_key,
    tanggal_serah_kurir_key,
    tanggal_tiba_key,
    tanggal_estimasi_key,
    lokasi_pelanggan_key,
    lokasi_penjual_key,
    customer_id,
    seller_id,
    tanggal_beli,
    tanggal_serah_kurir,
    tanggal_tiba,
    tanggal_estimasi,
    delay_days,
    is_late,
    jarak_km,
    review_score,
    ada_keluhan_pengiriman,
    state_pelanggan,
    state_penjual,
    precip_transit_mm,
    hari_hujan_transit,
    angin_maks_transit,
    order_status,
    NOW()
FROM tmp_fact_source;


-- =========================================================
-- 14. ISI BRIDGE PENGIRIMAN PRODUK
-- =========================================================

INSERT INTO dwh.bridge_pengiriman_produk (
    order_id,
    product_key,
    seller_id,
    order_item_id,
    quantity,
    price,
    freight_value
)
SELECT
    oi.order_id,
    dp.product_key,
    oi.seller_id,
    TRIM(oi.order_item_id)::integer,
    1,
    TRIM(oi.price)::numeric,
    TRIM(oi.freight_value)::numeric

FROM staging.olist_order_items oi

JOIN dwh.fact_pengiriman f
    ON f.order_id = oi.order_id

JOIN dwh.dim_produk dp
    ON dp.product_id = oi.product_id

WHERE pg_input_is_valid(TRIM(oi.order_item_id), 'integer')
  AND pg_input_is_valid(TRIM(oi.price), 'numeric')
  AND pg_input_is_valid(TRIM(oi.freight_value), 'numeric');


-- =========================================================
-- 15. LAPORAN PARSE ERROR
-- =========================================================

SELECT
    source_table,
    column_name,
    COUNT(*) AS failed_rows
FROM tmp_parse_errors
GROUP BY source_table, column_name
ORDER BY source_table, column_name;

SELECT *
FROM tmp_parse_errors
ORDER BY source_table, record_id
LIMIT 30;


-- =========================================================
-- 16. RINGKASAN HASIL TRANSFORMASI
-- =========================================================

SELECT 'dim_pelanggan' AS table_name, COUNT(*) AS total_rows
FROM dwh.dim_pelanggan

UNION ALL

SELECT 'dim_penjual', COUNT(*)
FROM dwh.dim_penjual

UNION ALL

SELECT 'dim_produk', COUNT(*)
FROM dwh.dim_produk

UNION ALL

SELECT 'fact_pengiriman', COUNT(*)
FROM dwh.fact_pengiriman

UNION ALL

SELECT 'bridge_pengiriman_produk', COUNT(*)
FROM dwh.bridge_pengiriman_produk;


COMMIT;


-- =========================================================
-- 17. AUDIT DASAR SETELAH COMMIT
-- =========================================================

SELECT
    COUNT(*) AS total_fact,
    COUNT(DISTINCT order_id) AS unique_order,
    COUNT(*) FILTER (WHERE is_late = TRUE) AS late_orders,
    COUNT(*) FILTER (WHERE is_late = FALSE) AS on_time_orders,
    COUNT(*) FILTER (WHERE jarak_km IS NULL) AS missing_distance,
    COUNT(*) FILTER (WHERE review_score IS NULL) AS missing_review,
    COUNT(*) FILTER (WHERE precip_transit_mm IS NULL) AS missing_weather
FROM dwh.fact_pengiriman;

SELECT
    COUNT(*) AS total_bridge,
    COUNT(DISTINCT order_id) AS orders_with_items,
    COUNT(DISTINCT (order_id, order_item_id)) AS unique_order_items
FROM dwh.bridge_pengiriman_produk;
