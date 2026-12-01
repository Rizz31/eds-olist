"""Menjalankan file SQL secara berurutan tanpa bergantung pada binary `psql`.

Contoh:
    python scripts/apply_sql.py sql/00_schema.sql sql/10_staging.sql sql/30_dwh.sql

File dieksekusi apa adanya (boleh memuat BEGIN/COMMIT) dengan autocommit,
sehingga cocok untuk DDL idempoten (`CREATE ... IF NOT EXISTS`).
"""

import argparse
import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")


def get_connection():
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5433"),
        dbname=os.getenv("POSTGRES_DB", "eds_olist"),
        user=os.getenv("POSTGRES_USER", "eds_admin"),
        password=os.getenv("POSTGRES_PASSWORD"),
        autocommit=True,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Apply SQL files in order")
    parser.add_argument("files", nargs="+")
    args = parser.parse_args()

    paths = []
    for value in args.files:
        path = Path(value)
        if not path.is_absolute():
            path = ROOT / path
        if not path.is_file():
            raise FileNotFoundError(f"SQL tidak ditemukan: {path}")
        paths.append(path)

    with get_connection() as conn:
        for path in paths:
            print(f"apply: {path.relative_to(ROOT)}")
            conn.execute(path.read_text(encoding="utf-8-sig"))

    print(f"OK: {len(paths)} file SQL diterapkan.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
