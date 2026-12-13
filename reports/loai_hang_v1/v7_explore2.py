"""Thăm dò v7 bước 2: so sánh hai cách tính trung vị của cặp (theo dòng / trung vị các trung vị sản phẩm): liệt kê các sản phẩm mà hai cách khác nhau."""
import gold_load as g
import loai_hang_gia as G
from v7_common import *

con = connect()
prods = products(con)
res6 = classify_all(catalog_from(git_config_dir("HEAD")), prods)
assigned = {k: v.ma_loai_hang for k, v in res6.items() if v.ma_loai_hang}
ps, pair_row, pair_prod = G.price_stats(con, assigned, "select comparison_key, base_unit, gia from clean")
mr = {m.comparison_key: m for m in G.find_mismatches(ps, pair_row, g.PRICE_OUTLIER_RATIO)}
mp = {m.comparison_key: m for m in G.find_mismatches(ps, pair_prod, g.PRICE_OUTLIER_RATIO)}
ns = {}
for k, ma, u, n, med in ps:
    ns.setdefault((ma, u), [0, 0])
    ns[(ma, u)][0] += 1
    ns[(ma, u)][1] += n
    if n >= 3:
        ns[(ma, u)].append(1)
for title, keys in (("CHỈ cách row (theo dòng)", sorted(set(mr) - set(mp))), ("CHỈ cách product", sorted(set(mp) - set(mr)))):
    print(f"\n=== {title}: {len(keys)}")
    for k in keys:
        m = mr.get(k) or mp.get(k)
        pr, pp = pair_row[(m.ma_loai_hang, m.base_unit)], pair_prod.get((m.ma_loai_hang, m.base_unit))
        name, hang, model, unit, nrow, ncl = prods[k]
        print(f"{m.ma_loai_hang}/{m.base_unit} | {name[:70]!r} | {hang[:20]} | sp={ns[(m.ma_loai_hang, m.base_unit)][0]} dòng sạch={ns[(m.ma_loai_hang, m.base_unit)][1]} | sp med={m.product_median:.0f} n={m.n_clean} | cặp row={pr:.0f} product={pp if pp is None else round(pp)} | tỷ số {'row' if k in mr else 'prod'}={m.ratio:.3f}")
