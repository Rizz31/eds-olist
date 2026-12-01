
-- =========================================================
-- AUDIT HASIL TRANSFORMASI FASE 4
-- =========================================================

-- 1. Rekonsiliasi jumlah order sumber dan fact
SELECT
    (SELECT COUNT(*)
     FROM staging.olist_orders
     WHERE LOWER(TRIM(order_status)) = 'delivered')
        AS delivered_source,

    (SELECT COUNT(*)
     FROM dwh.fact_pengiriman)
        AS fact_rows,

    (SELECT COUNT(*)
     FROM staging.olist_orders
     WHERE LOWER(TRIM(order_status)) = 'delivered'
       AND NULLIF(TRIM(order_delivered_customer_date), '') IS NOT NULL
       AND NULLIF(TRIM(order_estimated_delivery_date), '') IS NOT NULL)
        AS expected_fact;


-- 2. Periksa duplikasi order
SELECT
    COUNT(*) AS total_rows,
    COUNT(DISTINCT order_id) AS unique_orders,
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_orders
FROM dwh.fact_pengiriman;


-- 3. Periksa foreign key yang kosong
SELECT
    COUNT(*) FILTER (WHERE customer_key IS NULL) AS missing_customer_key,
    COUNT(*) FILTER (WHERE seller_key IS NULL) AS missing_seller_key,
    COUNT(*) FILTER (WHERE tanggal_beli_key IS NULL) AS missing_purchase_date_key,
    COUNT(*) FILTER (WHERE tanggal_tiba_key IS NULL) AS missing_delivery_date_key,
    COUNT(*) FILTER (WHERE tanggal_estimasi_key IS NULL) AS missing_estimate_date_key,
    COUNT(*) FILTER (WHERE lokasi_pelanggan_key IS NULL) AS missing_customer_location,
    COUNT(*) FILTER (WHERE lokasi_penjual_key IS NULL) AS missing_seller_location
FROM dwh.fact_pengiriman;


-- 4. Periksa konsistensi perhitungan keterlambatan
SELECT
    COUNT(*) AS total_fact,
    COUNT(*) FILTER (
        WHERE delay_days <> ((tanggal_tiba AT TIME ZONE 'America/Sao_Paulo')::date - (tanggal_estimasi AT TIME ZONE 'America/Sao_Paulo')::date)
    ) AS incorrect_delay,
    COUNT(*) FILTER (
        WHERE is_late IS DISTINCT FROM (delay_days > 0)
    ) AS incorrect_late_flag,
    COUNT(*) FILTER (
        WHERE delay_days IS NULL OR is_late IS NULL
    ) AS missing_delay
FROM dwh.fact_pengiriman;


-- 5. Distribusi keterlambatan
SELECT
    CASE
        WHEN delay_days > 0 THEN 'Terlambat'
        WHEN delay_days = 0 THEN 'Tepat pada estimasi'
        WHEN delay_days < 0 THEN 'Lebih cepat'
        ELSE 'Tidak diketahui'
    END AS delivery_category,
    COUNT(*) AS total_orders
FROM dwh.fact_pengiriman
GROUP BY 1
ORDER BY total_orders DESC;


-- 6. Pemeriksaan jarak
SELECT
    COUNT(*) AS total_fact,
    COUNT(*) FILTER (WHERE jarak_km IS NULL) AS missing_distance,
    COUNT(*) FILTER (WHERE jarak_km < 0) AS negative_distance,
    COUNT(*) FILTER (WHERE jarak_km > 20000) AS distance_over_20000_km,
    MIN(jarak_km) AS minimum_km,
    MAX(jarak_km) AS maximum_km,
    ROUND(AVG(jarak_km), 2) AS average_km
FROM dwh.fact_pengiriman;


-- 7. Pemeriksaan review
SELECT
    COUNT(*) AS total_fact,
    COUNT(*) FILTER (WHERE review_score IS NULL) AS missing_review,
    COUNT(*) FILTER (
        WHERE review_score IS NOT NULL
          AND review_score NOT BETWEEN 1 AND 5
    ) AS invalid_review
FROM dwh.fact_pengiriman;


-- 8. Pemeriksaan cuaca transit
SELECT
    COUNT(*) AS total_fact,
    COUNT(*) FILTER (WHERE precip_transit_mm IS NULL) AS missing_precipitation,
    COUNT(*) FILTER (WHERE hari_hujan_transit IS NULL) AS missing_rain_days,
    COUNT(*) FILTER (WHERE angin_maks_transit IS NULL) AS missing_wind,
    COUNT(*) FILTER (WHERE hari_hujan_transit < 0) AS invalid_rain_days
FROM dwh.fact_pengiriman;


-- 9. Pemeriksaan bridge
SELECT
    COUNT(*) AS total_bridge,
    COUNT(DISTINCT order_id) AS orders_with_items,
    COUNT(DISTINCT (order_id, order_item_id)) AS unique_order_items,
    COUNT(*) FILTER (WHERE quantity <> 1) AS invalid_quantity,
    COUNT(*) FILTER (WHERE price IS NULL OR freight_value IS NULL)
        AS missing_item_values
