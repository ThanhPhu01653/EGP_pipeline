"""Dùng chung cho task loại hàng 23/11. DuckDB tối đa 1GB, 1 luồng. Bảng làm việc ở data/work_loai_hang.duckdb (data/ không commit).
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/<script>.py"""
import re, sys, unicodedata
from pathlib import Path
import duckdb
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
WORK = ROOT / "data" / "work_loai_hang.duckdb"
SILVER = ROOT / "data" / "silver" / "equipments"
SEED = 20261123

def connect(read_only=False):
    con = duckdb.connect(str(WORK), read_only=read_only)
    con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
    return con

from loai_hang import norm, item_regex   # dùng chung với src (một nguồn duy nhất)
