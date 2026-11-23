"""Đo từng cơ chế của loại hàng v3 trên bảng làm việc (chỉ đọc): độ phủ cùng tiêu chí với v2 (họ + trục, mọi đơn vị gốc, dòng identified), từng bước bật dần
v2 -> + mã Latin chỉ khớp từ không dấu -> + danh từ đầu -> + combo. Ghi v3_steps.csv và v3_step_changes_<bước>.csv (toàn bộ sản phẩm đổi kết quả của bước đó).
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/v3_steps.py"""
import csv
import re
import sys

import loai_hang as L
from common import *

con = connect(read_only=True)
prods = con.execute("select p.comparison_key, p2.ten_hien_thi, p.n_rows from prod p join prod2 p2 using(comparison_key)").fetchall()
tot_rows = con.execute("select sum(n_rows) from prod").fetchone()[0]
cfg = ROOT / "config"
_orig_latin = L._LATIN_ALT


def build(latin, heads, combos):
    L._LATIN_ALT = _orig_latin if latin else re.compile(r"(?!)")
    cat = L.load_catalog(cfg / "loai_hang_rules.csv", cfg / "loai_hang_truc.csv", cfg / "loai_hang_phu_kien.csv", cfg / "loai_hang_tu_mo_dau.csv",
                         cfg / "loai_hang_dau_danh_tu.csv", cfg / "loai_hang_tu_viet.csv")
    if not heads:
        cat.heads = {}
    if not combos:
        cat.all_heads = frozenset()
    return cat


STEPS = [("v2 (không cơ chế mới)", False, False, False), ("+ mã Latin chỉ khớp từ không dấu", True, False, False), ("+ danh từ đầu", True, True, False), ("+ combo", True, True, True)]
res = {}
for name, lat, hd, cb in STEPS:
    cat = build(lat, hd, cb)
    res[name] = {k: cat.classify(n or "") for k, n, _ in prods}
rows_of = {k: nr for k, _, nr in prods}
names = {k: n for k, n, _ in prods}
out = []
prev = None
for name, *_ in STEPS:
    r = res[name]
    asg = [k for k, v in r.items() if v.ma_loai_hang]
    rows = sum(rows_of[k] for k in asg)
    d = ""
    if prev is not None:
        pr = res[prev]
        ch = [(k, pr[k].ma_loai_hang, r[k].ma_loai_hang, r[k].ly_do) for k in r if pr[k].ma_loai_hang != r[k].ma_loai_hang]
        fn = OUT / f"v3_step_changes_{STEPS.index(next(s for s in STEPS if s[0] == name))}.csv"
        with open(fn, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, lineterminator="\r\n")
            w.writerow(["comparison_key", "ten_hien_thi", "so_dong", "loai_hang_truoc", "loai_hang_sau", "ly_do_khong_gan"])
            for k, a, b, why in sorted(ch, key=lambda x: -rows_of[x[0]]):
                w.writerow([k, names[k][:150], rows_of[k], a or "", b or "", why or ""])
        d = f"{len(ch)} sản phẩm đổi ({sum(rows_of[k] for k, *_ in ch)} dòng)"
    out.append((name, len(asg), rows, round(100 * rows / tot_rows, 2), d))
    print(f"{name}: {len(asg):,} sản phẩm, {rows:,} dòng identified = {100*rows/tot_rows:.2f}% | {d}")
    prev = name
with open(OUT / "v3_steps.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["buoc", "san_pham_duoc_gan", "dong_identified_duoc_gan", "phu_dong_identified_%", "doi_so_voi_buoc_truoc"])
    w.writerows(out)
