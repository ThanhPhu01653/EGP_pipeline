"""Dựng bảng làm việc cho việc đo lại 11/12 trong data/work_loai_hang_1112.duckdb (data/ không commit) từ Silver đóng băng.
Dùng lại nguyên reports/loai_hang_v1/v7_build_work.py (chỉ đổi đường dẫn đầu ra), không viết lại luật. Chỉ đọc Silver.
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/danh_gia_1912/do_lai_1112_dung_bang.py"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports" / "loai_hang_v1")]
import v7_build_work as B   # noqa: E402

B.WORK = ROOT / "data" / "work_loai_hang_1112.duckdb"
B.main()
