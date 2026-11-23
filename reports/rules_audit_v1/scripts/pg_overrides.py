"""Nhóm hàng (chỉ đọc): đếm số dòng đi qua từng nhánh ngoại lệ của hs_group (hs6, hs4, hs4_conditional, +phu_luc_01, +n09, +n01) và các nguồn nhóm khác,
bằng cách chạy lại product_groups.classify_row trên (equipment_name, hs_code_raw) phân biệt và so với product_group_source trong Silver (tái hiện).
Ngoại lệ +n09/+n01/+phu_luc_01: bỏ ngoại lệ thì nhóm trở về nhóm HS nên số dòng ở nhánh = số dòng đổi nhóm (chính xác, trước bước đa số theo key).
Ghi PG_branches.csv, PG_summary.json."""
import json
from collections import Counter

from audit_common import *
from equipment_normalization import product_groups as pg

con = connect()
pg.load_rules()
rows = con.execute("select equipment_name, hs_code_raw, any_value(product_group_source), count(*) from s group by 1, 2").fetchall()
tally = Counter()
src_check = Counter()
bad = 0
for name, hs, src, n in rows:
    r = pg.classify_row(name, hs)
    if r["product_group_source"] != src and src != "key_majority":
        bad += n
    d = r["product_group_detail"] or ""
    branch = r["product_group_source"] if r["product_group_source"] != "hs" else "hs:" + (d if d in ("hs6", "hs4", "hs4_conditional") else ("hs" + d[d.index("+"):] if "+" in d else d))
    tally[branch] += n
print("dòng không tái hiện nguồn nhóm (không tính key_majority):", bad)
write_csv("PG_branches.csv", ["nhanh", "so_dong"], sorted(tally.items(), key=lambda kv: -kv[1]))
json.dump({"khong_tai_hien": bad, "nhanh": dict(tally), "tong": sum(tally.values())}, open(OUT / "PG_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(dict(tally))
