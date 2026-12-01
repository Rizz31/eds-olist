-- Fase 9: views analitik read-only untuk Q1-Q5, Data Quality, kesegaran live, dan Modul BMKG.
-- Tidak mengubah data pada tabel staging.* maupun dwh.*.

BEGIN;

-- 1. Ringkasan eksekutif DWH (read-only)
CREATE OR REPLACE VIEW dwh.vw_ringkasan_eksekutif AS
SELECT
    COUNT(*)::bigint AS total_orders,
    COUNT(*) FILTER (WHERE is_late IS TRUE)::bigint AS late_orders,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_late IS TRUE) / NULLIF(COUNT(*), 0), 2) AS late_pct,
    ROUND(AVG(delay_days)::numeric, 2) AS avg_delay_days,
    ROUND(AVG(review_score)::numeric, 3) AS avg_review_score,
    COUNT(*) FILTER (WHERE review_score IS NOT NULL)::bigint AS orders_with_score,
    COUNT(*) FILTER (WHERE ada_keluhan_pengiriman IS NOT NULL)::bigint AS total_terklasifikasi_keluhan,
    COUNT(*) FILTER (WHERE ada_keluhan_pengiriman IS TRUE)::bigint AS total_keluhan_true,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE ada_keluhan_pengiriman IS TRUE)
        / NULLIF(COUNT(*) FILTER (WHERE ada_keluhan_pengiriman IS NOT NULL), 0),
        2
    ) AS pct_keluhan_dari_terklasifikasi,
    MIN(tanggal_beli) AS min_tanggal_beli,
    MAX(tanggal_beli) AS max_tanggal_beli
FROM dwh.fact_pengiriman;

-- 2. Q1: Proporsi keterlambatan per bulan (beserta penanda cakupan parsial / <100 order sesuai T2)
CREATE OR REPLACE VIEW dwh.vw_q1_keterlambatan_bulanan AS
SELECT
    dt.tahun,
    dt.bulan,
    TO_CHAR(dt.tanggal, 'YYYY-MM') AS periode_ym,
    COUNT(*)::bigint AS total_orders,
    COUNT(*) FILTER (WHERE f.is_late IS TRUE)::bigint AS late_orders,
    ROUND(100.0 * COUNT(*) FILTER (WHERE f.is_late IS TRUE) / NULLIF(COUNT(*), 0), 2) AS late_pct,
    ROUND(AVG(f.delay_days)::numeric, 2) AS avg_delay_days,
    (COUNT(*) < 100) AS below_min_threshold
FROM dwh.fact_pengiriman f
JOIN dwh.dim_tanggal dt ON dt.date_key = f.tanggal_beli_key
GROUP BY dt.tahun, dt.bulan, TO_CHAR(dt.tanggal, 'YYYY-MM')
ORDER BY periode_ym;

-- 3. Q1: Proporsi keterlambatan per wilayah tujuan (state_pelanggan)
CREATE OR REPLACE VIEW dwh.vw_q1_keterlambatan_wilayah AS
SELECT
    COALESCE(state_pelanggan, 'UNKNOWN') AS state_pelanggan,
    COUNT(*)::bigint AS total_orders,
    COUNT(*) FILTER (WHERE is_late IS TRUE)::bigint AS late_orders,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_late IS TRUE) / NULLIF(COUNT(*), 0), 2) AS late_pct,
    ROUND(AVG(delay_days)::numeric, 2) AS avg_delay_days,
    ROUND(AVG(jarak_km)::numeric, 1) AS avg_jarak_km,
    ROUND(AVG(review_score)::numeric, 3) AS avg_review_score
FROM dwh.fact_pengiriman
GROUP BY COALESCE(state_pelanggan, 'UNKNOWN')
ORDER BY late_pct DESC, total_orders DESC;

