"""Reconcile reported buyer coverage directly with source files and exported CSVs."""

import csv
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path


REPORT = Path(__file__).resolve().parent
ROOT = REPORT.parents[1]


def csv_rows(name):
    with (REPORT / name).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def source_rows(root):
    for path in Path(root).rglob("*.jsonl"):
        with path.open(encoding="utf-8-sig") as file:
            for line in file:
                if line.strip():
                    yield json.loads(line)


def trimmed(value):
    return value.strip() if isinstance(value, str) else ""


def main():
    summary = json.loads((REPORT / "summary.json").read_text(encoding="utf-8"))
    equipment_buyers = set()
    equipment_pairs = Counter()
    equipment_row_count = 0
    missing = 0
    direct_rows = 0
    for row in source_rows(summary["sources"]["equipments"]["path"]):
        equipment_row_count += 1
        buyer, tender = trimmed(row.get("maCdt")), trimmed(row.get("maTbmt"))
        direct_rows += bool(trimmed(row.get("contractCode")) or trimmed(row.get("maHopDong")))
        if buyer:
            equipment_buyers.add(buyer)
            if tender:
                equipment_pairs[buyer, tender] += 1
        else:
            missing += 1
    contract_buyers = set()
    contract_pairs = set()
    contract_rows = 0
    for row in source_rows(summary["sources"]["contracts"]["path"]):
        contract_rows += 1
        buyer, tender = trimmed(row.get("investorCode")), trimmed(row.get("notifyNo"))
        if buyer:
            contract_buyers.add(buyer)
            if tender:
                contract_pairs.add((buyer, tender))
    raw = summary["all_contract_records"]
    selected = summary["latest_per_contract"]
    investor_rows = csv_rows("investor_coverage.csv")
    unmatched = {r["investor_code"] for r in csv_rows("unmatched_investors.csv")}
    matches = csv_rows("matched_contracts.csv")
    matched_latest = {trimmed(r["investorCode"]) for r in matches}
    latest_pairs = {(trimmed(r["investorCode"]), trimmed(r["notifyNo"])) for r in matches}
    paired_raw = equipment_pairs.keys() & contract_pairs
    paired_latest = equipment_pairs.keys() & latest_pairs
    checks = {
        "equipment_source_rows": equipment_row_count == summary["sources"]["equipments"]["valid_records"],
        "contract_source_rows": contract_rows == summary["sources"]["contracts"]["valid_records"],
        "distinct_investor_denominator": len(equipment_buyers) == raw["equipment_investors_total"] == selected["equipment_investors_total"],
        "raw_match_from_source_set_intersection": len(equipment_buyers & contract_buyers) == raw["investors_with_at_least_one_contract"],
        "raw_strict_match_from_source_pairs": len({b for b, t in paired_raw}) == raw["investors_with_same_buyer_and_tender_contract"],
        "raw_strict_rows_without_join_multiplication": sum(equipment_pairs[p] for p in paired_raw) == raw["equipment_rows_with_same_buyer_and_tender_contract"],
        "investor_csv_has_one_row_per_source_buyer": len(investor_rows) == len(equipment_buyers) and {r["investor_code"] for r in investor_rows} == equipment_buyers,
        "latest_match_count_matches_contract_export": len(matched_latest) == selected["investors_with_at_least_one_contract"],
        "latest_strict_match_matches_contract_export": len({b for b, t in paired_latest}) == selected["investors_with_same_buyer_and_tender_contract"],
        "latest_strict_rows_without_join_multiplication": sum(equipment_pairs[p] for p in paired_latest) == selected["equipment_rows_with_same_buyer_and_tender_contract"],
        "unmatched_csv_is_exact_complement": unmatched == equipment_buyers - matched_latest,
        "equipment_missing_buyer_rows": missing == summary["equipment_quality"]["rows_without_valid_buyer_code"],
        "direct_contract_code_availability_from_source": direct_rows == summary["equipment_quality"]["rows_with_direct_contract_code"],
        "equipment_rows_sum_investor_csv": sum(int(r["equipment_rows"]) for r in investor_rows) + missing == equipment_row_count,
    }
    for scope in ("all_contract_records", "latest_per_contract"):
        result = summary[scope]
        expected = round(100 * result["investors_with_at_least_one_contract"] / len(equipment_buyers), 4) if equipment_buyers else None
        checks[f"{scope}_percentage"] = expected == result["investor_coverage_percent"]
    tests = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_contracts*.py", "-v"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
    )
    (REPORT / "tests.log").write_text(tests.stdout + tests.stderr, encoding="utf-8")
    checks["contracts_test_suites_pass"] = tests.returncode == 0
    result = {"python": sys.executable, "equipment_source_rows": equipment_row_count,
              "contract_source_rows": contract_rows, "equipment_distinct_buyers": len(equipment_buyers),
              "checks": checks, "all_passed": all(checks.values())}
    (REPORT / "validation.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not result["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
