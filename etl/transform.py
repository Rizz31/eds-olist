"""Orkestrasi transformasi ELT (Fase 4) yang dapat direplikasi dari nol.

Menjalankan file SQL beku Fase 4 dengan urutan yang benar:

1. `sql/40_transform_fase4.sql`  - dimensi + fact + bridge (idempoten: DELETE fact/bridge lalu insert ulang)
2. `sql/46_extend_dim_tanggal_source_fase4.sql` - perluas dim_tanggal ke seluruh tanggal sumber
3. `sql/45_fix_dim_tanggal_fase4.sql` - sinkronkan date key estimasi yang tersisa
4. `sql/51_metadata_catalog.sql` - isi katalog metadata (idempoten)

Prasyarat (dicek sebelum eksekusi):
- staging CSV sudah dimuat (99.441 order);
- `dwh.dim_lokasi` = 27 dan `dwh.dim_tanggal` >= 774 (lihat `etl.seed_dims`);
- `dwh.fact_cuaca_harian` = 20.898 (lihat `etl.weather_snapshot`).

File SQL tidak diubah; hanya dieksekusi.
"""

import logging
import os
import time
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
LOG_DIR = ROOT / "log"
SQL_DIR = ROOT / "sql"

STEPS = [
    "40_transform_fase4.sql",
    "46_extend_dim_tanggal_source_fase4.sql",
    "45_fix_dim_tanggal_fase4.sql",
    "51_metadata_catalog.sql",
]

log = logging.getLogger("transform")


def setup_logging() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.FileHandler(LOG_DIR / "transform.log", encoding="utf-8"),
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
        autocommit=True,
    )


def counts(conn) -> dict[str, int]:
    def one(sql: str) -> int:
        return conn.execute(sql).fetchone()[0]

    return {
        "staging.olist_orders": one("SELECT COUNT(*) FROM staging.olist_orders"),
        "dwh.dim_lokasi": one("SELECT COUNT(*) FROM dwh.dim_lokasi"),
        "dwh.dim_tanggal": one("SELECT COUNT(*) FROM dwh.dim_tanggal"),
        "dwh.fact_cuaca_harian": one("SELECT COUNT(*) FROM dwh.fact_cuaca_harian"),
        "dwh.fact_pengiriman": one("SELECT COUNT(*) FROM dwh.fact_pengiriman"),
        "dwh.bridge_pengiriman_produk": one(
            "SELECT COUNT(*) FROM dwh.bridge_pengiriman_produk"
        ),
        "dwh.meta_katalog": one("SELECT COUNT(*) FROM dwh.meta_katalog"),
    }


def check_preconditions(before: dict[str, int]) -> None:
    if before["staging.olist_orders"] != 99_441:
        raise ValueError(
            "Staging belum lengkap: jalankan `make load` lebih dulu "
            f"(orders={before['staging.olist_orders']})"
        )
    if before["dwh.dim_lokasi"] != 27:
        raise ValueError(
            "dim_lokasi belum 27 baris: jalankan `make seed-dims` lebih dulu"
        )
    if before["dwh.dim_tanggal"] < 774:
        raise ValueError(
            "dim_tanggal belum 774 baris: jalankan `make seed-dims` lebih dulu"
        )
    if before["dwh.fact_cuaca_harian"] != 20_898:
        raise ValueError(
            "fact_cuaca_harian belum 20.898 baris: jalankan `make weather` lebih dulu"
        )


def verify_after(after: dict[str, int]) -> None:
    expected = {
        "dwh.fact_pengiriman": 96_470,
        "dwh.bridge_pengiriman_produk": 110_189,
        "dwh.dim_tanggal": 800,
        "dwh.meta_katalog": 182,
    }
    for key, value in expected.items():
        if after[key] != value:
            raise ValueError(
                f"Verifikasi gagal: {key}={after[key]}, seharusnya {value}"
            )


def main() -> int:
    setup_logging()

    with get_connection() as conn:
        before = counts(conn)
        check_preconditions(before)
        log.info("Prasyarat terpenuhi: %s", before)

        for filename in STEPS:
            path = SQL_DIR / filename
            if not path.is_file():
                raise FileNotFoundError(f"SQL tidak ditemukan: {path}")
            sql = path.read_text(encoding="utf-8-sig")
            started = time.monotonic()
            log.info("Menjalankan %s ...", filename)
            conn.execute(sql)
            log.info("%s selesai dalam %.1f detik", filename, time.monotonic() - started)

        after = counts(conn)
        verify_after(after)

    log.info("Transformasi selesai: %s", after)
    for key, value in after.items():
        print(f"{key:32s}: {value}")
    print("Transformasi ELT selesai dan terverifikasi (idempoten).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
