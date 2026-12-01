"""U3 - Load staging.

Jumlah baris setiap tabel staging harus sama dengan jumlah baris CSV sumber
pada manifest, dan seluruh kolom sumber harus bertipe TEXT (raw, tanpa
transformasi). Pengujian bersifat read-only dan tidak menjalankan TRUNCATE.
"""

import json

import pytest

from etl.load_staging import EXPECTED_TABLES

MANIFEST = "log/extract_manifest.json"


@pytest.fixture(scope="module")
def manifest(root):
    return json.loads((root / MANIFEST).read_text(encoding="utf-8"))


def test_sembilan_tabel_staging_ada(db, manifest):
    expected = {item["table_name"] for item in manifest["files"]}
    assert expected == set(EXPECTED_TABLES.values())

    rows = db.execute(
        """
        SELECT table_name
        FROM information_schema.tables
        WHERE table_schema = 'staging' AND table_type = 'BASE TABLE'
        """
    ).fetchall()
    actual = {r[0] for r in rows}

    # Empat tabel tambahan adalah milik modul cuaca/BMKG, bukan CSV Olist.
    assert expected.issubset(actual)


def test_jumlah_baris_staging_sama_dengan_sumber(db, manifest):
    for item in manifest["files"]:
        actual = db.execute(
            f"SELECT COUNT(*) FROM staging.{item['table_name']}"
        ).fetchone()[0]
        assert actual == item["row_count"], item["table_name"]


def test_total_baris_staging(db, manifest):
    total = 0
    for item in manifest["files"]:
        total += db.execute(
            f"SELECT COUNT(*) FROM staging.{item['table_name']}"
        ).fetchone()[0]
    assert total == manifest["total_rows"] == 1_550_922


def test_kolom_sumber_staging_bertipe_text(db):
    rows = db.execute(
        """
        SELECT table_name, column_name, data_type
        FROM information_schema.columns
        WHERE table_schema = 'staging'
          AND table_name LIKE 'olist%'
          AND column_name NOT IN ('loaded_at', 'source_file')
        """
    ).fetchall()
    assert rows
    non_text = [r for r in rows if r[2] != "text"]
    assert non_text == []


def test_tidak_ada_order_id_ganda_di_staging(db):
    total, unique = db.execute(
        "SELECT COUNT(*), COUNT(DISTINCT order_id) FROM staging.olist_orders"
    ).fetchone()
    assert total == unique == 99_441
