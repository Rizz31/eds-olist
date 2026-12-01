"""Fixture bersama untuk pengujian U1-U8 (Fase 10).

Prinsip:
- Pengujian BERSIFAT READ-ONLY terhadap skema `staging` dan `dwh` yang dibekukan.
- Koneksi database diambil dari variabel lingkungan yang sama dengan ETL.
- Tidak ada DDL/DML yang dikomit; transaksi selalu di-rollback saat koneksi ditutup.
"""

import os
import sys
from pathlib import Path

import psycopg
import pytest
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

load_dotenv(ROOT / ".env")


@pytest.fixture(scope="session")
def root() -> Path:
    return ROOT


def _connect(user: str | None = None) -> psycopg.Connection:
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5433"),
        dbname=os.getenv("POSTGRES_DB", "eds_olist"),
        user=user or os.getenv("POSTGRES_USER", "eds_admin"),
        password=os.getenv("POSTGRES_PASSWORD"),
        connect_timeout=10,
    )


@pytest.fixture(scope="session")
def db():
    conn = _connect()
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()


@pytest.fixture(scope="session")
def db_admin():
    """Koneksi superuser untuk pengujian hak akses (SET ROLE analyst_ro)."""
    conn = _connect()
    try:
        yield conn
    finally:
        conn.rollback()
        conn.close()


@pytest.fixture(scope="session")
def scalar(db):
    def _scalar(sql: str, params=None):
        row = db.execute(sql, params).fetchone()
        return row[0] if row else None

    return _scalar
