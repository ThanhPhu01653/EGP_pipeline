"""Thăm dò v7 bước 3 (luật 2): tần suất từ trong tên sản phẩm của Silver hiện hành, theo số sản phẩm và số HỌ hàng (v6) mà từ xuất hiện.
Mục đích: tìm cách SINH danh sách 'từ chung' theo tần suất mà không nuốt mất thuộc tính thật (gỗ)."""
import collections
import re
import unicodedata

from v7_common import *

con = connect()
prods = products(con)
res6 = classify_all(catalog_from(git_config_dir("HEAD")), prods)
cnt_sp = collections.Counter()
ho_of = collections.defaultdict(set)
for k, (name, *_rest) in prods.items():
    ws = set(re.findall(r"[^\W_]+", unicodedata.normalize("NFC", (name or "").lower())))
    r = res6[k]
    for w in ws:
        cnt_sp[w] += 1
        if r.ma_ho:
            ho_of[w].add(r.ma_ho)
for w in ["gỗ", "inox", "nhựa", "máy", "tay", "xe", "cho", "lấy", "máu", "khí", "kim", "bộ", "kết", "hợp", "thở", "cầu", "đẩy", "bun", "rh", "hóa", "đa", "số", "viêm", "gan", "silicone", "thép", "cao", "su", "latex", "vô", "trùng", "sơ", "sinh", "người", "lớn", "trẻ", "em", "nylon", "cotton"]:
    print(f"{w:10} sản phẩm={cnt_sp.get(w, 0):6} họ={len(ho_of.get(w, ()))}")
print("tổng sản phẩm:", len(prods), "| sản phẩm có họ:", sum(1 for v in res6.values() if v.ma_ho))
