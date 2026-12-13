"""Thăm dò v7 bước 8: cơ chế 'khớp cụm dài nhất' đứng riêng (cấu hình v6, chỉ bật công tắc khop_dai_nhat): bao nhiêu sản phẩm đổi so với v6 và đổi thế nào."""
import collections

from v7_common import *

con = connect()
prods = products(con)
cat = catalog_from(git_config_dir("38ad878"))
L.FEATURES["khop_dai_nhat"] = False
a = classify_all(cat, prods)
L.FEATURES["khop_dai_nhat"] = True
k = classify_all(cat, prods)
diff = [x for x in prods if a[x].ma_loai_hang != k[x].ma_loai_hang]
print("sản phẩm đổi khi chỉ bật khớp cụm dài nhất (cấu hình v6):", len(diff), "| dòng:", sum(prods[x][4] for x in diff))
for x in sorted(diff, key=lambda x: -prods[x][4])[:20]:
    print("  ", prods[x][0][:70], "|", a[x].ma_loai_hang or a[x].ly_do, "->", k[x].ma_loai_hang or k[x].ly_do)
