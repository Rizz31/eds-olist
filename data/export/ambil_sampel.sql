WITH latest_review AS (
    SELECT DISTINCT ON (order_id)
        order_id,
        review_id,
        review_comment_message,
        review_creation_date
    FROM staging.olist_order_reviews
    WHERE review_comment_message IS NOT NULL
      AND BTRIM(review_comment_message) <> ''
      AND pg_input_is_valid(review_creation_date, 'timestamp')
    ORDER BY
        order_id,
        review_creation_date::timestamp DESC,
        review_id
),
sampled AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            ORDER BY RANDOM()
        ) AS sample_order
    FROM latest_review
)
SELECT
    order_id,
    review_id,
    review_creation_date,
    review_comment_message,
    NULL::integer AS label_manual,
    NULL::text AS catatan_label
FROM (
    SELECT *
    FROM latest_review
    ORDER BY MD5(order_id || '42')
    LIMIT 100
) s
ORDER BY order_id;
