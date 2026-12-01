BEGIN;

WITH source_dates AS (
    SELECT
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
        CASE
            WHEN pg_input_is_valid(
                TRIM(order_estimated_delivery_date),
                'timestamp without time zone'
            )
            THEN TRIM(order_estimated_delivery_date)::timestamp::date
        END
    FROM staging.olist_orders
),
date_bounds AS (
    SELECT
        MIN(tanggal) AS tanggal_awal,
        MAX(tanggal) AS tanggal_akhir
    FROM source_dates
    WHERE tanggal IS NOT NULL
),
date_series AS (
    SELECT generate_series(
        tanggal_awal,
        tanggal_akhir,
        INTERVAL '1 day'
    )::date AS tanggal
    FROM date_bounds
)
INSERT INTO dwh.dim_tanggal (
    date_key,
    tanggal,
    tahun,
    kuartal,
    bulan,
    nama_bulan,
    minggu,
    hari,
    nama_hari,
    akhir_pekan
)
SELECT
    TO_CHAR(tanggal, 'YYYYMMDD')::integer,
    tanggal,
    EXTRACT(YEAR FROM tanggal)::smallint,
    EXTRACT(QUARTER FROM tanggal)::smallint,
    EXTRACT(MONTH FROM tanggal)::smallint,
    CASE EXTRACT(MONTH FROM tanggal)
        WHEN 1 THEN 'Januari'
        WHEN 2 THEN 'Februari'
        WHEN 3 THEN 'Maret'
        WHEN 4 THEN 'April'
        WHEN 5 THEN 'Mei'
        WHEN 6 THEN 'Juni'
        WHEN 7 THEN 'Juli'
        WHEN 8 THEN 'Agustus'
        WHEN 9 THEN 'September'
        WHEN 10 THEN 'Oktober'
        WHEN 11 THEN 'November'
        WHEN 12 THEN 'Desember'
    END,
    EXTRACT(WEEK FROM tanggal)::smallint,
    EXTRACT(DAY FROM tanggal)::smallint,
    CASE EXTRACT(ISODOW FROM tanggal)
        WHEN 1 THEN 'Senin'
        WHEN 2 THEN 'Selasa'
        WHEN 3 THEN 'Rabu'
        WHEN 4 THEN 'Kamis'
        WHEN 5 THEN 'Jumat'
        WHEN 6 THEN 'Sabtu'
        WHEN 7 THEN 'Minggu'
    END,
    EXTRACT(ISODOW FROM tanggal) IN (6, 7)
FROM date_series
ON CONFLICT (tanggal) DO NOTHING;

-- Sinkronkan estimasi date key pada fact
UPDATE dwh.fact_pengiriman f
SET tanggal_estimasi_key = d.date_key
FROM dwh.dim_tanggal d
WHERE d.tanggal = (
    f.tanggal_estimasi AT TIME ZONE 'America/Sao_Paulo'
)::date
AND f.tanggal_estimasi_key IS NULL;

COMMIT;
