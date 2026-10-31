"""Đo định danh sản phẩm bước 1 trên toàn bộ Silver hiện có (chỉ đọc).

Không ghi đè data/silver; mọi output nằm dưới reports/identity_profile/.
Chuẩn hóa dùng src/equipment_normalization/identity.py. Model được đếm theo
model_match_key (casefold + gộp khoảng trắng, giữ dấu câu).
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

ALIAS_MIN_SCORE = 90
ALIAS_MAX_KEYS = 3000
GENERIC_MIN_MFR_KEYS = 3
GENERIC_MIN_NAMES = 5  # chỉ còn là số liệu tham khảo, không thuộc định nghĩa
TOP_EXAMPLE_RAWS = 10
SAMPLE_MODELS = ("kr", "tnt", "66300")
SAMPLE_PER_MODEL = 10
FOCUS_MATCH_KEYS = ("kr", "tnt")
FOCUS_NAMES_LIMIT = 3
FOCUS_RAWS_LIMIT = 3


def norm_text(value):
    return " ".join(value.casefold().split())


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    identity.load_rules()

    files = sorted(
        path for path in (PROJECT_DIR / "data" / "silver" / "equipments").glob("**/*.parquet")
        if path.is_file()
    )
    print(f"Files: {len(files)}", flush=True)

    total_rows = 0
    raw_mfr_counter = Counter()           # giá trị manufacturer gốc -> rows
    key_counter = Counter()               # (key, status) -> rows
    key_to_raws = defaultdict(Counter)    # key -> Counter(raw)
    mfr_status_counter = Counter()        # status -> rows
    mfr_rule_counter = Counter()          # rule -> rows
    country_cut_counter = Counter()       # tên quốc gia bị cắt -> rows
    pre_country_keys = set()              # key trước bước cắt quốc gia
    post_country_keys = set()             # key sau bước cắt quốc gia
    match_counter = Counter()             # model_match_key -> rows
    match_to_raws = defaultdict(Counter)  # match_key -> Counter(model gốc)
    model_status_counter = Counter()      # status -> rows
    match_mfr_keys = defaultdict(set)     # match_key -> set(key hãng, bỏ None)
    match_names = defaultdict(set)        # match_key -> set(tên thiết bị chuẩn hóa)
    crosstab = Counter()                  # (mfr_status, model_status) -> rows
    brand_empty = 0
    brand_nonempty = 0
    brand_sample = []
    brand_seen = set()
    sample_rows = {value: [] for value in SAMPLE_MODELS}
    generic_total = 0
    generic_ge5_names_reference_rows = 0
    # Điều tra KR/TNT: mọi key hãng (không cap), số dòng, mẫu giá trị gốc, mẫu tên thiết bị.
    focus = {
        match_key: defaultdict(lambda: {"rows": 0, "raws": Counter(), "names": [], "names_seen": set()})
        for match_key in FOCUS_MATCH_KEYS
    }

    def mfr_of(raw):
        return identity.manufacturer_key(raw if isinstance(raw, str) else None)

    def model_of(raw):
        return identity.model_status(raw if isinstance(raw, str) else None)

    started = time.time()
    for index, path in enumerate(files, start=1):
        table = pq.read_table(
            path, columns=["manufacturer", "model", "equipment_name", "brand"]
        )
        df = table.to_pandas()
        total_rows += len(df)

        # ---- manufacturer ----
        mfr_cache = {}
        for raw, rows in df["manufacturer"].value_counts(dropna=False).items():
            result = mfr_of(raw)
            mfr_cache[raw] = result
            key = result["manufacturer_key"]
            status = result["manufacturer_status"]
            rule = result["manufacturer_rule"]
            raw_mfr_counter[raw if isinstance(raw, str) else None] += rows
            key_counter[(key, status)] += rows
            mfr_status_counter[status] += rows
            mfr_rule_counter[rule] += rows
            if key is not None:
                key_to_raws[key][raw] += rows
            cut = result["manufacturer_country_cut"]
            if cut is not None:
                country_cut_counter[cut] += rows
            pre = result["manufacturer_key_pre_country"]
            if pre is not None:
                pre_country_keys.add(pre)
            if key is not None:
                post_country_keys.add(key)

        mfr_keys_col = df["manufacturer"].map(lambda raw: mfr_cache[raw]["manufacturer_key"])
        mfr_status_col = df["manufacturer"].map(lambda raw: mfr_cache[raw]["manufacturer_status"])

        # ---- model ----
        model_cache = {}
        for raw, rows in df["model"].value_counts(dropna=False).items():
            result = model_of(raw)
            model_cache[raw] = result
            model_status_counter[result["model_status"]] += rows
            match_key = result["model_match_key"]
            if match_key is not None:
                match_counter[match_key] += rows
                match_to_raws[match_key][raw] += rows

        match_col = df["model"].map(lambda raw: model_cache[raw]["model_match_key"])
        model_status_col = df["model"].map(lambda raw: model_cache[raw]["model_status"])

        # ---- bảng chéo manufacturer_status x model_status ----
        for mfr_status, model_status in zip(mfr_status_col, model_status_col):
            crosstab[(mfr_status, model_status)] += 1

        # ---- model quá chung + mẫu tra cứu + điều tra KR/TNT ----
        present_mask = model_status_col == "present"
        for model_raw, match_key, mfr_key, name, manufacturer_raw in zip(
            df.loc[present_mask, "model"],
            match_col[present_mask],
            mfr_keys_col[present_mask],
            df.loc[present_mask, "equipment_name"],
            df.loc[present_mask, "manufacturer"],
        ):
            if isinstance(mfr_key, str) and len(match_mfr_keys[match_key]) < 10:
                match_mfr_keys[match_key].add(mfr_key)
            if name is not None and len(match_names[match_key]) < 12:
                match_names[match_key].add(norm_text(str(name)))
            sample = sample_rows.get(match_key)
            if sample is not None and len(sample) < SAMPLE_PER_MODEL:
                sample.append({
                    "equipment_name": name,
                    "manufacturer": manufacturer_raw,
                    "model": model_raw,
                })
            bucket = focus.get(match_key)
            if bucket is not None and isinstance(mfr_key, str):
                entry = bucket[mfr_key]
                entry["rows"] += 1
                if isinstance(manufacturer_raw, str):
                    entry["raws"][manufacturer_raw] += 1
                if name is not None:
                    name_norm = norm_text(str(name))
                    if name_norm not in entry["names_seen"] and len(entry["names"]) < FOCUS_NAMES_LIMIT:
                        entry["names_seen"].add(name_norm)
                        entry["names"].append(name_norm)

        # ---- brand (nhanHieu) ----
        brand = df["brand"]
        empty_mask = brand.isna() | (brand.astype("string").str.strip().fillna("") == "")
        brand_empty += int(empty_mask.sum())
        brand_nonempty += int((~empty_mask).sum())
        for value in brand[~empty_mask]:
            if value not in brand_seen:
                brand_seen.add(value)
                if len(brand_sample) < 30:
                    brand_sample.append(value)

        if index % 20 == 0 or index == len(files):
            print(f"  {index}/{len(files)} files, {total_rows} rows, {time.time() - started:.0f}s", flush=True)

    # ---- Tổng hợp ----
    key_rows = {key: rows for (key, status), rows in key_counter.items() if status == "accepted"}
    distinct_raw = sum(1 for raw in raw_mfr_counter if raw not in (None, ""))
    accepted_rows = sum(key_rows.values())
    sorted_keys = sorted(key_rows.items(), key=lambda item: (-item[1], item[0]))

    def coverage(top_n):
        return sum(rows for _, rows in sorted_keys[:top_n]) / accepted_rows * 100

    top200 = []
    for rank, (key, rows) in enumerate(sorted_keys[:200], start=1):
        raws = key_to_raws[key]
        top200.append({
            "rank": rank, "manufacturer_key": key, "rows": rows,
            "distinct_raw_values": len(raws),
            "share_of_accepted_rows_pct": round(rows / accepted_rows * 100, 4),
            "example_raw_values": [
                f"{raw} ({count})" for raw, count in raws.most_common(TOP_EXAMPLE_RAWS)
            ],
        })

    # Ứng viên alias: chỉ liệt kê, không gộp.
    alias_keys = [key for key, _ in sorted_keys[:ALIAS_MAX_KEYS]]
    alias_rows = {key: key_rows[key] for key in alias_keys}
    pairs = []
    try:
        from rapidfuzz import fuzz, process
        scorer_matrix = process.cdist(alias_keys, alias_keys, scorer=fuzz.ratio, workers=-1)
        for i in range(len(alias_keys)):
            row = scorer_matrix[i]
            for j in range(i + 1, len(alias_keys)):
                score = row[j]
                if score >= ALIAS_MIN_SCORE:
                    pairs.append((alias_keys[i], alias_keys[j], float(score),
                                  alias_rows[alias_keys[i]], alias_rows[alias_keys[j]]))
    except ImportError:
        from difflib import SequenceMatcher
        for i, key_a in enumerate(alias_keys):
            for key_b in alias_keys[i + 1:]:
                score = SequenceMatcher(None, key_a, key_b, autojunk=False).ratio() * 100
                if score >= ALIAS_MIN_SCORE:
                    pairs.append((key_a, key_b, score, alias_rows[key_a], alias_rows[key_b]))
    pairs.sort(key=lambda item: (-(item[3] + item[4]), item[0], item[1]))
    alias_top = [
        {"key_a": a, "rows_a": rows_a, "key_b": b, "rows_b": rows_b,
         "similarity_pct": round(score, 2), "combined_rows": rows_a + rows_b}
        for a, b, score, rows_a, rows_b in pairs[:300]
    ]

    # Model "quá chung": CHỈ tiêu chí >= GENERIC_MIN_MFR_KEYS manufacturer_key
    # (quyết định v1.4); số tên thiết bị giữ lại làm cột tham khảo.
    generic_all = []
    ge5_names_reference_rows = 0
    for match_key, rows in match_counter.items():
        mfr_count = len(match_mfr_keys.get(match_key, ()))
        name_count = len(match_names.get(match_key, ()))
        if name_count >= GENERIC_MIN_NAMES:
            ge5_names_reference_rows += rows
        if mfr_count >= GENERIC_MIN_MFR_KEYS:
            generic_all.append({
                "model_match_key": match_key, "rows": rows,
                "distinct_manufacturer_keys": mfr_count,
                "distinct_equipment_names_reference": name_count,
                "reason": f">= {GENERIC_MIN_MFR_KEYS} manufacturer_key",
                "example_model_values": [
                    f"{raw} ({count})" for raw, count in match_to_raws[match_key].most_common(3)
                ],
            })
    generic_total = len(generic_all)
    generic_ge5_names_reference_rows = ge5_names_reference_rows
    generic_all.sort(key=lambda item: (-item["rows"], item["model_match_key"]))

    top_models = []
    for match_key, rows in sorted(match_counter.items(), key=lambda item: (-item[1], item[0]))[:100]:
        top_models.append({
            "model_match_key": match_key, "rows": rows,
            "model_status": "present",
            "example_model_values": [
                f"{raw} ({count})" for raw, count in match_to_raws[match_key].most_common(3)
            ],
        })

    # Bảng chéo manufacturer_status x model_status.
    crosstab_rows = []
    for (mfr_status, model_status), rows in sorted(crosstab.items()):
        crosstab_rows.append({
            "manufacturer_status": mfr_status, "model_status": model_status,
            "rows": rows, "pct_of_total": round(rows / total_rows * 100, 4),
        })

    # Mẫu tra cứu KR/TNT/66300 kèm key hãng sau khi chuẩn hóa.
    sample_records = []
    for match_key in SAMPLE_MODELS:
        for entry in sample_rows.get(match_key, []):
            result = mfr_of(entry.get("manufacturer"))
            sample_records.append({
                "model_match_key": match_key,
                "equipment_name": entry.get("equipment_name"),
                "manufacturer": entry.get("manufacturer"),
                "manufacturer_key": result["manufacturer_key"],
                "manufacturer_status": result["manufacturer_status"],
                "model": entry.get("model"),
            })

    summary = {
        "total_rows": total_rows,
        "files": len(files),
        "manufacturer": {
            "distinct_raw_nonempty": distinct_raw,
            "distinct_keys_before_country_cut": len(pre_country_keys),
            "distinct_keys_after_country_cut": len(post_country_keys),
            "distinct_keys_accepted": len({k for (k, st) in key_counter if st == "accepted" and k}),
            "accepted_rows": accepted_rows,
            "status_rows": dict(mfr_status_counter),
            "rule_rows": dict(mfr_rule_counter),
            "country_cut_rows": sum(country_cut_counter.values()),
            "country_cut_by_name_top20": dict(
                sorted(country_cut_counter.items(), key=lambda item: -item[1])[:20]
            ),
            "reduction_pct": round((1 - len(post_country_keys) / distinct_raw) * 100, 2) if distinct_raw else None,
            "coverage_top_pct": {str(n): round(coverage(n), 4) for n in (100, 500, 2000)},
        },
        "model_status_rows": dict(model_status_counter),
        "model_status_pct": {
            status: round(rows / total_rows * 100, 4)
            for status, rows in model_status_counter.items()
        },
        "distinct_present_match_keys": len(match_counter),
        "generic_model_total": generic_total,
        "generic_model_criterion": f">= {GENERIC_MIN_MFR_KEYS} manufacturer_key (v1.4)",
        "generic_model_rows_ge5_names_reference": generic_ge5_names_reference_rows,
        "crosstab_manufacturer_x_model": crosstab_rows,
        "brand_empty_rows": brand_empty,
        "brand_nonempty_rows": brand_nonempty,
        "brand_empty_pct": round(brand_empty / total_rows * 100, 4),
        "alias_pair_method": (
            f"rapidfuzz fuzz.ratio >= {ALIAS_MIN_SCORE} trên top {len(alias_keys)} key "
            f"theo số dòng, xếp hạng theo tổng số dòng, lấy 300 cặp"
        ),
        "notes": [
            "Model đếm theo model_match_key (casefold + gộp khoảng trắng, giữ dấu câu); "
            "biến thể hoa/thường/khoảng trắng tự hội tụ nên mục case_space_variants cũ đã bỏ.",
            "manufacturer_key là chuẩn hóa deterministic + cắt quốc gia cuối + alias duyệt sẵn; chưa gộp thêm alias nào.",
            "Đo chỉ đọc trên Parquet Silver hiện có; không ghi đè data/silver.",
        ],
    }

    import csv
    (OUT_DIR / "summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    def write_csv(name, fieldnames, records):
        with (OUT_DIR / name).open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(records)

    write_csv("top200_manufacturer_keys.csv",
              ["rank", "manufacturer_key", "rows", "distinct_raw_values",
               "share_of_accepted_rows_pct", "example_raw_values"],
              top200)
    write_csv("alias_candidates.csv",
              ["rank", "key_a", "rows_a", "key_b", "rows_b", "similarity_pct", "combined_rows"],
              [{"rank": rank, **item} for rank, item in enumerate(alias_top, start=1)])
    write_csv("top100_model_values.csv",
              ["model_match_key", "rows", "model_status", "example_model_values"], top_models)
    write_csv("generic_models.csv",
              ["model_match_key", "rows", "distinct_manufacturer_keys",
               "distinct_equipment_names_reference", "reason", "example_model_values"],
              generic_all[:100])
    write_csv("crosstab_manufacturer_x_model.csv",
              ["manufacturer_status", "model_status", "rows", "pct_of_total"], crosstab_rows)
    # Điều tra KR/TNT: mọi key hãng (không cap), số dòng, mẫu giá trị gốc và tên thiết bị.
    kr_tnt_rows = []
    for match_key in FOCUS_MATCH_KEYS:
        for mfr_key, entry in sorted(
            focus[match_key].items(), key=lambda item: (-item[1]["rows"], item[0])
        ):
            kr_tnt_rows.append({
                "model_match_key": match_key,
                "manufacturer_key": mfr_key,
                "rows": entry["rows"],
                "manufacturer_raw_top3": " | ".join(
                    f"{raw} ({count})" for raw, count in entry["raws"].most_common(FOCUS_RAWS_LIMIT)
                ),
                "equipment_names_top3": " | ".join(entry["names"]),
            })
    write_csv("kr_tnt_keys.csv",
              ["model_match_key", "manufacturer_key", "rows",
               "manufacturer_raw_top3", "equipment_names_top3"],
              kr_tnt_rows)
    write_csv("sample_kr_tnt_66300.csv",
              ["model_match_key", "equipment_name", "manufacturer",
               "manufacturer_key", "manufacturer_status", "model"],
              sample_records)
    write_csv("brand_sample30.csv", ["brand_value"],
              [{"brand_value": value} for value in brand_sample])

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    print("DONE", flush=True)


if __name__ == "__main__":
    main()
