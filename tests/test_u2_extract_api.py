"""U2 - Ekstraksi API (Open-Meteo + BMKG).

Memverifikasi snapshot cuaca beku: checksum, cakupan 27 state x 774 hari,
atribusi lisensi, serta mode REPRODUCIBLE yang tidak memanggil API.
Snapshot BMKG (6 wilayah adm4) juga diperiksa strukturnya.
"""

import hashlib
import json

import pytest

from etl import extract_weather


def test_snapshot_open_meteo_konsisten(root):
    manifest = json.loads(
        (root / "data/snapshots/open_meteo/weather_manifest.json").read_text(
            encoding="utf-8"
        )
    )
    csv_path = root / "data/snapshots/open_meteo" / manifest["csv_file"]
    assert csv_path.is_file()

    digest = hashlib.sha256(csv_path.read_bytes()).hexdigest()
    assert digest == manifest["csv_sha256"]

    assert manifest["source"] == "Open-Meteo Historical Weather API"
    assert manifest["attribution"] == "Weather data by Open-Meteo.com"
    assert manifest["license"] == "CC BY 4.0"
    assert manifest["endpoint"] == extract_weather.API_URL
    assert manifest["state_count"] == 27
    assert manifest["expected_days_per_state"] == 774
    assert manifest["actual_rows"] == 20_898
    assert manifest["expected_rows"] == 27 * 774


def test_snapshot_mode_reproducible_tanpa_api(root):
    """Validasi mode REPRODUCIBLE memakai manifest, tanpa panggilan API.

    Catatan: `etl.extract_weather --reproducible` (frozen) menghitung lebar
    tanggal dari `dwh.dim_tanggal`; setelah Fase 4 tabel itu 800 hari sehingga
    proses lama menolak snapshot 774 hari. Wrapper Fase 10 memvalidasi terhadap
    manifest (bukan dim_tanggal) dan tidak pernah memanggil API.
    """
    from etl import weather_snapshot

    manifest = weather_snapshot.validate_snapshot()
    assert manifest["actual_rows"] == 20_898
    assert manifest["csv_sha256"] == hashlib.sha256(
        (root / "data/snapshots/open_meteo/weather_daily.csv").read_bytes()
    ).hexdigest()


def test_snapshot_bmkg_enam_wilayah(root):
    manifest = json.loads(
        (root / "data/snapshots/open_meteo/weather_manifest.json").read_text(
            encoding="utf-8"
        )
    )
    assert len(manifest["api_requests_log"]) == 27
    assert all(item["network_request"] for item in manifest["api_requests_log"])

    bmkg_dir = root / "data/snapshots/bmkg"
    files = sorted(bmkg_dir.glob("*.json"))
    assert len(files) == 6, f"Snapshot BMKG harus 6, ditemukan {len(files)}"

    adm4_seen = set()
    for path in files:
        payload = json.loads(path.read_text(encoding="utf-8"))
        assert "data" in payload and "lokasi" in payload, path.name
        adm4 = payload["lokasi"]["adm4"]
        adm4_seen.add(adm4)
        assert len(adm4.split(".")) == 4, f"adm4 tidak valid: {adm4}"
        cuaca = payload["data"][0]["cuaca"]
        assert cuaca, f"Tidak ada entri cuaca di {path.name}"
        assert "analysis_date" in cuaca[0][0]

    assert len(adm4_seen) == 6
