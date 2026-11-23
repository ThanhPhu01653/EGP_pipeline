"""Dùng chung cho kiểm kê luật (CHỈ ĐỌC): kết nối DuckDB (1GB, 1 luồng) trên Silver run mốc, nạp các bảng giá trị phân biệt vào bộ nhớ.
Chạy script con: PYTHONPATH=src:reports/rules_audit_v1/scripts .venv-docker/bin/python reports/rules_audit_v1/scripts/<file>.py"""
import json
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "reports" / "rules_audit_v1"
SILVER = ROOT / "data" / "silver" / "equipments"
RUN = "20261123_125221_299319"
sys.path.insert(0, str(ROOT / "src"))


def connect():
    con = duckdb.connect()
    con.execute("SET memory_limit='1GB'")
    con.execute("SET threads=1")
    con.execute(f"create or replace view s as select * from read_parquet('{SILVER.as_posix()}/**/*.parquet', union_by_name=true)")
    runs = con.execute("select list(distinct transform_run_id) from s").fetchone()[0]
    assert runs == [RUN], f"Silver không phải run mốc: {runs}"
    return con


def distinct_counts(con, column, where="true"):
    """{giá trị: (số dòng, số dòng identified)} của một cột Silver."""
    rows = con.execute(f"""select {column}, count(*), count(*) filter (where identity_tier='identified')
                           from s where {where} and {column} is not null group by 1""").fetchall()
    return {r[0]: (r[1], r[2]) for r in rows}


def read_json(path):
    return json.loads(Path(path).read_bytes().decode("utf-8-sig"))


def write_csv(name, header, rows):
    import csv
    with open(OUT / name, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print(f"{name}: {len(rows)} dòng")
