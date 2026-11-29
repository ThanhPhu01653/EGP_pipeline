"""Xuất ứng viên địa danh trần (chưa nằm trong luật) -> dia_danh_ung_vien.csv, cột `duyet` để trống cho chủ dự án (không áp vào luật).
Tiêu chí (như t2_manufacturer.py): key hãng một từ, là từ đầu của >= 5 key khác, chưa phải địa danh trần theo fx.is_bare_name.
Chạy: PYTHONPATH=src:reports/silver_rerun_prep .venv-docker/bin/python reports/silver_rerun_prep/dia_danh_ung_vien.py [thư_mục_silver]"""
import sys, csv, collections
from pathlib import Path
import duckdb
sys.path.insert(0, "src")
from equipment_normalization import identity_fixes as fx
silver = sys.argv[1] if len(sys.argv) > 1 else "data/silver/equipments"
OUT = Path(__file__).resolve().parent
con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
rows = con.execute(f"select manufacturer_key, count(*) from read_parquet('{silver}/**/*.parquet', union_by_name=true) where manufacturer_key is not null group by 1").fetchall()
key_rows = {k: c for k, c in rows}
first = collections.Counter(k.split()[0] for k in key_rows if k.split())
cand = [(k, c, first[k] - 1) for k, c in key_rows.items() if len(k.split()) == 1 and first[k] - 1 >= 5 and not fx.is_bare_name(k)]
cand.sort(key=lambda x: (-x[1], x[0]))
with open(OUT / "dia_danh_ung_vien.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f); w.writerow(["manufacturer_key", "so_dong", "so_key_bat_dau_bang_tu_nay", "duyet"])
    for k, c, n in cand: w.writerow([k, c, n, ""])
print(silver, len(cand), "key", sum(c for _, c, _ in cand), "dòng; 48 key đã có trong luật:", sum(1 for k in key_rows if fx.is_bare_name(k)))
