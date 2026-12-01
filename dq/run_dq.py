import csv
import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path

import psycopg
import yaml
from dotenv import load_dotenv
from psycopg.types.json import Jsonb
import os


ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

RULES_FILE = ROOT / "dq" / "rules.yml"
SQL_FILE = ROOT / "sql" / "40_dq.sql"
EXPORT_DIR = ROOT / "data" / "export"
CSV_FILE = EXPORT_DIR / "dq_sebelum_sesudah.csv"
LOG_DIR = ROOT / "log"
LOG_FILE = LOG_DIR / "dq_run.log"

EXPORT_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    filename=LOG_FILE,
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    encoding="utf-8"
)


def get_connection():
    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "127.0.0.1"),
        port=os.getenv("POSTGRES_PORT", "5433"),
        dbname=os.getenv("POSTGRES_DB", "eds_olist"),
        user=os.getenv("POSTGRES_USER", "eds_admin"),
        password=os.getenv("POSTGRES_PASSWORD")
    )


def get_percent(failed, checked):
    if not checked:
        return None
    return round((failed / checked) * 100, 4)


def determine_status(checked, failed, threshold, severity):
    if checked == 0:
        return "WARN"

    failure_pct = get_percent(failed, checked)

    if failure_pct <= threshold:
        return "PASS"

    if severity == "ERROR":
        return "FAIL"

    return "WARN"


def main():
    run_id = str(uuid.uuid4())
    checked_at = datetime.now(timezone.utc)

    with open(RULES_FILE, "r", encoding="utf-8") as file:
        config = yaml.safe_load(file)

    rules = {
        rule["code"]: rule
        for rule in config["rules"]
    }

    sql = SQL_FILE.read_text(encoding="utf-8-sig").strip()

    if not sql.strip():
        raise ValueError("File SQL kosong")

    results = []

    with get_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(sql)

            columns = [desc.name for desc in cur.description]
            rows = cur.fetchall()

            for row in rows:
                result = dict(zip(columns, row))
                code = result["rule_code"]

                if code not in rules:
                    raise ValueError(f"Rule {code} tidak ditemukan di rules.yml")

                rule = rules[code]
                threshold = float(rule["threshold_percent"])
                severity = rule["severity"].upper()

                if severity not in ("INFO", "WARN", "ERROR"):
                    raise ValueError(f"Severity tidak valid: {severity}")

                before_checked = int(result["records_checked"] or 0)
                before_failed = int(result["records_failed"] or 0)
                after_checked = int(result["after_checked"] or 0)
                after_failed = int(result["after_failed"] or 0)

                before_pct = get_percent(before_failed, before_checked)
                after_pct = get_percent(after_failed, after_checked)

                status = determine_status(
                    before_checked,
                    before_failed,
                    threshold,
                    severity
                )

                details = result["details"] or {}

                if isinstance(details, str):
                    details = json.loads(details)

                details.update({
                    "aspect": rule["aspect"],
                    "threshold_percent": threshold,
                    "before_failure_percent": before_pct,
                    "after_checked": after_checked,
                    "after_failed": after_failed,
                    "after_failure_percent": after_pct,
                    "action": details.get(
                        "action",
                        "Tidak ada tindakan khusus yang tercatat"
                    )
                })

                cur.execute(
                    """
                    INSERT INTO dwh.dq_hasil (
                        run_id,
                        checked_at,
                        schema_name,
                        table_name,
                        rule_code,
                        rule_description,
                        severity,
                        status,
                        records_checked,
                        records_failed,
                        details
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                    )
                    """,
                    (
                        run_id,
                        checked_at,
                        result["schema_name"],
                        result["table_name"],
                        code,
                        result["rule_description"],
                        severity,
                        status,
                        before_checked,
                        before_failed,
                        Jsonb(details)
                    )
                )

                results.append({
                    "run_id": run_id,
                    "checked_at": checked_at.isoformat(),
                    "rule_code": code,
                    "aspect": rule["aspect"],
                    "rule_description": result["rule_description"],
                    "severity": severity,
                    "status": status,
                    "before_checked": before_checked,
                    "before_failed": before_failed,
                    "before_failure_pct": before_pct,
                    "after_checked": after_checked,
                    "after_failed": after_failed,
                    "after_failure_pct": after_pct,
                    "threshold_pct": threshold,
                    "action": details["action"],
                    "details": json.dumps(
                        details,
                        ensure_ascii=False,
                        default=str
                    )
                })

        # Commit otomatis ketika blok koneksi selesai tanpa error

    expected_codes = set(rules.keys())
    actual_codes = {row["rule_code"] for row in results}

    if expected_codes != actual_codes:
        missing = expected_codes - actual_codes
        extra = actual_codes - expected_codes
        raise ValueError(
            f"Rule tidak cocok. Missing: {missing}; Extra: {extra}"
        )

    fieldnames = [
        "run_id",
        "checked_at",
        "rule_code",
        "aspect",
        "rule_description",
        "severity",
        "status",
        "before_checked",
        "before_failed",
        "before_failure_pct",
        "after_checked",
        "after_failed",
        "after_failure_pct",
        "threshold_pct",
        "action",
        "details"
    ]

    with open(CSV_FILE, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(results)

    logging.info(
        "DQ selesai | run_id=%s | rules=%s | csv=%s",
        run_id,
        len(results),
        CSV_FILE
    )

    print("\nDATA QUALITY RUN BERHASIL")
    print(f"Run ID       : {run_id}")
    print(f"Jumlah rules : {len(results)}")
    print(f"CSV          : {CSV_FILE.relative_to(ROOT)}")
    print(f"Log          : {LOG_FILE.relative_to(ROOT)}")

    print("\nSTATUS RULE:")
    for item in results:
        print(
            f"{item['rule_code']:>3} | "
            f"{item['aspect']:<12} | "
            f"{item['status']:<4} | "
            f"{item['before_failure_pct']}%"
        )


if __name__ == "__main__":
    try:
        main()
    except Exception as err:
        logging.exception("DQ gagal: %s", err)
        print(f"DQ GAGAL: {err}")
        raise
