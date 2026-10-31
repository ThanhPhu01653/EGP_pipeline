"""Independent output reconciliation, without importing the analysis implementation."""

import csv
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]
REPORT = Path(__file__).resolve().parent


def read_csv(name):
    with (REPORT / name).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def main():
    checks = {}
    summary = json.loads((REPORT / "summary.json").read_text(encoding="utf-8"))
    details = read_csv("contracts_detail.csv")
    latest = summary["latest_per_contract"]
    checks["detail_count_equals_selected_total"] = len(details) == latest["total"]
    checks["unique_contract_codes_in_details"] = len({r["contractCode"] for r in details}) == len(details)
    checks["detail_categories_equal_summary"] = dict(Counter(r["category"] for r in details)) == latest["counts"]
    # Reconcile with the actual Bronze file contents rather than a checkpoint.
    bronze_rows = 0
    bronze_codes = set()
    for path in Path(summary["input_dir"]).rglob("*.jsonl"):
        with path.open(encoding="utf-8-sig") as file:
            for line in file:
                if line.strip():
                    row = json.loads(line)
                    bronze_rows += 1
                    bronze_codes.add(row["contractCode"].strip())
    checks["source_rows_equal_raw_total"] = bronze_rows == summary["all_bronze_records"]["total"]
    checks["source_codes_equal_selected_codes"] = bronze_codes == {r["contractCode"].strip() for r in details}
    checks["all_discovered_files_read"] = summary["read_files"] == summary["discovered_files"]
    checks["file_counts_sum_to_source_rows"] = sum(f["valid_records_read"] for f in summary["files"]) == bronze_rows
    checks["no_invalid_source_objects"] = (
        summary["input_quality"]["invalid_json"] == summary["input_quality"]["non_object"] == 0
    )
    groups = read_csv("progress_by_group.csv")
    for dimension in {r["dimension"] for r in groups}:
        selected_groups = [r for r in groups if r["dimension"] == dimension]
        checks[f"group_{dimension}_totals"] = sum(int(r["total"]) for r in selected_groups) == len(details)
        for category in latest["counts"]:
            checks[f"group_{dimension}_{category}"] = (
                sum(int(r[category]) for r in selected_groups) == latest["counts"][category]
            )
    cross = read_csv("status_quality_vs_dates.csv")
    for scope in ("all_bronze_records", "latest_per_contract"):
        for category, count in summary[scope]["counts"].items():
            checks[f"cross_{scope}_{category}"] = sum(
                int(r["count"]) for r in cross if r["scope"] == scope and r["category"] == category
            ) == count
    tests = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_contracts_progress.py", "-v"],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
    )
    (REPORT / "tests.log").write_text(tests.stdout + tests.stderr, encoding="utf-8")
    checks["unit_tests_passed"] = tests.returncode == 0
    result = {"python": sys.executable, "python_version": sys.version,
              "bronze_rows": bronze_rows, "selected_contract_codes": len(bronze_codes),
              "checks": checks, "all_passed": all(checks.values())}
    (REPORT / "validation.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if not result["all_passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
