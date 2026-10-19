import json
from datetime import datetime
from pathlib import Path


PROJECT_DIR = Path(__file__).resolve().parent.parent
REPORT_DIR = PROJECT_DIR / "reports"


# Mỗi nguồn có cấu hình kiểm tra riêng.
DATASETS = {
    "equipments": {
        "checkpoint": (
            PROJECT_DIR / "config" / "equipments_checkpoint.json"
        ),
        "report": REPORT_DIR / "equipment_quality.json",
        "id_field": "id",
        "latest_snapshot_only": False,
        "check_fields": [
            "id",
            "maTbmt",
            "maCdt",
            "tenCdtBmt",
            "winningCode",
            "winningName",
            "tenThietBi",
            "kyMaHieu",
            "nhanHieu",
            "hangSanXuat",
            "donViTinh",
            "cauHinh",
            "chungLoai",
            "maHs",
            "xuatXu",
            "khoiLuongDouble",
            "donGia",
            "ngayBanHanhQuyetDinh",
            "ngayDangTaiKqlcnt",
            "diaDiem",
        ],
    },

    "contracts": {
        "checkpoint": (
            PROJECT_DIR / "config" / "contracts_checkpoint.json"
        ),
        "report": REPORT_DIR / "contract_quality.json",
        "id_field": "id",
        "latest_snapshot_only": False,
        "check_fields": [
            # Định danh và phiên bản
            "id",
            "idNo",
            "version",
            "contractCode",
            "contractVersion",

            # Thông tin hợp đồng và gói thầu
            "contractName",
            "contractNo",
            "notifyNo",
            "notifyVersion",
            "resultEbidVersion",
            "bidName",
            "projectName",

            # Chủ đầu tư và nhà thầu
            "investorCode",
            "investorName",
            "contractorCode",
            "contractorName",
            "taxCode",

            # Các mốc thời gian
            "contractSignDate",
            "contractPublicDate",
            "publicDate",
            "updatedDate",
            "completePlanDate",
            "completeRealityDate",

            # Phân loại và kết quả thực hiện
            "investField",
            "status",
            "performType",
            "processApply",
            "contractStatus",
            "contractQualityPer",
            "contractEnd",
            "contractViolate",
        ],
    },

    "investors": {
        "checkpoint": (
            PROJECT_DIR / "config" / "investors_checkpoint.json"
        ),
        "report": REPORT_DIR / "investor_quality.json",
        "id_field": "orgCode",
        "latest_snapshot_only": True,
        "check_fields": [
            "orgCode",
            "orgFullname",
            "taxCode",
            "status",
            "officePro",
            "officeDis",
            "officeWar",
            "officeAdd",
            "effRoleDate",
        ],
    },
}


COUNTER_FIELDS = [
    "total_lines",
    "blank_lines",
    "invalid_json",
    "not_object",
    "valid_records",
    "missing_id",
    "invalid_id_type",
    "duplicate_id_rows",
]


def is_missing(value):
    if value is None:
        return True

    if isinstance(value, str):
        return value.strip() == ""

    if isinstance(value, (list, dict)):
        return len(value) == 0

    return False


def inspect_jsonl(path, seen_ids, id_field, check_fields):
    stats = {name: 0 for name in COUNTER_FIELDS}

    stats["missing_fields"] = {
        field: 0 for field in check_fields
    }
    stats["examples"] = []

    def add_example(line_number, issue, **details):
        if len(stats["examples"]) < 5:
            stats["examples"].append({
                "line": line_number,
                "issue": issue,
                **details,
            })

    # utf-8-sig đọc được cả UTF-8 có BOM và không có BOM.
    with path.open("r", encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):
            stats["total_lines"] += 1
            line = line.strip()

            if not line:
                stats["blank_lines"] += 1
                continue

            try:
                row = json.loads(line)

            except json.JSONDecodeError as error:
                stats["invalid_json"] += 1
                add_example(
                    line_number,
                    "invalid_json",
                    message=error.msg,
                )
                continue

            if not isinstance(row, dict):
                stats["not_object"] += 1
                add_example(line_number, "not_object")
                continue

            stats["valid_records"] += 1

            for field in check_fields:
                if is_missing(row.get(field)):
                    stats["missing_fields"][field] += 1

            record_id = row.get(id_field)

            if is_missing(record_id):
                stats["missing_id"] += 1
                add_example(line_number, "missing_id")

            elif not isinstance(record_id, str):
                stats["invalid_id_type"] += 1
                add_example(
                    line_number,
                    "invalid_id_type",
                    value=record_id,
                )

            elif record_id in seen_ids:
                stats["duplicate_id_rows"] += 1
                add_example(
                    line_number,
                    "duplicate_id",
                    value=record_id,
                )

            else:
                seen_ids.add(record_id)

    return stats


