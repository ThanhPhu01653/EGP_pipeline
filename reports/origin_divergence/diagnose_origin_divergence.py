# -*- coding: utf-8 -*-
"""Chẩn đoán lệch origin_status giữa silver (đã lưu trong Parquet) và profile.

Đối chiếu từng dòng:
- silver_status: cột origin_status trong data/silver/equipments/*.parquet
  (silver gọi normalize_origin trên origin_raw).
- profile_status: normalize_origin() gọi trên cột 'origin' (clean_text của
  origin_raw) — đúng luồng equipments_profile.py (profile_text_field
 (paths, "origin") -> read_origin_frequency -> evaluate_origin_rules).

Tally chuyển trạng thái + thu thập ví dụ thực tế. Không sửa rules, không
chạy lại pipeline, không crawl.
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

LIMIT_FILES = None  # None = tất cả 183 file
MAX_EXAMPLES_PER_TRANSITION = 8
OUT_DIR = project_root() / "reports/origin_divergence"


def main():
    origins.load_rules()
    files = sorted((project_root() / "data/silver/equipments").rglob("*.parquet"))
    if LIMIT_FILES:
        files = files[:LIMIT_FILES]
    print("files:", len(files), flush=True)

    tally = Counter()
    rule_tally = Counter()
    examples = {}  # (silver_status, profile_status) -> list
    n = 0
    t0 = time.time()
    for fi, f in enumerate(files, 1):
        pf = pq.ParquetFile(f)
        for batch in pf.iter_batches(
            batch_size=5000,
            columns=["origin_raw", "origin", "origin_status", "origin_rule"],
        ):
            d = batch.to_pydict()
            for raw, cl, st, ru in zip(
                d["origin_raw"], d["origin"], d["origin_status"], d["origin_rule"]
            ):
                n += 1
                p = normalize_origin(cl)
                ps = p["origin_status"]
                tally[(st, ps)] += 1
                rule_tally[(st, ru, ps, p["origin_rule"])] += 1
                if ps != st:
                    key = (st, ps)
                    bucket = examples.setdefault(key, [])
                    if len(bucket) < MAX_EXAMPLES_PER_TRANSITION:
                        bucket.append(
                            {
                                "source_file": f.name,
                                "origin_raw": raw,
                                "origin": cl,
                                "silver_status": st,
                                "silver_rule": ru,
                                "profile_status": ps,
                                "profile_rule": p["origin_rule"],
                                "profile_standard": p["origin_standard"],
                                "profile_reason": p["origin_reason"],
                            }
                        )
        if fi % 20 == 0 or fi == len(files):
            print(f"file {fi}/{len(files)} rows={n} elapsed={time.time()-t0:.0f}s", flush=True)

    print("total rows:", n, "elapsed:", round(time.time() - t0, 1), flush=True)
    print("\n== transitions (silver -> profile) ==")
    for (st, ps), v in sorted(tally.items(), key=lambda x: -x[1]):
        mark = "  <-- LECH" if st != ps else ""
        print(f"{st!r:20s} -> {ps!r:20s} : {v}{mark}", flush=True)

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    result = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S+00:00"),
        "files": len(files),
        "total_rows": n,
        "match": sum(v for (a, b), v in tally.items() if a == b),
        "mismatch": sum(v for (a, b), v in tally.items() if a != b),
        "transitions": {f"{a} -> {b}": v for (a, b), v in tally.items()},
        "rule_transitions": {
            f"{a} | {b} -> {c} | {d}": v
            for (a, b, c, d), v in rule_tally.items()
            if a != c
        },
        "examples": {f"{a} -> {b}": v for (a, b), v in examples.items()},
    }
    out = OUT_DIR / "origin_divergence_result.json"
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("saved:", out)


if __name__ == "__main__":
    main()
