"""SIMULASI near real-time (micro-batch replay) untuk Fase 8.

Memutar ulang pesanan historis Olist secara berurutan berdasarkan order_purchase_timestamp
dalam batch berukuran N setiap interval T detik, lalu menjalankan transformasi inkremental
idempoten ke skema `live` (TIDAK menulis ke skema `staging` atau `dwh` yang dibekukan).
"""

import argparse
import logging
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = ROOT / "log"
LOG_FILE = LOG_DIR / "replay_simulator.log"

KELUHAN_STRONG_REGEX = (
    r"(^|[^[:alnum:]_])("
    r"atraso|atrasou|atrasado|atrasada|demorou|demora\s+da\s+entrega|"
    r"passou\s+do\s+prazo|prazo\s+muito\s+grande|nao\s+chegou|nao\s+recebi|"
    r"ainda\s+nao\s+chegou|aguardando\s+a\s+entrega|aguardando\s+entrega|"
    r"aguardo\s+a\s+entrega|ainda\s+aguardo\s+a\s+entrega|nao\s+foi\s+enviado|"
    r"nao\s+foi\s+enviada|nao\s+foram\s+enviados|nao\s+foram\s+entregues|"
    r"nao\s+foi\s+entregue|nao\s+entrega|parado\s+no\s+correio|parada\s+no\s+correio|"
    r"paguei\s+duas\s+e\s+recebi\s+uma|comprei\s+dois\s+e\s+recebi\s+um|"
    r"comprei\s+duas\s+e\s+recebi\s+uma|so\s+recebi|apenas\s+recebi|"
    r"so\s+chegou|apenas\s+chegou"
    r")([^[:alnum:]_]|$)"
)

KELUHAN_SOFT_REGEX = (
    r"(^|[^[:alnum:]_])("
    r"entrega\s+deixou\s+a\s+desejar|problemas\s+com\s+a\s+entrega|"
    r"problemas\s+com\s+entregas|problema\s+com\s+a\s+entrega"
    r")([^[:alnum:]_]|$)"
)

KELUHAN_NEGATION_REGEX = (
    r"(^|[^[:alnum:]_])("
    r"sem\s+problemas?\s+com\s+a\s+entrega|sem\s+problemas?\s+com\s+entregas|"
    r"nao\s+tenho\s+problemas?\s+com\s+a\s+entrega|nao\s+tenho\s+problemas?\s+com\s+entregas"
    r")([^[:alnum:]_]|$)"
)


def setup_logging() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(sys.stdout),
        ],
        force=True,
    )


def get_connection():
    load_dotenv(ROOT / ".env")
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "eds_olist"),
        user=os.getenv("POSTGRES_USER", "eds_admin"),
        password=os.getenv("POSTGRES_PASSWORD"),
    )


def reset_live_replay(conn) -> None:
    """Mengosongkan hanya tabel simulasi replay di skema `live`."""
    with conn.cursor() as cur:
        cur.execute("TRUNCATE TABLE live.fact_pengiriman_sim, live.replay_batch_log RESTART IDENTITY;")
        cur.execute(
            """
            UPDATE live.replay_checkpoint
            SET last_purchase_ts = NULL,
                last_order_id = NULL,
                last_batch_id = 0,
                total_replayed = 0,
                updated_at = CURRENT_TIMESTAMP
            WHERE checkpoint_id = 1;
            """
        )
    conn.commit()
    logging.info("[SIMULASI] Reset tabel replay pada skema live selesai.")