def get_snapshot_date(saved):
    """
    Đọc ngày snapshot từ đường dẫn dạng:
    .../snapshot_date=2026-10-18/investors.jsonl
    """
    path = Path(saved["path"])

    for part in path.parts:
        if part.startswith("snapshot_date="):
            date_text = part.split("=", 1)[1]
            return datetime.strptime(
                date_text, "%Y-%m-%d"
            ).date()

    raise ValueError(
        "Không xác định được ngày snapshot Investors từ "
        f"đường dẫn: {path}. "
        "Cần thư mục dạng snapshot_date=YYYY-MM-DD."
    )


def load_entries(config):
    checkpoint_path = config["checkpoint"]

    with checkpoint_path.open(
        "r", encoding="utf-8-sig"
    ) as file:
        checkpoint = json.load(file)

    if not isinstance(checkpoint, dict):
        raise ValueError(
            f"Checkpoint phải là dictionary: {checkpoint_path}"
        )

    completed = checkpoint.get("completed")

    if not isinstance(completed, dict):
        raise ValueError(
            "Checkpoint thiếu completed dạng dictionary: "
            f"{checkpoint_path}"
        )

    if not completed:
        raise ValueError(
            f"Checkpoint chưa có file để kiểm tra: {checkpoint_path}"
        )

    for key, saved in completed.items():
        if not isinstance(saved, dict):
            raise ValueError(
                f"Mục checkpoint {key} không phải dictionary"
            )

        if "path" not in saved or "rows" not in saved:
            raise ValueError(
                f"Mục checkpoint {key} thiếu path hoặc rows"
            )

        if (
            not isinstance(saved["path"], str)
            or not saved["path"].strip()
        ):
            raise ValueError(
                f"Đường dẫn không hợp lệ tại mục {key}"
            )

        if (
            type(saved["rows"]) is not int
            or saved["rows"] < 0
        ):
            raise ValueError(
                f"Số dòng không hợp lệ tại mục {key}"
            )

    entries = sorted(completed.items())
    snapshot_date = None

    if config["latest_snapshot_only"]:
        dated_entries = [
            (get_snapshot_date(saved), key, saved)
            for key, saved in entries
        ]

        latest_date = max(
            item[0] for item in dated_entries
        )

        entries = [
            (key, saved)
            for date_value, key, saved in dated_entries
            if date_value == latest_date
        ]

        snapshot_date = latest_date.isoformat()

    return completed, entries, snapshot_date


