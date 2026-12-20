"""Đo lại case study model KR trên Silver đóng băng (chỉ đọc). Cùng định nghĩa với docs/report_facts.md mục "Định danh — case study KR":
model_match_key = 'kr'; số giá trị manufacturer_raw khác nhau -> số khóa hãng (manufacturer_key, hãng accepted) -> comparison_key kèm số dòng.
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/danh_gia_1912/do_lai_1112_b.py  (DuckDB 1GB, 1 luồng). Ghi so_do_lai_1112_b.json"""
import json
import sys
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
import gold_load as g   # noqa: E402

OUT = Path(__file__).resolve().parent
con = duckdb.connect()
con.execute("SET memory_limit='1GB'")
con.execute("SET threads=1")
files = g.select_silver_files(g.SILVER_DIR)
paths = ", ".join(g.sql_literal(Path(f).as_posix()) for f in files)
con.execute(f"create view s as select manufacturer_raw, manufacturer_key, manufacturer_status, model_match_key, comparison_key, identity_tier, transform_run_id from read_parquet([{paths}], union_by_name=true)")
runs = [r[0] for r in con.execute("select distinct transform_run_id from s").fetchall()]
n_all = con.execute("select count(*) from s").fetchone()[0]
n_kr, n_raw = con.execute("select count(*), count(distinct manufacturer_raw) from s where model_match_key = 'kr'").fetchone()
n_key = con.execute("select count(distinct manufacturer_key) from s where model_match_key = 'kr' and manufacturer_status = 'accepted' and manufacturer_key is not null").fetchone()[0]
n_raw_acc = con.execute("select count(distinct manufacturer_raw) from s where model_match_key = 'kr' and manufacturer_status = 'accepted' and manufacturer_key is not null").fetchone()[0]
keys = con.execute("select comparison_key, count(*) from s where model_match_key = 'kr' and comparison_key is not null group by 1 order by 2 desc, 1").fetchall()
n_ident = con.execute("select count(*) from s where model_match_key = 'kr' and identity_tier = 'identified'").fetchone()[0]
res = {"silver_run": runs, "files": len(files), "silver_rows": n_all, "kr_rows": n_kr, "kr_rows_identified": n_ident, "manufacturer_raw_all_kr_rows": n_raw,
       "manufacturer_raw_accepted": n_raw_acc, "manufacturer_keys_accepted": n_key, "comparison_keys": [[k, n] for k, n in keys]}
(OUT / "so_do_lai_1112_b.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(res, ensure_ascii=False, indent=1))