def run_one_batch(conn, batch_size: int) -> dict:
    """Menjalankan satu micro-batch replay secara idempoten ke live.fact_pengiriman_sim."""
    started_at = datetime.now(timezone.utc)

    with conn.cursor() as cur:
        cur.execute("SET LOCAL TIME ZONE 'UTC';")

        cur.execute(
            """
            SELECT last_purchase_ts, last_order_id, last_batch_id, total_replayed
            FROM live.replay_checkpoint
            WHERE checkpoint_id = 1
            FOR UPDATE;
            """
        )
        cp = cur.fetchone()
        if cp is None:
            raise RuntimeError("Baris live.replay_checkpoint (checkpoint_id=1) tidak ditemukan.")
        last_ts, last_oid, last_batch_id, _ = cp

        cur.execute(
            """
            CREATE TEMP TABLE tmp_sim_batch ON COMMIT DROP AS
            WITH parsed AS (
                SELECT
                    o.order_id,
                    o.customer_id,
                    o.order_status,
                    TRIM(o.order_purchase_timestamp)::timestamp AS purchase_ts,
                    CASE
                        WHEN NULLIF(TRIM(o.order_delivered_carrier_date), '') IS NOT NULL
                         AND pg_input_is_valid(TRIM(o.order_delivered_carrier_date), 'timestamp without time zone')
                        THEN TRIM(o.order_delivered_carrier_date)::timestamp
                    END AS carrier_ts,
                    TRIM(o.order_delivered_customer_date)::timestamp AS delivered_ts,
                    TRIM(o.order_estimated_delivery_date)::timestamp AS estimated_ts
                FROM staging.olist_orders o
                WHERE LOWER(TRIM(o.order_status)) = 'delivered'
                  AND NULLIF(TRIM(o.order_purchase_timestamp), '') IS NOT NULL
                  AND pg_input_is_valid(TRIM(o.order_purchase_timestamp), 'timestamp without time zone')
                  AND NULLIF(TRIM(o.order_delivered_customer_date), '') IS NOT NULL
                  AND pg_input_is_valid(TRIM(o.order_delivered_customer_date), 'timestamp without time zone')
                  AND NULLIF(TRIM(o.order_estimated_delivery_date), '') IS NOT NULL
                  AND pg_input_is_valid(TRIM(o.order_estimated_delivery_date), 'timestamp without time zone')
            )
            SELECT *
            FROM parsed
            WHERE (
                %s::timestamp IS NULL
                OR (purchase_ts, order_id) > (%s::timestamp, %s::text)
            )
            ORDER BY purchase_ts ASC, order_id ASC
            LIMIT %s;
            """,
            (last_ts, last_ts, last_oid, batch_size),
        )

        cur.execute(
            """
            SELECT COUNT(*), MIN(purchase_ts), MAX(purchase_ts)
            FROM tmp_sim_batch;
            """
        )
        rows_selected, min_ts, max_ts = cur.fetchone()

        if rows_selected == 0:
            finished_at = datetime.now(timezone.utc)
            cur.execute(
                """
                INSERT INTO live.replay_batch_log (
                    started_at, finished_at, batch_size_requested,
                    rows_selected, rows_inserted, min_purchase_ts, max_purchase_ts,
                    is_simulation, status, notes
                )
                VALUES (%s, %s, %s, 0, 0, NULL, NULL, TRUE, 'EMPTY',
                        'SIMULASI: seluruh pesanan eligible telah diputar ulang')
                RETURNING batch_id;
                """,
                (started_at, finished_at, batch_size),
            )
            batch_id = cur.fetchone()[0]
            conn.commit()
            return {
                "batch_id": batch_id,
                "rows_selected": 0,
                "rows_inserted": 0,
                "min_ts": None,
                "max_ts": None,
                "status": "EMPTY",
            }

        next_batch_num = int(last_batch_id) + 1

        cur.execute(
            """
            WITH geo_centroid AS (
                SELECT
                    TRIM(geolocation_state) AS state,
                    TRIM(geolocation_zip_code_prefix) AS zip_code_prefix,
                    AVG(TRIM(geolocation_lat)::numeric) AS latitude,
                    AVG(TRIM(geolocation_lng)::numeric) AS longitude
                FROM staging.olist_geolocation
                WHERE NULLIF(TRIM(geolocation_state), '') IS NOT NULL
                  AND NULLIF(TRIM(geolocation_zip_code_prefix), '') IS NOT NULL
                  AND pg_input_is_valid(TRIM(geolocation_lat), 'numeric')
                  AND pg_input_is_valid(TRIM(geolocation_lng), 'numeric')
                  AND TRIM(geolocation_lat)::numeric BETWEEN -34 AND 6
                  AND TRIM(geolocation_lng)::numeric BETWEEN -74 AND -32
                GROUP BY TRIM(geolocation_state), TRIM(geolocation_zip_code_prefix)
            ),
            main_seller AS (
                SELECT DISTINCT ON (oi.order_id)
                    oi.order_id,
                    oi.seller_id
                FROM staging.olist_order_items oi
                JOIN tmp_sim_batch b ON b.order_id = oi.order_id
                WHERE pg_input_is_valid(TRIM(oi.price), 'numeric')
                  AND pg_input_is_valid(TRIM(oi.order_item_id), 'integer')
                ORDER BY
                    oi.order_id,
                    TRIM(oi.price)::numeric DESC,
                    TRIM(oi.order_item_id)::integer ASC,
                    oi.seller_id ASC
            ),
            latest_review AS (
                SELECT DISTINCT ON (r.order_id)
                    r.order_id,
                    CASE
                        WHEN pg_input_is_valid(TRIM(r.review_score), 'numeric')
                        THEN TRIM(r.review_score)::numeric
                    END AS review_score
                FROM staging.olist_order_reviews r
                JOIN tmp_sim_batch b ON b.order_id = r.order_id
                WHERE NULLIF(TRIM(r.review_creation_date), '') IS NOT NULL
                  AND pg_input_is_valid(TRIM(r.review_creation_date), 'timestamp without time zone')
                ORDER BY
                    r.order_id,
                    TRIM(r.review_creation_date)::timestamp DESC,
                    r.review_id DESC
            ),
            latest_comment AS (
                SELECT DISTINCT ON (r.order_id)
                    r.order_id,
                    REGEXP_REPLACE(
                        LOWER(UNACCENT(r.review_comment_message)),
                        '\\s+',
                        ' ',
                        'g'
                    ) AS comment_text
                FROM staging.olist_order_reviews r
                JOIN tmp_sim_batch b ON b.order_id = r.order_id
                WHERE r.review_comment_message IS NOT NULL
                  AND BTRIM(r.review_comment_message) <> ''
                  AND pg_input_is_valid(r.review_creation_date, 'timestamp')
                ORDER BY
                    r.order_id,
                    r.review_creation_date::timestamp DESC,
                    r.review_id ASC
            ),
            keluhan_flag AS (
                SELECT
                    order_id,
                    CASE
                        WHEN comment_text ~ %s THEN TRUE
                        WHEN comment_text ~ %s AND comment_text !~ %s THEN TRUE
                        ELSE FALSE
                    END AS ada_keluhan_pengiriman
                FROM latest_comment
            ),
            weather_transit AS (
                SELECT
                    b.order_id,
                    SUM(w.precipitation_mm) AS precip_transit_mm,
                    COUNT(*) FILTER (WHERE w.precipitation_mm >= 1)::integer AS hari_hujan_transit,
                    MAX(w.wind_speed_max_kmh) AS angin_maks_transit
                FROM tmp_sim_batch b
                JOIN staging.olist_customers c
                    ON c.customer_id = b.customer_id
                JOIN dwh.dim_lokasi loc
                    ON loc.location_code = 'STATE-' || TRIM(c.customer_state)
                   AND loc.source_system = 'olist'
                JOIN dwh.fact_cuaca_harian w
                    ON w.location_key = loc.location_key
                   AND w.source_name = 'open-meteo'
                JOIN dwh.dim_tanggal dt
                    ON dt.date_key = w.date_key
                   AND dt.tanggal BETWEEN b.carrier_ts::date AND b.delivered_ts::date
                WHERE b.carrier_ts IS NOT NULL
                GROUP BY b.order_id
            ),
            transformed AS (
                SELECT
                    b.order_id,
                    dc.customer_key,
                    ds.seller_key,
                    db.date_key AS tanggal_beli_key,
                    dh.date_key AS tanggal_serah_kurir_key,
                    dt.date_key AS tanggal_tiba_key,
                    de.date_key AS tanggal_estimasi_key,
                    lc.location_key AS lokasi_pelanggan_key,
                    ls.location_key AS lokasi_penjual_key,
                    b.customer_id,
                    ms.seller_id,
                    b.purchase_ts AT TIME ZONE 'America/Sao_Paulo' AS tanggal_beli,
                    b.carrier_ts AT TIME ZONE 'America/Sao_Paulo' AS tanggal_serah_kurir,
                    b.delivered_ts AT TIME ZONE 'America/Sao_Paulo' AS tanggal_tiba,
                    b.estimated_ts AT TIME ZONE 'America/Sao_Paulo' AS tanggal_estimasi,
                    (b.delivered_ts::date - b.estimated_ts::date)::integer AS delay_days,
                    (b.delivered_ts::date > b.estimated_ts::date) AS is_late,
                    CASE
                        WHEN gc.latitude IS NOT NULL AND gs.latitude IS NOT NULL
                        THEN (
                            2 * 6371 * ASIN(
                                SQRT(
                                    LEAST(
                                        1.0,
                                        GREATEST(
                                            0.0,
                                            POWER(SIN(RADIANS(gc.latitude - gs.latitude) / 2), 2)
                                            + COS(RADIANS(gc.latitude))
                                            * COS(RADIANS(gs.latitude))
                                            * POWER(SIN(RADIANS(gc.longitude - gs.longitude) / 2), 2)
                                        )
                                    )
                                )
                            )
                        )::numeric(12,3)
                    END AS jarak_km,
                    rv.review_score,
                    kf.ada_keluhan_pengiriman,
                    c.customer_state AS state_pelanggan,
                    s.seller_state AS state_penjual,
                    wt.precip_transit_mm,
                    wt.hari_hujan_transit,
                    wt.angin_maks_transit,
                    b.order_status
                FROM tmp_sim_batch b
                JOIN staging.olist_customers c ON c.customer_id = b.customer_id
                JOIN dwh.dim_pelanggan dc ON dc.customer_id = b.customer_id
                LEFT JOIN main_seller ms ON ms.order_id = b.order_id
                LEFT JOIN staging.olist_sellers s ON s.seller_id = ms.seller_id
                LEFT JOIN dwh.dim_penjual ds ON ds.seller_id = ms.seller_id
                LEFT JOIN dwh.dim_lokasi lc
                    ON lc.location_code = 'STATE-' || TRIM(c.customer_state)
                   AND lc.source_system = 'olist'
                LEFT JOIN dwh.dim_lokasi ls
                    ON ls.location_code = 'STATE-' || TRIM(s.seller_state)
                   AND ls.source_system = 'olist'
                LEFT JOIN geo_centroid gc
                    ON gc.state = TRIM(c.customer_state)
                   AND gc.zip_code_prefix = TRIM(c.customer_zip_code_prefix)
                LEFT JOIN geo_centroid gs
                    ON gs.state = TRIM(s.seller_state)
                   AND gs.zip_code_prefix = TRIM(s.seller_zip_code_prefix)
                LEFT JOIN dwh.dim_tanggal db ON db.tanggal = b.purchase_ts::date
                LEFT JOIN dwh.dim_tanggal dh ON dh.tanggal = b.carrier_ts::date
                LEFT JOIN dwh.dim_tanggal dt ON dt.tanggal = b.delivered_ts::date
                LEFT JOIN dwh.dim_tanggal de ON de.tanggal = b.estimated_ts::date
                LEFT JOIN latest_review rv ON rv.order_id = b.order_id
                LEFT JOIN keluhan_flag kf ON kf.order_id = b.order_id
                LEFT JOIN weather_transit wt ON wt.order_id = b.order_id
            )
            INSERT INTO live.fact_pengiriman_sim (
                order_id, customer_key, seller_key,
                tanggal_beli_key, tanggal_serah_kurir_key, tanggal_tiba_key, tanggal_estimasi_key,
                lokasi_pelanggan_key, lokasi_penjual_key,
                customer_id, seller_id,
                tanggal_beli, tanggal_serah_kurir, tanggal_tiba, tanggal_estimasi,
                delay_days, is_late, jarak_km, review_score, ada_keluhan_pengiriman,
                state_pelanggan, state_penjual,
                precip_transit_mm, hari_hujan_transit, angin_maks_transit,
                order_status, batch_id, is_simulation, simulated_at
            )
            SELECT
                order_id, customer_key, seller_key,
                tanggal_beli_key, tanggal_serah_kurir_key, tanggal_tiba_key, tanggal_estimasi_key,
                lokasi_pelanggan_key, lokasi_penjual_key,
                customer_id, seller_id,
                tanggal_beli, tanggal_serah_kurir, tanggal_tiba, tanggal_estimasi,
                delay_days, is_late, jarak_km, review_score, ada_keluhan_pengiriman,
                state_pelanggan, state_penjual,
                precip_transit_mm, hari_hujan_transit, angin_maks_transit,
                order_status, %s, TRUE, NOW()
            FROM transformed
            ON CONFLICT (order_id) DO NOTHING;
            """,
            (KELUHAN_STRONG_REGEX, KELUHAN_SOFT_REGEX, KELUHAN_NEGATION_REGEX, next_batch_num),
        )
        rows_inserted = cur.rowcount

        cur.execute(
            """
            SELECT purchase_ts, order_id
            FROM tmp_sim_batch
            ORDER BY purchase_ts DESC, order_id DESC
            LIMIT 1;
            """
        )
        new_last_ts, new_last_oid = cur.fetchone()

        finished_at = datetime.now(timezone.utc)
        cur.execute(
            """
            INSERT INTO live.replay_batch_log (
                started_at, finished_at, batch_size_requested,
                rows_selected, rows_inserted, min_purchase_ts, max_purchase_ts,
                is_simulation, status, notes
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, TRUE, 'OK',
                    'SIMULASI micro-batch near real-time ke skema live')
            RETURNING batch_id;
            """,
            (started_at, finished_at, batch_size, rows_selected, rows_inserted, min_ts, max_ts),
        )
        logged_batch_id = cur.fetchone()[0]

        cur.execute(
            """
            UPDATE live.replay_checkpoint
            SET last_purchase_ts = %s,
                last_order_id = %s,
                last_batch_id = %s,
                total_replayed = (SELECT COUNT(*) FROM live.fact_pengiriman_sim),
                updated_at = CURRENT_TIMESTAMP
            WHERE checkpoint_id = 1;
            """,
            (new_last_ts, new_last_oid, logged_batch_id),
        )

    conn.commit()
    return {
        "batch_id": logged_batch_id,
        "rows_selected": rows_selected,
        "rows_inserted": rows_inserted,
        "min_ts": min_ts.isoformat() if min_ts else None,
        "max_ts": max_ts.isoformat() if max_ts else None,
        "status": "OK",
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="[SIMULASI] Replay micro-batch pesanan Olist ke skema live."
    )
    parser.add_argument("--batch-size", type=int, default=100, help="Jumlah pesanan per batch (N).")
    parser.add_argument("--interval", type=float, default=5.0, help="Jeda antar batch dalam detik (T).")
    parser.add_argument(
        "--cycles",
        type=int,
        default=1,
        help="Jumlah siklus batch; gunakan 0 untuk terus berjalan hingga data habis.",
    )
    parser.add_argument(
        "--reset",
        action="store_true",
        help="Reset hanya tabel simulasi skema `live` sebelum mulai replay.",
    )
    args = parser.parse_args()

    if args.batch_size <= 0:
        raise ValueError("--batch-size harus > 0")
    if args.interval < 0:
        raise ValueError("--interval tidak boleh negatif")

    setup_logging()
    logging.info(
        "[SIMULASI] Memulai replay_simulator | batch_size=%s | interval=%.2fs | cycles=%s | reset=%s",
        args.batch_size,
        args.interval,
        args.cycles,
        args.reset,
    )

    with get_connection() as conn:
        if args.reset:
            reset_live_replay(conn)

        cycle_idx = 0
        while True:
            cycle_idx += 1
            res = run_one_batch(conn, args.batch_size)
            total_live = conn.execute("SELECT COUNT(*) FROM live.fact_pengiriman_sim").fetchone()[0]
            logging.info(
                "[SIMULASI] Siklus %s | batch_id=%s | status=%s | selected=%s | inserted=%s | total_live=%s | rentang=%s..%s",
                cycle_idx,
                res["batch_id"],
                res["status"],
                res["rows_selected"],
                res["rows_inserted"],
                total_live,
                res["min_ts"],
                res["max_ts"],
            )

            if res["status"] == "EMPTY":
                break
            if args.cycles > 0 and cycle_idx >= args.cycles:
                break
            if args.interval > 0:
                time.sleep(args.interval)

    return 0


if __name__ == "__main__":
    sys.exit(main())
