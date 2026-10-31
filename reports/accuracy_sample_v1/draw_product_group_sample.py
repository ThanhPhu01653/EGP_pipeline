"""Rút mẫu kiểm tra NHÓM HÀNG (60 dòng) từ Silver hiện tại: 20 nguồn hs, 25 keyword, 15 key_majority. Chỉ đọc Silver.
Seed cố định 20261031; ứng viên sắp theo source_id trước khi rút. Mỗi dòng gồm tên thiết bị đã làm sạch, maHs gốc, nhóm cấp 1/2, nguồn;
cột nhom_dung (Đ/S/?) và ghi_chu để trống cho người soát. Tiêu chí: nhóm cấp 2 đúng với tên thiết bị.
Chạy: cd /project && .venv-docker/bin/python reports/accuracy_sample_v1/draw_product_group_sample.py
(Rút trên Silver MỚI sau lần chạy cuối; KHÔNG chạy lại draw_sample.py vì sẽ ghi đè sample_to_review.csv đang soát.)"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
SILVER_GLOB = (project_root() / "data/silver/equipments/**/*.parquet").as_posix()
import csv, json, random
from pathlib import Path
import duckdb
SEED = 20261031
OUT = project_root() / "reports/accuracy_sample_v1"
STRATA = [("hs", 20), ("keyword", 25), ("key_majority", 15)]
con = duckdb.connect()
con.execute(f"create view s as select * from read_parquet('{SILVER_GLOB}', union_by_name=true)")
n_run, run = con.execute("select count(distinct transform_run_id), min(transform_run_id) from s").fetchone(); assert n_run == 1
rng = random.Random(SEED); rows = []; pools = {}
for source, n in STRATA:
    ids = [r[0] for r in con.execute("select source_id from s where product_group_source=? order by source_id", [source]).fetchall()]
    pools[source] = len(ids)
    pick = rng.sample(ids, n)
    con.execute("create or replace temp table p(source_id varchar)"); con.executemany("insert into p values (?)", [(i,) for i in pick])
    rows += con.execute("""select source_id, equipment_name, hs_code_raw, product_group_l1, product_group_l2, product_group_source
       from s join p using (source_id) order by source_id""").fetchall()
with open(OUT / "product_group_sample.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.writer(f); w.writerow(["id", "tenThietBi", "maHs", "product_group_l1", "product_group_l2", "product_group_source", "nhom_dung", "ghi_chu"])
    for r in rows: w.writerow([r[0], r[1], r[2] or "", r[3], r[4], r[5], "", ""])
json.dump({"seed": SEED, "run": run, "pool_size": pools, "drawn": dict(STRATA), "total": len(rows)}, open(OUT / "product_group_sample_summary.json", "w"), indent=1)
print(pools, len(rows))
