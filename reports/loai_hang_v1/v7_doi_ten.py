"""Đếm loại hàng đổi TÊN (mã giữ nguyên) giữa v6 và v7 trên các sản phẩm của Silver hiện hành: để Power BI/báo cáo biết bao nhiêu tên loại hàng thay đổi."""
import collections

from v7_common import *

con = connect()
prods = products(con)
L.FEATURES["khop_dai_nhat"] = False
a = classify_all(catalog_from(git_config_dir("38ad878")), prods)
L.FEATURES["khop_dai_nhat"] = True
d = classify_all(L.default_catalog(ROOT), prods)
name_a = {v.ma_loai_hang: v.ten_loai_hang for v in a.values() if v.ma_loai_hang}
name_d = {v.ma_loai_hang: v.ten_loai_hang for v in d.values() if v.ma_loai_hang}
renamed = {c: (name_a[c], name_d[c]) for c in name_a if c in name_d and name_a[c] != name_d[c]}
print("loại hàng v6:", len(name_a), "| v7 (trước luật 1):", len(name_d), "| mã có ở cả hai:", len(set(name_a) & set(name_d)), "| ĐỔI TÊN (mã giữ nguyên):", len(renamed))
fam = collections.Counter(c.split(".")[0] for c in renamed)
print(dict(fam))
for c, (x, y) in sorted(renamed.items())[:60]:
    print("  ", c, "|", x, "->", y)
print("mã mới:", sorted(set(name_d) - set(name_a)), "| mã hết:", sorted(set(name_a) - set(name_d)))
