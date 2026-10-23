import argparse
import csv
import json
import logging
import random

from difflib import SequenceMatcher
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

from equipment_normalization import units as unit_normalization
from equipment_normalization import origins as origin_normalization



PROJECT_DIR = Path(__file__).resolve().parent.parent

SILVER_DIR = (
    PROJECT_DIR / "data" / "silver" / "equipments"
)

REPORT_DIR = PROJECT_DIR / "reports" / "profiling"
LOG_DIR = PROJECT_DIR / "logs"

BATCH_SIZE = 5000

SAMPLE_UNITS = [
]

SAMPLE_COLUMNS = [
    "source_id",
    "tender_code",
    "equipment_name_raw",
    "unit",
    "unit_raw",
    "model_raw",
    "manufacturer_raw",
    "specification_raw",
    "quantity_raw",
    "unit_price_raw",
    "source_file",
    "source_line",
]

def evaluate_unit_rules(unit_counts, missing_count, total_rows):
    logger = logging.getLogger(__name__)

    status_counts = Counter()
    detail_rows = []

    for unit, count in unit_counts.most_common():
        result = unit_normalization.standardize_unit(unit)
        status = result["unit_status"]

        status_counts[status] += count

        detail_rows.append({
            "unit": unit,
            **result,
            "row_count": count,
            "percent_all_rows": (
                round(count / total_rows * 100, 4)
                if total_rows > 0
                else None
            ),
        })

    status_counts["missing"] += missing_count

    if missing_count > 0:
        detail_rows.append({
            "unit": None,
            **unit_normalization.standardize_unit(None),
            "row_count": missing_count,
            "percent_all_rows": (
                round(missing_count / total_rows * 100, 4)
                if total_rows > 0
                else None
            ),
        })

    if sum(status_counts.values()) != total_rows:
        raise ValueError(
            "Tổng số dòng theo trạng thái không khớp tổng đầu vào"
        )

    output_path = REPORT_DIR / "unit_rule_report.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    columns = [
        "unit",
        "unit_standard",
        "unit_status",
        "unit_rule",
        "unit_similarity",
        "row_count",
        "percent_all_rows",
    ]

    with output_path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(detail_rows)

    for status, count in sorted(status_counts.items()):
        rate = count / total_rows * 100 if total_rows else 0

        logger.info(
            "Trạng thái=%s | Số dòng=%s | Tỷ lệ=%.2f%%",
            status,
            count,
            rate,
        )

    covered_rows = (
        status_counts["accepted"]
        + status_counts["mapped"]
        + status_counts["auto_corrected"]
    )

    logger.info(
        "Số dòng có nhãn đơn vị chuẩn: %s/%s",
        covered_rows,
        total_rows,
    )
    logger.info("Báo cáo quy tắc đơn vị: %s", output_path)

logger = logging.getLogger(__name__)

def setup_logging():
    LOG_DIR.mkdir(parents=True, exist_ok=True)

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
    log_path = LOG_DIR / f"profile_equipment_{run_id}.log"

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(
                log_path,
                encoding="utf-8",
            ),
        ],
        force=True,
    )

    logger.info("File log: %s", log_path)

def count_units(paths):
    import pyarrow.parquet as pq

    counts = Counter()

    total_rows = 0
    missing_rows = 0

    for file_index, path in enumerate(paths, start=1):
        logger.info(
            "Đang đọc file %s/%s: %s",
            file_index,
            len(paths),
            path.name,
        )

        with pq.ParquetFile(path) as parquet:
            for batch in parquet.iter_batches(
                batch_size=BATCH_SIZE,
                columns=["unit"],
            ):
                units = batch.column("unit").to_pylist()

                for unit in units:
                    total_rows += 1

                    if unit is None or unit.strip() == "":
                        missing_rows += 1
                    else:
                        counts[unit] += 1

    return counts, total_rows, missing_rows

