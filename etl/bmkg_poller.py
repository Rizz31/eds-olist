"""Modul Indonesia (terpisah dari analisis Olist): Poller prakiraan cuaca BMKG.

Mengambil JSON prakiraan cuaca per kelurahan/desa (adm4) untuk 6 kota terverifikasi di Fase 0,
lalu melakukan APPEND-ONLY ke staging.bmkg_forecast_raw beserta fetched_at dan analysis_date.
Mematuhi batas BMKG (maks 60 request/menit/IP) dan mencantumkan atribusi wajib BMKG.
"""

import argparse
import json
import logging
import os
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import psycopg
import requests
from dotenv import load_dotenv
from psycopg.types.json import Jsonb


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_DIR = ROOT / "data" / "snapshots" / "bmkg"
LOG_DIR = ROOT / "log"
LOG_FILE = LOG_DIR / "bmkg_poller.log"

BMKG_ENDPOINT = "https://api.bmkg.go.id/publik/prakiraan-cuaca"
BMKG_ATTRIBUTION = "Sumber data prakiraan cuaca: BMKG (https://data.bmkg.go.id/prakiraan-cuaca/)"

# 6 wilayah adm4 terverifikasi pada Fase 0 (docs/verifikasi_fase0.md)
VERIFIED_CITIES = [
    {"kota": "Jakarta Pusat", "wilayah": "Kemayoran", "adm4": "31.71.03.1001", "snapshot": "bmkg_kemayoran_test.json"},
    {"kota": "Semarang", "wilayah": "Miroto", "adm4": "33.74.01.1001", "snapshot": "semarang_miroto.json"},
    {"kota": "Surabaya", "wilayah": "Pradah Kalikendal", "adm4": "35.78.21.1004", "snapshot": "surabaya_pradah_kalikendal.json"},
    {"kota": "Bandung", "wilayah": "Cipaganti", "adm4": "32.73.02.1001", "snapshot": "bandung_cipaganti.json"},
    {"kota": "Medan", "wilayah": "Pasar Baru", "adm4": "12.71.01.1001", "snapshot": "medan_pasar_baru.json"},
    {"kota": "Makassar", "wilayah": "Maricaya", "adm4": "73.71.03.1001", "snapshot": "makassar_maricaya.json"},
]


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


def extract_analysis_date(payload: dict) -> datetime | None:
    """Mengambil analysis_date dari payload BMKG (data[0].cuaca[0][0].analysis_date)."""
    try:
        raw_val = payload["data"][0]["cuaca"][0][0].get("analysis_date")
    except (KeyError, IndexError, TypeError):
        return None
    if not raw_val:
        return None
    text = str(raw_val).strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    dt = datetime.fromisoformat(text)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


def fetch_city_live(adm4: str, max_retries: int = 3, timeout_sec: float = 20.0) -> dict:
    """Mengambil JSON BMKG secara live dengan retry eksponensial."""
    last_err = None
    for attempt in range(1, max_retries + 1):
        try:
            resp = requests.get(
                BMKG_ENDPOINT,
                params={"adm4": adm4},
                headers={"User-Agent": "eds-olist-academic-prototype/1.0"},
                timeout=timeout_sec,
            )
            resp.raise_for_status()
            data = resp.json()
            if not isinstance(data, dict) or not data.get("data"):
                raise ValueError(f"Struktur respons BMKG tidak valid untuk adm4={adm4}")
            return data
        except Exception as exc:
            last_err = exc
            if attempt < max_retries:
                wait_sec = 2 ** attempt
                logging.warning(
                    "Retry %s/%s untuk adm4=%s karena %s; tunggu %ss",
                    attempt,
                    max_retries,
                    adm4,
                    exc,
                    wait_sec,
                )
                time.sleep(wait_sec)
    raise RuntimeError(f"Gagal mengambil BMKG adm4={adm4} setelah {max_retries} percobaan: {last_err}")


