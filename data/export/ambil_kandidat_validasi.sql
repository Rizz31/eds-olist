
WITH latest_review AS (
    SELECT DISTINCT ON (order_id)
        order_id,
        review_id,
        review_creation_date,
        review_comment_message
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
    order_id,
    review_id,
    review_creation_date,
    review_comment_message
FROM latest_review
ORDER BY order_id;
