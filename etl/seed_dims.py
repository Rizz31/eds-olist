"""Seed dimensi awal yang dibutuhkan sebelum cuaca & transformasi.

Latar belakang: `etl/load_weather.py` (Fase 3, dibekukan) mensyaratkan
`dwh.dim_lokasi` berisi 27 state dan `dwh.dim_tanggal` berisi 774 tanggal
(rentang snapshot cuaca). Skrip ini membangun kedua dimensi tersebut secara
deterministik dari data mentah yang sudah ada di staging/snapshot, sehingga
repo dapat direplikasi dari nol.

Aturan (idempoten, tidak menimpa baris yang sudah ada):
1. `dim_lokasi`: centroid dua tahap Olist — rata-rata lat/lng per ZIP,
   lalu rata-rata centroid ZIP per state, dibulatkan 7 desimal.
2. `dim_tanggal`: seluruh tanggal dari min s.d. max snapshot cuaca beku
   (2016-09-04 .. 2018-10-17 = 774 hari).

Jalankan setelah `make load`, sebelum `make weather` dan `make transform`.
"""

import csv
import logging
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "data" / "snapshots" / "open_meteo" / "weather_daily.csv"
LOG_DIR = ROOT / "log"

log = logging.getLogger("seed_dims")


def setup_logging() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(LOG_DIR / "seed_dims.log", encoding="utf-8"),
            logging.StreamHandler(),
        ],
        force=True,
    )


def get_connection():
    load_dotenv(ROOT / ".env")
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5433"),
        dbname=os.getenv("POSTGRES_DB", "eds_olist"),
        user=os.getenv("POSTGRES_USER", "eds_admin"),
        password=os.getenv("POSTGRES_PASSWORD"),
    )


def snapshot_bounds() -> tuple[str, str]:
    with open(SNAPSHOT, encoding="utf-8", newline="") as f:
        dates = [row["date"] for row in csv.DictReader(f)]
    if not dates:
        raise ValueError("Snapshot cuaca kosong")
    return min(dates), max(dates)


def seed_lokasi(conn) -> int:
    """Centroid dua tahap ZIP -> state, hanya bila belum ada."""
    existing = conn.execute("SELECT COUNT(*) FROM dwh.dim_lokasi").fetchone()[0]
    if existing:
        log.info("dim_lokasi sudah berisi %s baris; seed dilewati", existing)
        return existing

    conn.execute(
        """
        WITH zip_centroid AS (
            SELECT
                geolocation_state AS state,
                geolocation_zip_code_prefix AS zip,
                AVG(geolocation_lat::numeric) AS lat,
                AVG(geolocation_lng::numeric) AS lng
            FROM staging.olist_geolocation
            WHERE NULLIF(TRIM(geolocation_state), '') IS NOT NULL
              AND NULLIF(TRIM(geolocation_zip_code_prefix), '') IS NOT NULL
              AND pg_input_is_valid(TRIM(geolocation_lat), 'numeric')
              AND pg_input_is_valid(TRIM(geolocation_lng), 'numeric')
            GROUP BY geolocation_state, geolocation_zip_code_prefix
        ),
        state_centroid AS (
            SELECT state, AVG(lat) AS lat, AVG(lng) AS lng
            FROM zip_centroid
            GROUP BY state
        )
        INSERT INTO dwh.dim_lokasi (
            location_code, state, latitude, longitude, source_system
        )
        SELECT
            'STATE-' || state,
            state,
            ROUND(lat, 7),
            ROUND(lng, 7),
            'olist'
        FROM state_centroid
        ON CONFLICT (location_code) DO NOTHING
        """
    )
    count = conn.execute("SELECT COUNT(*) FROM dwh.dim_lokasi").fetchone()[0]
    if count != 27:
        raise ValueError(f"dim_lokasi harus 27 state, hasil={count}")
    return count


def seed_tanggal(conn) -> int:
    existing = conn.execute("SELECT COUNT(*) FROM dwh.dim_tanggal").fetchone()[0]
    if existing:
        log.info("dim_tanggal sudah berisi %s baris; seed dilewati", existing)
        return existing

    start, end = snapshot_bounds()
    conn.execute(
        """
        INSERT INTO dwh.dim_tanggal (
            date_key, tanggal, tahun, kuartal, bulan,
            nama_bulan, minggu, hari, nama_hari, akhir_pekan
        )
        SELECT
            TO_CHAR(tanggal, 'YYYYMMDD')::integer,
            tanggal,
            EXTRACT(YEAR FROM tanggal)::smallint,
            EXTRACT(QUARTER FROM tanggal)::smallint,
            EXTRACT(MONTH FROM tanggal)::smallint,
            CASE EXTRACT(MONTH FROM tanggal)
                WHEN 1 THEN 'Januari' WHEN 2 THEN 'Februari'
                WHEN 3 THEN 'Maret' WHEN 4 THEN 'April'
                WHEN 5 THEN 'Mei' WHEN 6 THEN 'Juni'
                WHEN 7 THEN 'Juli' WHEN 8 THEN 'Agustus'
                WHEN 9 THEN 'September' WHEN 10 THEN 'Oktober'
                WHEN 11 THEN 'November' WHEN 12 THEN 'Desember'
            END,
            EXTRACT(WEEK FROM tanggal)::smallint,
            EXTRACT(DAY FROM tanggal)::smallint,
            CASE EXTRACT(ISODOW FROM tanggal)
                WHEN 1 THEN 'Senin' WHEN 2 THEN 'Selasa'
                WHEN 3 THEN 'Rabu' WHEN 4 THEN 'Kamis'
                WHEN 5 THEN 'Jumat' WHEN 6 THEN 'Sabtu'
                WHEN 7 THEN 'Minggu'
            END,
            EXTRACT(ISODOW FROM tanggal) IN (6, 7)
        FROM generate_series(%s::date, %s::date, INTERVAL '1 day') AS g(tanggal)
        ON CONFLICT (tanggal) DO NOTHING
        """,
        (start, end),
    )
    count = conn.execute("SELECT COUNT(*) FROM dwh.dim_tanggal").fetchone()[0]
    if count != 774:
        raise ValueError(f"dim_tanggal awal harus 774 hari, hasil={count}")
    return count


def main() -> int:
    setup_logging()
    if not SNAPSHOT.is_file():
        raise FileNotFoundError(f"Snapshot cuaca tidak ditemukan: {SNAPSHOT}")

    with get_connection() as conn:
        n_lokasi = seed_lokasi(conn)
        n_tanggal = seed_tanggal(conn)

    log.info(
        "Seed dimensi selesai | dim_lokasi=%s | dim_tanggal=%s", n_lokasi, n_tanggal
    )
    print(f"dim_lokasi  : {n_lokasi} baris")
    print(f"dim_tanggal : {n_tanggal} baris")
    print("Seed dimensi selesai (idempoten).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
