"""Dùng chung cho pha 2: kết nối DuckDB (1GB, 1 luồng) trên Silver run MỐC (bản sao data/silver_baseline_20261123_125221_299319) hoặc Silver mới.
PYTHONPATH=src:reports/rules_phase2 .venv-docker/bin/python reports/rules_phase2/<file>.py"""
import csv
import json
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "rules_phase2"
BASE_RUN = "20261123_125221_299319"
BASE_DIR = ROOT / "data" / f"silver_baseline_{BASE_RUN}" / "equipments"
NEW_DIR = ROOT / "data" / "silver" / "equipments"
sys.path.insert(0, str(ROOT / "src"))


def connect(directory=BASE_DIR, run=BASE_RUN, view="s"):
    con = duckdb.connect()
    con.execute("SET memory_limit='1GB'")
    con.execute("SET threads=1")
    con.execute(f"create or replace view {view} as select * from read_parquet('{Path(directory).as_posix()}/**/*.parquet', union_by_name=true)")
    if run:
        runs = con.execute(f"select list(distinct transform_run_id) from {view}").fetchone()[0]
        assert runs == [run], f"Silver không phải run {run}: {runs}"
    return con


def write_csv(name, header, rows):
    with open(OUT / name, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(header)
        w.writerows(rows)
    print(f"{name}: {len(rows)} dòng", flush=True)


def read_csv(path):
    return list(csv.DictReader(open(path, encoding="utf-8-sig", newline="")))