-- 4. Q1: Proporsi keterlambatan per penjual utama
CREATE OR REPLACE VIEW dwh.vw_q1_keterlambatan_penjual AS
SELECT
    f.seller_id,
    COALESCE(f.state_penjual, 'UNKNOWN') AS state_penjual,
    COUNT(*)::bigint AS total_orders,
    COUNT(*) FILTER (WHERE f.is_late IS TRUE)::bigint AS late_orders,
    ROUND(100.0 * COUNT(*) FILTER (WHERE f.is_late IS TRUE) / NULLIF(COUNT(*), 0), 2) AS late_pct,
    ROUND(AVG(f.delay_days)::numeric, 2) AS avg_delay_days,
    ROUND(AVG(f.review_score)::numeric, 3) AS avg_review_score
FROM dwh.fact_pengiriman f
WHERE f.seller_id IS NOT NULL
GROUP BY f.seller_id, COALESCE(f.state_penjual, 'UNKNOWN')
ORDER BY total_orders DESC, late_pct DESC;

-- 5. Q2: Keterlambatan menurut rentang jarak penjual-pembeli
CREATE OR REPLACE VIEW dwh.vw_q2_jarak_bins AS
WITH binned AS (
    SELECT
        CASE
            WHEN jarak_km < 50 THEN '1. < 50 km'
            WHEN jarak_km < 200 THEN '2. 50 - <200 km'
            WHEN jarak_km < 500 THEN '3. 200 - <500 km'
            WHEN jarak_km < 1000 THEN '4. 500 - <1000 km'
            ELSE '5. >= 1000 km'
        END AS jarak_bin,
        is_late,
        delay_days,
        jarak_km
    FROM dwh.fact_pengiriman
    WHERE jarak_km IS NOT NULL
)
SELECT
    jarak_bin,
    COUNT(*)::bigint AS total_orders,
    COUNT(*) FILTER (WHERE is_late IS TRUE)::bigint AS late_orders,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_late IS TRUE) / NULLIF(COUNT(*), 0), 2) AS late_pct,
    ROUND(AVG(delay_days)::numeric, 2) AS avg_delay_days,
    ROUND(AVG(jarak_km)::numeric, 1) AS avg_jarak_km
FROM binned
GROUP BY jarak_bin
ORDER BY jarak_bin;

-- 6. Q3: Keterlambatan menurut tertile curah hujan transit (mengecualikan V2 tanggal serah < beli)
CREATE OR REPLACE VIEW dwh.vw_q3_cuaca_tertile AS
WITH valid_weather AS (
    SELECT
        order_id,
        is_late,
        delay_days,
        jarak_km,
        precip_transit_mm,
        hari_hujan_transit,
        angin_maks_transit,
        NTILE(3) OVER (ORDER BY precip_transit_mm ASC, order_id ASC) AS tertile_num
    FROM dwh.fact_pengiriman
    WHERE precip_transit_mm IS NOT NULL
      AND tanggal_serah_kurir IS NOT NULL
      AND tanggal_beli IS NOT NULL
      AND tanggal_serah_kurir >= tanggal_beli
)
SELECT
    tertile_num,
    CASE tertile_num
        WHEN 1 THEN 'Tertile 1 (Rendah)'
        WHEN 2 THEN 'Tertile 2 (Sedang)'
        ELSE 'Tertile 3 (Tinggi)'
    END AS tertile_label,
    COUNT(*)::bigint AS total_orders,
    COUNT(*) FILTER (WHERE is_late IS TRUE)::bigint AS late_orders,
    ROUND(100.0 * COUNT(*) FILTER (WHERE is_late IS TRUE) / NULLIF(COUNT(*), 0), 2) AS late_pct,
    ROUND(MIN(precip_transit_mm)::numeric, 2) AS min_precip_mm,
    ROUND(MAX(precip_transit_mm)::numeric, 2) AS max_precip_mm,
    ROUND(AVG(precip_transit_mm)::numeric, 2) AS avg_precip_mm,
    ROUND(AVG(jarak_km)::numeric, 1) AS avg_jarak_km
FROM valid_weather
GROUP BY tertile_num
ORDER BY tertile_num;

