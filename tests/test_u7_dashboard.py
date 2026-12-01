"""U7 (otomatis) - Semua halaman dashboard terisi tanpa exception.

Menggunakan Streamlit AppTest in-process, sehingga tidak membutuhkan browser.
U7 tetap memiliki prosedur manual (tangkapan layar) pada docs/validitas_fase10.md.
"""

import pathlib

import pytest

streamlit_testing = pytest.importorskip("streamlit.testing.v1")


PAGES = [
    "Ringkasan",
    "Wilayah",
    "Cuaca & Jarak",
    "Ulasan",
    "Kualitas Data",
    "Modul Indonesia",
    "Kesegaran Data",
]


@pytest.fixture(scope="module")
def app_path(root):
    return str((root / "dashboard" / "app.py").resolve())


@pytest.mark.parametrize("page", PAGES)
def test_halaman_dashboard_render(app_path, page):
    at = streamlit_testing.AppTest.from_file(app_path, default_timeout=90).run()
    at.radio[0].set_value(page).run()

    assert not at.exception, [e.value for e in at.exception]
    # Setiap halaman harus menghasilkan minimal satu elemen visual.
    total = len(at.metric) + len(at.dataframe) + len(at.markdown)
    assert total > 0