def write_unit_report(counts, total_rows, missing_rows):
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    output_path = REPORT_DIR / "unit_frequency.csv"

    with output_path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        writer = csv.writer(file)

        writer.writerow([
            "unit",
            "is_missing",
            "row_count",
            "percent_all_rows",
        ])

        for unit, count in counts.most_common():
            percent = (
                round(count / total_rows * 100, 4)
                if total_rows > 0
                else 0
            )

            writer.writerow([
                unit,
                False,
                count,
                percent,
            ])

        if missing_rows > 0:
            writer.writerow([
                "",
                True,
                missing_rows,
                round(missing_rows / total_rows * 100, 4),
            ])

    return output_path

def export_unit_samples(paths, max_per_unit=3):
    logger = logging.getLogger(__name__)
    if not SAMPLE_UNITS:
        logger.info("SAMPLE_UNITS rỗng: bỏ qua lấy mẫu, giữ file mẫu cũ")
        return

    import pyarrow.parquet as pq

    samples = {unit: [] for unit in SAMPLE_UNITS}
    seen_groups = {unit: set() for unit in SAMPLE_UNITS}

    for path in paths:
        logger.info("Lấy mẫu đơn vị từ: %s", path.name)

        parquet_file = pq.ParquetFile(path)

        for batch in parquet_file.iter_batches(
            batch_size=BATCH_SIZE,
            columns=SAMPLE_COLUMNS,
        ):
            for row in batch.to_pylist():
                unit = row["unit"]

                if unit not in samples:
                    continue

                if len(samples[unit]) >= max_per_unit:
                    continue

                # Ưu tiên các mẫu đến từ gói thầu khác nhau.
                # Nếu thiếu mã gói thầu, phân biệt bằng vị trí nguồn.
                tender_code = row["tender_code"]

                if tender_code:
                    group_key = ("tender", tender_code)
                else:
                    group_key = (
                        "source",
                        row["source_file"],
                        row["source_line"],
                    )

                if group_key in seen_groups[unit]:
                    continue

                samples[unit].append(row)
                seen_groups[unit].add(group_key)

        parquet_file.close()


    output_path = REPORT_DIR / "unit_samples.csv"
    output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=SAMPLE_COLUMNS,
        )
        writer.writeheader()

        for unit, rows in samples.items():
            writer.writerows(rows)

            logger.info(
                "Đơn vị=%r | Lấy được %s/%s mẫu",
                unit,
                len(rows),
                max_per_unit,
            )

    logger.info("Đã lưu mẫu khảo sát: %s", output_path)

def evaluate_packaging(counts, total_rows, missing_rows):
    """Tách quy cách trên từng chuỗi khác nhau, đếm theo số bản ghi."""
    output_path = REPORT_DIR / "unit_packaging_report.csv"
    status_counts = Counter()
    columns = [
        "unit", "unit_standard", "unit_status", "packaging_input",
        "package_unit", "package_content_amount", "package_content_unit",
        "packaging_status", "packaging_rule", "row_count",
        "percent_all_rows",
    ]
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        entries = list(counts.most_common())
        if missing_rows:
            entries.append((None, missing_rows))
        for unit, count in entries:
            normalized = unit_normalization.standardize_unit(unit)
            candidate = normalized["unit_standard"] or unit
            result = unit_normalization.parse_packaging(candidate)
            if normalized["unit_status"] in {"invalid", "needs_review"}:
                # Không dùng quy tắc tách để vượt qua quyết định cần review.
                result = unit_normalization.parse_packaging(None)
                result["packaging_status"] = "skipped_unit_status"
            status_counts[result["packaging_status"]] += count
            writer.writerow({
                "unit": unit,
                "unit_standard": normalized["unit_standard"],
                "unit_status": normalized["unit_status"],
                "packaging_input": candidate,
                **result,
                "row_count": count,
                "percent_all_rows": round(count / total_rows * 100, 4) if total_rows else None,
            })
    if sum(status_counts.values()) != total_rows:
        raise ValueError("Lệch tổng số dòng báo cáo quy cách")
    for status, count in sorted(status_counts.items()):
        logger.info("Quy cách | %s: %s dòng", status, count)
    logger.info("Báo cáo quy cách: %s", output_path)

