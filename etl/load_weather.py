import csv
import json
import logging
import hashlib
import os

from pathlib import Path
from datetime import datetime, timezone
from decimal import Decimal

import psycopg
from psycopg.types.json import Jsonb
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "data" / "snapshots" / "open_meteo" / "weather_daily.csv"
MANIFEST = ROOT / "data" / "snapshots" / "open_meteo" / "weather_manifest.json"
LOG_DIR = ROOT / "log"

LOG_DIR.mkdir(exist_ok=True)

logging.basicConfig(
    filename=LOG_DIR / "load_weather.log",
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s"
)

load_dotenv(ROOT / ".env")


def get_connection():
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=os.getenv("POSTGRES_PORT", "5433"),
        dbname=os.getenv("POSTGRES_DB", "eds_olist"),
        user=os.getenv("POSTGRES_USER", "eds_admin"),
        password=os.getenv("POSTGRES_PASSWORD")
    )


def read_snapshot():
    if not SNAPSHOT.exists():
        raise FileNotFoundError(f"Snapshot tidak ditemukan: {SNAPSHOT}")

    if not MANIFEST.exists():
        raise FileNotFoundError(f"Manifest tidak ditemukan: {MANIFEST}")

    with open(MANIFEST, encoding="utf-8") as f:
        manifest = json.load(f)

    sha = hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest()

    if sha != manifest["csv_sha256"]:
        raise ValueError("Checksum snapshot tidak cocok dengan manifest")

    rows = []

    with open(SNAPSHOT, encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)

        required = {
            "state",
            "date",
            "latitude",
            "longitude",
            "precipitation_mm",
            "temperature_mean_c",
            "wind_speed_max_kmh"
        }

        if not required.issubset(set(reader.fieldnames or [])):
            raise ValueError("Kolom CSV tidak lengkap")

        for row in reader:
            payload = {
                "date": row["date"],
                "precipitation_sum": (
                    float(row["precipitation_mm"])
                    if row["precipitation_mm"] else None
                ),
                "temperature_2m_mean": (
                    float(row["temperature_mean_c"])
                    if row["temperature_mean_c"] else None
                ),
                "wind_speed_10m_max": (
                    float(row["wind_speed_max_kmh"])
                    if row["wind_speed_max_kmh"] else None
                ),
                "units": {
                    "precipitation_sum": "mm",
                    "temperature_2m_mean": "°C",
                    "wind_speed_10m_max": "km/h"
                }
            }

            rows.append({
                "state": row["state"],
                "date": row["date"],
                "latitude": Decimal(row["latitude"]),
                "longitude": Decimal(row["longitude"]),
                "precipitation": (
                    Decimal(row["precipitation_mm"])
                    if row["precipitation_mm"] else None
                ),
                "temperature": (
                    Decimal(row["temperature_mean_c"])
                    if row["temperature_mean_c"] else None
                ),
                "wind": (
                    Decimal(row["wind_speed_max_kmh"])
                    if row["wind_speed_max_kmh"] else None
                ),
                "payload": payload
            })

    if len(rows) != 20898:
        raise ValueError(f"Jumlah baris tidak sesuai: {len(rows)}")

    keys = {(r["state"], r["date"]) for r in rows}

    if len(keys) != len(rows):
        raise ValueError("Ditemukan duplikasi state-date")

    return rows, sha


