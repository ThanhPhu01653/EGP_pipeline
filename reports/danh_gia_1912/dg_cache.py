"""Dựng bộ nhớ đệm CHỈ ĐỌC cho Việc 3–5: logs/dg1912_cache.duckdb = bảng của logs/kt20_cache.duckdb (dựng 13/12 từ Gold 20261213_021701 qua kt20_cache.py)
+ cột bổ sung từ Silver 20261213_022504_307584 (quantity, identity_tier, comparison_key, unit_raw, specification) để tính lại cờ giá Tầng 3 trước ngày T.
Không ghi vào Gold, Silver, src, config, sql. Chạy: .venv-docker/bin/python reports/danh_gia_1912/dg_cache.py"""
from pathlib import Path
import duckdb
ROOT = Path(__file__).resolve().parents[2]
SRC, DST = ROOT / "logs/kt20_cache.duckdb", ROOT / "logs/dg1912_cache.duckdb"
if DST.exists(): DST.unlink()
con = duckdb.connect(str(DST)); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
con.execute(f"ATTACH '{SRC}' AS k (READ_ONLY)")
for t in ("fact", "sp", "lh", "tc"): con.execute(f"create table {t} as select * from k.{t}")
silver = (ROOT / "data/silver/equipments").as_posix() + "/**/*.parquet"
con.execute(f"""create table sv as select source_id, quantity::double quantity, identity_tier, comparison_key, unit_compare, unit_standard, unit_raw, published_date,
    equipment_name_raw name_raw, manufacturer_raw, model_raw, specification_raw, transform_run_id from read_parquet('{silver}')""")
con.execute("create table f2 as select f.*, s.quantity, s.identity_tier, s.comparison_key, s.unit_standard, s.unit_raw, lower(trim(s.unit_raw)) unit_raw_l, s.published_date from fact f join sv s using (source_id)")
for t in ("fact", "sp", "lh", "tc", "sv", "f2"): print(t, con.execute(f"select count(*) from {t}").fetchone()[0])
print(con.execute("select distinct transform_run_id from sv").fetchall(), con.execute("select max(ngay) from fact").fetchone())
