"""Coverage of equipment buyers in Bronze contracts; no API calls or data writes."""

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from contracts_progress import PROJECT_DIR, VN, identity, latest_rank, percentage, write_csv


DIRECT_FIELDS = ("contractCode", "maHopDong")


def code(value):
    # Preserve case, prefixes and leading zeros. Never match null/invalid keys.
    return value.strip() if isinstance(value, str) else ""


def read_rows(root, stats, limit=None):
    files = sorted(root.rglob("*.jsonl"))
    if not files:
        raise ValueError(f"Không tìm thấy JSONL: {root}")
    stats.update(discovered_files=len(files), read_files=0, valid_records=0,
                 invalid_json=0, non_object=0, blank_lines=0, field_presence=Counter(),
                 error_examples=[], files=[])
    for path in files:
        if limit is not None and stats["valid_records"] >= limit:
            break
        stats["read_files"] += 1
        count = 0
        with path.open(encoding="utf-8-sig") as file:
            for number, line in enumerate(file, 1):
                if limit is not None and stats["valid_records"] >= limit:
                    break
                if not line.strip():
                    stats["blank_lines"] += 1
                    continue
                try:
                    row = json.loads(line)
                except ValueError:
                    stats["invalid_json"] += 1
                    if len(stats["error_examples"]) < 10:
                        stats["error_examples"].append({"file": str(path), "line": number, "issue": "invalid_json"})
                    continue
                if not isinstance(row, dict):
                    stats["non_object"] += 1
                    continue
                stats["valid_records"] += 1
                count += 1
                stats["field_presence"].update(row.keys())
                yield row, path.relative_to(root).as_posix(), number
        stats["files"].append({"path": str(path), "bytes": path.stat().st_size, "valid_records_read": count})


class ContractIndex:
    def __init__(self):
        self.by_investor = defaultdict(set)
        self.by_pair = defaultdict(set)
        self.by_tender = defaultdict(set)
        self.by_contract_code = defaultdict(set)
        self.missing_investor = 0

    def add(self, row):
        buyer = code(row.get("investorCode"))
        tender = code(row.get("notifyNo"))
        contract = code(row.get("contractCode"))
        key = identity(row)
        if buyer:
            self.by_investor[buyer].add(key)
            if tender:
                self.by_pair[buyer, tender].add(key)
        else:
            self.missing_investor += 1
        if tender:
            self.by_tender[tender].add(buyer)
        if contract:
            self.by_contract_code[contract].add(buyer)


def coverage(index, buyers, equipment_tenders, equipment_pairs):
    buyer_codes = set(buyers)
    matched = buyer_codes & index.by_investor.keys()
    matched_pairs = equipment_pairs.keys() & index.by_pair.keys()
    paired_buyers = {buyer for buyer, _ in matched_pairs}
    folded = {c.casefold() for c in index.by_investor}
    folded_buyers = {c for c in buyer_codes if c.casefold() in folded}
    return {
        "equipment_investors_total": len(buyer_codes),
        "investors_with_at_least_one_contract": len(matched),
        "investors_without_contract_match": len(buyer_codes - matched),
        "investor_coverage_percent": percentage(len(matched), len(buyer_codes)),
        "investors_with_same_buyer_and_tender_contract": len(paired_buyers),
        "same_buyer_and_tender_investor_coverage_percent": percentage(len(paired_buyers), len(buyer_codes)),
        "equipment_rows_from_matched_investors": sum(buyers[b]["rows"] for b in matched),
        "equipment_rows_with_same_buyer_and_tender_contract": sum(equipment_pairs[p] for p in matched_pairs),
        "distinct_equipment_buyer_tender_pairs": len(equipment_pairs),
        "matched_equipment_buyer_tender_pairs": len(matched_pairs),
        "buyer_tender_pair_coverage_percent": percentage(len(matched_pairs), len(equipment_pairs)),
        "distinct_equipment_tenders": len(equipment_tenders),
        "equipment_tenders_present_in_contracts_any_buyer": len(equipment_tenders & index.by_tender.keys()),
        "case_insensitive_sensitivity": {
            "matched_investors": len(folded_buyers),
            "coverage_percent": percentage(len(folded_buyers), len(buyer_codes)),
            "additional_investors_beyond_exact_trimmed": sorted(folded_buyers - matched),
        },
    }


