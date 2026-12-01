"""U4 - Transformasi DWH (integritas kunci dan jumlah pesanan).

Menguji hasil transformasi yang tersimpan: jumlah fact, keunikan PK,
integritas referensial ke dimensi, konsistensi delay_days/is_late,
serta rekonsiliasi dengan staging. Semua query read-only.

Catatan zona waktu: transformasi Fase 4 menyimpan waktu lokal Sao Paulo
sebagai TIMESTAMPTZ (session timezone UTC). Perbandingan tanggal karena itu
memakai `AT TIME ZONE 'America/Sao_Paulo'`, sama seperti SQL transformasi.
"""

TZ = "America/Sao_Paulo"


def test_jumlah_fact_sama_dengan_pesanan_delivered_berhasil(db):
    expected = db.execute(
        """
        SELECT COUNT(*)
        FROM staging.olist_orders
        WHERE LOWER(TRIM(order_status)) = 'delivered'
          AND NULLIF(TRIM(order_delivered_customer_date), '') IS NOT NULL
          AND NULLIF(TRIM(order_estimated_delivery_date), '') IS NOT NULL
        """
    ).fetchone()[0]
    actual = db.execute("SELECT COUNT(*) FROM dwh.fact_pengiriman").fetchone()[0]
    assert actual == expected == 96_470


def test_primary_key_fact_unik(db):
    total, unique = db.execute(
        "SELECT COUNT(*), COUNT(DISTINCT order_id) FROM dwh.fact_pengiriman"
    ).fetchone()
    assert total == unique == 96_470


def test_integritas_referensial_ke_dimensi(db):
    checks = {
        "dim_pelanggan": "customer_key",
        "dim_penjual": "seller_key",
        "dim_lokasi_pelanggan": "lokasi_pelanggan_key",
        "dim_lokasi_penjual": "lokasi_penjual_key",
        "dim_tanggal_beli": "tanggal_beli_key",
        "dim_tanggal_tiba": "tanggal_tiba_key",
    }
    for name, col in checks.items():
        nulls = db.execute(
            f"SELECT COUNT(*) FROM dwh.fact_pengiriman WHERE {col} IS NULL"
        ).fetchone()[0]
        assert nulls == 0, f"{name}.{col} masih NULL"

    orphan_customer = db.execute(
        """
        SELECT COUNT(*)
        FROM dwh.fact_pengiriman f
        LEFT JOIN staging.olist_customers c ON c.customer_id = f.customer_id
        WHERE c.customer_id IS NULL
        """
    ).fetchone()[0]
    assert orphan_customer == 0

    orphan_seller = db.execute(
        """
        SELECT COUNT(*)
        FROM dwh.fact_pengiriman f
        LEFT JOIN staging.olist_sellers s ON s.seller_id = f.seller_id
        WHERE s.seller_id IS NULL
        """
    ).fetchone()[0]
    assert orphan_seller == 0


def test_delay_days_dan_is_late_konsisten(db):
    bad_delay = db.execute(
        f"""
        SELECT COUNT(*)
        FROM dwh.fact_pengiriman
        WHERE delay_days <> (
            (tanggal_tiba AT TIME ZONE '{TZ}')::date
            - (tanggal_estimasi AT TIME ZONE '{TZ}')::date
        )
        """
    ).fetchone()[0]
    assert bad_delay == 0

    bad_late = db.execute(
        f"""
        SELECT COUNT(*)
        FROM dwh.fact_pengiriman
        WHERE is_late <> (
            (tanggal_tiba AT TIME ZONE '{TZ}')::date
            > (tanggal_estimasi AT TIME ZONE '{TZ}')::date
        )
        """
    ).fetchone()[0]
    assert bad_late == 0

    late = db.execute(
        "SELECT COUNT(*) FROM dwh.fact_pengiriman WHERE is_late"
    ).fetchone()[0]
    assert late == 6_534


def test_dimensi_dan_bridge_sesuai_baseline(db):
    expected = {
        "dim_pelanggan": 99_441,
        "dim_penjual": 3_095,
        "dim_produk": 32_951,
        "dim_lokasi": 27,
        "dim_tanggal": 800,
        "bridge_pengiriman_produk": 110_189,
        "fact_cuaca_harian": 20_898,
    }
    for table, count in expected.items():
        actual = db.execute(f"SELECT COUNT(*) FROM dwh.{table}").fetchone()[0]
        assert actual == count, table


def test_review_score_valid(db):
    bad = db.execute(
        """
        SELECT COUNT(*)
        FROM dwh.fact_pengiriman
        WHERE review_score IS NOT NULL
          AND (review_score < 1 OR review_score > 5)
        """
    ).fetchone()[0]
    assert bad == 0
