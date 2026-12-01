"""U1 - Ekstraksi CSV Olist.

Menguji ulang logika `etl.extract_csv.inspect_csv` terhadap 9 file mentah:
header, jumlah kolom, jumlah baris, ukuran, dan SHA-256 harus sama dengan
manifest hasil ekstraksi. Tidak menulis file apa pun.
"""

import json

import pytest

from etl import extract_csv


@pytest.fixture(scope="module")
def manifest(root):
    path = root / "log" / "extract_manifest.json"
    assert path.is_file(), "Manifest ekstraksi tidak ditemukan"
    return json.loads(path.read_text(encoding="utf-8"))


def test_jumlah_file_dan_total_baris(manifest):
    assert manifest["total_files"] == 9
    assert len(manifest["files"]) == 9
    assert manifest["total_rows"] == 1_550_922


def test_sembilan_csv_cocok_dengan_manifest(root, manifest):
    # Parameterisasi dinamis agar setiap file tampil sebagai satu test case.
    results = []
    for item in manifest["files"]:
        filename = item["source_file"]
        table_name, columns = extract_csv.FILES[filename]
        actual = extract_csv.inspect_csv(filename, table_name, columns)
        results.append((filename, actual, item))

    for filename, actual, expected in results:
        assert actual["row_count"] == expected["row_count"], filename
        assert actual["column_count"] == expected["column_count"], filename
        assert actual["file_size_bytes"] == expected["file_size_bytes"], filename
        assert actual["sha256"] == expected["sha256"], filename


def test_checksums_txt_sama_dengan_manifest(root, manifest):
    checksums = {}
    for line in (root / "data" / "raw" / "CHECKSUMS.txt").read_text(
        encoding="utf-8"
    ).splitlines():
        if not line.strip():
            continue
        digest, filename = line.split(maxsplit=1)
        checksums[filename.strip()] = digest.lower()

    assert len(checksums) == 9
    for item in manifest["files"]:
        assert checksums[item["source_file"]] == item["sha256"].lower()