def suggest_unit_typos(counts, min_score=0.7):
    output_path = REPORT_DIR / "unit_typo_suggestions.csv"
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    # So với các đơn vị đã được chấp nhận.
    candidates = sorted(unit_normalization.ACCEPTED_UNITS)
    suggestions = []

    for unit, count in counts.most_common():
        result = unit_normalization.standardize_unit(unit)

        # Chỉ đề xuất cho những giá trị chưa có quy tắc.
        if result["unit_status"] != "unmapped":
            continue

        # Bước đầu chỉ xét một từ gồm các chữ cái.
        # Tránh nhầm chuỗi quy cách với lỗi chính tả.
        if not unit.isalpha():
            continue

        ranked = []

        for candidate in candidates:
            if not candidate.isalpha():
                continue

            score = SequenceMatcher(
                None,
                unit,
                candidate,
                autojunk=False,
            ).ratio()

            if score >= min_score:
                ranked.append((candidate, score))

        ranked.sort(key=lambda item: (-item[1], item[0]))

        for rank, (candidate, score) in enumerate(
            ranked[:3],
            start=1,
        ):
            suggestions.append({
                "unit": unit,
                "row_count": count,
                "suggested_unit": candidate,
                "similarity_score": round(score, 4),
                "rank": rank,
                "review_status": "pending",
            })

    columns = [
        "unit",
        "row_count",
        "suggested_unit",
        "similarity_score",
        "rank",
        "review_status",
    ]

    with output_path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(suggestions)

    logger.info(
        "Gợi ý chính tả: %s cách ghi, %s đề xuất",
        len({row["unit"] for row in suggestions}),
        len(suggestions),
    )
    logger.info("Báo cáo gợi ý chính tả: %s", output_path)

def profile_text_field(paths, field):
    import pyarrow.parquet as pq

    counts = Counter()
    total_rows = 0
    missing_rows = 0

    for index, path in enumerate(paths, start=1):
        logger.info(
            "Thống kê %s | File %s/%s: %s",
            field,
            index,
            len(paths),
            path.name,
        )

        with pq.ParquetFile(path) as parquet:
            if field not in parquet.schema_arrow.names:
                raise ValueError(
                    f"File {path} thiếu cột {field}"
                )

            for batch in parquet.iter_batches(
                batch_size=BATCH_SIZE,
                columns=[field],
            ):
                values = batch.column(field).to_pylist()

                for value in values:
                    total_rows += 1

                    if value is None:
                        missing_rows += 1
                        continue

                    if not isinstance(value, str):
                        raise TypeError(
                            f"Cột {field} phải là chuỗi, "
                            f"nhận {type(value).__name__}"
                        )

                    if not value.strip():
                        missing_rows += 1
                    else:
                        counts[value] += 1

    if sum(counts.values()) + missing_rows != total_rows:
        raise ValueError(
            f"Tổng thống kê cột {field} không khớp"
        )

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = REPORT_DIR / f"{field}_frequency.csv"

    with output_path.open(
        "w",
        encoding="utf-8-sig",
        newline="",
    ) as file:
        writer = csv.writer(file)

        writer.writerow([
            "value",
            "is_missing",
            "row_count",
            "percent_all_rows",
        ])

        for value, count in counts.most_common():
            writer.writerow([
                value,
                False,
                count,
                round(count / total_rows * 100, 4),
            ])

        if missing_rows:
            writer.writerow([
                "",
                True,
                missing_rows,
                round(missing_rows / total_rows * 100, 4),
            ])

    logger.info(
        "%s | Tổng=%s | Cách ghi khác nhau=%s | Thiếu=%s",
        field,
        total_rows,
        len(counts),
        missing_rows,
    )

    for value, count in counts.most_common(10):
        logger.info(
            "%s | %r: %s dòng",
            field,
            value,
            count,
        )

    logger.info("Đã lưu: %s", output_path)
    return output_path


