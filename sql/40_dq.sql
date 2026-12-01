
WITH
orders AS (
    SELECT
        *,
        NULLIF(BTRIM(order_purchase_timestamp), '')::timestamp AS purchase_ts,
        NULLIF(BTRIM(order_approved_at), '')::timestamp AS approved_ts,
        NULLIF(BTRIM(order_delivered_carrier_date), '')::timestamp AS carrier_ts,
        NULLIF(BTRIM(order_delivered_customer_date), '')::timestamp AS arrival_ts,
        NULLIF(BTRIM(order_estimated_delivery_date), '')::timestamp AS estimated_ts
    FROM staging.olist_orders
),
reviews AS (
    SELECT
        *,
        NULLIF(BTRIM(review_score), '')::integer AS score,
        NULLIF(BTRIM(review_comment_message), '') AS comment_text,
        NULLIF(BTRIM(review_creation_date), '')::timestamp AS review_ts
    FROM staging.olist_order_reviews
),
latest_reviews AS (
    SELECT DISTINCT ON (order_id) *
    FROM reviews
    ORDER BY order_id, review_ts DESC NULLS LAST, review_id DESC
),
geo AS (
    SELECT
        geolocation_zip_code_prefix AS zip,
        UPPER(BTRIM(geolocation_state)) AS state,
        COUNT(*) AS row_count,
        AVG(NULLIF(BTRIM(geolocation_lat), '')::numeric) AS lat,
        AVG(NULLIF(BTRIM(geolocation_lng), '')::numeric) AS lng
    FROM staging.olist_geolocation
    GROUP BY geolocation_zip_code_prefix, UPPER(BTRIM(geolocation_state))
),
geo_zip AS (
    SELECT
        geolocation_zip_code_prefix AS zip,
        COUNT(DISTINCT UPPER(BTRIM(geolocation_state))) AS state_count
    FROM staging.olist_geolocation
    GROUP BY geolocation_zip_code_prefix
),
month_bounds AS (
    SELECT
        MIN(DATE_TRUNC('month', purchase_ts))::date AS first_month,
        MAX(DATE_TRUNC('month', purchase_ts))::date AS last_month
    FROM orders
    WHERE purchase_ts IS NOT NULL
),
monthly AS (
    SELECT
        DATE_TRUNC('month', purchase_ts)::date AS month_start,
        COUNT(*)::bigint AS order_count
    FROM orders
    WHERE purchase_ts IS NOT NULL
    GROUP BY 1
),
month_audit AS (
    SELECT
        gs.month_start::date,
        COALESCE(m.order_count, 0)::bigint AS order_count
    FROM month_bounds b
    CROSS JOIN LATERAL GENERATE_SERIES(
        b.first_month,
        b.last_month,
        INTERVAL '1 month'
    ) AS gs(month_start)
    LEFT JOIN monthly m
      ON m.month_start = gs.month_start::date
    WHERE gs.month_start::date > b.first_month
      AND gs.month_start::date < b.last_month
),
metrics AS (

    SELECT 'C1' AS rule_code, 'staging' AS schema_name,
           'olist_orders' AS table_name,
           'Delivered order tanpa tanggal tiba' AS rule_description,
           COUNT(*)::bigint AS records_checked,
           COUNT(*) FILTER (WHERE arrival_ts IS NULL)::bigint AS records_failed,
           (SELECT COUNT(*) FROM dwh.fact_pengiriman)::bigint AS after_checked,
           (SELECT COUNT(*) FROM dwh.fact_pengiriman WHERE tanggal_tiba IS NULL)::bigint AS after_failed,
           jsonb_build_object(
               'excluded_from_delivery_analysis',
               COUNT(*) FILTER (WHERE arrival_ts IS NULL),
               'action', 'Order delivered tanpa tanggal tiba tidak dimasukkan ke fact pengiriman'
           ) AS details
    FROM orders
    WHERE order_status = 'delivered'

    UNION ALL

    SELECT 'C2', 'staging', 'olist_order_reviews',
           'Komentar ulasan kosong',
           COUNT(*)::bigint,
           COUNT(*) FILTER (WHERE comment_text IS NULL)::bigint,
           COUNT(*) FILTER (WHERE comment_text IS NOT NULL)::bigint,
           0::bigint,
           jsonb_build_object(
               'action', 'Komentar kosong dikeluarkan dari analisis teks, data sumber dipertahankan'
           )
    FROM reviews

    UNION ALL

    SELECT 'C3', 'staging', 'olist_orders',
           'Tanggal persetujuan order kosong',
           COUNT(*)::bigint,
           COUNT(*) FILTER (WHERE approved_ts IS NULL)::bigint,
           COUNT(*)::bigint,
           COUNT(*) FILTER (WHERE approved_ts IS NULL)::bigint,
           jsonb_build_object(
               'action', 'Nilai kosong dipertahankan; tidak direkonstruksi tanpa sumber'
           )
    FROM orders

    UNION ALL

    SELECT 'U1', 'staging', 'olist_geolocation',
           'ZIP-state memiliki lebih dari satu baris geolokasi',
           COUNT(*)::bigint,
           COUNT(*) FILTER (WHERE row_count > 1)::bigint,
           COUNT(*)::bigint,
           0::bigint,
           jsonb_build_object(
               'raw_geolocation_rows',
               (SELECT COUNT(*) FROM staging.olist_geolocation),
               'unique_zip_state_groups', COUNT(*),
               'duplicate_extra_rows',
               COALESCE(SUM(row_count - 1), 0),
               'ambiguous_zip_prefixes',
               (SELECT COUNT(*) FROM geo_zip WHERE state_count > 1),
               'action', 'Koordinat diagregasi dengan rata-rata per pasangan ZIP prefix dan state; data mentah dipertahankan'
           )
    FROM geo

    UNION ALL

    SELECT 'U2', 'staging', 'olist_order_reviews',
           'Order memiliki lebih dari satu ulasan',
           COUNT(*)::bigint,
           COUNT(*) FILTER (WHERE review_count > 1)::bigint,
           (SELECT COUNT(*) FROM latest_reviews)::bigint,
           0::bigint,
           jsonb_build_object(
               'raw_review_rows', (SELECT COUNT(*) FROM reviews),
               'action', 'Pilih ulasan terbaru per order berdasarkan review_creation_date'
           )
    FROM (
        SELECT order_id, COUNT(*) AS review_count
        FROM reviews
        GROUP BY order_id
    ) r

    UNION ALL

    SELECT 'U3', 'staging', 'olist_orders',
           'Duplikasi order_id pada tabel orders',
           COUNT(*)::bigint,
           COUNT(*) FILTER (WHERE duplicate_count > 1)::bigint,
           (SELECT COUNT(*) FROM dwh.fact_pengiriman)::bigint,
           (
               SELECT COUNT(*)::bigint
               FROM (
                   SELECT order_id
                   FROM dwh.fact_pengiriman
                   GROUP BY order_id
                   HAVING COUNT(*) > 1
               ) d
           ),
           jsonb_build_object(
               'action', 'Grain fact_pengiriman satu baris per order_id'
           )
    FROM (
        SELECT order_id, COUNT(*) AS duplicate_count
        FROM staging.olist_orders
        GROUP BY order_id
    ) d

    UNION ALL

    SELECT 'U4', 'staging', 'bmkg_forecast_raw',
           'Duplikasi polling BMKG',
           COUNT(*)::bigint,
           COALESCE(SUM(duplicate_count - 1), 0)::bigint,
           COUNT(*)::bigint,
           COALESCE(SUM(duplicate_count - 1), 0)::bigint,
           jsonb_build_object(
               'action', 'Pemeriksaan berdasarkan kombinasi adm4 dan analysis_date',
               'note',
               CASE
                   WHEN COUNT(*) = 0 THEN 'Belum ada data BMKG; tidak dapat dinilai'
                   ELSE 'Data polling BMKG tersedia'
               END
           )
    FROM (
        SELECT adm4, analysis_date, COUNT(*) AS duplicate_count
        FROM staging.bmkg_forecast_raw
        GROUP BY adm4, analysis_date
    ) b

    UNION ALL

    SELECT 'V1', 'staging', 'olist_orders',
           'Tanggal tiba lebih awal daripada tanggal pembelian',
           COUNT(*)::bigint,
           COUNT(*) FILTER (WHERE arrival_ts < purchase_ts)::bigint,
           (SELECT COUNT(*) FROM dwh.fact_pengiriman)::bigint,
           (SELECT COUNT(*) FROM dwh.fact_pengiriman WHERE tanggal_tiba < tanggal_beli)::bigint,
           jsonb_build_object(
               'action', 'Baris dengan urutan tanggal tidak valid dikeluarkan dari analisis durasi'
           )
    FROM orders
    WHERE arrival_ts IS NOT NULL AND purchase_ts IS NOT NULL

    UNION ALL

    SELECT 'V2', 'staging', 'olist_orders',
           'Tanggal serah ke kurir lebih awal daripada tanggal pembelian',
           COUNT(*)::bigint,
           COUNT(*) FILTER (WHERE carrier_ts < purchase_ts)::bigint,
           (SELECT COUNT(*) FROM dwh.fact_pengiriman)::bigint,
           (
               SELECT COUNT(*)
               FROM dwh.fact_pengiriman
               WHERE tanggal_serah_kurir < tanggal_beli
           )::bigint,
           jsonb_build_object(
               'invalid_source_rows',
               COUNT(*) FILTER (WHERE carrier_ts < purchase_ts),
               'invalid_fact_rows',
               (
                   SELECT COUNT(*)
                   FROM dwh.fact_pengiriman
                   WHERE tanggal_serah_kurir < tanggal_beli
               ),
               'action', 'Order dengan urutan tanggal tidak valid dikecualikan dari analisis durasi transit; fact historis dipertahankan'
           )
    FROM orders
    WHERE carrier_ts IS NOT NULL AND purchase_ts IS NOT NULL

    UNION ALL

    SELECT 'V3', 'staging', 'olist_geolocation',
           'Koordinat di luar bounding box pemeriksaan Brasil',
           COUNT(*)::bigint,
           COUNT(*) FILTER (
               WHERE lat NOT BETWEEN -34 AND 6
                  OR lng NOT BETWEEN -74 AND -32
           )::bigint,
           COUNT(*)::bigint,
           COUNT(*) FILTER (
               WHERE lat NOT BETWEEN -34 AND 6
                  OR lng NOT BETWEEN -74 AND -32
           )::bigint,
           jsonb_build_object(
               'bounds', jsonb_build_object(
                   'lat', '[-34, 6]',
                   'lng', '[-74, -32]'
               ),
               'aggregation', 'Rata-rata koordinat per ZIP-state',
               'ambiguous_zip_prefixes',
               (SELECT COUNT(*) FROM geo_zip WHERE state_count > 1),
               'action', 'Pengukuran sesudah menggunakan granularitas ZIP-state yang sama; koordinat di luar batas ditandai, bukan dihapus',
               'note', 'Bounding box merupakan heuristik QA, bukan batas administratif resmi'
           )
    FROM geo

    UNION ALL

    SELECT 'V4', 'staging', 'olist_order_reviews',
           'Review score di luar rentang 1 sampai 5',
           COUNT(*)::bigint,
           COUNT(*) FILTER (WHERE score IS NOT NULL AND score NOT BETWEEN 1 AND 5)::bigint,
           (SELECT COUNT(*) FROM dwh.fact_pengiriman WHERE review_score IS NOT NULL)::bigint,
           (SELECT COUNT(*) FROM dwh.fact_pengiriman WHERE review_score IS NOT NULL AND review_score NOT BETWEEN 1 AND 5)::bigint,
           jsonb_build_object(
               'action', 'Skor di luar rentang tidak digunakan dalam analisis rating'
           )
    FROM reviews
    WHERE score IS NOT NULL

    UNION ALL

    SELECT 'V5', 'staging', 'olist_orders',
           'Tanggal estimasi lebih awal daripada tanggal pembelian',
           COUNT(*)::bigint,
           COUNT(*) FILTER (WHERE estimated_ts < purchase_ts)::bigint,
           (SELECT COUNT(*) FROM dwh.fact_pengiriman)::bigint,
           (SELECT COUNT(*) FROM dwh.fact_pengiriman WHERE tanggal_estimasi < tanggal_beli)::bigint,
           jsonb_build_object(
               'action', 'Baris dengan estimasi sebelum pembelian dikeluarkan dari analisis keterlambatan'
           )
    FROM orders
    WHERE estimated_ts IS NOT NULL AND purchase_ts IS NOT NULL

    UNION ALL

    SELECT 'T1', 'dwh', 'fact_pengiriman',
           'Persentase order terlambat',
           COUNT(*)::bigint,
           COUNT(*) FILTER (WHERE is_late IS TRUE)::bigint,
           COUNT(*)::bigint,
           COUNT(*) FILTER (WHERE is_late IS TRUE)::bigint,
           jsonb_build_object(
               'late_rate_percent',
               ROUND(
                   100.0 * COUNT(*) FILTER (WHERE is_late IS TRUE)
                   / NULLIF(COUNT(*), 0), 2
               )
           )
    FROM dwh.fact_pengiriman
    WHERE is_late IS NOT NULL

    UNION ALL

    SELECT 'T2', 'staging', 'olist_orders',
           'Bulan dengan jumlah order di bawah ambang minimum',
           COUNT(*)::bigint,
           COUNT(*) FILTER (WHERE order_count < 100)::bigint,
           COUNT(*)::bigint,
           COUNT(*) FILTER (WHERE order_count < 100)::bigint,
           jsonb_build_object(
               'minimum_orders', 100,
               'excluded_boundary_months', (
                   SELECT jsonb_build_array(first_month, last_month)
                   FROM month_bounds
               ),
               'monthly_counts', (
                   SELECT jsonb_agg(
                       jsonb_build_object(
                           'month', month_start,
                           'orders', order_count,
                           'below_threshold', order_count < 100
                       ) ORDER BY month_start
                   )
                   FROM month_audit
               ),
               'action', 'Bulan pertama dan terakhir dikeluarkan karena observasi parsial. Bulan kosong dan bulan dengan order di bawah 100 tetap ditandai untuk investigasi'
           )
    FROM month_audit

    UNION ALL

    SELECT 'T3', 'dwh', 'fact_cuaca_harian',
           'Umur snapshot cuaca Open-Meteo',
           CASE WHEN MAX(fetched_at) IS NULL THEN 0 ELSE 1 END::bigint,
           CASE
               WHEN MAX(fetched_at) IS NULL THEN 0
               WHEN CURRENT_TIMESTAMP - MAX(fetched_at) > INTERVAL '24 hours' THEN 1
               ELSE 0
           END::bigint,
           CASE WHEN MAX(fetched_at) IS NULL THEN 0 ELSE 1 END::bigint,
           CASE
               WHEN MAX(fetched_at) IS NULL THEN 0
               WHEN CURRENT_TIMESTAMP - MAX(fetched_at) > INTERVAL '24 hours' THEN 1
               ELSE 0
           END::bigint,
           jsonb_build_object(
               'latest_snapshot', MAX(fetched_at),
               'age_hours',
               ROUND(
                   EXTRACT(EPOCH FROM (
                       CURRENT_TIMESTAMP - MAX(fetched_at)
                   )) / 3600.0, 2
               ),
               'threshold_hours', 24
           )
    FROM dwh.fact_cuaca_harian
    WHERE source_name = 'open-meteo'

    UNION ALL

    SELECT 'K1', 'staging', 'olist_customers',
           'State customer tidak cocok dengan geolokasi ZIP prefix yang tidak ambigu',
           COUNT(*)::bigint,
           COUNT(*) FILTER (
               WHERE UPPER(BTRIM(c.customer_state)) <> g.state
           )::bigint,
           COUNT(*)::bigint,
           COUNT(*) FILTER (
               WHERE UPPER(BTRIM(c.customer_state)) <> g.state
           )::bigint,
           jsonb_build_object(
               'ambiguous_zip_prefixes',
               (SELECT COUNT(*) FROM geo_zip WHERE state_count > 1),
               'excluded_ambiguous_zip_customers',
               (
                   SELECT COUNT(*)
                   FROM staging.olist_customers c2
                   JOIN geo_zip z
                     ON z.zip = c2.customer_zip_code_prefix
                   WHERE z.state_count > 1
               ),
               'action', 'ZIP prefix yang memiliki lebih dari satu state dikeluarkan dari perbandingan'
           )
    FROM staging.olist_customers c
    JOIN (
        SELECT zip, MIN(state) AS state
        FROM geo
        GROUP BY zip
        HAVING COUNT(*) = 1
    ) g
      ON g.zip = c.customer_zip_code_prefix
)
SELECT
    rule_code,
    schema_name,
    table_name,
    rule_description,
    records_checked,
    records_failed,
    after_checked,
    after_failed,
    details
FROM metrics
ORDER BY rule_code;
