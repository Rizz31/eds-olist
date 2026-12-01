import hashlib
import json
import os
import re
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv


ROOT = Path(__file__).resolve().parents[1]
BASELINE_PATH = ROOT / "docs" / "baseline_fase7.md"

FILE_ROW_RE = re.compile(r"^\|\s*`([^`]+)`\s*\|\s*`([0-9a-f]{64})`\s*\|\s*$")
TABLE_ROW_RE = re.compile(r"^\|\s*`(staging\.[^`]+|dwh\.[^`]+)`\s*\|\s*(\d+)\s*\|\s*([^|]+)\|\s*$")
DQ_COUNT_RE = re.compile(r"^- Jumlah baris `dwh\.dq_hasil`:\s*`(\d+)`\s*$")
DQ_SHA_RE = re.compile(r"^- SHA-256 query terurut `dwh\.dq_hasil`.*:\s*`([0-9a-f]{64})`\s*$")


def parse_baseline(path: Path) -> tuple[dict[str, str], dict[str, tuple[int, str]], int, str]:
    """Mem-parsing docs/baseline_fase7.md menjadi kamus hash file, jumlah baris tabel, dan checksum DQ."""
    if not path.is_file():
        raise FileNotFoundError(f"Baseline tidak ditemukan: {path}")

    file_hashes: dict[str, str] = {}
    table_counts: dict[str, tuple[int, str]] = {}
    dq_count = None
    dq_sha = None

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if m := FILE_ROW_RE.match(line):
            file_hashes[m.group(1)] = m.group(2)
        elif m := TABLE_ROW_RE.match(line):
            mode = "APPEND" if "APPEND_ONLY" in m.group(3) else "EXACT"
            table_counts[m.group(1)] = (int(m.group(2)), mode)
        elif m := DQ_COUNT_RE.match(line):
            dq_count = int(m.group(1))
        elif m := DQ_SHA_RE.match(line):
            dq_sha = m.group(1)

    if not file_hashes or not table_counts or dq_count is None or dq_sha is None:
        raise ValueError("Format docs/baseline_fase7.md tidak lengkap atau rusak")

    return file_hashes, table_counts, dq_count, dq_sha


def get_connection():
    load_dotenv(ROOT / ".env")
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        dbname=os.getenv("POSTGRES_DB", "eds_olist"),
        user=os.getenv("POSTGRES_USER", "eds_admin"),
        password=os.getenv("POSTGRES_PASSWORD"),
    )


def main() -> int:
    file_hashes, table_counts, expected_dq_count, expected_dq_sha = parse_baseline(BASELINE_PATH)
    diffs: list[str] = []

    for rel_path, expected_sha in sorted(file_hashes.items()):
        target = ROOT / rel_path
        if not target.is_file():
            diffs.append(f"FILE HILANG: {rel_path}")
            continue
        actual_sha = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual_sha != expected_sha:
            diffs.append(
                f"FILE BERUBAH: {rel_path} (expected {expected_sha[:12]}..., got {actual_sha[:12]}...)"
            )

    bmkg_rows_info = None
    try:
        with get_connection() as conn:
            for full_name, (expected_cnt, mode) in sorted(table_counts.items()):
                schema_name, table_name = full_name.split(".", 1)
                exists = conn.execute(
                    """
                    SELECT 1
                    FROM information_schema.tables
                    WHERE table_schema = %s AND table_name = %s
                    """,
                    (schema_name, table_name),
                ).fetchone()
                if not exists:
                    diffs.append(f"TABEL HILANG: {full_name}")
                    continue

                actual_cnt = conn.execute(
                    f"SELECT COUNT(*) FROM {schema_name}.{table_name}"
                ).fetchone()[0]

                if mode == "APPEND":
                    bmkg_rows_info = actual_cnt
                    if actual_cnt < expected_cnt:
                        diffs.append(
                            f"BARIS BERKURANG: {full_name} (expected >= {expected_cnt}, got {actual_cnt})"
                        )
                elif actual_cnt != expected_cnt:
                    diffs.append(
                        f"BARIS BERUBAH: {full_name} (expected {expected_cnt}, got {actual_cnt})"
                    )

            dq_rows = conn.execute(
                """
                SELECT
                    dq_id, run_id, checked_at::text, schema_name, table_name,
                    rule_code, rule_description, severity, status,
                    records_checked, records_failed, details::text
                FROM dwh.dq_hasil
                ORDER BY dq_id
                """
            ).fetchall()
            actual_dq_count = len(dq_rows)
            dq_payload = json.dumps(dq_rows, ensure_ascii=False, separators=(",", ":"))
            actual_dq_sha = hashlib.sha256(dq_payload.encode("utf-8")).hexdigest()

            if actual_dq_count != expected_dq_count:
                diffs.append(
                    f"DQ COUNT BERUBAH: dwh.dq_hasil (expected {expected_dq_count}, got {actual_dq_count})"
                )
            if actual_dq_sha != expected_dq_sha:
                diffs.append(
                    f"DQ CHECKSUM BERUBAH: dwh.dq_hasil (expected {expected_dq_sha[:12]}..., got {actual_dq_sha[:12]}...)"
                )
    except Exception as exc:
        diffs.append(f"KONEKSI/QUERY DB GAGAL: {exc}")

    if diffs:
        print("GAGAL")
        print(f"Ditemukan {len(diffs)} perbedaan terhadap baseline Fase 7:")
        for item in diffs:
            print(f" - {item}")
        return 1

    print("LULUS")
    print(
        f"Terverifikasi: {len(file_hashes)} file beku identik, "
        f"{len(table_counts)} tabel staging/dwh sesuai baseline "
        f"(staging.bmkg_forecast_raw={bmkg_rows_info}), "
        f"dwh.dq_hasil={expected_dq_count} baris (sha256={expected_dq_sha[:12]}...)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
