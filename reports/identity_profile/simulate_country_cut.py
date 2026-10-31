"""[LƯU TRỮ v1.3] Mô phỏng phương án cắt quốc gia A vs B trên toàn bộ Silver (chỉ đọc).

Từ v1.4 (23/10): phương án B là hành vi duy nhất trong identity.py; tham số
`mode` đã bị xóa nên script này KHÔNG CÒN CHẠY ĐƯỢC. Giữ lại làm bằng chứng
so sánh A/B đã duyệt (kết quả: reports/identity_profile/simulation_summary.json,
simulation_diff_top30.csv). KHÔNG sửa script này.

Không ghi đè data/silver; output nằm dưới reports/identity_profile/.
"""

import json
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT_DIR / "src"))

import pyarrow.parquet as pq

from equipment_normalization import identity

OUT_DIR = PROJECT_DIR / "reports" / "identity_profile"
GENERIC_MIN_MFR_KEYS = 3
GENERIC_MIN_NAMES = 5
FOCUS_COUNTRIES = ("việt nam", "anh", "mỹ")


def norm_text(value):
    return " ".join(value.casefold().split())


def main():
    identity.load_rules()
    files = sorted(
        path for path in (PROJECT_DIR / "data" / "silver" / "equipments").glob("**/*.parquet")
        if path.is_file()
    )
    print(f"Files: {len(files)}", flush=True)

    total_rows = 0
    modes = ("A", "B")
    agg = {
        mode: {
            "cut_rows": 0,
            "cut_by_country": Counter(),
            "accepted_key_rows": Counter(),   # key -> rows (accepted)
            "status_counter": Counter(),
            "crosstab": Counter(),            # (mfr_status, model_status) -> rows
            "match_mfr_keys": defaultdict(set),   # match_key -> set key hãng
            "match_names": defaultdict(set),
            "match_rows": Counter(),
        }
        for mode in modes
    }
    diff_raw_counter = Counter()          # raw khác nhau giữa A và B -> rows
    diff_examples = {}                    # raw -> (keyA, keyB)
    started = time.time()

    for index, path in enumerate(files, start=1):
        table = pq.read_table(
            path, columns=["manufacturer", "model", "equipment_name"]
        )
        df = table.to_pandas()
        total_rows += len(df)

        cache = {}
        for raw in df["manufacturer"].dropna().unique():
            cache[raw] = {
                mode: identity.manufacturer_key(raw, mode=mode) for mode in modes
            }

        for raw, rows in df["manufacturer"].value_counts(dropna=False).items():
            results = cache.get(raw)
            if results is None:
                results = {mode: identity.manufacturer_key(None, mode=mode) for mode in modes}
            key_a = results["A"]["manufacturer_key"]
            key_b = results["B"]["manufacturer_key"]
            for mode in modes:
                result = results[mode]
                agg[mode]["status_counter"][result["manufacturer_status"]] += rows
                if result["manufacturer_country_cut"] is not None:
                    agg[mode]["cut_rows"] += rows
                    agg[mode]["cut_by_country"][result["manufacturer_country_cut"]] += rows
                if result["manufacturer_status"] == "accepted":
                    agg[mode]["accepted_key_rows"][result["manufacturer_key"]] += rows
            if key_a != key_b:
                diff_raw_counter[raw] += rows
                diff_examples.setdefault(raw, (key_a, key_b))

        mfr_cache_status = {
            mode: df["manufacturer"].map(
                lambda raw, m=mode: (cache.get(raw) or {m: identity.manufacturer_key(None, mode=m)})[m]["manufacturer_status"]
            )
            for mode in modes
        }
        mfr_cache_key = {
            mode: df["manufacturer"].map(
                lambda raw, m=mode: (cache.get(raw) or {m: identity.manufacturer_key(None, mode=m)})[m]["manufacturer_key"]
            )
            for mode in modes
        }
        model_status_col = df["model"].map(
            lambda raw: identity.model_status(raw if isinstance(raw, str) else None)["model_status"]
        )
        match_col = df["model"].map(
            lambda raw: identity.model_status(raw if isinstance(raw, str) else None)["model_match_key"]
        )
        present_mask = model_status_col == "present"

        for mode in modes:
            for mfr_status, model_status in zip(mfr_cache_status[mode], model_status_col):
                agg[mode]["crosstab"][(mfr_status, model_status)] += 1
            for match_key, mfr_key, name in zip(
                match_col[present_mask],
                mfr_cache_key[mode][present_mask],
                df.loc[present_mask, "equipment_name"],
            ):
                agg[mode]["match_rows"][match_key] += 1
                if isinstance(mfr_key, str) and len(agg[mode]["match_mfr_keys"][match_key]) < 10:
                    agg[mode]["match_mfr_keys"][match_key].add(mfr_key)
                if name is not None and len(agg[mode]["match_names"][match_key]) < 12:
                    agg[mode]["match_names"][match_key].add(norm_text(str(name)))

        if index % 40 == 0 or index == len(files):
            print(f"  {index}/{len(files)}, {total_rows} rows, {time.time() - started:.0f}s", flush=True)

    # ---- Tổng hợp ----
    def mode_summary(mode):
        data = agg[mode]
        accepted_rows = sum(data["accepted_key_rows"].values())
        sorted_keys = sorted(data["accepted_key_rows"].items(), key=lambda item: (-item[1], item[0]))
        coverage = {
            str(n): round(sum(rows for _, rows in sorted_keys[:n]) / accepted_rows * 100, 4)
            for n in (100, 500, 2000)
        }
        # Model quá chung: tách theo tiêu chí.
        crit = Counter()
        for match_key, rows in data["match_rows"].items():
            mfr_count = len(data["match_mfr_keys"].get(match_key, ()))
            name_count = len(data["match_names"].get(match_key, ()))
            ge3, ge5 = mfr_count >= GENERIC_MIN_MFR_KEYS, name_count >= GENERIC_MIN_NAMES
            if ge3 and ge5:
                crit["both"] += rows
            elif ge3:
                crit["only_ge3_mfr_keys"] += rows
            elif ge5:
                crit["only_ge5_names"] += rows
        return {
            "cut_rows": data["cut_rows"],
            "cut_by_country_top": dict(
                sorted(data["cut_by_country"].items(), key=lambda item: -item[1])[:10]
            ),
            "focus_cut_rows": {
                country: data["cut_by_country"].get(country, 0)
                for country in FOCUS_COUNTRIES
            },
            "accepted_key_count": len(data["accepted_key_rows"]),
            "accepted_rows": accepted_rows,
            "coverage_top_pct": coverage,
            "status_rows": dict(data["status_counter"]),
            "crosstab_accepted_present_rows": data["crosstab"].get(("accepted", "present"), 0),
            "crosstab_accepted_present_pct": round(
                data["crosstab"].get(("accepted", "present"), 0) / total_rows * 100, 4
            ),
            "generic_model_rows_by_criteria": dict(crit),
            "kr_distinct_mfr_keys": len(data["match_mfr_keys"].get("kr", ())),
            "tnt_distinct_mfr_keys": len(data["match_mfr_keys"].get("tnt", ())),
            "kr_mfr_keys_sample": sorted(data["match_mfr_keys"].get("kr", ()))[:10],
            "tnt_mfr_keys_sample": sorted(data["match_mfr_keys"].get("tnt", ()))[:10],
        }

    summary = {
        "total_rows": total_rows,
        "files": len(files),
        "mode_A": mode_summary("A"),
        "mode_B": mode_summary("B"),
        "diff_rows_A_vs_B": sum(diff_raw_counter.values()),
        "diff_raw_values": len(diff_raw_counter),
        "diff_focus_raw_rows": {
            value: sum(
                rows for raw, rows in diff_raw_counter.items()
                if isinstance(raw, str) and norm_text(raw).endswith(value)
            )
            for value in FOCUS_COUNTRIES
        },
        "notes": [
            "Mode A là mặc định trong code; mode B chỉ dùng cho mô phỏng này.",
            "Không lặp cắt quốc gia đến ổn định (theo quyết định người dùng).",
            "Alias áp cuối cùng, đích alias không bị cắt quốc gia.",
            "Đo chỉ đọc; không ghi đè data/silver.",
        ],
    }

    (OUT_DIR / "simulation_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    import csv
    top_diff = diff_raw_counter.most_common(30)
    with (OUT_DIR / "simulation_diff_top30.csv").open(
        "w", encoding="utf-8-sig", newline=""
    ) as file:
        writer = csv.writer(file)
        writer.writerow(["rank", "manufacturer_raw", "rows", "key_A", "key_B"])
        for rank, (raw, rows) in enumerate(top_diff, start=1):
            key_a, key_b = diff_examples[raw]
            writer.writerow([rank, raw, rows, key_a or "", key_b or ""])

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
