"""Loại hàng (config mới) chỉ đọc: (1) số mục loại trừ (tu_loai_tru, mau_loai_tru) và bỏ riêng cột loại trừ của từng họ -> số sản phẩm/dòng đổi loại hàng;
(2) số sản phẩm/dòng bị chặn bởi từng từ phụ kiện. Dùng bảng prod/prod2 của data/work_loai_hang.duckdb (cùng Silver run mốc, build_display_table.py).
Ghi: LH_exclusions.csv, LH_accessory_words.csv, LH_summary.json."""
import csv
import json
import re

import duckdb

from audit_common import *
from loai_hang import default_catalog, norm, compile_spec, n_items

cat = default_catalog(ROOT)
con = duckdb.connect(str(ROOT / "data" / "work_loai_hang.duckdb"), read_only=True)
con.execute("SET memory_limit='1GB'")
con.execute("SET threads=1")
prods = con.execute("select p2.comparison_key, p2.ten_hien_thi, p.n_rows from prod2 p2 join prod p using (comparison_key) where p2.ten_hien_thi is not null").fetchall()
names = [(k, n, r) for k, n, r in prods]
base = {k: cat.classify(n).ma_loai_hang for k, n, _ in names}
nrows = {k: r for k, _, r in names}
print("sản phẩm:", len(names), "| gán:", sum(1 for v in base.values() if v))
fam_rows = list(csv.DictReader(open(ROOT / "config" / "loai_hang_rules.csv", encoding="utf-8-sig")))
axis_rows = list(csv.DictReader(open(ROOT / "config" / "loai_hang_truc.csv", encoding="utf-8-sig")))
out = []
for fam in cat.families:
    row = next(r for r in fam_rows if r["ma_ho"] == fam.code)
    n_exc = n_items(row["tu_loai_tru"])
    axis_exc = sum(n_items(a["mau_loai_tru"]) for a in axis_rows if a["ma_ho"] == fam.code)
    if not fam.exc:
        out.append((fam.code, fam.name, n_exc, axis_exc, 0, 0, row["nguon"]))
        continue
    saved = fam.exc
    fam.exc = []
    ch = [k for k, n, _ in names if fam.detect(norm(n)) and cat.classify(n).ma_loai_hang != base[k]]
    fam.exc = saved
    out.append((fam.code, fam.name, n_exc, axis_exc, len(ch), sum(nrows[k] for k in ch), row["nguon"]))
write_csv("LH_exclusions.csv", ["ma_ho", "ten_ho", "so_muc_tu_loai_tru", "so_muc_loai_tru_trong_truc", "so_san_pham_doi_neu_bo_tu_loai_tru", "so_dong_doi", "nguon_luat"], out)
# từ phụ kiện: bị chặn bao nhiêu sản phẩm
acc_rows = list(csv.DictReader(open(ROOT / "config" / "loai_hang_phu_kien.csv", encoding="utf-8-sig")))
acc = []
for r in acc_rows:
    w = norm(r["tu_dau_ten"])
    rx = re.compile(r"^" + re.escape(w).replace("\\ ", r"\s+") + r"(?![a-z0-9])")
    hit = [k for k, n, _ in names if rx.match(re.sub(r"^[^a-z0-9]+", "", norm(n)))]
    acc.append((r["tu_dau_ten"], len(hit), sum(nrows[k] for k in hit), r["ghi_chu"][:60]))
write_csv("LH_accessory_words.csv", ["tu_dau_ten", "so_san_pham_bat_dau_bang_tu_nay", "so_dong", "ghi_chu"], acc)
summary = {"so_ho": len(cat.families), "so_muc_tu_loai_tru_tong": sum(r[2] for r in out), "so_muc_loai_tru_truc_tong": sum(r[3] for r in out),
           "ho_co_tu_loai_tru": sum(1 for r in out if r[2] > 0), "ho_bo_loai_tru_thi_doi": sum(1 for r in out if r[4] > 0),
           "tong_dong_doi_neu_bo_het_loai_tru(tong_tung_ho)": sum(r[5] for r in out), "nguon_luat": {n: sum(1 for r in fam_rows if r["nguon"] == n) for n in {r["nguon"] for r in fam_rows}},
           "so_tu_phu_kien": len(acc_rows), "so_dong_bi_chan_boi_tu_phu_kien_tong(co_the_trung)": sum(r[2] for r in acc)}
json.dump(summary, open(OUT / "LH_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False, indent=1))
for r in sorted(out, key=lambda r: -r[5])[:8]:
    print(r)
