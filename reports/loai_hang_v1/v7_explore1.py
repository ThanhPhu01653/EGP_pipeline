"""Thăm dò v7 bước 1: độ phủ v6 trên Silver hiện hành (mốc so sánh) và luật lệch giá (luật 1) theo hai cách tính trung vị của cặp.
In ra màn hình, không ghi file báo cáo (số chính thức do v7_evaluate.py ghi)."""
import collections
import sys

import gold_load as g
import loai_hang_gia as G
from v7_common import *

con = connect()
prods = products(con)
v6 = catalog_from(git_config_dir("HEAD"))
res6 = classify_all(v6, prods)
n, rows, pct = cover(res6, prods)
print(f"v6 trên Silver hiện hành: {n:,} sản phẩm có loại hàng, {rows:,}/{sum(r[4] for r in prods.values()):,} dòng identified = {pct:.4f}%; loại hàng: {len({v.ma_loai_hang for v in res6.values() if v.ma_loai_hang})}")

assigned = {k: v.ma_loai_hang for k, v in res6.items() if v.ma_loai_hang}
clean_sql = "select comparison_key, base_unit, gia from clean"
products_stats, pair_row, pair_prod = G.price_stats(con, assigned, clean_sql)
print("sản phẩm có >= 3 dòng sạch:", sum(1 for p in products_stats if p[3] >= 3), "| cặp:", len(pair_row))
for method, pm in (("row", pair_row), ("product", pair_prod)):
    mm = G.find_mismatches(products_stats, pm, g.PRICE_OUTLIER_RATIO)
    by = collections.defaultdict(lambda: [0, 0])
    for m in mm:
        by[(m.ma_loai_hang, m.base_unit)][0] += 1
        by[(m.ma_loai_hang, m.base_unit)][1] += prods[m.comparison_key][4]
    tot_rows = sum(prods[m.comparison_key][4] for m in mm)
    print(f"\n== cách {method}: {len(mm)} sản phẩm bị loại ({tot_rows:,} dòng identified, {100 * tot_rows / sum(r[4] for r in prods.values()):.4f}%), {len(by)} cặp (loại hàng, đơn vị), {len({k[0] for k in by})} loại hàng")
    for (ma, u), (a, b) in sorted(by.items(), key=lambda kv: -kv[1][0])[:25]:
        print(f"   {ma} / {u}: {a} sản phẩm, {b} dòng")
    if method == "row":
        mm_row = {m.comparison_key for m in mm}
    else:
        mm_prod = {m.comparison_key for m in mm}
print("\nchỉ ở cách row:", len(mm_row - mm_prod), "| chỉ ở cách product:", len(mm_prod - mm_row), "| chung:", len(mm_row & mm_prod))
print("\nĐè lưỡi (DE-LUOI):")
for p in products_stats:
    if p[1] == "DE-LUOI":
        pass
print({k: v for k, v in pair_row.items() if k[0] == "DE-LUOI"}, {k: v for k, v in pair_prod.items() if k[0] == "DE-LUOI"})
for m in G.find_mismatches(products_stats, pair_row, g.PRICE_OUTLIER_RATIO):
    if m.ma_loai_hang == "DE-LUOI":
        print("  row:", prods[m.comparison_key][:3], m.n_clean, round(m.product_median), round(m.pair_median, 1), round(m.ratio, 1))
for m in G.find_mismatches(products_stats, pair_prod, g.PRICE_OUTLIER_RATIO):
    if m.ma_loai_hang == "DE-LUOI":
        print("  product:", prods[m.comparison_key][:3], m.n_clean, round(m.product_median), round(m.pair_median, 1), round(m.ratio, 1))
