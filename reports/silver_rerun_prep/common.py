"""Dùng chung: DuckDB 1GB/1 luồng, view Silver đầy đủ cột cần cho mô phỏng (chỉ đọc). Chạy: PYTHONPATH=src:reports/silver_rerun_prep .venv-docker/bin/python reports/silver_rerun_prep/<script>.py"""
import sys, json
from pathlib import Path
import duckdb
sys.path.insert(0, "src")
import gold_load as g
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
SEED = 20261123
def connect():
    con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
    paths = ", ".join(g.sql_literal(Path(f).as_posix()) for f in g.select_silver_files(g.SILVER_DIR))
    con.execute(f"create view silver as select * from read_parquet([{paths}], union_by_name=true)")
    return con
