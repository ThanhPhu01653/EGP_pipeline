"""Thăm dò v7 bước 4 (luật 2): phân bố số họ mà một từ xuất hiện (từ có >= 20 sản phẩm), và các từ còn lại khi dùng K khác nhau."""
import collections
import re
import sys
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
big = [w for w, c in cnt_sp.items() if c >= 20]
hist = collections.Counter(min(len(ho_of.get(w, ())), 40) for w in big)
print("từ >= 20 sản phẩm:", len(big))
for h in sorted(hist):
    ex = sorted((w for w in big if min(len(ho_of.get(w, ())), 40) == h), key=lambda w: -cnt_sp[w])[:8]
    print(f"  {h:2d} họ: {hist[h]} từ", "" if h > 8 else "  vd " + ", ".join(ex))
