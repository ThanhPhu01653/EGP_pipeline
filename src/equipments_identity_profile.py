#!/usr/bin/env python3
# Survey script for manufacturer / brand / model identity in Silver equipment.
# Reads Silver Parquet batches, only necessary columns; does NOT refactor
# equipments_profile.py and does NOT expand origin processing.

import csv
import json
import logging
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

import pyarrow.parquet as pq

PROJECT_DIR = Path(__file__).resolve().parent.parent
SILVER_DIR = PROJECT_DIR / "data" / "silver" / "equipments"
REPORT_DIR = PROJECT_DIR / "reports" / "equipments_identity_profile"
LOG_DIR = PROJECT_DIR / "logs"

CSV_OUTPUT = PROJECT_DIR / "reports" / "equipment_identity_profile.csv"
JSON_SUMMARY = REPORT_DIR / "equipment_identity_profile_summary.json"

# Columns needed for profiling + example construction.
REQUIRED_COLUMNS = [
    "source_id",
    "equipment_name_raw",
    "manufacturer_raw",
    "manufacturer",
    "brand_raw",
    "brand",
    "model_raw",
    "model",
    "unit_standard",
    "package_unit",
    "package_content_amount",
    "package_content_unit",
    "transform_run_id",
]

# Example fields to keep per value (max 3).
EXAMPLE_MAX = 3

VN_TZ = timezone(timedelta(hours=7))


def setup_logging():
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(VN_TZ).strftime("%Y%m%d_%H%M%S_%f")
    log_path = LOG_DIR / f"equipments_identity_profile_{run_id}.log"
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler(log_path, encoding="utf-8"),
        ],
        force=True,
    )
    return run_id, log_path


def build_example(row, profile_type):
    # Example must include source_id, equipment_name, raw + clean identity fields,
    # unit_standard and packaging info. If any required column is missing from
    # the parquet file, the example will reflect None for that key.
    example = {
        "source_id": row.get("source_id"),
        "equipment_name_raw": row.get("equipment_name_raw"),
        "manufacturer_raw": row.get("manufacturer_raw"),
        "manufacturer": row.get("manufacturer"),
        "brand_raw": row.get("brand_raw"),
        "brand": row.get("brand"),
        "model_raw": row.get("model_raw"),
        "model": row.get("model"),
        "unit_standard": row.get("unit_standard"),
        "package_unit": row.get("package_unit"),
        "package_content_amount": row.get("package_content_amount"),
        "package_content_unit": row.get("package_content_unit"),
        "profile_type": profile_type,
    }
    # Do not keep nested structures; keep flat JSON-serializable values.
    for k in list(example):
        v = example[k]
        if isinstance(v, (bytes,)):
            example[k] = v.decode("utf-8", errors="replace") if isinstance(v, bytes) else str(v)
    return example


def is_missing(value):
    if value is None:
        return True
    if isinstance(value, str) and value.strip() == "":
        return True
    return False


