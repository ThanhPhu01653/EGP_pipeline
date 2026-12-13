"""Thăm dò v7 bước 7: độ tin cậy của trung vị cặp ở các cặp bị luật 1 tác động: số sản phẩm đủ 3 dòng sạch, phần dòng sạch của sản phẩm lớn nhất; hai cách tính khác nhau ở đâu."""
import collections

import gold_load as g
import loai_hang_gia as G
from v7_common import *

con = connect()
prods = products(con)
L.FEATURES["khop_dai_nhat"] = True
resD = classify_all(L.default_catalog(ROOT), prods)
assigned = {k: v.ma_loai_hang for k, v in resD.items() if v.ma_loai_hang}
ps, pair_row, pair_prod = G.price_stats(con, assigned, "select comparison_key, base_unit, gia from clean")
by_pair = collections.defaultdict(list)
for k, ma, u, n, med in ps:
    by_pair[(ma, u)].append((n, k))
mr = {m.comparison_key for m in G.find_mismatches(ps, pair_row, g.PRICE_OUTLIER_RATIO)}
mp = {m.comparison_key for m in G.find_mismatches(ps, pair_prod, g.PRICE_OUTLIER_RATIO)}
rows = []
for (ma, u), lst in by_pair.items():
    flagged_r = [k for n, k in lst if k in mr]
    flagged_p = [k for n, k in lst if k in mp]
    if not (flagged_r or flagged_p):
        continue
    tot = sum(n for n, _ in lst)
    top = max(n for n, _ in lst)
    qual = sum(1 for n, _ in lst if n >= 3)
    rows.append((ma, u, len(lst), qual, tot, round(100 * top / tot), len(flagged_r), len(flagged_p)))
rows.sort(key=lambda r: -(r[6] + r[7]))
print("cặp bị tác động:", len(rows), "| (loại hàng, đơn vị, sản phẩm, sản phẩm >=3 dòng sạch, dòng sạch, % dòng của sản phẩm lớn nhất, bị loại theo row, bị loại theo product)")
for r in rows:
    print(r)
print("cặp mà sản phẩm lớn nhất > 50% dòng sạch:", sum(1 for r in rows if r[5] > 50), "/", len(rows))
print("cặp có <= 2 sản phẩm đủ 3 dòng sạch:", sum(1 for r in rows if r[3] <= 2), "/", len(rows))
print("sản phẩm bị loại ở cặp có <= 2 sản phẩm đủ 3 dòng sạch: row", sum(r[6] for r in rows if r[3] <= 2), "product", sum(r[7] for r in rows if r[3] <= 2))
print("sản phẩm bị loại ở cặp mà sản phẩm lớn nhất > 50%: row", sum(r[6] for r in rows if r[5] > 50), "product", sum(r[7] for r in rows if r[5] > 50))
# Q: sản phẩm có tên hiển thị 'gỗ' trong model nhưng không có trong tên, đang ở DE-LUOI v6
n_model, rows_model = 0, 0
for k, (name, hang, model, unit, nrow, ncl) in prods.items():
    if "gỗ" in (model or "").lower() and "gỗ" not in (name or "").lower() and ("đè lưỡi" in (name or "").lower()):
        n_model += 1
        rows_model += nrow
print("DE-LUOI: sản phẩm có 'gỗ' ở model nhưng không ở tên:", n_model, "sản phẩm,", rows_model, "dòng")