-- 7. Q4: Perbandingan skor ulasan tepat waktu vs terlambat
CREATE OR REPLACE VIEW dwh.vw_q4_skor_ulasan AS
SELECT
    CASE WHEN is_late THEN 'Terlambat' ELSE 'Tepat Waktu' END AS status_pengiriman,
    is_late,
    COUNT(*)::bigint AS total_orders,
    COUNT(review_score)::bigint AS orders_with_score,
    ROUND(AVG(review_score)::numeric, 4) AS avg_review_score,
    PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY review_score) AS median_review_score,
    ROUND(100.0 * COUNT(*) FILTER (WHERE review_score = 1) / NULLIF(COUNT(review_score), 0), 2) AS pct_skor_1,
    ROUND(100.0 * COUNT(*) FILTER (WHERE review_score = 5) / NULLIF(COUNT(review_score), 0), 2) AS pct_skor_5
FROM dwh.fact_pengiriman
GROUP BY is_late
ORDER BY is_late ASC;

-- 8. Q5: Proporsi ulasan keluhan pengiriman per wilayah
CREATE OR REPLACE VIEW dwh.vw_q5_keluhan_wilayah AS
SELECT
    COALESCE(state_pelanggan, 'UNKNOWN') AS state_pelanggan,
    COUNT(*)::bigint AS total_orders,
    COUNT(*) FILTER (WHERE ada_keluhan_pengiriman IS NOT NULL)::bigint AS total_terklasifikasi,
    COUNT(*) FILTER (WHERE ada_keluhan_pengiriman IS TRUE)::bigint AS keluhan_true,
    COUNT(*) FILTER (WHERE ada_keluhan_pengiriman IS FALSE)::bigint AS keluhan_false,
    COUNT(*) FILTER (WHERE ada_keluhan_pengiriman IS NULL)::bigint AS tanpa_komentar_null,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE ada_keluhan_pengiriman IS TRUE)
        / NULLIF(COUNT(*) FILTER (WHERE ada_keluhan_pengiriman IS NOT NULL), 0),
        2
    ) AS pct_keluhan_terklasifikasi,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE ada_keluhan_pengiriman IS TRUE)
        / NULLIF(COUNT(*), 0),
        2
    ) AS pct_keluhan_total
FROM dwh.fact_pengiriman
GROUP BY COALESCE(state_pelanggan, 'UNKNOWN')
ORDER BY pct_keluhan_terklasifikasi DESC NULLS LAST, total_terklasifikasi DESC;

-- 9. Ringkasan Data Quality terbaru dari dwh.dq_hasil
CREATE OR REPLACE VIEW dwh.vw_dq_ringkasan AS
WITH latest_run AS (
    SELECT run_id
    FROM dwh.dq_hasil
    ORDER BY checked_at DESC
    LIMIT 1
)
SELECT
    d.dq_id,
    d.run_id,
    d.checked_at,
    d.rule_code,
    d.details->>'aspect' AS aspect,
    d.schema_name,
    d.table_name,
    d.rule_description,
    d.severity,
    d.status,
    d.records_checked AS before_checked,
    d.records_failed AS before_failed,
    (d.details->>'before_failure_percent')::numeric AS before_failure_pct,
    (d.details->>'after_checked')::bigint AS after_checked,
    (d.details->>'after_failed')::bigint AS after_failed,
    (d.details->>'after_failure_percent')::numeric AS after_failure_pct,
    (d.details->>'threshold_percent')::numeric AS threshold_pct,
    d.details->>'action' AS action
FROM dwh.dq_hasil d
JOIN latest_run lr ON lr.run_id = d.run_id
ORDER BY d.dq_id;

