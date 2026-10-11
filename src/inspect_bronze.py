import json
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent.parent
BRONZE_DIR = PROJECT_DIR / "data" / "bronze"

import json
from pathlib import Path


def inspect_jsonl(path):
    stats = {
        "total_lines": 0,
        "blank_lines": 0,
        "invalid_json": 0,
        "not_object": 0,
        "valid_records": 0
    }

    with path.open("r", encoding="utf-8") as file:
        for line_number, line in enumerate(file, start=1):
            stats["total_lines"] += 1
            line = line.strip() #remove blank space
            if not line:
                stats["blank_lines"] += 1
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as error:
                stats["invalid_json"] += 1
                # Chỉ in tối đa 5 lỗi để tránh quá nhiều log
                if stats["invalid_json"] <= 5:
                    print(
                        f"{path.name}, dòng {line_number}: "
                        f"{error.msg}"
                    )
                continue
            if not isinstance(row, dict):
                stats["not_object"] += 1
                continue
            stats["valid_records"] += 1
    return stats

    