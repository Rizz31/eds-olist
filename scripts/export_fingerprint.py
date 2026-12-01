"""Ekspor sidik jari (fingerprint) hasil untuk uji replikasi U9.

Menulis ke `data/export/replication/`:
- `hasil_analisis_normalized.csv` : salinan hasil_analisis.csv (sudah deterministik)
- `dq_normalized.csv`             : dq_sebelum_sesudah.csv tanpa run_id & checked_at
- `fingerprint.json`              : SHA-256 file di atas + jumlah baris tabel + agregat fact

Dua eksekusi (utama vs replika) dianggap identik bila `fingerprint.json`
memiliki nilai `content_sha256` yang sama.
"""

import csv
import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import psycopg
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
EXPORT = ROOT / "data" / "export"
OUT_DIR = EXPORT / "replication"
HASIL = EXPORT / "hasil_analisis.csv"
DQ = EXPORT / "dq_sebelum_sesudah.csv"


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize_csv(src: Path, dst: Path, drop: set[str]) -> int:
    with open(src, encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        fields = [f for f in reader.fieldnames or [] if f not in drop]
        rows = [{k: row[k] for k in fields} for row in reader]

    with open(dst, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return len(rows)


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
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    n_hasil = normalize_csv(HASIL, OUT_DIR / "hasil_analisis_normalized.csv", set())
    n_dq = normalize_csv(
        DQ,
        OUT_DIR / "dq_normalized.csv",
        {"run_id", "checked_at"},
    )

    with get_connection() as conn:
        # Sidik jari DQ langsung dari tabel, tanpa dq_id/run_id/checked_at
        # (kolom yang memang berbeda antar-run). Ini membuktikan isi hasil DQ,
        # bukan hanya file CSV ekspor yang ikut tersalin.
        dq_rows = conn.execute(
            """
            SELECT schema_name, table_name, rule_code, rule_description,
                   severity, status, records_checked, records_failed, details
            FROM dwh.dq_hasil
            ORDER BY rule_code
            """
        ).fetchall()
        dq_payload = [list(row) for row in dq_rows]
        dq_db_sha256 = hashlib.sha256(
            json.dumps(dq_payload, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()

        # T3 (timeliness) sengaja mengukur umur snapshot pada saat DQ dijalankan,
        # sehingga `latest_snapshot` dan `age_hours` selalu berbeda antar-run.
        # Untuk perbandingan isi, dua kunci itu dinormalisasi; nilai aslinya
        # tetap dilaporkan lewat dq_db_sha256 dan dq_t3_volatile.
        dq_stable = []
        t3_volatile = {}
        for row in dq_rows:
            rec = list(row)
            details = rec[8]
            if isinstance(details, dict):
                details = dict(details)
                if rec[2] == "T3":
                    t3_volatile = {
                        k: details.get(k)
                        for k in ("latest_snapshot", "age_hours")
                        if k in details
                    }
                    details.pop("latest_snapshot", None)
                    details.pop("age_hours", None)
                rec[8] = details
            dq_stable.append(rec)
        dq_stable_sha256 = hashlib.sha256(
            json.dumps(dq_stable, sort_keys=True, default=str).encode("utf-8")
        ).hexdigest()

        tables = [
            "staging.olist_customers",
            "staging.olist_geolocation",
            "staging.olist_orders",
            "staging.olist_order_items",
            "staging.olist_order_payments",
            "staging.olist_order_reviews",
            "staging.olist_products",
            "staging.olist_sellers",
            "staging.product_category_name_translation",
            "staging.weather_raw",
            "dwh.dim_pelanggan",
            "dwh.dim_penjual",
            "dwh.dim_produk",
            "dwh.dim_lokasi",
            "dwh.dim_tanggal",
            "dwh.fact_pengiriman",
            "dwh.bridge_pengiriman_produk",
            "dwh.fact_cuaca_harian",
            "dwh.dq_hasil",
            "dwh.meta_katalog",
        ]
        counts = {
            table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            for table in tables
        }

        agg = conn.execute(
            """
            SELECT
                COUNT(*) AS total,
                COUNT(*) FILTER (WHERE is_late) AS late,
                ROUND(SUM(delay_days)::numeric, 0) AS sum_delay,
                COUNT(*) FILTER (WHERE review_score IS NOT NULL) AS with_review,
                COUNT(*) FILTER (WHERE ada_keluhan_pengiriman) AS with_complaint
            FROM dwh.fact_pengiriman
            """
        ).fetchone()

    content = {
        "counts": counts,
        "fact_aggregate": {
            "total": agg[0],
            "late": agg[1],
            "sum_delay": int(agg[2]),
            "with_review": agg[3],
            "with_complaint": agg[4],
        },
        "hasil_analisis_rows": n_hasil,
        "dq_rows": n_dq,
        "dq_db_rows": len(dq_rows),
        # Isi DQ yang stabil (T3 tanpa latest_snapshot/age_hours).
        "dq_db_stable_sha256": dq_stable_sha256,
        "hasil_analisis_sha256": sha256_file(OUT_DIR / "hasil_analisis_normalized.csv"),
    }
    content["content_sha256"] = hashlib.sha256(
        json.dumps(content, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()
    # Nilai mentah (termasuk T3) tetap disimpan untuk transparansi, tetapi
    # tidak dipakai sebagai dasar kesamaan.
    content["dq_db_raw_sha256"] = dq_db_sha256
    content["dq_t3_volatile"] = t3_volatile
    content["dq_normalized_csv_sha256"] = sha256_file(OUT_DIR / "dq_normalized.csv")
    content["exported_at_utc"] = datetime.now(timezone.utc).isoformat()

    (OUT_DIR / "fingerprint.json").write_text(
        json.dumps(content, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(f"hasil_analisis rows : {n_hasil}")
    print(f"dq normalized rows  : {n_dq}")
    print(f"dq_db rows/hash     : {len(dq_rows)}/{dq_db_sha256[:12]}")
    print(f"dq_db stable hash   : {dq_stable_sha256[:12]}")
    print(f"dq T3 volatile      : {t3_volatile}")
    print(f"fact total/late     : {agg[0]}/{agg[1]}")
    print(f"sum delay_days      : {int(agg[2])}")
    print(f"content_sha256      : {content['content_sha256']}")
    print(f"output              : {OUT_DIR.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