-- 10. Kesegaran data live, DWH, dan BMKG (untuk dashboard)
CREATE OR REPLACE VIEW live.vw_kesegaran_data AS
SELECT
    (SELECT COUNT(*)::bigint FROM dwh.fact_pengiriman) AS dwh_total_orders,
    (SELECT MAX(loaded_at) FROM dwh.fact_pengiriman) AS dwh_last_loaded_at,
    (SELECT COUNT(*)::bigint FROM live.fact_pengiriman_sim) AS live_sim_orders,
    (SELECT MAX(simulated_at) FROM live.fact_pengiriman_sim) AS live_last_simulated_at,
    (SELECT last_batch_id FROM live.replay_checkpoint WHERE checkpoint_id = 1) AS live_last_batch_id,
    (SELECT last_purchase_ts FROM live.replay_checkpoint WHERE checkpoint_id = 1) AS live_last_purchase_ts,
    (SELECT COUNT(*)::bigint FROM staging.bmkg_forecast_raw) AS bmkg_raw_rows,
    (SELECT MAX(fetched_at) FROM staging.bmkg_forecast_raw) AS bmkg_last_fetched_at;

-- 11. Ringkasan U4 duplikasi BMKG langsung dari staging.bmkg_forecast_raw
CREATE OR REPLACE VIEW live.vw_bmkg_u4_summary AS
SELECT
    adm4,
    MAX(payload->'lokasi'->>'kotkab') AS kotkab,
    MAX(payload->'lokasi'->>'desa') AS desa,
    analysis_date,
    COUNT(*)::bigint AS total_rows,
    (COUNT(*) - 1)::bigint AS duplicate_extra_rows,
    MIN(fetched_at) AS first_fetched_at,
    MAX(fetched_at) AS last_fetched_at
FROM staging.bmkg_forecast_raw
GROUP BY adm4, analysis_date
ORDER BY adm4, analysis_date DESC;

-- 12. Flattening prakiraan cuaca BMKG terbaru per wilayah (sumber: BMKG)
CREATE OR REPLACE VIEW live.vw_bmkg_prakiraan_terbaru AS
WITH latest_per_city AS (
    SELECT DISTINCT ON (adm4)
        bmkg_raw_id,
        adm4,
        analysis_date,
        fetched_at,
        payload
    FROM staging.bmkg_forecast_raw
    ORDER BY adm4, fetched_at DESC, bmkg_raw_id DESC
)
SELECT
    l.adm4,
    l.payload->'lokasi'->>'provinsi' AS provinsi,
    l.payload->'lokasi'->>'kotkab' AS kotkab,
    l.payload->'lokasi'->>'kecamatan' AS kecamatan,
    l.payload->'lokasi'->>'desa' AS desa,
    l.analysis_date,
    l.fetched_at,
    slot->>'local_datetime' AS local_datetime,
    slot->>'utc_datetime' AS utc_datetime,
    NULLIF(slot->>'t', '')::numeric AS suhu_c,
    NULLIF(slot->>'tp', '')::numeric AS curah_hujan_mm,
    NULLIF(slot->>'hu', '')::numeric AS kelembapan_pct,
    NULLIF(slot->>'ws', '')::numeric AS kecepatan_angin_kmh,
    slot->>'weather_desc' AS kondisi_cuaca,
    'Sumber data prakiraan cuaca: BMKG (https://data.bmkg.go.id/prakiraan-cuaca/)' AS atribusi_bmkg
FROM latest_per_city l
CROSS JOIN LATERAL jsonb_array_elements(l.payload->'data'->0->'cuaca') AS grp
CROSS JOIN LATERAL jsonb_array_elements(grp) AS slot
ORDER BY l.adm4, slot->>'utc_datetime';

-- Hak baca untuk analyst_ro pada seluruh view baru
GRANT SELECT ON
    dwh.vw_ringkasan_eksekutif,
    dwh.vw_q1_keterlambatan_bulanan,
    dwh.vw_q1_keterlambatan_wilayah,
    dwh.vw_q1_keterlambatan_penjual,
    dwh.vw_q2_jarak_bins,
    dwh.vw_q3_cuaca_tertile,
    dwh.vw_q4_skor_ulasan,
    dwh.vw_q5_keluhan_wilayah,
    dwh.vw_dq_ringkasan
TO analyst_ro;

GRANT SELECT ON
    live.vw_kesegaran_data,
    live.vw_bmkg_u4_summary,
    live.vw_bmkg_prakiraan_terbaru
TO analyst_ro;

COMMIT;