FROM dwh.bridge_pengiriman_produk;


-- 10. Rekonsiliasi bridge dengan item sumber
SELECT
    COUNT(*) AS expected_bridge_rows
FROM staging.olist_order_items oi
JOIN dwh.fact_pengiriman f
    ON f.order_id = oi.order_id;


-- 11. Periksa status order di fact
SELECT
    order_status,
    COUNT(*) AS total_orders
FROM dwh.fact_pengiriman
GROUP BY order_status
ORDER BY total_orders DESC;


-- 12. Sampel 10 order untuk pemeriksaan manual
SELECT
    order_id,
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
    precip_transit_mm,
    hari_hujan_transit,
    angin_maks_transit
FROM dwh.fact_pengiriman
ORDER BY MD5(order_id)
LIMIT 10;


-- 13. Verifikasi delay menggunakan tanggal lokal Brasil
SELECT
    COUNT(*) AS total_fact,

    COUNT(*) FILTER (
        WHERE delay_days <>
        (
            (tanggal_tiba AT TIME ZONE 'America/Sao_Paulo')::date
            -
            (tanggal_estimasi AT TIME ZONE 'America/Sao_Paulo')::date
        )
    ) AS incorrect_delay_local,

    COUNT(*) FILTER (
        WHERE delay_days <>
        ((tanggal_tiba AT TIME ZONE 'America/Sao_Paulo')::date - (tanggal_estimasi AT TIME ZONE 'America/Sao_Paulo')::date)
    ) AS incorrect_delay_utc

FROM dwh.fact_pengiriman;


-- 14. Tampilkan rentang tanggal dimensi
SELECT
    MIN(tanggal) AS min_date,
    MAX(tanggal) AS max_date,
    COUNT(*) AS total_dates
FROM dwh.dim_tanggal;


-- 15. Cari tanggal estimasi yang belum tersedia di dimensi
SELECT
    f.order_id,
    f.tanggal_estimasi,
    (f.tanggal_estimasi AT TIME ZONE 'America/Sao_Paulo')::date
        AS tanggal_estimasi_lokal
FROM dwh.fact_pengiriman f
LEFT JOIN dwh.dim_tanggal d
    ON d.tanggal =
       (f.tanggal_estimasi AT TIME ZONE 'America/Sao_Paulo')::date
WHERE d.date_key IS NULL
LIMIT 20;


-- 16. Periksa rentang tanggal dari sumber
SELECT
    MIN(
        CASE
            WHEN pg_input_is_valid(
                TRIM(order_purchase_timestamp),
                'timestamp without time zone'
            )
            THEN TRIM(order_purchase_timestamp)::timestamp::date
        END
    ) AS min_purchase,

    MAX(
        CASE
            WHEN pg_input_is_valid(
                TRIM(order_delivered_customer_date),
                'timestamp without time zone'
            )
            THEN TRIM(order_delivered_customer_date)::timestamp::date
        END
    ) AS max_delivery,

    MAX(
        CASE
            WHEN pg_input_is_valid(
                TRIM(order_estimated_delivery_date),
                'timestamp without time zone'
            )
            THEN TRIM(order_estimated_delivery_date)::timestamp::date
        END
    ) AS max_estimate

FROM staging.olist_orders;

-- Audit rentang tanggal seluruh kolom timestamp order
WITH source_dates AS (
    SELECT
        'purchase' AS date_type,
        CASE
            WHEN pg_input_is_valid(
                TRIM(order_purchase_timestamp),
                'timestamp without time zone'
            )
            THEN TRIM(order_purchase_timestamp)::timestamp::date
        END AS tanggal
    FROM staging.olist_orders

    UNION ALL

    SELECT
        'approved',
        CASE
            WHEN pg_input_is_valid(
                TRIM(order_approved_at),
                'timestamp without time zone'
            )
            THEN TRIM(order_approved_at)::timestamp::date
        END
    FROM staging.olist_orders

    UNION ALL

    SELECT
        'carrier',
        CASE
            WHEN pg_input_is_valid(
                TRIM(order_delivered_carrier_date),
                'timestamp without time zone'
            )
            THEN TRIM(order_delivered_carrier_date)::timestamp::date
        END
    FROM staging.olist_orders

    UNION ALL

    SELECT
        'delivered',
        CASE
            WHEN pg_input_is_valid(
                TRIM(order_delivered_customer_date),
                'timestamp without time zone'
            )
            THEN TRIM(order_delivered_customer_date)::timestamp::date
        END
    FROM staging.olist_orders

    UNION ALL

    SELECT
        'estimated',
        CASE
            WHEN pg_input_is_valid(
                TRIM(order_estimated_delivery_date),
                'timestamp without time zone'
            )
            THEN TRIM(order_estimated_delivery_date)::timestamp::date
        END
    FROM staging.olist_orders
)
SELECT
    date_type,
    MIN(tanggal) AS min_date,
    MAX(tanggal) AS max_date,
    COUNT(tanggal) AS valid_dates,
    COUNT(*) FILTER (WHERE tanggal IS NULL) AS invalid_or_empty
FROM source_dates
GROUP BY date_type
ORDER BY date_type;
