"""Đo chỉ đọc: donGia vs donGiaDuThau trên toàn bộ Bronze thiết bị.

Chạy: cd /project && .venv-docker/bin/python reports/bronze_price_fields/check_price_fields.py
Ghi:  reports/bronze_price_fields/check_price_fields_output.json

Định nghĩa "có giá trị": trường tồn tại, không null, không phải chuỗi rỗng/chỉ khoảng trắng.
So sánh khi có cả hai: cả hai đọc thành Decimal (số hoặc chuỗi số) rồi so bằng nhau;
nếu một bên không đọc được thành số thì so chuỗi đã strip. Không sửa/ghi Bronze.
Đọc theo thư mục data/bronze/equipments (không dùng checkpoint) từng dòng, không nạp cả file.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
import json
from collections import Counter
from decimal import Decimal, InvalidOperation
from pathlib import Path

ROOT = project_root()
BRONZE = ROOT / "data" / "bronze" / "equipments"
OUT = ROOT / "reports" / "bronze_price_fields" / "check_price_fields_output.json"
EXAMPLE_LIMIT = 10


def has_value(row, field):
    if field not in row:
        return False
    value = row[field]
    return not (value is None or (isinstance(value, str) and not value.strip()))


def as_decimal(value):
    if isinstance(value, bool):
        return None
    try:
        return Decimal(str(value).strip())
    except InvalidOperation:
        return None


def same_value(a, b):
    da, db = as_decimal(a), as_decimal(b)
    if da is not None and db is not None:
        return da == db
    return str(a).strip() == str(b).strip()


def main():
    files = sorted(BRONZE.rglob("*.jsonl"))
    combos = Counter()
    absent_vs_null = Counter()
    both_equal = both_diff = 0
    examples = []
    total = invalid = 0
    for path in files:
        with path.open("r", encoding="utf-8-sig") as stream:
            for line_number, line in enumerate(stream, 1):
                if not line.strip():
                    continue
                try:
                    row = json.loads(line, parse_float=Decimal)
                except json.JSONDecodeError:
                    invalid += 1
                    continue
                if not isinstance(row, dict):
                    invalid += 1
                    continue
                total += 1
                a, b = has_value(row, "donGia"), has_value(row, "donGiaDuThau")
                combos[f"donGia={'co' if a else 'khong'};donGiaDuThau={'co' if b else 'khong'}"] += 1
                for field in ("donGia", "donGiaDuThau"):
                    if field not in row:
                        absent_vs_null[f"{field}.vang_han"] += 1
                    elif row[field] is None:
                        absent_vs_null[f"{field}.null"] += 1
                if a and b:
                    if same_value(row["donGia"], row["donGiaDuThau"]):
                        both_equal += 1
                    else:
                        both_diff += 1
                        if len(examples) < EXAMPLE_LIMIT:
                            examples.append({
                                "file": str(path.relative_to(ROOT)), "line": line_number,
                                "donGia": str(row["donGia"]), "donGiaDuThau": str(row["donGiaDuThau"]),
                            })
    result = {
        "files": len(files), "valid_rows": total, "invalid_rows": invalid,
        "combinations": dict(sorted(combos.items())),
        "both_present_equal": both_equal, "both_present_different": both_diff,
        "different_examples": examples,
        "absent_vs_null": dict(sorted(absent_vs_null.items())),
        "definition": "co = truong ton tai, khong null, khong rong/khoang trang",
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