def inspect_dataset(name, config):
    completed, entries, snapshot_date = load_entries(config)

    check_fields = config["check_fields"]
    id_field = config["id_field"]

    totals = {field: 0 for field in COUNTER_FIELDS}
    missing_totals = {
        field: 0 for field in check_fields
    }

    # Tạo set mới cho từng nguồn.
    seen_ids = set()
    seen_paths = set()
    file_reports = []

    print(f"\n===== {name.upper()} =====")
    print(f"Trường định danh: {id_field}")

    if snapshot_date:
        print(f"Snapshot được kiểm tra: {snapshot_date}")

    for key, saved in entries:
        path = Path(saved["path"])

        # Quy ước: đường dẫn tương đối tính từ gốc dự án.
        if not path.is_absolute():
            path = PROJECT_DIR / path

        path = path.resolve()
        expected_rows = saved["rows"]

        if path in seen_paths:
            raise ValueError(
                f"Nhiều mục checkpoint cùng trỏ tới file: {path}"
            )

        seen_paths.add(path)

        if not path.is_file():
            file_reports.append({
                "chunk": key,
                "path": str(path),
                "status": "missing_file",
                "expected_rows": expected_rows,
            })
            print(f"MẤT FILE: {key}")
            continue

        result = inspect_jsonl(
            path=path,
            seen_ids=seen_ids,
            id_field=id_field,
            check_fields=check_fields,
        )

        row_count_match = (
            result["valid_records"] == expected_rows
        )

        file_reports.append({
            "chunk": key,
            "path": str(path),
            "status": "checked",
            "expected_rows": expected_rows,
            "row_count_match": row_count_match,
            **result,
        })

        for field in COUNTER_FIELDS:
            totals[field] += result[field]

        for field in check_fields:
            missing_totals[field] += (
                result["missing_fields"][field]
            )

        print(
            f"{key}: {result['valid_records']}/{expected_rows}"
            f" | Khớp: {row_count_match}"
            f" | ID trùng: {result['duplicate_id_rows']}"
        )

    valid_records = totals["valid_records"]

    missing_rates = {
        field: (
            round(count / valid_records * 100, 2)
            if valid_records > 0
            else None
        )
        for field, count in missing_totals.items()
    }

    report = {
        "dataset": name,
        "generated_at": (
            datetime.now().astimezone().isoformat(timespec="seconds")
        ),
        "checkpoint_path": str(config["checkpoint"]),
        "id_field": id_field,
        "inspection_scope": (
            "latest_snapshot"
            if config["latest_snapshot_only"]
            else "all_checkpoint_entries"
        ),
        "snapshot_date": snapshot_date,
        "checkpoint_files": len(completed),
        "selected_files": len(entries),
        "checked_files": sum(
            item["status"] == "checked"
            for item in file_reports
        ),
        "missing_files": sum(
            item["status"] == "missing_file"
            for item in file_reports
        ),
        "row_count_mismatch_files": sum(
            item["status"] == "checked"
            and not item["row_count_match"]
            for item in file_reports
        ),
        "expected_rows_selected": sum(
            saved["rows"] for _, saved in entries
        ),
        "unique_ids": len(seen_ids),
        "totals": totals,
        "missing_fields": missing_totals,
        "missing_rates_percent": missing_rates,
        "files": file_reports,
    }

    report_path = config["report"]
    report_path.parent.mkdir(parents=True, exist_ok=True)

    with report_path.open("w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            ensure_ascii=False,
            indent=4,
        )

    print(f"\nTỔNG HỢP {name.upper()}")
    print(f"Số bản ghi đọc được: {valid_records}")
    print(f"Số ID khác nhau: {len(seen_ids)}")
    print(f"Số file mất: {report['missing_files']}")
    print(
        "Số file lệch số dòng: "
        f"{report['row_count_mismatch_files']}"
    )
    print(f"Báo cáo: {report_path}")


def main():
    failures = []

    for name, config in DATASETS.items():
        try:
            inspect_dataset(name, config)

        except (OSError, ValueError, KeyError, TypeError) as error:
            # Một nguồn lỗi thì vẫn kiểm tra các nguồn còn lại.
            failures.append(name)
            print(f"\nLỖI KIỂM TRA {name}: {error}")
            print(
                "Không tạo report mới cho nguồn này. "
                "Nếu có report cũ, đó vẫn là kết quả lần chạy trước."
            )

    if failures:
        print(
            "\nCác nguồn chưa kiểm tra xong: "
            + ", ".join(failures)
        )
        raise SystemExit(1)

    print("\nĐã tạo report cho cả ba nguồn.")


if __name__ == "__main__":
    main()