"""U5 - Data quality (hasil tersimpan dan checksum baseline).

Membaca `dwh.dq_hasil` (read-only), mencocokkan cakupan rule dengan
dq/rules.yml, memastikan minimal 3 aspek DQ terpenuhi, dan membandingkan
checksum query terurut dengan baseline Fase 7.
"""

import hashlib
import json
import re

import pytest
import yaml

BASELINE = "docs/baseline_fase7.md"
DQ_SHA_RE = re.compile(r"SHA-256 query terurut `dwh\.dq_hasil`.*`([0-9a-f]{64})`")


@pytest.fixture(scope="module")
def rules(root):
    config = yaml.safe_load((root / "dq/rules.yml").read_text(encoding="utf-8"))
    return {rule["code"]: rule for rule in config["rules"]}


def test_jumlah_dan_kode_rule(db, rules):
    rows = db.execute(
        "SELECT rule_code, COUNT(*) FROM dwh.dq_hasil GROUP BY rule_code"
    ).fetchall()
    assert len(rows) == 16
    assert {r[0] for r in rows} == set(rules)
    assert all(r[1] == 1 for r in rows)


def test_minimal_tiga_aspek_dq(db):
    aspects = {
        r[0]
        for r in db.execute(
            "SELECT DISTINCT details->>'aspect' FROM dwh.dq_hasil"
        ).fetchall()
    }
    assert {"Completeness", "Uniqueness", "Validity"}.issubset(aspects)
    assert len(aspects) >= 3
    assert aspects == {
        "Completeness",
        "Consistency",
        "Timeliness",
        "Uniqueness",
        "Validity",
    }


def test_status_dan_severity_valid(db):
    rows = db.execute(
        "SELECT DISTINCT status, severity FROM dwh.dq_hasil"
    ).fetchall()
    assert {r[0] for r in rows}.issubset({"PASS", "WARN", "FAIL"})
    assert {r[1] for r in rows}.issubset({"WARN", "ERROR"})


def test_checksum_dq_sama_dengan_baseline(db, root):
    baseline = (root / BASELINE).read_text(encoding="utf-8")
    expected = DQ_SHA_RE.search(baseline).group(1)

    rows = db.execute(
        """
        SELECT
            dq_id, run_id, checked_at::text, schema_name, table_name,
            rule_code, rule_description, severity, status,
            records_checked, records_failed, details::text
        FROM dwh.dq_hasil
        ORDER BY dq_id
        """
    ).fetchall()
    payload = json.dumps(rows, ensure_ascii=False, separators=(",", ":"))
    actual = hashlib.sha256(payload.encode("utf-8")).hexdigest()
    assert actual == expected
