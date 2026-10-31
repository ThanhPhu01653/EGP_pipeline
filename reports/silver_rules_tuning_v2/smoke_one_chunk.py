"""Smoke test Silver: chạy 1 chunk vào thư mục tạm (không đụng data/silver, reports/silver).

Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python reports/silver_rules_tuning_v2/smoke_one_chunk.py
"""
import tempfile, sys
from pathlib import Path

import equipments_silver as silver

TMP = Path(tempfile.gettempdir()) / "smoke_v2"
silver.PROCESS_ALL_CHUNKS = False
silver.TRIAL_CHUNK_KEY = "2025-01-17_2025-01-24"
silver.SILVER_DIR = TMP / "silver"
silver.REPORT_DIR = TMP / "reports"
silver.LOG_DIR = TMP / "logs"
silver.CSV_PATH = TMP / "equipments.csv"
silver.REPORT_DIR.mkdir(parents=True, exist_ok=True)
silver.main()
