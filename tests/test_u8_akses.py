"""U8 - Hak akses (analyst_ro hanya boleh membaca).

Pengujian memakai `SET LOCAL ROLE analyst_ro` di dalam transaksi yang selalu
di-rollback, sehingga tidak ada data yang berubah. Yang diuji:
- analyst_ro dapat SELECT dari dwh dan live;
- INSERT/UPDATE/DELETE ke dwh dan live ditolak dengan insufficient_privilege;
- INSERT ke staging ditolak.
"""

import os

import psycopg
import pytest
from dotenv import load_dotenv

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(os.path.join(ROOT, ".env"))


def _connect():
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5433"),
        dbname=os.getenv("POSTGRES_DB", "eds_olist"),
        user=os.getenv("POSTGRES_USER", "eds_admin"),
        password=os.getenv("POSTGRES_PASSWORD"),
        connect_timeout=10,
    )


def test_analyst_ro_bisa_membaca(db_admin):
    with db_admin.transaction():
        db_admin.execute("SET LOCAL ROLE analyst_ro")
        assert db_admin.execute(
            "SELECT COUNT(*) FROM dwh.fact_pengiriman"
        ).fetchone()[0] == 96_470
        assert db_admin.execute(
            "SELECT COUNT(*) FROM live.fact_pengiriman_sim"
        ).fetchone()[0] >= 0


@pytest.mark.parametrize(
    "statement",
    [
        "INSERT INTO dwh.fact_pengiriman (order_id) VALUES ('U8-TEST-dwh')",
        "UPDATE dwh.fact_pengiriman SET is_late = is_late WHERE order_id = 'x'",
        "DELETE FROM dwh.fact_pengiriman WHERE order_id = 'x'",
        "INSERT INTO live.fact_pengiriman_sim (order_id, batch_id) VALUES ('U8-TEST-live', 0)",
        "INSERT INTO staging.bmkg_forecast_raw (adm4, payload) VALUES ('x', '{}'::jsonb)",
    ],
)
def test_analyst_ro_ditolak_menulis(statement):
    conn = _connect()
    try:
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            with conn.transaction():
                conn.execute("SET LOCAL ROLE analyst_ro")
                conn.execute(statement)
    finally:
        conn.rollback()
        conn.close()