def read_origin_frequency(path):
    """Đọc tần suất đã có, dùng row_count thay vì đếm mỗi cách ghi là một dòng."""
    counts = Counter()
    total_rows = 0
    missing_rows = 0

    with path.open("r", encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        required = {"value", "is_missing", "row_count"}
        if not required <= set(reader.fieldnames or []):
            raise ValueError(f"{path} thiếu cột {sorted(required)}")

        for row in reader:
            value = row["value"]
            missing_flag = row["is_missing"]
            if (
                value is None
                or missing_flag not in {"True", "False"}
                or (not value.strip()) != (missing_flag == "True")
            ):
                raise ValueError(f"{path}, dòng CSV {reader.line_num}: value/is_missing không hợp lệ")
            try:
                count = int(row["row_count"])
            except (TypeError, ValueError) as error:
                raise ValueError(f"{path}, dòng CSV {reader.line_num}: row_count phải là số nguyên") from error
            if count <= 0:
                raise ValueError(f"{path}, dòng CSV {reader.line_num}: row_count phải dương")

            total_rows += count
            if missing_flag == "True":
                missing_rows += count
            else:
                counts[value] += count

    logger.info("Đọc tần suất xuất xứ: %s", path)
    return counts, total_rows, missing_rows


def evaluate_origin_rules(origin_counts, missing_count, total_rows, output_path=None, baseline_path=None):
    """Đánh giá theo row_count, tách exact/extracted/ứng viên cần kiểm tra."""
    if (
        type(total_rows) is not int or type(missing_count) is not int
        or total_rows < 0 or missing_count < 0
        or any(type(count) is not int or count <= 0 for count in origin_counts.values())
        or sum(origin_counts.values()) + missing_count != total_rows
    ):
        raise ValueError("Tổng tần suất xuất xứ không khớp tổng đầu vào")
    if origin_normalization.ORIGIN_RULES is None:
        raise RuntimeError("Cần gọi origins.load_rules() trước")

    output_path = Path(output_path) if output_path is not None else REPORT_DIR / "origin_rule_report.csv"
    sample_path = output_path.with_name(output_path.stem + "_samples.csv")
    summary_path = output_path.with_name(output_path.stem + "_summary.json")
    organization_sample_path = output_path.with_name(output_path.stem + "_organization_tail_samples.csv")
    baseline = {}
    before_counts = Counter()
    if baseline_path is not None:
        if Path(baseline_path).resolve() == output_path.resolve():
            raise ValueError("Baseline phải khác đường dẫn báo cáo đầu ra")
        with Path(baseline_path).open(encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                key, count = row["origin"], int(row["row_count"])
                if key in baseline or count <= 0:
                    raise ValueError("Baseline có xuất xứ lặp hoặc row_count không hợp lệ")
                baseline[key] = (count, row["origin_status"], row["origin_standard"])
                before_counts[row["origin_status"]] += count
        expected = {origin: count for origin, count in origin_counts.items()}
        if missing_count:
            expected[""] = missing_count
        if {key: row[0] for key, row in baseline.items()} != expected:
            raise ValueError("Baseline và bảng tần suất phải có cùng xuất xứ và row_count")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp_paths = {
        path: path.with_suffix(path.suffix + ".tmp")
        for path in (output_path, sample_path, organization_sample_path, summary_path)
    }
    columns = [
        "origin", "origin_standard", "origin_status", "origin_rule",
        "origin_candidates", "origin_matches", "origin_reason",
        "row_count", "percent_all_rows",
    ]
    status_counts = Counter({status: 0 for status in (
        "accepted", "mapped", "auto_corrected", "extracted_single", "multiple_candidates",
        "scoped_origin", "needs_review", "unmapped", "missing", "invalid_type",
    )})
    review_statuses = {"multiple_candidates", "scoped_origin", "needs_review"}
    sample_statuses = ["auto_corrected", "extracted_single", "multiple_candidates", "scoped_origin", "needs_review"]
    # Mỗi trạng thái: 10 cách ghi phổ biến nhất + tối đa 10 cách ghi ngẫu nhiên còn lại.
    top_samples = {status: [] for status in sample_statuses}
    random_samples = {status: [] for status in sample_statuses}
    remaining_seen = Counter()
    randomizer = random.Random(0)
    candidate_review_rows = 0
    review_without_candidates_rows = 0
    typo_matched_rows = 0
    typo_standardized_rows = 0
    typo_status_counts = Counter()
    rule_counts, transitions = Counter(), Counter()
    changed_values = changed_standard_rows = 0
    organization_rows = organization_seen = 0
    organization_top, organization_random = [], []
    organization_randomizer = random.Random(0)
    organization_rule = origin_normalization.ORIGIN_RULES["decision_ids"]["organization_country_tail"]
    entries = origin_counts.most_common()
    if missing_count:
        entries.append((None, missing_count))

    try:
        with temp_paths[output_path].open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=columns)
            writer.writeheader()
            for index, (origin, count) in enumerate(entries, start=1):
                result = origin_normalization.normalize_origin(origin)
                status = result["origin_status"]
                if status not in status_counts:
                    raise ValueError(f"Trạng thái xuất xứ chưa được khai báo: {status}")
                status_counts[status] += count
                if result["origin_rule"]:
                    rule_counts[result["origin_rule"]] += count
                if baseline_path is not None:
                    _, previous_status, previous_standard = baseline[origin or ""]
                    if previous_status != status:
                        transitions[previous_status, status] += count
                        changed_values += 1
                    if previous_standard != (result["origin_standard"] or ""):
                        changed_standard_rows += count
                if any(match["match_kind"] == "auto_corrected" for match in result["origin_matches"]):
                    typo_matched_rows += count
                    typo_status_counts[status] += count
                    if result["origin_standard"] is not None:
                        typo_standardized_rows += count
                if status in review_statuses:
                    if result["origin_candidates"]:
                        candidate_review_rows += count
                    else:
                        review_without_candidates_rows += count
                row = {
                    "origin": origin, **result, "row_count": count,
                    "percent_all_rows": round(count / total_rows * 100, 4) if total_rows else None,
                }
                for key in ("origin_candidates", "origin_matches"):
                    row[key] = json.dumps(row[key], ensure_ascii=False)
                writer.writerow(row)
                if status == "extracted_single" and result["origin_rule"] == organization_rule:
                    organization_rows += count
                    if len(organization_top) < 10:
                        organization_top.append({**row, "sample_selection": "top_frequency"})
                    else:
                        organization_seen += 1
                        sample = {**row, "sample_selection": "random_remaining_seed_0"}
                        if len(organization_random) < 10:
                            organization_random.append(sample)
                        else:
                            slot = organization_randomizer.randrange(organization_seen)
                            if slot < 10:
                                organization_random[slot] = sample

                if status in sample_statuses:
                    if len(top_samples[status]) < 10:
                        top_samples[status].append({**row, "sample_selection": "top_frequency"})
                    else:
                        remaining_seen[status] += 1
                        sample = {**row, "sample_selection": "random_remaining_seed_0"}
                        if len(random_samples[status]) < 10:
                            random_samples[status].append(sample)
                        else:
                            slot = randomizer.randrange(remaining_seen[status])
                            if slot < 10:
                                random_samples[status][slot] = sample
                if index % 25000 == 0:
                    logger.info("Đánh giá xuất xứ | %s/%s cách ghi", index, len(entries))

        if sum(status_counts.values()) != total_rows:
            raise ValueError("Tổng trạng thái xuất xứ không khớp tổng đầu vào")
        # Đọc lại CSV vừa ghi: không dùng số dòng vật lý vì origin có thể chứa newline.
        written_counts = Counter()
        detail_rows = 0
        with temp_paths[output_path].open("r", encoding="utf-8-sig", newline="") as file:
            for row in csv.DictReader(file):
                written_counts[row["origin_status"]] += int(row["row_count"])
                detail_rows += 1
        if written_counts != +status_counts or detail_rows != len(entries):
            raise ValueError("Số bản ghi đầu ra không khớp đánh giá trong bộ nhớ")

        with temp_paths[sample_path].open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=[*columns, "sample_selection"])
            writer.writeheader()
            for status in sample_statuses:
                writer.writerows(top_samples[status])
                writer.writerows(random_samples[status])
        with temp_paths[organization_sample_path].open("w", encoding="utf-8-sig", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=[*columns, "sample_selection"])
            writer.writeheader()
            writer.writerows(organization_top)
            writer.writerows(organization_random)

        def percent(count, denominator=total_rows):
            return count / denominator * 100 if denominator else 0

        exact_rows = status_counts["accepted"] + status_counts["mapped"]
        extracted_rows = status_counts["extracted_single"]
        corrected_rows = status_counts["auto_corrected"]
        covered_rows = exact_rows + corrected_rows + extracted_rows
        summary = {
            "generated_at": datetime.now(timezone(timedelta(hours=7))).isoformat(),
            "total_rows": total_rows,
            "unique_nonmissing_values": len(origin_counts),
            "report_detail_rows": detail_rows,
            "report_weighted_rows": sum(written_counts.values()),
            "status_counts": dict(status_counts),
            "rule_counts": dict(rule_counts),
            "organization_tail_rows": organization_rows,
            "organization_tail_sample_rows": len(organization_top) + len(organization_random),
            "organization_tail_sample_path": str(organization_sample_path),
            "exact_rows": exact_rows,
            "exact_percent_all": percent(exact_rows),
            "auto_corrected_rows": corrected_rows,
            "auto_corrected_percent_all": percent(corrected_rows),
            "extracted_single_rows": extracted_rows,
            "extracted_single_percent_all": percent(extracted_rows),
            "candidate_review_rows": candidate_review_rows,
            "candidate_review_percent_all": percent(candidate_review_rows),
            "review_without_candidates_rows": review_without_candidates_rows,
            "typo_matched_rows": typo_matched_rows,
            "typo_standardized_rows": typo_standardized_rows,
            "typo_status_counts": dict(typo_status_counts),
            "covered_rows": covered_rows,
            "coverage_all_percent": percent(covered_rows),
            "coverage_nonmissing_percent": percent(covered_rows, total_rows - missing_count),
            "sample_rows_by_status": {
                status: len(top_samples[status]) + len(random_samples[status])
                for status in sample_statuses
            },
            "rules_sha256": origin_normalization.ORIGIN_RULES["config_sha256"],
            "rules_snapshot": origin_normalization.ORIGIN_RULES["config_snapshot"],
            "output_path": str(output_path),
            "sample_path": str(sample_path),
            "summary_path": str(summary_path),
        }
        if baseline_path is not None:
            before_covered = sum(before_counts[status] for status in (
                "accepted", "mapped", "auto_corrected", "extracted_single",
            ))
            summary["comparison"] = {
                "baseline_path": str(baseline_path),
                "before_status_counts": dict(before_counts),
                "changed_status_rows": sum(transitions.values()),
                "changed_status_values": changed_values,
                "changed_standard_rows": changed_standard_rows,
                "status_transitions": [
                    {"before": before, "after": after, "row_count": count}
                    for (before, after), count in sorted(transitions.items())
                ],
                "before_covered_rows": before_covered,
                "after_covered_rows": covered_rows,
                "before_coverage_all_percent": percent(before_covered),
                "after_coverage_all_percent": percent(covered_rows),
                "coverage_delta_percentage_points": percent(covered_rows - before_covered),
            }
        with temp_paths[summary_path].open("w", encoding="utf-8") as file:
            json.dump(summary, file, ensure_ascii=False, indent=2)
            file.write("\n")
        # Chỉ thay từng file đích sau khi toàn bộ file tạm đã ghi và kiểm tra thành công.
        for path, temp_path in temp_paths.items():
            temp_path.replace(path)
    finally:
        for temp_path in temp_paths.values():
            temp_path.unlink(missing_ok=True)

    logger.info(
        "Xuất xứ | Đầu vào=%s | Đầu ra có trọng số=%s | Dòng chi tiết CSV=%s",
        total_rows, summary["report_weighted_rows"], detail_rows,
    )
    for status, count in sorted(status_counts.items()):
        logger.info("Xuất xứ | Trạng thái=%s | Số bản ghi=%s | Tỷ lệ=%.4f%%", status, count, percent(count))
    for label, count in (
        ("Exact/alias", exact_rows), ("Tự sửa toàn trường", corrected_rows),
        ("Trích xuất đơn nhất", extracted_rows),
        ("Có ứng viên cần kiểm tra", candidate_review_rows),
    ):
        logger.info("Xuất xứ | %s=%s/%s (%.4f%%)", label, count, total_rows, percent(count))
    logger.info("Xuất xứ | Cần review tên/mã nhưng chưa có ứng viên=%s", review_without_candidates_rows)
    logger.info(
        "Xuất xứ | Có khớp sửa chính tả=%s | Được gán chuẩn=%s | Trạng thái=%s",
        typo_matched_rows, typo_standardized_rows, dict(typo_status_counts),
    )
    logger.info(
        "Xuất xứ | Đã gán chuẩn=%s/%s (%.4f%%) | Trên không thiếu=%.4f%%",
        covered_rows, total_rows, summary["coverage_all_percent"], summary["coverage_nonmissing_percent"],
    )
    logger.info("extracted_single là trích xuất theo quy tắc, chưa xác minh xuất xứ từ hồ sơ")
    logger.info("Nhóm cần kiểm tra không được cộng vào độ bao phủ đã gán chuẩn")
    logger.info("Tổ chức + nước cuối không dấu phân cách: %s bản ghi | Mẫu: %s", organization_rows, organization_sample_path)
    if baseline_path is not None:
        logger.info("Đối chiếu trước–sau (row_count): %s", summary["comparison"])
    logger.info("Báo cáo: %s | Mẫu: %s | Tổng hợp: %s", output_path, sample_path, summary_path)
    return {**summary, "output_path": output_path, "sample_path": sample_path, "summary_path": summary_path}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Thống kê và đánh giá chuẩn hóa thiết bị")
    parser.add_argument(
        "--origin-only", action="store_true",
        help="Chỉ đánh giá xuất xứ từ reports/profiling/origin_frequency.csv đã có",
    )
    parser.add_argument("--origin-baseline", type=Path, help="CSV kết quả đã lưu để đối chiếu cùng bảng tần suất")
    args = parser.parse_args(argv)
    setup_logging()
    origin_normalization.load_rules()

    if args.origin_only:
        counts, total_rows, missing_rows = read_origin_frequency(REPORT_DIR / "origin_frequency.csv")
        evaluate_origin_rules(counts, missing_rows, total_rows, baseline_path=args.origin_baseline)
        return

    unit_normalization.load_rules()

    paths = sorted(SILVER_DIR.rglob("*.parquet"))

    if not paths:
        raise FileNotFoundError(
            f"Không tìm thấy Parquet trong {SILVER_DIR}"
        )

    logger.info(
        "Bắt đầu thống kê đơn vị tính từ %s file",
        len(paths),
    )

    counts, total_rows, missing_rows = count_units(paths)
    evaluate_unit_rules(
            counts,
            missing_rows,
            total_rows,
    )
    # Kiểm tra các nhóm đã bao phủ toàn bộ dòng đọc được.
    counted_rows = sum(counts.values()) + missing_rows

    if counted_rows != total_rows:
        raise ValueError(
            f"Lệch số đếm: {counted_rows}/{total_rows}"
        )

    output_path = write_unit_report(
        counts,
        total_rows,
        missing_rows,
    )

    evaluate_packaging(counts, total_rows, missing_rows)
    export_unit_samples(paths)
    suggest_unit_typos(counts)
    origin_path = profile_text_field(paths, "origin_raw")
    origin_counts, origin_total, origin_missing = read_origin_frequency(origin_path)
    evaluate_origin_rules(origin_counts, origin_missing, origin_total, baseline_path=args.origin_baseline)

    logger.info("Tổng số bản ghi: %s", total_rows)
    logger.info("Số cách ghi đơn vị khác nhau: %s", len(counts))
    logger.info("Số dòng thiếu đơn vị: %s", missing_rows)

    logger.info("10 đơn vị xuất hiện nhiều nhất:")

    for unit, count in counts.most_common(10):
        logger.info("%r: %s dòng", unit, count)

    logger.info("Đã lưu báo cáo: %s", output_path)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logger.exception("Thống kê thiết bị thất bại")
        raise SystemExit(1)
