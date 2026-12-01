from pathlib import Path
from datetime import date, datetime, timedelta, timezone
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
import argparse
import csv
import hashlib
import json
import logging
import os
import random
import time

import psycopg
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_DIR = ROOT / "data" / "snapshots" / "open_meteo"
RAW_DIR = SNAPSHOT_DIR / "raw"
LOG_DIR = ROOT / "log"
LOG_FILE = LOG_DIR / "extract_weather.log"

API_URL = "https://archive-api.open-meteo.com/v1/archive"
TIMEZONE = "America/Sao_Paulo"
DAILY_VARS = [
    "precipitation_sum",
    "temperature_2m_mean",
    "wind_speed_10m_max",
]
CSV_COLUMNS = [
    "state", "date", "latitude", "longitude",
    "precipitation_mm", "temperature_mean_c", "wind_speed_max_kmh",
]
REQUEST_DELAY = 1.2
MAX_RETRIES = 4


def setup_logging():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler(),
        ],
        force=True,
    )


def db_connection():
    load_dotenv(ROOT / ".env")
    db_name = os.getenv("POSTGRES_DB")
    db_user = os.getenv("POSTGRES_USER")
    db_password = os.getenv("POSTGRES_PASSWORD")

    if db_name != "eds_olist":
        raise ValueError(f"Database target harus eds_olist, bukan {db_name!r}")
    if not db_user or not db_password:
        raise ValueError("POSTGRES_USER atau POSTGRES_PASSWORD belum tersedia")

    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=db_name,
        user=db_user,
        password=db_password,
    )