def analyze(equipments_dir, contracts_dir, output_dir, max_rows=None):
    equipments_dir, contracts_dir, output_dir = (
        Path(p).resolve() for p in (equipments_dir, contracts_dir, output_dir)
    )
    bronze = (PROJECT_DIR / "data/bronze").resolve()
    if output_dir == bronze or output_dir.is_relative_to(bronze) or any(
        output_dir == p or output_dir.is_relative_to(p) or p.is_relative_to(output_dir)
        for p in (equipments_dir, contracts_dir)
    ):
        raise ValueError("Thư mục báo cáo phải nằm ngoài Bronze và không chứa nguồn đầu vào.")
    if max_rows is not None and max_rows < 1:
        raise ValueError("max_rows phải lớn hơn 0")
    contracts_stats = {}
    raw = ContractIndex()
    selected = {}
    contract_names = defaultdict(set)
    for original, source, line in read_rows(contracts_dir, contracts_stats, max_rows):
        row = {field: original.get(field) for field in (
            "id", "idNo", "contractCode", "contractVersion", "version", "updatedDate", "publicDate",
            "investorCode", "investorName", "notifyNo",
        )}
        row.update(source_file=source, source_line=line)
        raw.add(row)
        buyer, name = code(row["investorCode"]), code(row["investorName"])
        if buyer and name:
            contract_names[buyer].add(name)
        key = identity(row)
        if key not in selected or latest_rank(row) > latest_rank(selected[key]):
            selected[key] = row
    latest = ContractIndex()
    for row in selected.values():
        latest.add(row)

    equipment_stats = {}
    buyers = defaultdict(lambda: {"rows": 0, "names": set(), "tenders": set(),
                                  "direct_codes": set(), "source_file": "", "source_line": 0})
    equipment_pairs = Counter()
    equipment_tenders = set()
    missing_buyer = missing_tender = invalid_buyer = 0
    direct_value_rows = 0
    for row, source, line in read_rows(equipments_dir, equipment_stats, max_rows):
        buyer, tender = code(row.get("maCdt")), code(row.get("maTbmt"))
        direct = {code(row.get(field)) for field in DIRECT_FIELDS} - {""}
        direct_value_rows += bool(direct)
        if tender:
            equipment_tenders.add(tender)
        else:
            missing_tender += 1
        if not buyer:
            missing_buyer += 1
            invalid_buyer += row.get("maCdt") is not None and not isinstance(row.get("maCdt"), str)
            continue
        item = buyers[buyer]
        item["rows"] += 1
        name = code(row.get("tenCdtBmt"))
        if name:
            item["names"].add(name)
        if not item["source_file"]:
            item.update(source_file=source, source_line=line)
        if tender:
            item["tenders"].add(tender)
            equipment_pairs[buyer, tender] += 1
        item["direct_codes"].update(direct)

    scopes = {"all_contract_records": raw, "latest_per_contract": latest}
    summaries = {scope: coverage(index, buyers, equipment_tenders, equipment_pairs)
                 for scope, index in scopes.items()}
    for scope, index in scopes.items():
        direct_buyers = {b for b, item in buyers.items() if any(
            b in index.by_contract_code.get(c, ()) for c in item["direct_codes"]
        )}
        summaries[scope]["direct_contract_code_and_buyer_match"] = {
            "available": direct_value_rows > 0,
            "investors": len(direct_buyers) if direct_value_rows else None,
            "percent_of_equipment_investors": percentage(len(direct_buyers), len(buyers)) if direct_value_rows else None,
        }

    output_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for buyer, item in sorted(buyers.items()):
        pair_contracts = set().union(*(latest.by_pair.get((buyer, tender), set()) for tender in item["tenders"]))
        rows.append({
            "investor_code": buyer,
            "equipment_names": json.dumps(sorted(item["names"]), ensure_ascii=False),
            "contract_names": json.dumps(sorted(contract_names.get(buyer, ())), ensure_ascii=False),
            "equipment_rows": item["rows"], "equipment_distinct_tenders": len(item["tenders"]),
            "raw_distinct_contracts_for_investor": len(raw.by_investor.get(buyer, ())),
            "latest_distinct_contracts_for_investor": len(latest.by_investor.get(buyer, ())),
            "has_contract_raw": buyer in raw.by_investor,
            "has_contract_latest": buyer in latest.by_investor,
            "latest_contracts_same_buyer_and_tender": len(pair_contracts),
            "equipment_tenders_with_same_buyer_contract": sum((buyer, t) in latest.by_pair for t in item["tenders"]),
            "equipment_tenders_present_with_other_buyer_only": sum(
                t in latest.by_tender and (buyer, t) not in latest.by_pair for t in item["tenders"]
            ),
            "equipment_source_file": item["source_file"], "equipment_source_line": item["source_line"],
        })
    row_fields = ["investor_code", "equipment_names", "contract_names", "equipment_rows", "equipment_distinct_tenders",
                  "raw_distinct_contracts_for_investor", "latest_distinct_contracts_for_investor", "has_contract_raw",
                  "has_contract_latest", "latest_contracts_same_buyer_and_tender", "equipment_tenders_with_same_buyer_contract",
                  "equipment_tenders_present_with_other_buyer_only", "equipment_source_file", "equipment_source_line"]
    write_csv(output_dir / "investor_coverage.csv", row_fields, rows)
    write_csv(output_dir / "unmatched_investors.csv", row_fields, (r for r in rows if not r["has_contract_latest"]))
    match_fields = ["investorCode", "investorName", "contractCode", "idNo", "id", "contractVersion", "version",
                    "notifyNo", "equipment_rows_same_buyer_tender", "source_file", "source_line"]
    with (output_dir / "matched_contracts.csv").open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=match_fields)
        writer.writeheader()
        for _, row in sorted(selected.items()):
            buyer, tender = code(row["investorCode"]), code(row["notifyNo"])
            if buyer in buyers:
                writer.writerow({**{f: row.get(f) for f in match_fields if f != "equipment_rows_same_buyer_tender"},
                                 "equipment_rows_same_buyer_tender": equipment_pairs.get((buyer, tender), 0)})
    report = {
        "generated_at_vn": datetime.now(VN).isoformat(timespec="seconds"),
        "scope": "bounded_sample_each_source" if max_rows else "all_bronze_jsonl",
        "max_rows_each_source": max_rows,
        "rules": {
            "denominator": "Distinct nonempty string maCdt in equipments; not equipment rows or investors-directory rows",
            "primary_match": "Trimmed maCdt == trimmed investorCode (case sensitive); any contract suffices",
            "strict_match": "Primary match AND trimmed maTbmt == trimmed notifyNo; tender-level evidence, not a unique contract join",
            "direct_contract_code": "Only observed nonempty equipment contractCode/maHopDong; never substitute maTbmt or soQuyetDinh",
            "case_insensitive": "Sensitivity metric only; no fuzzy/name/tax-code/prefix matching",
            "latest_selection": "Same contractCode/fallback identity and version/timestamp order as contracts_progress.py",
        },
        "sources": {"equipments": {"path": str(equipments_dir), **equipment_stats},
                    "contracts": {"path": str(contracts_dir), **contracts_stats}},
        "equipment_quality": {"rows_without_valid_buyer_code": missing_buyer,
                              "rows_with_invalid_buyer_type": invalid_buyer,
                              "rows_without_valid_tender_code": missing_tender,
                              "direct_contract_code_candidate_fields": list(DIRECT_FIELDS),
                              "rows_with_direct_contract_code": direct_value_rows},
        "contracts_quality": {"selected_contract_groups": len(selected),
                              "raw_rows_without_valid_investor_code": raw.missing_investor,
                              "latest_rows_without_valid_investor_code": latest.missing_investor,
                              "raw_distinct_investors": len(raw.by_investor),
                              "latest_distinct_investors": len(latest.by_investor)},
        **summaries,
    }
    (output_dir / "summary.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for scope, result in summaries.items():
        print(f"{scope}: {result['investors_with_at_least_one_contract']:,}/{len(buyers):,}"
              f" chủ đầu tư có hợp đồng ({result['investor_coverage_percent']}%)")
        print(f"  Cùng chủ đầu tư và TBMT: {result['investors_with_same_buyer_and_tender_contract']:,}"
              f" ({result['same_buyer_and_tender_investor_coverage_percent']}%)")
    print(f"Báo cáo: {output_dir}")
    return report


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--equipments-dir", type=Path, default=PROJECT_DIR / "data/bronze/equipments")
    parser.add_argument("--contracts-dir", type=Path, default=PROJECT_DIR / "data/bronze/contracts")
    parser.add_argument("--output-dir", type=Path, default=PROJECT_DIR / "reports/contracts_equipment_coverage")
    parser.add_argument("--max-rows", type=int, help="Sample limit per source; not a population estimate")
    args = parser.parse_args()
    try:
        result = analyze(args.equipments_dir, args.contracts_dir, args.output_dir, args.max_rows)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Lỗi: {error}\n")
    if any(s["invalid_json"] or s["non_object"] for s in result["sources"].values()):
        parser.exit(2, "Có JSON lỗi/non-object bị loại; xem sources trong summary.json.\n")


if __name__ == "__main__":
    main()
