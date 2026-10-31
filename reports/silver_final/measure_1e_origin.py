"""Đo mục 1e: số dòng đổi origin do quy tắc nhãn không gán khi 'nước/nước khác' (so với Silver run 20261031_112520_812384)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
SILVER_GLOB = (project_root() / "data/silver/equipments/**/*.parquet").as_posix()
import sys, csv, json
import duckdb
from equipment_normalization import origins as o
o.load_rules()
con = duckdb.connect()
con.execute(f"create view s as select * from read_parquet('{SILVER_GLOB}', union_by_name=true)")
rows = con.execute("select origin_raw, origin_standard, origin_status, origin_rule, count(*) n from s where origin_rule='origin_labeled_v1' group by 1,2,3,4").fetchall()
ch = []
for raw, std, st, rule, n in rows:
    r = o.normalize_origin(raw)
    if (r["origin_standard"], r["origin_status"]) != (std, st): ch.append((n, raw, std, st, r["origin_standard"], r["origin_status"], r["origin_rule"]))
ch.sort(reverse=True)
res = {"gia_tri_labeled_duoc_do": len(rows), "dong_labeled_duoc_do": sum(r[4] for r in rows), "gia_tri_doi": len(ch), "dong_doi": sum(c[0] for c in ch)}
res["chuyen_trang_thai"] = {}
for c in ch: k = f"{c[3]}->{c[5]}"; res["chuyen_trang_thai"][k] = res["chuyen_trang_thai"].get(k, 0) + c[0]
print(json.dumps(res, ensure_ascii=False, indent=1))
for c in ch[:15]: print(c)
with open(project_root() / "reports/silver_final/1e_gia_tri_doi.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["so_dong", "origin_raw", "std_cu", "status_cu", "std_moi", "status_moi", "rule_moi"]); w.writerows(ch)
