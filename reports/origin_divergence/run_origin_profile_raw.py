# -*- coding: utf-8 -*-
"""Chạy lại profile xuất xứ với đầu vào origin_raw (giữ xuống dòng), như Silver.

Vì profile luôn tạo lại bảng tần suất từ Parquet trước khi đánh giá rules,
không thể chỉ tái sử dụng bảng tần suất đã mất xuống dòng. Luồng này:
  1. profile_text_field(paths, "origin_raw")  -> tần suất giữ nguyên \r\n
  2. read_origin_frequency()                  -> weights
  3. evaluate_origin_rules()                  -> tương tự luồng main() gốc,
     dùng cùng normalize_origin + cùng config với Silver.

Chỉ chạy phần xuất xứ (không đơn vị tính, không đóng gói). Mọi logic
đánh giá được gọi qua equipments_profile, không copy code.
"""
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(PROJECT / "src"))

import equipments_profile as profile  # noqa: E402
from equipment_normalization import origins as origin_normalization  # noqa: E402


def main():
    # R#4: giữ logging đầy đủ (setup_logging ghi ra logs/profile_equipment_*.log).
    profile.setup_logging()
    origin_normalization.load_rules()

    paths = sorted(profile.SILVER_DIR.rglob("*.parquet"))
    if not paths:
        raise FileNotFoundError(f"Không tìm thấy Parquet trong {profile.SILVER_DIR}")
    profile.logger.info(
        "Bắt đầu chạy lại profile xuất xứ với đầu vào origin_raw | số file=%s",
        len(paths),
    )

    # R#2: Tạo lại tần suất từ origin_raw (giữ \r\n).
    origin_path = profile.profile_text_field(paths, "origin_raw")

    counts, total_rows, missing_rows = profile.read_origin_frequency(origin_path)

    profile.logger.info(
        "origin_raw | Tổng=%s | Cách ghi khác nhau=%s | Thiếu=%s",
        total_rows,
        len(counts),
        missing_rows,
    )
    if sum(counts.values()) + missing_rows != total_rows:
        raise ValueError(
            f"Không khớp: sum(counts) + missing != total | "
            f"sum={sum(counts.values())} missing={missing_rows} total={total_rows}"
        )
    profile.logger.info(
        "Tổng khớp: sum(counts)=%s + missing=%s == total=%s",
        sum(counts.values()), missing_rows, total_rows,
    )

    # R#3: cùng normalize_origin + cùng config với Silver (load_rules() đã nạp
    # config/origin_rules.json hiện hành). R#5: chạy đánh giá để tạo báo cáo mới.
    profile.evaluate_origin_rules(counts, missing_rows, total_rows)


if __name__ == "__main__":
    main()
