# -*- coding: utf-8 -*-
"""Đối chiếu profile (đã chạy lại với origin_raw) với snapshot Silver 20261020.

So sánh từng dòng:
- profile_status / profile_standard: normalize_origin trên cột 'origin_raw'
  (luồng mới) hoặc 'origin' (luồng cũ) từ Parquet Silver.
- silver_status / silver_standard: các cột đã lưu trong Parquet Silver.

Tiêu chí R#5:
  + Tổng bản ghi khớp (tổng dòng Parquet == summary.total_rows).
  + Số dòng khác origin_status = 0.
  + origin_standard: xử lý null nhất quán (None == None).
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
import json
import sys
import time
from collections import Counter
from pathlib import Path

from equipment_normalization import origins  # noqa: E402
from equipment_normalization.origins import normalize_origin  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402

LIMIT_FILES = None
OUT_DIR = project_root() / "reports/origin_divergence"
SILVER = project_root() / "data/silver/equipments"
SUMMARY = project_root() / "reports/profiling/origin_rule_report_summary.json"


def main():
    origins.load_rules()
    files = sorted(SILVER.rglob("*.parquet"))
    if LIMIT_FILES:
        files = files[:LIMIT_FILES]

    verify_column = "origin_raw"
    status_tally = Counter()
    standard_tally = Counter()
    mismatch_examples = []
    mismatch_standard_examples = []
    n = 0

    t0 = time.time()
    for index, path in enumerate(files, start=1):
        with pq.ParquetFile(path) as parquet:
            cols = [c for c in ("origin_raw", "origin", "origin_status", "origin_standard")
                    if c in parquet.schema_arrow.names]
            for batch in parquet.iter_batches(batch_size=5000, columns=cols):
                d = batch.to_pydict()
                for raw, cleaned, s_status, s_standard in zip(
                    d["origin_raw"], d["origin"], d["origin_status"], d["origin_standard"]
                ):
                    n += 1
                    p = normalize_origin(raw)
                    p_status = p["origin_status"]
                    p_standard = p["origin_standard"]
                    status_tally[(s_status, p_status)] += 1
                    standard_tally[(s_standard, p_standard)] += 1
                    if s_status != p_status and len(mismatch_examples) < 8:
                        mismatch_examples.append({
                            "source_file": path.name,
                            "origin_raw": raw,
                            "origin": cleaned,
                            "silver_status": s_status,
                            "profile_status": p_status,
                            "profile_standard": p_standard,
                        })
                    if s_standard != p_standard and len(mismatch_standard_examples) < 8:
                        mismatch_standard_examples.append({
                            "source_file": path.name,
                            "origin_raw": raw,
                            "silver_standard": s_standard,
                            "profile_standard": p_standard,
                            "profile_status": p_status,
                            "silver_status": s_status,
                        })
        if index % 40 == 0:
            print(f"file {index}/{len(files)} rows={n} elapsed={time.time()-t0:.0f}s", flush=True)

    match = sum(v for (a, b), v in status_tally.items() if a == b)
    mismatch = sum(v for (a, b), v in status_tally.items() if a != b)
    standard_match = sum(v for (a, b), v in standard_tally.items() if a == b)
    standard_mismatch = sum(v for (a, b), v in standard_tally.items() if a != b)

    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    silver_status_totals = Counter()
    for (a, b), v in status_tally.items():
        silver_status_totals[a] += v

    result = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S+00:00"),
        "verify_column": verify_column,
        "files": len(files),
        "total_rows_read": n,
        "profile_summary_total_rows": summary.get("total_rows"),
        "total_rows_match": n == summary.get("total_rows"),
        "status_match": match,
        "status_mismatch": mismatch,
        "status_match_percent": round(match / n * 100, 4) if n else 0,
        "status_transitions": {f"{a} -> {b}": v for (a, b), v in status_tally.items()},
        "silver_status_totals_from_parquet": dict(silver_status_totals),
        "profile_summary_status_counts": summary.get("status_counts"),
        "status_totals_match_summary": dict(silver_status_totals) == summary.get("status_counts"),
        "standard_match": standard_match,
        "standard_mismatch": standard_mismatch,
        "standard_transitions": {
            f"{a} -> {b}": v for (a, b), v in standard_tally.items() if a != b
        },
        "mismatch_examples": mismatch_examples,
        "mismatch_standard_examples": mismatch_standard_examples,
        "elapsed_s": round(time.time() - t0, 1),
    }

    out = OUT_DIR / "verify_profile_raw_result.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("total_rows:", n, "| profile summary total:", summary.get("total_rows"),
          "| total match:", result["total_rows_match"])
    print("status_match:", match, "| status_mismatch:", mismatch)
    print("standard_match:", standard_match, "| standard_mismatch:", standard_mismatch)
    for k, v in status_tally.most_common(20):
        print(k, v)
    print("saved:", out)


if __name__ == "__main__":
    main()
