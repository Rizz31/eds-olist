BEGIN;

-- Ambil komentar terbaru yang tidak kosong untuk setiap order
CREATE TEMP TABLE tmp_keluhan_fase5 ON COMMIT DROP AS
WITH latest_review AS (
    SELECT DISTINCT ON (order_id)
        order_id,
        review_comment_message
    FROM staging.olist_order_reviews
    WHERE review_comment_message IS NOT NULL
      AND BTRIM(review_comment_message) <> ''
      AND pg_input_is_valid(review_creation_date, 'timestamp')
    ORDER BY
        order_id,
        review_creation_date::timestamp DESC,
        review_id
),
normalized AS (
    SELECT
        order_id,
        REGEXP_REPLACE(
            LOWER(UNACCENT(review_comment_message)),
            '\s+',
            ' ',
            'g'
        ) AS comment_text
    FROM latest_review
),
classified AS (
    SELECT
        order_id,
        CASE
            -- Pola kuat selain keluhan umum tentang pengiriman
            WHEN comment_text ~
                '(^|[^[:alnum:]_])(atraso|atrasou|atrasado|atrasada|demorou|demora\s+da\s+entrega|passou\s+do\s+prazo|prazo\s+muito\s+grande|nao\s+chegou|nao\s+recebi|ainda\s+nao\s+chegou|aguardando\s+a\s+entrega|aguardando\s+entrega|aguardo\s+a\s+entrega|ainda\s+aguardo\s+a\s+entrega|nao\s+foi\s+enviado|nao\s+foi\s+enviada|nao\s+foram\s+enviados|nao\s+foram\s+entregues|nao\s+foi\s+entregue|nao\s+entrega|parado\s+no\s+correio|parada\s+no\s+correio|paguei\s+duas\s+e\s+recebi\s+uma|comprei\s+dois\s+e\s+recebi\s+um|comprei\s+duas\s+e\s+recebi\s+uma|so\s+recebi|apenas\s+recebi|so\s+chegou|apenas\s+chegou)([^[:alnum:]_]|$)'
            THEN TRUE

            -- Keluhan pengiriman, kecuali jika konteksnya negasi
            WHEN comment_text ~
                '(^|[^[:alnum:]_])(entrega\s+deixou\s+a\s+desejar|problemas\s+com\s+a\s+entrega|problemas\s+com\s+entregas|problema\s+com\s+a\s+entrega)([^[:alnum:]_]|$)'
             AND comment_text !~
                '(^|[^[:alnum:]_])(sem\s+problemas?\s+com\s+a\s+entrega|sem\s+problemas?\s+com\s+entregas|nao\s+tenho\s+problemas?\s+com\s+a\s+entrega|nao\s+tenho\s+problemas?\s+com\s+entregas)([^[:alnum:]_]|$)'
            THEN TRUE

            ELSE FALSE
        END AS predicted
    FROM normalized
)
SELECT order_id, predicted
FROM classified;

-- Preview sebelum perubahan DWH
SELECT
    COUNT(*) AS total_fact,
    COUNT(t.order_id) AS fact_dengan_komentar,
    COUNT(*) FILTER (WHERE t.predicted IS TRUE) AS prediksi_keluhan,
    COUNT(*) FILTER (WHERE t.predicted IS FALSE) AS prediksi_bukan_keluhan,
    COUNT(*) FILTER (WHERE t.order_id IS NULL) AS tanpa_komentar_teranalisis
FROM dwh.fact_pengiriman f
LEFT JOIN tmp_keluhan_fase5 t
    ON t.order_id = f.order_id;

-- Terapkan hasil klasifikasi.
-- Order tanpa komentar yang dapat dianalisis tetap NULL.
UPDATE dwh.fact_pengiriman f
SET ada_keluhan_pengiriman = t.predicted
FROM (
    SELECT
        f2.order_id,
        t2.predicted
    FROM dwh.fact_pengiriman f2
    LEFT JOIN tmp_keluhan_fase5 t2
        ON t2.order_id = f2.order_id
) t
WHERE f.order_id = t.order_id;

-- Audit hasil akhir
SELECT
    COUNT(*) AS total_fact,
    COUNT(*) FILTER (
        WHERE ada_keluhan_pengiriman IS TRUE
    ) AS keluhan_true,
    COUNT(*) FILTER (
        WHERE ada_keluhan_pengiriman IS FALSE
    ) AS bukan_keluhan_false,
    COUNT(*) FILTER (
        WHERE ada_keluhan_pengiriman IS NULL
    ) AS tidak_dapat_dinilai_null
FROM dwh.fact_pengiriman;

COMMIT;
