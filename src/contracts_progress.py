"""Read-only Bronze contract progress analysis (Python standard library only).

Run from the project root: python src/contracts_progress.py --as-of 2026-10-20
See reports/contracts_progress/README.md for grain, denominators and caveats.
"""

import argparse
import csv
import json
import math
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from statistics import mean, median


PROJECT_DIR = Path(__file__).resolve().parent.parent
VN = timezone(timedelta(hours=7))
LABELS = {
    "early": "Sớm tiến độ",
    "on_time": "Đúng tiến độ",
    "late": "Chậm tiến độ",
    "unclassified": "Chưa đủ ngày hợp lệ để phân loại",
}
FIELDS = (
    "id", "idNo", "version", "contractCode", "contractVersion", "contractName",
    "contractorCode", "contractorName", "investorCode", "investorName",
    "investField", "contractStatus", "contractQualityPer", "contractEnd",
    "contractViolate", "completePlanDate", "completeRealityDate",
    "contractSignDate", "updatedDate", "publicDate",
)


def text(value):
    return "" if value is None else str(value).strip()


def parse_day(value):
    """Validate the complete ISO value; compare calendar dates in Vietnam time."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None, "missing"
    if not isinstance(value, str):
        return None, "invalid"
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        if parsed.tzinfo is not None:
            parsed = parsed.astimezone(VN)
        return parsed.date(), "valid"
    except (ValueError, OverflowError):
        return None, "invalid"


def version_rank(value):
    value = text(value)
    return int(value) if value.isascii() and value.isdigit() else -1


def timestamp_rank(value):
    try:
        parsed = datetime.fromisoformat(text(value).replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=VN)
        return parsed.astimezone(VN).isoformat(timespec="microseconds")
    except (ValueError, OverflowError):
        return ""


def identity(row):
    # Fallbacks are reported separately; they are not proven contract identifiers.
    for field in ("contractCode", "idNo", "id"):
        if text(row.get(field)):
            return field, text(row[field])
    return "source_row", f"{row['source_file']}:{row['source_line']}"


def latest_rank(row):
    return (
        version_rank(row.get("contractVersion")), version_rank(row.get("version")),
        timestamp_rank(row.get("updatedDate")), timestamp_rank(row.get("publicDate")),
        row["source_file"], row["source_line"],
    )


def classify(row, as_of):
    plan, plan_state = parse_day(row.get("completePlanDate"))
    actual, actual_state = parse_day(row.get("completeRealityDate"))
    sign, sign_state = parse_day(row.get("contractSignDate"))
    delta = (actual - plan).days if plan and actual else None
    category = (
        "unclassified" if delta is None else
        "early" if delta < 0 else "late" if delta > 0 else "on_time"
    )
    return {
        "category": category,
        "delta_days": delta,
        "plan_day": plan.isoformat() if plan else "",
        "actual_day": actual.isoformat() if actual else "",
        "plan_date_state": plan_state,
        "actual_date_state": actual_state,
        "sign_date_state": sign_state,
        # Missing is different from invalid. Neither establishes live contract status.
        "missing_actual_past_plan": bool(plan and plan < as_of and actual_state == "missing"),
        "missing_actual_not_past_plan": bool(plan and plan >= as_of and actual_state == "missing"),
        "invalid_actual_past_plan": bool(plan and plan < as_of and actual_state == "invalid"),
        "actual_before_sign": bool(actual and sign and actual < sign),
        "plan_before_sign": bool(plan and sign and plan < sign),
        "actual_after_as_of": bool(actual and actual > as_of),
    }


def percentage(numerator, denominator):
    return round(100 * numerator / denominator, 4) if denominator else None


class Metrics:
    def __init__(self):
        self.total = 0
        self.categories = Counter({key: 0 for key in LABELS})
        self.flags = Counter()
        self.date_states = Counter()
        self.deltas = []
        self.codes = {field: Counter() for field in (
            "contractStatus", "contractQualityPer", "contractEnd", "contractViolate",
        )}
        self.cross = Counter()

    def add(self, row, result):
        self.total += 1
        self.categories[result["category"]] += 1
        if result["delta_days"] is not None:
            self.deltas.append(result["delta_days"])
        for key, value in result.items():
            if isinstance(value, bool):
                self.flags[key] += value
            elif key.endswith("_state"):
                self.date_states[f"{key}:{value}"] += 1
        for field, counts in self.codes.items():
            counts[text(row.get(field)) or "(missing)"] += 1
        self.cross[(text(row.get("contractStatus")) or "(missing)",
                    text(row.get("contractQualityPer")) or "(missing)",
                    result["category"])] += 1

    def summary(self):
        classified = len(self.deltas)
        early = [-d for d in self.deltas if d < 0]
        late = sorted(d for d in self.deltas if d > 0)
        return {
            "total": self.total,
            "classified": classified,
            "counts": dict(self.categories),
            "percent_of_classified": {
                k: percentage(self.categories[k], classified) for k in ("early", "on_time", "late")
            },
            "percent_of_all": {k: percentage(v, self.total) for k, v in self.categories.items()},
            "classified_coverage_percent": percentage(classified, self.total),
            "on_or_ahead_percent_of_classified": percentage(
                self.categories["early"] + self.categories["on_time"], classified
            ),
            "days": {
                "mean_signed_delta": round(mean(self.deltas), 4) if classified else None,
                "median_signed_delta": median(self.deltas) if classified else None,
                "mean_early_days_among_early": round(mean(early), 4) if early else None,
                "max_early_days": max(early) if early else None,
                "mean_late_days_among_late": round(mean(late), 4) if late else None,
                "median_late_days_among_late": median(late) if late else None,
                "p90_late_days_nearest_rank": late[math.ceil(.9 * len(late)) - 1] if late else None,
                "max_late_days": max(late) if late else None,
            },
            "late_buckets_days": {
                "1_7": sum(1 <= d <= 7 for d in late),
                "8_30": sum(8 <= d <= 30 for d in late),
                "31_90": sum(31 <= d <= 90 for d in late),
                "over_90": sum(d > 90 for d in late),
            },
            "date_quality": dict(sorted(self.date_states.items())),
            "flags": dict(sorted(self.flags.items())),
            "raw_code_distributions": {k: dict(sorted(v.items())) for k, v in self.codes.items()},
        }


def write_csv(path, fields, rows):
    with path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def analyze(input_dir, output_dir, as_of, max_rows=None):
    input_dir = input_dir.resolve()
    output_dir = output_dir.resolve()
    # Protect all Bronze sources, including sibling datasets and output parent paths.
    bronze = (PROJECT_DIR / "data" / "bronze").resolve()
    if (output_dir == input_dir or output_dir.is_relative_to(input_dir)
            or input_dir.is_relative_to(output_dir)
            or output_dir == bronze or output_dir.is_relative_to(bronze)):
        raise ValueError("Output phải nằm ngoài Bronze và không chứa thư mục đầu vào.")
    files = sorted(input_dir.rglob("*.jsonl"))
    if not files:
        raise ValueError(f"Không tìm thấy file JSONL trong {input_dir}")
    raw = Metrics()
    selected = {}
    id_counts = Counter()
    group_sizes = Counter()
    group_idnos = defaultdict(set)
    quality = Counter({key: 0 for key in (
        "lines_read", "blank_lines", "invalid_json", "non_object", "valid_records",
        "missing_id", "missing_contract_code", "invalid_version_values",
    )})
    errors = []
    file_reports = []
    for path in files:
        if max_rows is not None and raw.total >= max_rows:
            break
        before = raw.total
        lines = 0
        with path.open(encoding="utf-8-sig") as file:
            for line_number, line in enumerate(file, 1):
                if max_rows is not None and raw.total >= max_rows:
                    break
                lines += 1
                quality["lines_read"] += 1
                if not line.strip():
                    quality["blank_lines"] += 1
                    continue
                try:
                    original = json.loads(line)
                    if not isinstance(original, dict):
                        raise TypeError("Record is not an object")
                except (ValueError, TypeError) as error:
                    issue = "invalid_json" if isinstance(error, ValueError) else "non_object"
                    quality[issue] += 1
                    if len(errors) < 20:
                        errors.append({"source_file": str(path), "line": line_number, "issue": issue})
                    continue
                quality["valid_records"] += 1
                row = {field: original.get(field) for field in FIELDS}
                row.update(source_file=path.relative_to(input_dir).as_posix(), source_line=line_number)
                record_id = text(row["id"])
                if record_id:
                    id_counts[record_id] += 1
                else:
                    quality["missing_id"] += 1
                if not text(row["contractCode"]):
                    quality["missing_contract_code"] += 1
                if any(version_rank(row.get(k)) < 0 for k in ("version", "contractVersion")):
                    quality["invalid_version_values"] += 1
                raw.add(row, classify(row, as_of))
                key = identity(row)
                group_sizes[key] += 1
                if text(row["idNo"]):
                    group_idnos[key].add(text(row["idNo"]))
                if key not in selected or latest_rank(row) > latest_rank(selected[key]):
                    selected[key] = row
        file_reports.append({"path": str(path), "bytes": path.stat().st_size,
                             "lines_read": lines, "valid_records_read": raw.total - before})

    latest = Metrics()
    groups = defaultdict(Metrics)
    output_dir.mkdir(parents=True, exist_ok=True)
    details_path = output_dir / "contracts_detail.csv"
    detail_fields = [*FIELDS, "source_file", "source_line", "identity_field", "identity_value",
                     "source_rows_in_group", "category", "category_label", "delta_days", "plan_day",
                     "actual_day", "plan_date_state", "actual_date_state", "sign_date_state",
                     "missing_actual_past_plan", "missing_actual_not_past_plan",
                     "invalid_actual_past_plan", "actual_before_sign", "plan_before_sign", "actual_after_as_of"]
    with details_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=detail_fields)
        writer.writeheader()
        for key, row in sorted(selected.items()):
            result = classify(row, as_of)
            latest.add(row, result)
            writer.writerow({**row, **result, "identity_field": key[0], "identity_value": key[1],
                             "source_rows_in_group": group_sizes[key],
                             "category_label": LABELS[result["category"]]})
            dimensions = {
                "plan_year": result["plan_day"][:4] or "(missing_or_invalid)",
                "plan_month": result["plan_day"][:7] or "(missing_or_invalid)",
                **{field: text(row.get(field)) or "(missing)" for field in (
                    "contractorCode", "investorCode", "investField", "contractStatus", "contractQualityPer",
                )},
            }
            for dimension, value in dimensions.items():
                groups[(dimension, value)].add(row, result)

    summary_rows = []
    for scope, metrics in (("all_bronze_records", raw), ("latest_per_contract", latest)):
        summary = metrics.summary()
        for category in LABELS:
            summary_rows.append({"scope": scope, "category": category, "label": LABELS[category],
                                 "count": summary["counts"][category],
                                 "percent_of_all": summary["percent_of_all"][category],
                                 "percent_of_classified": summary["percent_of_classified"].get(category)})
    write_csv(output_dir / "progress_summary.csv", list(summary_rows[0]), summary_rows)
    group_rows = []
    for (dimension, value), metrics in sorted(groups.items()):
        summary = metrics.summary()
        group_rows.append({"dimension": dimension, "value": value, "total": summary["total"],
                           "classified": summary["classified"], **summary["counts"],
                           "late_percent_of_classified": summary["percent_of_classified"]["late"],
                           "on_or_ahead_percent_of_classified": summary["on_or_ahead_percent_of_classified"],
                           "mean_late_days_among_late": summary["days"]["mean_late_days_among_late"]})
    write_csv(output_dir / "progress_by_group.csv",
              ["dimension", "value", "total", "classified", *LABELS,
               "late_percent_of_classified", "on_or_ahead_percent_of_classified", "mean_late_days_among_late"], group_rows)
    cross_rows = []
    for scope, metrics in (("all_bronze_records", raw), ("latest_per_contract", latest)):
        for (status, quality_code, category), count in sorted(metrics.cross.items()):
            cross_rows.append({"scope": scope, "contractStatus": status,
                               "contractQualityPer": quality_code, "category": category, "count": count})
    write_csv(output_dir / "status_quality_vs_dates.csv",
              ["scope", "contractStatus", "contractQualityPer", "category", "count"], cross_rows)
    report = {
        "generated_at_vn": datetime.now(VN).isoformat(timespec="seconds"),
        "as_of": as_of.isoformat(), "input_dir": str(input_dir),
        "scope": "bounded_sample" if max_rows is not None else "all_jsonl_under_input_dir",
        "sample_max_rows": max_rows, "discovered_files": len(files), "read_files": len(file_reports),
        "rules": {
            "delta_days": "Vietnam calendar date(completeRealityDate) - date(completePlanDate)",
            "category": "early < 0; on_time == 0; late > 0; unclassified if either date missing/invalid",
            "identity": "contractCode; fallback idNo, id, then source row; contract grain is an analytical assumption",
            "selection": "max numeric contractVersion, numeric version, updatedDate, publicDate, source_file, source_line",
            "rates": "progress rates use classified rows only; coverage/all percentages use all rows in that scope",
            "codes": "Raw code distributions and cross-tabs only; no official business meaning inferred",
            "flags": "Date anomalies remain included; missing completion past plan is not proof of an ongoing contract",
        },
        "input_quality": dict(quality), "error_examples": errors,
        "deduplication": {
            "unique_nonempty_ids": len(id_counts),
            "duplicate_id_rows": sum(n - 1 for n in id_counts.values()),
            "selected_groups": len(selected), "discarded_older_or_duplicate_rows": raw.total - len(selected),
            "groups_with_multiple_rows": sum(n > 1 for n in group_sizes.values()),
            "groups_with_multiple_idNo": sum(len(v) > 1 for v in group_idnos.values()),
            "selected_identity_fields": dict(Counter(key[0] for key in selected)),
        },
        "all_bronze_records": raw.summary(), "latest_per_contract": latest.summary(),
        "files": file_reports,
    }
    (output_dir / "summary.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    for scope in ("all_bronze_records", "latest_per_contract"):
        summary = report[scope]
        print(f"\n{scope}: {summary['total']:,}")
        for key, label in LABELS.items():
            print(f"  {label}: {summary['counts'][key]:,}")
        print(f"  Tỷ lệ sớm hoặc đúng: {summary['on_or_ahead_percent_of_classified']}% (trên bản ghi đủ ngày)")
    print(f"\nBáo cáo: {output_dir}")
    return report


def main():
    # PowerShell/redirected Windows output may default to a legacy code page.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, default=PROJECT_DIR / "data/bronze/contracts")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_DIR / "reports/contracts_progress")
    parser.add_argument("--as-of", type=date.fromisoformat, default=datetime.now(VN).date())
    parser.add_argument("--max-rows", type=int, help="Bounded validation only; outputs marked as sample")
    args = parser.parse_args()
    if args.max_rows is not None and args.max_rows < 1:
        parser.error("--max-rows phải lớn hơn 0")
    try:
        report = analyze(args.input_dir, args.output_dir, args.as_of, args.max_rows)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Lỗi thống kê: {error}\n")
    if report["input_quality"]["invalid_json"] or report["input_quality"]["non_object"]:
        parser.exit(2, "Có bản ghi JSON lỗi bị loại; xem input_quality/error_examples trong summary.json.\n")


if __name__ == "__main__":
    main()
