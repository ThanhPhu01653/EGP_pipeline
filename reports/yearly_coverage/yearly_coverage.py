"""Bảng theo năm published_date (chỉ đọc Silver). Chạy: cd /project && .venv-docker/bin/python reports/yearly_coverage/yearly_coverage.py"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
import csv, json
from pathlib import Path
import duckdb
ROOT = project_root(); OUT = ROOT / "reports" / "yearly_coverage"
con = duckdb.connect()
con.execute(f"create view s as select * from read_parquet('{Path(ROOT).as_posix()}/data/silver/equipments/**/*.parquet', union_by_name=true)")
runs = con.execute("select distinct transform_run_id from s").fetchall()
assert len(runs) == 1, runs   # đúng một lượt chạy Silver
UNIT = "unit_status in ('accepted','mapped','package_parsed','auto_corrected')"
ORI = "origin_status in ('accepted','mapped','auto_corrected','extracted_single')"
agg = f"""count(*) rows, count(distinct buyer_code) buyers, count(distinct equipment_name) items,
 count(distinct comparison_key) ckeys,
 100.0*avg(coalesce(unit_price>0,false)::int) pct_price, 100.0*avg(coalesce(identity_tier='identified',false)::int) pct_identified,
 100.0*avg(coalesce({ORI},false)::int) pct_origin, 100.0*avg(coalesce({UNIT},false)::int) pct_unit,
 min(published_date) dmin, max(published_date) dmax"""
rows = []
for (y,) in con.execute("select distinct year(published_date) from s order by 1").fetchall():
    rows.append((str(y),) + con.execute(f"select {agg} from s where year(published_date)={y}").fetchone())
rows.append(("2023-08..2024-01 (gộp, chồng lên các năm)",) + con.execute(f"select {agg} from s where published_date between date '2023-08-01' and date '2024-01-31'").fetchone())
rows.append(("TOÀN KỲ",) + con.execute(f"select {agg} from s").fetchone())
hdr = ["giai_doan","so_dong","so_don_vi_mua","so_mat_hang","so_comparison_key","pct_don_gia_duong","pct_identified","pct_xuat_xu_chuan_hoa","pct_don_vi_chuan_hoa","ngay_dang_min","ngay_dang_max"]
with open(OUT/"yearly_coverage.csv","w",newline="",encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(hdr)
    for r in rows: w.writerow([r[0],*r[1:5],*[round(x,2) for x in r[5:9]],r[9],r[10]])
tot_buyers = con.execute("select count(distinct buyer_code) from s").fetchone()[0]
# phép kiểm: dòng theo năm cộng lại = tổng
assert sum(r[1] for r in rows[:-2]) == rows[-1][1]
extra = {"tong_don_vi_mua_toan_ky": tot_buyers, "dong_buyer_code_null": con.execute("select count(*) from s where buyer_code is null").fetchone()[0],
 "dong_published_date_null": con.execute("select count(*) from s where published_date is null").fetchone()[0],
 "dong_equipment_name_null": con.execute("select count(*) from s where equipment_name is null").fetchone()[0],
 "run": runs[0][0]}
json.dump(extra, open(OUT/"summary.json","w"), ensure_ascii=False, indent=1)
print(extra)
for r in rows: print(r)
