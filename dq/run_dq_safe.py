"""Jalankan DQ sekali (default) agar baseline `dwh.dq_hasil` tidak berganda.

`dq/run_dq.py` (Fase 6, dibekukan) selalu INSERT 16 baris audit baru. Karena
baseline freeze mensyaratkan tepat 16 baris, target `make dq` memakai pembungkus
ini: jalankan bila kosong, lewati bila sudah 16, dan tolak keadaan tak dikenal.

Gunakan `--force` HANYA di database sekali pakai untuk mengganti hasil DQ:
pembungkus akan menghapus 16 baris lama lalu menjalankan ulang.
"""

import argparse
import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from dq import run_dq

ROOT = Path(__file__).resolve().parents[1]


def get_connection():
    load_dotenv(ROOT / ".env")
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5433"),
        dbname=os.getenv("POSTGRES_DB", "eds_olist"),
        user=os.getenv("POSTGRES_USER", "eds_admin"),
        password=os.getenv("POSTGRES_PASSWORD"),
    )


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--force",
        action="store_true",
        help="Hapus hasil DQ lama lalu jalankan ulang (database sekali pakai).",
    )
    args = parser.parse_args()

    with get_connection() as conn:
        existing = conn.execute("SELECT COUNT(*) FROM dwh.dq_hasil").fetchone()[0]
        if args.force and existing:
            conn.execute("DELETE FROM dwh.dq_hasil")
            conn.commit()
            existing = 0

    if existing == 16:
        print("dwh.dq_hasil sudah berisi 16 baris; DQ dilewati (idempoten).")
        return 0
    if existing != 0:
        raise ValueError(
            f"dwh.dq_hasil berisi {existing} baris (tidak dikenali). "
            "Gunakan --force hanya pada database sekali pakai."
        )

    run_dq.main()
    return 0


if __name__ == "__main__":
    sys.exit(main())
