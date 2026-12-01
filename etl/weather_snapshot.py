"""Validasi snapshot cuaca beku + muat ke `dwh.fact_cuaca_harian`.

Skrip ini adalah pintu masuk mode REPRODUCIBLE yang dipakai Makefile:
1. Memvalidasi checksum snapshot terhadap manifest (tanpa panggilan API).
2. Memuat ke DWH hanya bila belum termuat (idempoten).
3. Melewati pemuatan bila 20.898 baris sudah ada dan checksum tetap sama.

Catatan: `etl/extract_weather.py --reproducible` (dibekukan Fase 3) menghitung
rentang tanggal dari `dwh.dim_tanggal`; setelah transformasi Fase 4 tabel itu
memuat 800 hari, sehingga proses lama akan menolak snapshot 774 hari. Skrip ini
memvalidasi terhadap manifest snapshot, bukan terhadap lebar dim_tanggal,
sehingga aman dijalankan kapan pun setelah transformasi.
"""

import hashlib
import json
import logging
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from etl import load_weather

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "data" / "snapshots" / "open_meteo" / "weather_daily.csv"
MANIFEST = ROOT / "data" / "snapshots" / "open_meteo" / "weather_manifest.json"
LOG_DIR = ROOT / "log"

log = logging.getLogger("weather_snapshot")


def setup_logging() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(LOG_DIR / "weather_snapshot.log", encoding="utf-8"),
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


def validate_snapshot() -> dict:
    if not SNAPSHOT.is_file() or not MANIFEST.is_file():
        raise FileNotFoundError("Snapshot atau manifest cuaca tidak ditemukan")

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    digest = hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest()

    if digest != manifest["csv_sha256"]:
        raise ValueError(
            f"Checksum snapshot tidak cocok: {digest} != {manifest['csv_sha256']}"
        )
    if manifest["actual_rows"] != 20_898:
        raise ValueError("Jumlah baris manifest bukan 20.898")
    if manifest["state_count"] != 27:
        raise ValueError("Jumlah state manifest bukan 27")
    if manifest["expected_days_per_state"] != 774:
        raise ValueError("Cakupan hari manifest bukan 774")
    if manifest["license"] != "CC BY 4.0":
        raise ValueError("Lisensi snapshot bukan CC BY 4.0")

    return manifest


def main() -> int:
    setup_logging()
    manifest = validate_snapshot()
    log.info("Snapshot valid | sha256=%s | rows=%s", manifest["csv_sha256"][:12], manifest["actual_rows"])

    with get_connection() as conn:
        existing = conn.execute(
            "SELECT COUNT(*) FROM dwh.fact_cuaca_harian WHERE source_name = 'open-meteo'"
        ).fetchone()[0]

    if existing == 20_898:
        log.info("fact_cuaca_harian sudah berisi 20.898 baris; pemuatan dilewati")
        print("Mode             : reproducible (snapshot beku)")
        print(f"Checksum snapshot: {manifest['csv_sha256']}")
        print("API request      : 0")
        print("fact_cuaca_harian: 20898 baris (sudah termuat, dilewati)")
        return 0
    if existing != 0:
        raise ValueError(
            f"fact_cuaca_harian berisi {existing} baris; keadaan tidak dikenali"
        )

    load_weather.load_weather()

    with get_connection() as conn:
        after = conn.execute(
            "SELECT COUNT(*) FROM dwh.fact_cuaca_harian WHERE source_name = 'open-meteo'"
        ).fetchone()[0]
    if after != 20_898:
        raise ValueError(f"Pemuatan cuaca tidak lengkap: {after} baris")

    print("Mode             : reproducible (snapshot beku)")
    print(f"Checksum snapshot: {manifest['csv_sha256']}")
    print("API request      : 0")
    print(f"fact_cuaca_harian: {after} baris")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