def get_reference_data():
    with db_connection() as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT state, latitude::float8, longitude::float8
                FROM dwh.dim_lokasi
                WHERE location_code LIKE 'STATE-%'
                ORDER BY state
            """)
            locations = cur.fetchall()

            cur.execute("""
                SELECT MIN(tanggal), MAX(tanggal), COUNT(DISTINCT tanggal)
                FROM dwh.dim_tanggal
            """)
            start_date, end_date, date_count = cur.fetchone()

    if len(locations) != 27 or len({x[0] for x in locations}) != 27:
        raise ValueError(f"Dimensi lokasi tidak valid: {len(locations)} state")
    if not start_date or not end_date:
        raise ValueError("Dimensi tanggal kosong")

    expected_days = (end_date - start_date).days + 1
    if date_count != expected_days:
        raise ValueError(
            f"Kalender tidak berurutan: {date_count} tanggal, "
            f"seharusnya {expected_days}"
        )

    for state, lat, lng in locations:
        if lat is None or lng is None or not (-90 <= lat <= 90) or not (-180 <= lng <= 180):
            raise ValueError(f"Koordinat tidak valid untuk state {state}")

    return locations, start_date, end_date, date_count


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def request_weather(state, lat, lng, start_date, end_date):
    params = {
        "latitude": f"{lat:.6f}",
        "longitude": f"{lng:.6f}",
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "daily": ",".join(DAILY_VARS),
        "timezone": TIMEZONE,
        "temperature_unit": "celsius",
        "wind_speed_unit": "kmh",
        "precipitation_unit": "mm",
        "timeformat": "iso8601",
    }
    url = API_URL + "?" + urlencode(params)
    cache_path = RAW_DIR / f"{state}.json"
    request_identity = {
        "state": state,
        "params": params,
    }

    if cache_path.exists():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            if cached.get("_request") == request_identity and "response" in cached:
                logging.info("%s | cache=HIT", state)
                return cached["response"], url, "HIT", 0
        except (json.JSONDecodeError, OSError):
            logging.warning("%s | cache rusak, request ulang", state)

    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        started = time.monotonic()
        status = None
        try:
            req = Request(url, headers={"User-Agent": "EDS-Olist-WeatherETL/1.0"})
            with urlopen(req, timeout=90) as response:
                status = response.status
                payload = json.loads(response.read().decode("utf-8"))

            if status != 200:
                raise RuntimeError(f"HTTP status {status}")

            cache_data = {
                "_request": request_identity,
                "_retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
                "response": payload,
            }
            RAW_DIR.mkdir(parents=True, exist_ok=True)
            temp_path = cache_path.with_suffix(".json.tmp")
            temp_path.write_text(
                json.dumps(cache_data, ensure_ascii=False),
                encoding="utf-8",
            )
            temp_path.replace(cache_path)

            duration = time.monotonic() - started
            logging.info(
                "%s | HTTP=%s | attempt=%s | duration=%.2fs | cache=MISS",
                state, status, attempt, duration,
            )
            return payload, url, "MISS", attempt - 1

        except HTTPError as exc:
            status = exc.code
            last_error = exc
            if 400 <= exc.code < 500 and exc.code != 429:
                raise RuntimeError(
                    f"Request tidak valid untuk {state}: HTTP {exc.code}"
                ) from exc
        except (URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            last_error = exc

        if attempt < MAX_RETRIES:
            wait = min(30, (2 ** (attempt - 1)) + random.random())
            logging.warning(
                "%s | HTTP=%s | attempt=%s gagal: %s | retry %.1fs",
                state, status, attempt, last_error, wait,
            )
            time.sleep(wait)

    raise RuntimeError(f"Gagal mengambil cuaca untuk {state}: {last_error}")


def response_to_rows(state, lat, lng, payload, expected_dates):
    if "error" in payload:
        raise ValueError(f"API error untuk {state}: {payload.get('reason')}")

    daily = payload.get("daily") or {}
    dates = daily.get("time") or []

    for key in DAILY_VARS:
        if key not in daily or len(daily[key]) != len(dates):
            raise ValueError(f"Variabel {key} tidak lengkap untuk {state}")

    if dates != [d.isoformat() for d in expected_dates]:
        raise ValueError(
            f"Cakupan tanggal API tidak sesuai untuk {state}: "
            f"{len(dates)} tanggal diterima, {len(expected_dates)} diharapkan"
        )

    rows = []
    null_counts = {key: 0 for key in DAILY_VARS}

    for i, day in enumerate(dates):
        values = [daily[key][i] for key in DAILY_VARS]
        for key, value in zip(DAILY_VARS, values):
            if value is None:
                null_counts[key] += 1

        rows.append({
            "state": state,
            "date": day,
            "latitude": lat,
            "longitude": lng,
            "precipitation_mm": values[0],
            "temperature_mean_c": values[1],
            "wind_speed_max_kmh": values[2],
        })

    return rows, null_counts, payload.get("daily_units", {})


def write_csv(rows, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp_path = path.with_suffix(path.suffix + ".tmp")
    with open(temp_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)
    temp_path.replace(path)


def validate_csv(path, expected_rows, expected_states, expected_dates):
    seen = set()
    states = set()
    dates_by_state = {}

    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames != CSV_COLUMNS:
            raise ValueError("Urutan kolom CSV tidak sesuai kontrak")

        count = 0
        for row in reader:
            key = (row["state"], row["date"])
            if key in seen:
                raise ValueError(f"Duplikasi state/date: {key}")
            seen.add(key)
            states.add(row["state"])
            dates_by_state.setdefault(row["state"], set()).add(row["date"])
            count += 1

    if count != expected_rows:
        raise ValueError(f"Jumlah baris {count}, seharusnya {expected_rows}")
    if states != set(expected_states):
        raise ValueError("Daftar state dalam CSV tidak sesuai")
    expected = {d.isoformat() for d in expected_dates}
    for state in expected_states:
        if dates_by_state.get(state) != expected:
            raise ValueError(f"Cakupan tanggal tidak lengkap untuk {state}")

    return count


def run_live():
    locations, start_date, end_date, date_count = get_reference_data()
    expected_dates = [
        start_date + timedelta(days=i) for i in range(date_count)
    ]
    expected_rows = len(locations) * date_count

    RAW_DIR.mkdir(parents=True, exist_ok=True)
    all_rows = []
    api_log = []
    total_nulls = {key: 0 for key in DAILY_VARS}

    logging.info(
        "LIVE dimulai | states=%s | tanggal=%s..%s | target_rows=%s",
        len(locations), start_date, end_date, expected_rows,
    )

    for index, (state, lat, lng) in enumerate(locations):
        started = time.monotonic()
        payload, url, cache_status, retries = request_weather(
            state, lat, lng, start_date, end_date
        )
        rows, nulls, units = response_to_rows(
            state, lat, lng, payload, expected_dates
        )
        all_rows.extend(rows)

        for key, value in nulls.items():
            total_nulls[key] += value

        api_log.append({
            "state": state,
            "latitude": lat,
            "longitude": lng,
            "url": url,
            "http_status": 200 if cache_status == "MISS" else None,
            "network_request": cache_status == "MISS",
            "rows": len(rows),
            "duration_seconds": round(time.monotonic() - started, 3),
            "cache": cache_status,
            "retries": retries,
        })

        logging.info(
            "%s | rows=%s | nulls=%s | elapsed=%.2fs",
            state, len(rows), nulls, time.monotonic() - started,
        )

        if index < len(locations) - 1 and cache_status == "MISS":
            time.sleep(REQUEST_DELAY)

    all_rows.sort(key=lambda x: (x["state"], x["date"]))
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    csv_path = SNAPSHOT_DIR / f"weather_daily_candidate_{stamp}.csv"
    manifest_path = SNAPSHOT_DIR / f"weather_manifest_candidate_{stamp}.json"

    write_csv(all_rows, csv_path)
    row_count = validate_csv(
        csv_path,
        expected_rows,
        [x[0] for x in locations],
        expected_dates,
    )
    checksum = sha256_file(csv_path)

    manifest = {
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "source": "Open-Meteo Historical Weather API",
        "attribution": "Weather data by Open-Meteo.com",
        "license": "CC BY 4.0",
        "endpoint": API_URL,
        "timezone": TIMEZONE,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "state_count": len(locations),
        "expected_days_per_state": date_count,
        "expected_rows": expected_rows,
        "actual_rows": row_count,
        "daily_variables": DAILY_VARS,
        "units": {
            "precipitation_sum": "mm",
            "temperature_2m_mean": "°C",
            "wind_speed_10m_max": "km/h",
        },
        "null_counts": total_nulls,
        "csv_file": csv_path.name,
        "csv_sha256": checksum,
        "api_requests_log": api_log,
        "actual_http_requests": sum(1 for item in api_log if item["network_request"]),
        "cache_hits": sum(1 for item in api_log if item["cache"] == "HIT"),
        "note": (
            "Candidate snapshot; not automatically promoted to the frozen "
            "reproducible snapshot. Coordinates are two-stage Olist "
            "geolocation ZIP/state centroids, not official state centroids."
        ),
    }
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    logging.info("LIVE selesai | rows=%s | csv=%s", row_count, csv_path)
    logging.info("SHA256=%s", checksum)
    logging.info("NULL total=%s", total_nulls)
    print(f"\nCSV kandidat : {csv_path.relative_to(ROOT)}")
    print(f"Manifest     : {manifest_path.relative_to(ROOT)}")
    print(f"Jumlah baris : {row_count}")
    print(f"SHA256       : {checksum}")
    print(f"NULL         : {total_nulls}")


def run_reproducible():
    path = SNAPSHOT_DIR / "weather_daily.csv"
    if not path.exists():
        raise FileNotFoundError(
            f"Snapshot beku belum ada: {path}. Jalankan --live, "
            "verifikasi kandidat, lalu promosikan secara manual."
        )

    locations, start_date, end_date, date_count = get_reference_data()
    expected_dates = [
        start_date + timedelta(days=i) for i in range(date_count)
    ]
    expected_rows = len(locations) * date_count

    count = validate_csv(
        path,
        expected_rows,
        [x[0] for x in locations],
        expected_dates,
    )
    print("Mode             : reproducible")
    print("API request      : 0")
    print(f"Snapshot         : {path.relative_to(ROOT)}")
    print(f"Jumlah baris     : {count}")
    print(f"SHA256           : {sha256_file(path)}")
    logging.info("REPRODUCIBLE valid | rows=%s | API requests=0", count)


def main():
    parser = argparse.ArgumentParser(
        description="Extract historical weather for Olist destination states"
    )
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--live", action="store_true",
        help="Ambil data dari Open-Meteo dan buat snapshot kandidat",
    )
    group.add_argument(
        "--reproducible", action="store_true",
        help="Validasi dan baca snapshot beku tanpa request API",
    )
    args = parser.parse_args()

    setup_logging()
    logging.info("Memulai extract weather")

    if args.live:
        run_live()
    else:
        run_reproducible()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logging.exception("Extract weather gagal")
        raise