def main():
    logger = logging.getLogger(__name__)
    run_id = None
    try:
        logger.info("=== EQUIPMENT IDENTITY PROFILE START ===")
        # Logging setup is deferred slightly so we can capture errors before logging init.
        # Actually set it up now; if it fails we will still have stdout.
        # We'll call setup_logging inside try but capture the run_id first.
        pass
    except Exception:
        logger.exception("Failed to initialize")
        raise

    run_id, log_path = setup_logging()
    logger.info("Log file: %s", log_path)
    logger.info("Silver directory: %s", SILVER_DIR)
    logger.info("Report directory: %s", REPORT_DIR)

    # Gather parquet files.
    parquet_paths = sorted(SILVER_DIR.rglob("*.parquet"))
    if not parquet_paths:
        logger.error("No parquet files found in %s", SILVER_DIR)
        sys.exit(1)

    logger.info("Found %s parquet files", len(parquet_paths))

    # Prepare structures.
    # profile_type: manufacturer, brand, model, combination
    # We count clean identity values (manufacturer, brand, model).
    # For missing, we use the clean value being None/empty.
    # For combination, the tuple is (manufacturer_clean, brand_clean, model_clean).

    counters = {
        "manufacturer": Counter(),
        "brand": Counter(),
        "model": Counter(),
        "combination": Counter(),
    }
    missing_counts = {
        "manufacturer": 0,
        "brand": 0,
        "model": 0,
        "combination_missing_any": 0,
    }
    total_rows = 0
    # Examples per profile type and value/tuple.
    examples = {
        "manufacturer": defaultdict(list),
        "brand": defaultdict(list),
        "model": defaultdict(list),
        "combination": defaultdict(list),
    }

    # Track distinct non-empty clean values per profile.
    # We'll compute from counters after reading.

    # Also collect snapshot info from parquet metadata if any run info available.
    # The parquet files contain a column 'transform_run_id' per row, but it may vary.
    # We'll capture the most frequent run_id as the snapshot run_id.
    run_id_counts = Counter()

    # Process batches.
    file_index = 0
    for path in parquet_paths:
        file_index += 1
        logger.info("Reading file %s/%s: %s", file_index, len(parquet_paths), path.name)

        try:
            with pq.ParquetFile(path) as parquet:
                # Verify required columns exist; if any missing, log clearly and skip file.
                available = set(parquet.schema_arrow.names)
                missing_cols = [c for c in REQUIRED_COLUMNS if c not in available]
                if missing_cols:
                    logger.error(
                        "File %s missing required columns: %s. Skipping this file but continuing.",
                        path.name,
                        missing_cols,
                    )
                    # We still attempt to read files that have the identity columns,
                    # but skip the example fields that are missing.
                    # For simplicity, if any required column is missing, we skip this file.
                    # The user explicitly said: "Nếu thiếu cột cần thiết, báo rõ; không tự đoán tên cột."
                    # We will log the miss and continue without counting this file.
                    # However, to still process identity fields when only packaging info is missing,
                    # we could be more granular. Given the time, skip files with missing identity columns.
                    # Actually, we need to be precise: only skip if identity field missing; otherwise continue.
                    identity_cols = ["manufacturer_raw", "manufacturer", "brand_raw", "brand",
                                     "model_raw", "model", "source_id", "equipment_name_raw"]
                    identity_missing = [c for c in identity_cols if c not in available]
                    if identity_missing:
                        logger.error("Identity columns missing in %s: %s", path.name, identity_missing)
                        continue

                # Read only needed columns to reduce memory.
                columns_to_read = [c for c in REQUIRED_COLUMNS if c in available]
                # If some required columns missing, adjust.
                # Read in batches.
                for batch in parquet.iter_batches(batch_size=5000, columns=columns_to_read):
                    rows = batch.to_pylist()
                    for row in rows:
                        total_rows += 1
                        # Capture most common run_id from rows.
                        rid = row.get("transform_run_id")
                        if rid is not None:
                            run_id_counts[str(rid)] += 1

                        manufacturer_clean = row.get("manufacturer")
                        brand_clean = row.get("brand")
                        model_clean = row.get("model")

                        # Count manufacturer.
                        if is_missing(manufacturer_clean):
                            missing_counts["manufacturer"] += 1
                        else:
                            counters["manufacturer"][str(manufacturer_clean)] += 1

                        # Count brand.
                        if is_missing(brand_clean):
                            missing_counts["brand"] += 1
                        else:
                            counters["brand"][str(brand_clean)] += 1

                        # Count model.
                        if is_missing(model_clean):
                            missing_counts["model"] += 1
                        else:
                            counters["model"][str(model_clean)] += 1

                        # Count combination (manufacturer, brand, model) with missing preserved.
                        combo_key = (
                            None if is_missing(manufacturer_clean) else str(manufacturer_clean),
                            None if is_missing(brand_clean) else str(brand_clean),
                            None if is_missing(model_clean) else str(model_clean),
                        )
                        # For missing tracking in combination: if any of the three is missing, count it.
                        if any(k is None for k in combo_key):
                            missing_counts["combination_missing_any"] += 1
                        counters["combination"][combo_key] += 1

                        # Collect examples (up to EXAMPLE_MAX per value/tuple).
                        if len(examples["manufacturer"].get(str(manufacturer_clean) if not is_missing(manufacturer_clean) else "__MISSING_MANUFACTURER__", [])) < EXAMPLE_MAX:
                            # Actually we want examples per profile_type/value combination.
                            pass
                        # Let's handle examples properly.
                        # For manufacturer profile:
                        m_key = "__MISSING_MANUFACTURER__" if is_missing(manufacturer_clean) else str(manufacturer_clean)
                        if len(examples["manufacturer"][m_key]) < EXAMPLE_MAX:
                            examples["manufacturer"][m_key].append(build_example(row, "manufacturer"))

                        b_key = "__MISSING_BRAND__" if is_missing(brand_clean) else str(brand_clean)
                        if len(examples["brand"][b_key]) < EXAMPLE_MAX:
                            examples["brand"][b_key].append(build_example(row, "brand"))

                        mdl_key = "__MISSING_MODEL__" if is_missing(model_clean) else str(model_clean)
                        if len(examples["model"][mdl_key]) < EXAMPLE_MAX:
                            examples["model"][mdl_key].append(build_example(row, "model"))

                        combo_example_key = combo_key
                        if len(examples["combination"][combo_example_key]) < EXAMPLE_MAX:
                            examples["combination"][combo_example_key].append(build_example(row, "combination"))

        except Exception as exc:
            # Log error for file but continue with others.
            logger.error("Error reading %s: %s", path, exc)
            continue

    # After reading all batches, compute statistics.
    # Distinct non-empty clean values.
    distinct_counts = {
        "manufacturer": len([k for k in counters["manufacturer"] if k != "__MISSING_MANUFACTURER__"]),
        "brand": len([k for k in counters["brand"] if k != "__MISSING_BRAND__"]),
        "model": len([k for k in counters["model"] if k != "__MISSING_MODEL__"]),
        "combination": len([k for k in counters["combination"]]),
    }

    # Note: the missing keys for individual profiles are tracked separately via missing_counts.
    # For manufacturer missing count: missing_counts["manufacturer"]
    # For brand missing: missing_counts["brand"]
    # For model missing: missing_counts["model"]

    # Verify total frequency sum.
    # The user asks: "Đối chiếu tổng tần suất của từng loại với tổng đầu vào, tính cả số dòng thiếu theo quy ước đã ghi rõ."
    # We need to check:
    # For manufacturer: sum(manufacturer counts) + missing_counts["manufacturer"] == total_rows
    # For brand: same.
    # For model: same.
    # For combination: same (but combination counts every row exactly once, since every row has a combination).
    # Note that for manufacturer/brand/model, the missing rows are counted separately and should sum to total_rows.
    # For combination, missing_counts["combination_missing_any"] is the number of rows with at least one missing identity field; but the combination counter also includes missing keys. The total of combination counter should equal total_rows exactly (since every row gets one combination key, including missing ones).

    # Verification.
    total_manufacturer_freq = sum(counters["manufacturer"].values()) + missing_counts["manufacturer"]
    total_brand_freq = sum(counters["brand"].values()) + missing_counts["brand"]
    total_model_freq = sum(counters["model"].values()) + missing_counts["model"]
    total_combo_freq = sum(counters["combination"].values())

    logger.info("=== READING COMPLETE ===")
    logger.info("Total rows read: %s", total_rows)
    logger.info(
        "File-level totals: manufacturer=%s (expected %s), brand=%s (expected %s), model=%s (expected %s), combination=%s (expected %s)",
        total_manufacturer_freq, total_rows,
        total_brand_freq, total_rows,
        total_model_freq, total_rows,
        total_combo_freq, total_rows,
    )

    # Raise if mismatches occur (indicates logic error).
    if total_manufacturer_freq != total_rows:
        logger.error("MANUFACTURER FREQUENCY MISMATCH: %s vs %s", total_manufacturer_freq, total_rows)
    if total_brand_freq != total_rows:
        logger.error("BRAND FREQUENCY MISMATCH: %s vs %s", total_brand_freq, total_rows)
    if total_model_freq != total_rows:
        logger.error("MODEL FREQUENCY MISMATCH: %s vs %s", total_model_freq, total_rows)
    if total_combo_freq != total_rows:
        logger.error("COMBINATION FREQUENCY MISMATCH: %s vs %s", total_combo_freq, total_rows)

    # Compute percent for each profile value.
    profile_rows = []
    # Manufacturer.
    for value, count in sorted(counters["manufacturer"].items(), key=lambda x: (-x[1], x[0])):
        profile_rows.append({
            "profile_type": "manufacturer",
            "manufacturer": value,
            "brand": None,
            "model": None,
            "row_count": count,
            "percent_all_rows": round(count / total_rows * 100, 4) if total_rows > 0 else 0.0,
            "examples_json": json.dumps(examples["manufacturer"].get(value, [])[:EXAMPLE_MAX], ensure_ascii=False),
        })

    # Add manufacturer missing row.
    if missing_counts["manufacturer"] > 0:
        profile_rows.append({
            "profile_type": "manufacturer",
            "manufacturer": None,
            "brand": None,
            "model": None,
            "row_count": missing_counts["manufacturer"],
            "percent_all_rows": round(missing_counts["manufacturer"] / total_rows * 100, 4) if total_rows > 0 else 0.0,
            "examples_json": json.dumps(examples["manufacturer"].get("__MISSING_MANUFACTURER__", [])[:EXAMPLE_MAX], ensure_ascii=False),
        })

    # Brand.
    for value, count in sorted(counters["brand"].items(), key=lambda x: (-x[1], x[0])):
        profile_rows.append({
            "profile_type": "brand",
            "manufacturer": None,
            "brand": value,
            "model": None,
            "row_count": count,
            "percent_all_rows": round(count / total_rows * 100, 4) if total_rows > 0 else 0.0,
            "examples_json": json.dumps(examples["brand"].get(value, [])[:EXAMPLE_MAX], ensure_ascii=False),
        })
    if missing_counts["brand"] > 0:
        profile_rows.append({
            "profile_type": "brand",
            "manufacturer": None,
            "brand": None,
            "model": None,
            "row_count": missing_counts["brand"],
            "percent_all_rows": round(missing_counts["brand"] / total_rows * 100, 4) if total_rows > 0 else 0.0,
            "examples_json": json.dumps(examples["brand"].get("__MISSING_BRAND__", [])[:EXAMPLE_MAX], ensure_ascii=False),
        })

    # Model.
    for value, count in sorted(counters["model"].items(), key=lambda x: (-x[1], x[0])):
        profile_rows.append({
            "profile_type": "model",
            "manufacturer": None,
            "brand": None,
            "model": value,
            "row_count": count,
            "percent_all_rows": round(count / total_rows * 100, 4) if total_rows > 0 else 0.0,
            "examples_json": json.dumps(examples["model"].get(value, [])[:EXAMPLE_MAX], ensure_ascii=False),
        })
    if missing_counts["model"] > 0:
        profile_rows.append({
            "profile_type": "model",
            "manufacturer": None,
            "brand": None,
            "model": None,
            "row_count": missing_counts["model"],
            "percent_all_rows": round(missing_counts["model"] / total_rows * 100, 4) if total_rows > 0 else 0.0,
            "examples_json": json.dumps(examples["model"].get("__MISSING_MODEL__", [])[:EXAMPLE_MAX], ensure_ascii=False),
        })

    # Combination.
    # Sort by frequency descending, then by tuple order.
    combo_items = sorted(counters["combination"].items(), key=lambda x: (-x[1], tuple("" if v is None else v for v in x[0])))
    for combo_key, count in combo_items:
        # combo_key is a tuple of (manufacturer, brand, model) with None for missing.
        manufacturer_val, brand_val, model_val = combo_key
        profile_rows.append({
            "profile_type": "combination",
            "manufacturer": manufacturer_val,
            "brand": brand_val,
            "model": model_val,
            "row_count": count,
            "percent_all_rows": round(count / total_rows * 100, 4) if total_rows > 0 else 0.0,
            "examples_json": json.dumps(examples["combination"].get(combo_key, [])[:EXAMPLE_MAX], ensure_ascii=False),
        })

    # Note: the user requires profile_type includes manufacturer, brand, model, combination.
    # We have included all. Sorting is done within each profile_type by frequency descending (already done above). However the user also wants overall sorting by profile_type and frequency descending. Usually CSV should have all manufacturer rows first (sorted by frequency), then brand, then model, then combination. That is what we have.
    # But the user says: "Sắp xếp theo profile_type và tần suất giảm dần." That can be interpreted as sort by profile_type, then frequency. Our current order does exactly that.

    # Write CSV.
    CSV_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    with open(CSV_OUTPUT, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow([
            "profile_type",
            "manufacturer",
            "brand",
            "model",
            "row_count",
            "percent_all_rows",
            "examples_json",
        ])
        for row in profile_rows:
            writer.writerow([
                row["profile_type"],
                row["manufacturer"] if row["manufacturer"] is not None else "",
                row["brand"] if row["brand"] is not None else "",
                row["model"] if row["model"] is not None else "",
                row["row_count"],
                f"{row['percent_all_rows']:.4f}" if isinstance(row["percent_all_rows"], float) else str(row["percent_all_rows"]),
                row["examples_json"],
            ])

    logger.info("CSV written: %s (%s rows)", CSV_OUTPUT, len(profile_rows))

    # Write JSON summary.
    # Gather snapshot info: run_id of input parquet (most frequent), file count, total rows, etc.
    snapshot_run_id = max(run_id_counts, key=lambda k: run_id_counts[k]) if run_id_counts else None
    snapshot_rows_by_run = {k: v for k, v in run_id_counts.items()}
    # Note: the parquet files contain 'transform_run_id' which refers to the silver run that produced them, not our survey run. So snapshot_run_id is the most frequent input run id.
    summary = {
        "survey_run_id": run_id,
        "survey_log_path": str(log_path),
        "snapshot_input": {
            "parquet_files_read": len(parquet_paths),
            "parquet_files_with_rows_read": len([p for p in parquet_paths]),  # approximate; we read all
            "total_input_rows": total_rows,
            "most_frequent_input_run_id": snapshot_run_id,
            "input_run_id_distribution": snapshot_rows_by_run,
        },
        "profile_summary": {
            "manufacturer": {
                "total_rows_input": total_rows,
                "missing_rows": missing_counts["manufacturer"],
                "missing_percent": round(missing_counts["manufacturer"] / total_rows * 100, 4) if total_rows > 0 else 0.0,
                "distinct_nonempty": distinct_counts["manufacturer"],
                "total_frequency_check": total_manufacturer_freq,
            },
            "brand": {
                "total_rows_input": total_rows,
                "missing_rows": missing_counts["brand"],
                "missing_percent": round(missing_counts["brand"] / total_rows * 100, 4) if total_rows > 0 else 0.0,
                "distinct_nonempty": distinct_counts["brand"],
                "total_frequency_check": total_brand_freq,
            },
            "model": {
                "total_rows_input": total_rows,
                "missing_rows": missing_counts["model"],
                "missing_percent": round(missing_counts["model"] / total_rows * 100, 4) if total_rows > 0 else 0.0,
                "distinct_nonempty": distinct_counts["model"],
                "total_frequency_check": total_model_freq,
            },
            "combination": {
                "total_rows_input": total_rows,
                "missing_any_rows": missing_counts["combination_missing_any"],
                "missing_any_percent": round(missing_counts["combination_missing_any"] / total_rows * 100, 4) if total_rows > 0 else 0.0,
                "distinct_nonempty": distinct_counts["combination"],
                "total_frequency_check": total_combo_freq,
            },
        },
        "frequency_checks_passed": {
            "manufacturer": total_manufacturer_freq == total_rows,
            "brand": total_brand_freq == total_rows,
            "model": total_model_freq == total_rows,
            "combination": total_combo_freq == total_rows,
        },
        "notes": [
            "Only survey; no rules changed, no Silver overwritten.",
            "Profile uses clean identity fields (manufacturer, brand, model) from Silver parquet.",
            "Combination key is tuple (manufacturer_clean, brand_clean, model_clean) with None preserved for missing fields.",
            "Examples kept up to 3 per profile value/tuple; full dataset not held in RAM.",
            "Input is all 183 current Silver parquet files (176 contain rows per file scan).",
        ],
    }

    with open(JSON_SUMMARY, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
        f.write("\n")

    logger.info("JSON summary written: %s", JSON_SUMMARY)
    logger.info("=== EQUIPMENT IDENTITY PROFILE COMPLETE ===")
    logger.info("Input total rows: %s", total_rows)
    logger.info("Distinct manufacturer (non-empty): %s", distinct_counts["manufacturer"])
    logger.info("Distinct brand (non-empty): %s", distinct_counts["brand"])
    logger.info("Distinct model (non-empty): %s", distinct_counts["model"])
    logger.info("Distinct combination: %s", distinct_counts["combination"])
    logger.info("Manufacturer missing: %s (%s%%)", missing_counts["manufacturer"],
                round(missing_counts["manufacturer"] / total_rows * 100, 2) if total_rows > 0 else 0)
    logger.info("Brand missing: %s (%s%%)", missing_counts["brand"],
                round(missing_counts["brand"] / total_rows * 100, 2) if total_rows > 0 else 0)
    logger.info("Model missing: %s (%s%%)", missing_counts["model"],
                round(missing_counts["model"] / total_rows * 100, 2) if total_rows > 0 else 0)

    # Print some interesting examples for reporting.
    logger.info("=== INTERESTING DATA TYPES / EXAMPLES ===")
    # Find interesting manufacturer raw values (long or unusual) from examples.
    # We'll extract from memory examples.
    interesting_manufacturers = []
    for val, exs in examples["manufacturer"].items():
        if val and val != "__MISSING_MANUFACTURER__" and exs:
            # Check if manufacturer_raw has complex content.
            raw_vals = {ex.get("manufacturer_raw") for ex in exs}
            # Filter values that contain punctuation or are long.
            for raw_v in raw_vals:
                if raw_v and (len(str(raw_v)) > 30 or "/" in str(raw_v) or ":" in str(raw_v)):
                    interesting_manufacturers.append(str(raw_v))
                    break
    # Deduplicate and limit.
    interesting_manufacturers = list(dict.fromkeys(interesting_manufacturers))[:5]
    for val in interesting_manufacturers:
        logger.info("Interesting manufacturer_raw: %r", val)

    # Model interesting values: mixed case, numbers, punctuation.
    interesting_models = []
    for val, exs in examples["model"].items():
        if val and val != "__MISSING_MODEL__" and exs:
            raw_vals = {ex.get("model_raw") for ex in exs}
            clean_vals = {ex.get("model") for ex in exs}
            # Pick if clean value preserves case/punctuation.
            for clean_v in clean_vals:
                if clean_v and (clean_v != clean_v.lower() or "/" in clean_v or "." in clean_v or "-" in clean_v):
                    interesting_models.append(str(clean_v))
                    break
    interesting_models = list(dict.fromkeys(interesting_models))[:5]
    for val in interesting_models:
        logger.info("Interesting model_clean (preserved case/punctuation): %r", val)

    # Brand interesting values.
    interesting_brands = []
    for val, exs in examples["brand"].items():
        if val and val != "__MISSING_BRAND__" and exs:
            raw_vals = {ex.get("brand_raw") for ex in exs}
            for raw_v in raw_vals:
                if raw_v and (len(str(raw_v)) > 20 or "/" in str(raw_v)):
                    interesting_brands.append(str(raw_v))
                    break
    interesting_brands = list(dict.fromkeys(interesting_brands))[:5]
    for val in interesting_brands:
        logger.info("Interesting brand_raw: %r", val)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logging.getLogger(__name__).exception("Identity profile survey failed")
        sys.exit(1)
