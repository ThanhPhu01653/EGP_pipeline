import json
import logging
from pathlib import Path

import pyarrow.parquet as pq


PROJECT_DIR = Path(__file__).resolve().parent.parent
SILVER_DIR = PROJECT_DIR / "data" / "silver" / "equipments"
OUTPUT_PATH = PROJECT_DIR / "reports" / "invalid_numbers_detail.json"

logger = logging.getLogger(__name__)

COLUMNS = [
    "source_id",
    "equipment_name_raw",
    "quantity_raw",
    "unit_price_raw",
    "source_file",
    "source_line",
    "source_chunk",
    "transform_run_id",
    "issues_json",
]

def main():
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(
                PROJECT_DIR / "reports" / "check_invalid_numbers.log",
                mode="w",
                encoding="utf-8",
            ),
        ],
        force=True,
    )

    paths = sorted(SILVER_DIR.rglob("*.parquet"))

    if not paths:
        raise FileNotFoundError(
            f"Không tìm thấy Parquet trong {SILVER_DIR}"
        )

    results = []
    invalid_field_count = 0

    for path in paths:
        with pq.ParquetFile(path) as parquet:
            for batch in parquet.iter_batches(
                batch_size=1000,
                columns=COLUMNS,
            ):
                for row in batch.to_pylist():
                    issues = json.loads(row["issues_json"])

                    invalid_issues = [
                        issue
                        for issue in issues
                        if issue["issue"] == "invalid_number"
                    ]

                    if not invalid_issues:
                        continue

                    invalid_field_count += len(invalid_issues)

                    detail = {
                        "source_id": row["source_id"],
                        "equipment_name_raw": row["equipment_name_raw"],
                        "quantity_raw": row["quantity_raw"],
                        "unit_price_raw": row["unit_price_raw"],
                        "source_file": row["source_file"],
                        "source_line": row["source_line"],
                        "source_chunk": row["source_chunk"],
                        "transform_run_id": row["transform_run_id"],
                        "parquet_file": str(path),
                        "invalid_issues": invalid_issues,
                    }

                    results.append(detail)

                    logger.info(
                        "ID=%s | Số lượng gốc=%r | Đơn giá gốc=%r | Lỗi=%s",
                        row["source_id"],
                        row["quantity_raw"],
                        row["unit_price_raw"],
                        invalid_issues,
                    )

    unit_counts, missing_count, total_rows = count_units(paths)

    evaluate_unit_rules(
        unit_counts,
        missing_count,
        total_rows,
    )

    with OUTPUT_PATH.open("w", encoding="utf-8") as file:
        json.dump(
            {
                "matched_records": len(results),
                "invalid_field_count": invalid_field_count,
                "records": results,
            },
            file,
            ensure_ascii=False,
            indent=4,
        )

    logger.info(
        "Tìm thấy %s bản ghi, %s lượt lỗi trường số",
        len(results),
        invalid_field_count,
    )
    logger.info("Chi tiết: %s", OUTPUT_PATH)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        logger.exception("Kiểm tra invalid_number thất bại")
        raise SystemExit(1)