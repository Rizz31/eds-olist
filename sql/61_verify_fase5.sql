
WITH latest_review AS (
    SELECT DISTINCT ON (order_id)
        order_id
    FROM staging.olist_order_reviews
    WHERE review_comment_message IS NOT NULL
      AND BTRIM(review_comment_message) <> ''
      AND pg_input_is_valid(review_creation_date, 'timestamp')
    ORDER BY
        order_id,
        review_creation_date::timestamp DESC,
        review_id
)
SELECT
    COUNT(*) AS total_fact,

    COUNT(*) FILTER (
        WHERE f.ada_keluhan_pengiriman IS TRUE
    ) AS keluhan_true,

    COUNT(*) FILTER (
        WHERE f.ada_keluhan_pengiriman IS FALSE
    ) AS bukan_keluhan_false,

    COUNT(*) FILTER (
        WHERE f.ada_keluhan_pengiriman IS NULL
    ) AS tidak_dapat_dinilai_null,

    COUNT(*) FILTER (
        WHERE f.ada_keluhan_pengiriman IS NULL
          AND r.order_id IS NOT NULL
    ) AS komentar_ada_tapi_flag_null,

    COUNT(*) FILTER (
        WHERE f.ada_keluhan_pengiriman IS NOT NULL
          AND r.order_id IS NULL
    ) AS flag_terisi_tanpa_komentar

FROM dwh.fact_pengiriman f
LEFT JOIN latest_review r
    ON r.order_id = f.order_id;