def load_weather():
    rows, sha = read_snapshot()
    fetched_at = datetime.now(timezone.utc)

    states = sorted({r["state"] for r in rows})
    start_date = min(r["date"] for r in rows)
    end_date = max(r["date"] for r in rows)

    logging.info(
        "Memulai load weather | rows=%s | sha256=%s",
        len(rows), sha
    )

    with get_connection() as conn:
        with conn.cursor() as cur:

            # Cek dimensi
            cur.execute("""
                SELECT COUNT(*)
                FROM dwh.dim_lokasi
                WHERE state IS NOT NULL
            """)
            location_count = cur.fetchone()[0]

            cur.execute("""
                SELECT COUNT(*)
                FROM dwh.dim_tanggal
            """)
            date_count = cur.fetchone()[0]

            if location_count != 27 or date_count != 774:
                raise ValueError(
                    f"Dimensi tidak sesuai: lokasi={location_count}, "
                    f"tanggal={date_count}"
                )

            # Pastikan semua state tersedia
            cur.execute("""
                SELECT state
                FROM dwh.dim_lokasi
                WHERE state = ANY(%s)
            """, (states,))

            found_states = {r[0] for r in cur.fetchall()}

            if found_states != set(states):
                raise ValueError(
                    "Ada state snapshot yang tidak ditemukan di dim_lokasi"
                )

            # Pastikan semua tanggal tersedia
            cur.execute("""
                SELECT COUNT(*)
                FROM dwh.dim_tanggal
                WHERE tanggal BETWEEN %s AND %s
            """, (start_date, end_date))

            available_dates = cur.fetchone()[0]

            if available_dates != 774:
                raise ValueError(
                    f"Jumlah tanggal dimensi tidak sesuai: {available_dates}"
                )

            # Hapus data staging lama pada rentang yang akan dimuat
            cur.execute("""
                DELETE FROM staging.weather_raw
                WHERE state = ANY(%s)
                  AND tanggal BETWEEN %s AND %s
            """, (states, start_date, end_date))

            # Masukkan payload harian ke staging
            with cur.copy("""
                COPY staging.weather_raw
                (state, lat, lng, tanggal, payload, fetched_at)
                FROM STDIN
            """) as copy:
                for r in rows:
                    copy.write_row((
                        r["state"],
                        r["latitude"],
                        r["longitude"],
                        r["date"],
                        Jsonb(r["payload"]),
                        fetched_at
                    ))

            # Hapus fact Open-Meteo lama pada rentang yang sama
            cur.execute("""
                DELETE FROM dwh.fact_cuaca_harian f
                USING dwh.dim_lokasi l, dwh.dim_tanggal d
                WHERE f.location_key = l.location_key
                  AND f.date_key = d.date_key
                  AND f.source_name = 'open-meteo'
                  AND l.state = ANY(%s)
                  AND d.tanggal BETWEEN %s AND %s
            """, (states, start_date, end_date))

            # Masukkan data terstruktur ke fact table
            cur.execute("""
                INSERT INTO dwh.fact_cuaca_harian (
                    location_key,
                    date_key,
                    source_name,
                    precipitation_mm,
                    temperature_mean_c,
                    wind_speed_max_kmh,
                    fetched_at,
                    source_payload
                )
                SELECT
                    l.location_key,
                    d.date_key,
                    'open-meteo',
                    (w.payload->>'precipitation_sum')::numeric,
                    (w.payload->>'temperature_2m_mean')::numeric,
                    (w.payload->>'wind_speed_10m_max')::numeric,
                    w.fetched_at,
                    w.payload
                FROM staging.weather_raw w
                JOIN dwh.dim_lokasi l
                  ON l.state = w.state
                JOIN dwh.dim_tanggal d
                  ON d.tanggal = w.tanggal
                WHERE w.state = ANY(%s)
                  AND w.tanggal BETWEEN %s AND %s
            """, (states, start_date, end_date))

            fact_inserted = cur.rowcount

            # Verifikasi staging
            cur.execute("""
                SELECT COUNT(*)
                FROM staging.weather_raw
                WHERE state = ANY(%s)
                  AND tanggal BETWEEN %s AND %s
            """, (states, start_date, end_date))

            staging_count = cur.fetchone()[0]

            # Verifikasi fact
            cur.execute("""
                SELECT COUNT(*)
                FROM dwh.fact_cuaca_harian f
                JOIN dwh.dim_lokasi l
                  ON l.location_key = f.location_key
                JOIN dwh.dim_tanggal d
                  ON d.date_key = f.date_key
                WHERE f.source_name = 'open-meteo'
                  AND l.state = ANY(%s)
                  AND d.tanggal BETWEEN %s AND %s
            """, (states, start_date, end_date))

            fact_count = cur.fetchone()[0]

            if (
                staging_count != len(rows)
                or fact_count != len(rows)
                or fact_inserted != len(rows)
            ):
                raise ValueError(
                    f"Verifikasi gagal: staging={staging_count}, "
                    f"fact={fact_count}, inserted={fact_inserted}, "
                    f"expected={len(rows)}"
                )

    logging.info(
        "Load berhasil | staging=%s | fact=%s",
        staging_count, fact_count
    )

    print("LOAD WEATHER BERHASIL")
    print("Snapshot rows :", len(rows))
    print("Staging rows  :", staging_count)
    print("Fact rows     :", fact_count)
    print("Fact inserted :", fact_inserted)
    print("SHA256        :", sha)


if __name__ == "__main__":
    load_weather()