def fetch_city_reproducible(snapshot_name: str) -> dict:
    """Membaca snapshot beku BMKG dari data/snapshots/bmkg/ untuk uji offline/replikasi."""
    path = SNAPSHOT_DIR / snapshot_name
    if not path.is_file():
        raise FileNotFoundError(f"Snapshot BMKG tidak ditemukan: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def run_one_cycle(conn, mode: str, delay_between_cities: float) -> dict:
    """Menjalankan 1 siklus polling ke 6 kota BMKG (append-only ke staging.bmkg_forecast_raw)."""
    cycle_started = datetime.now(timezone.utc)
    rows_inserted = 0
    failed_cities = 0

    for idx, city in enumerate(VERIFIED_CITIES):
        adm4 = city["adm4"]
        try:
            if mode == "live":
                payload = fetch_city_live(adm4)
            else:
                payload = fetch_city_reproducible(city["snapshot"])

            analysis_dt = extract_analysis_date(payload)
            fetched_at = datetime.now(timezone.utc)

            with conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO staging.bmkg_forecast_raw (
                        adm4, analysis_date, payload, fetched_at
                    )
                    VALUES (%s, %s, %s, %s);
                    """,
                    (adm4, analysis_dt, Jsonb(payload), fetched_at),
                )
            conn.commit()
            rows_inserted += 1
            logging.info(
                "BMKG [%s] | kota=%s (%s) | adm4=%s | analysis_date=%s | fetched_at=%s",
                mode,
                city["kota"],
                city["wilayah"],
                adm4,
                analysis_dt.isoformat() if analysis_dt else None,
                fetched_at.isoformat(),
            )
        except Exception as exc:
            conn.rollback()
            failed_cities += 1
            logging.error("BMKG gagal pada %s (%s): %s", city["kota"], adm4, exc)

        if idx < len(VERIFIED_CITIES) - 1 and delay_between_cities > 0:
            time.sleep(delay_between_cities)

    cycle_finished = datetime.now(timezone.utc)
    status = "OK" if failed_cities == 0 else ("PARTIAL" if rows_inserted > 0 else "FAIL")

    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO live.bmkg_poller_log (
                cycle_started_at, cycle_finished_at, mode,
                cities_requested, rows_inserted, failed_cities,
                attribution, status, notes
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            RETURNING cycle_id;
            """,
            (
                cycle_started,
                cycle_finished,
                mode,
                len(VERIFIED_CITIES),
                rows_inserted,
                failed_cities,
                BMKG_ATTRIBUTION,
                status,
                f"Append-only ke staging.bmkg_forecast_raw ({mode}); batas <= 60 req/menit/IP",
            ),
        )
        cycle_id = cur.fetchone()[0]
    conn.commit()

    return {
        "cycle_id": cycle_id,
        "rows_inserted": rows_inserted,
        "failed_cities": failed_cities,
        "status": status,
    }


def print_u4_summary(conn) -> None:
    """Mencetak ringkasan aturan U4 (duplikasi adm4 + analysis_date) untuk demo."""
    rows = conn.execute(
        """
        SELECT
            adm4,
            analysis_date,
            COUNT(*) AS total_rows,
            COUNT(*) - 1 AS duplicate_extra_rows,
            MIN(fetched_at) AS first_fetched,
            MAX(fetched_at) AS last_fetched
        FROM staging.bmkg_forecast_raw
        GROUP BY adm4, analysis_date
        ORDER BY adm4, analysis_date;
        """
    ).fetchall()
    total_rows = sum(r[2] for r in rows)
    total_dups = sum(r[3] for r in rows)
    print(f"\n[U4 BMKG DUPLICATE CHECK] {BMKG_ATTRIBUTION}")
    print(f"Total grup unik (adm4, analysis_date): {len(rows)} | Total baris: {total_rows} | Duplikat ekstra: {total_dups}")
    for adm4, adate, cnt, dup, first_f, last_f in rows:
        print(f" - adm4={adm4} | analysis_date={adate} | rows={cnt} | dup={dup} | {first_f} .. {last_f}")


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Poller prakiraan cuaca BMKG untuk 6 wilayah adm4 terverifikasi."
    )
    parser.add_argument(
        "--mode",
        choices=["live", "reproducible"],
        default="live",
        help="live = panggil API BMKG; reproducible = muat snapshot beku di data/snapshots/bmkg/.",
    )
    parser.add_argument("--cycles", type=int, default=1, help="Jumlah siklus polling.")
    parser.add_argument("--interval", type=float, default=3600.0, help="Jeda antar siklus (detik).")
    parser.add_argument(
        "--delay-between-cities",
        type=float,
        default=1.2,
        help="Jeda antar request kota (detik) agar aman di bawah 60 req/menit/IP.",
    )
    parser.add_argument(
        "--report-u4",
        action="store_true",
        help="Tampilkan ringkasan duplikasi U4 (adm4 + analysis_date) setelah selesai.",
    )
    args = parser.parse_args()

    if args.delay_between_cities < 1.0 and args.mode == "live":
        raise ValueError("Untuk mode live, --delay-between-cities minimal 1.0 detik (batas 60 req/menit/IP).")

    setup_logging()
    logging.info("Memulai bmkg_poller | %s", BMKG_ATTRIBUTION)
    logging.info(
        "Konfigurasi: mode=%s | cycles=%s | interval=%.1fs | delay_city=%.2fs",
        args.mode,
        args.cycles,
        args.interval,
        args.delay_between_cities,
    )

    with get_connection() as conn:
        for idx in range(1, args.cycles + 1):
            res = run_one_cycle(conn, args.mode, args.delay_between_cities)
            logging.info(
                "Siklus BMKG %s/%s selesai | cycle_id=%s | status=%s | inserted=%s | failed=%s",
                idx,
                args.cycles,
                res["cycle_id"],
                res["status"],
                res["rows_inserted"],
                res["failed_cities"],
            )
            if idx < args.cycles and args.interval > 0:
                time.sleep(args.interval)

        if args.report_u4:
            print_u4_summary(conn)

    return 0


if __name__ == "__main__":
    sys.exit(main())
