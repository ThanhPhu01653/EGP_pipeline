"""Thăm dò v7 bước 5 (luật 2): thử bộ lọc token 'tên hứa mà luật không đòi' với các ngưỡng K (số họ) khác nhau cho danh sách từ chung."""
import collections
import csv
import re
import sys
import unicodedata

from loai_hang import norm
from v7_common import *

con = connect()
prods = products(con)
res6 = classify_all(catalog_from(git_config_dir("HEAD")), prods)
cnt_sp = collections.Counter()
ho_of = collections.defaultdict(set)
for k, (name, *_rest) in prods.items():
    for w in set(re.findall(r"[^\W_]+", unicodedata.normalize("NFC", (name or "").lower()))):
        cnt_sp[w] += 1
        if res6[k].ma_ho:
            ho_of[w].add(res6[k].ma_ho)
tok = lambda s: set(re.findall(r"[a-z0-9]+", norm(s)))
rules, truc = rd(CFG / "loai_hang_rules.csv"), rd(CFG / "loai_hang_truc.csv")
heads = rd(CFG / "loai_hang_dau_danh_tu.csv")
groups = rd(CFG / "loai_hang_nhom_dau_danh_tu.csv")
pho = {norm(r["tu"]) for r in rd(CFG / "loai_hang_tu_pho_bien.csv")}
by_ho_head = collections.defaultdict(set)
for r in heads:
    if (r.get("cho_phep") or "").strip() == "1":
        by_ho_head[r["ma_ho"]] |= tok(r["dau_danh_tu"])
grp = collections.defaultdict(set)
for r in groups:
    grp[r["nhom"]] |= tok(r["dau_danh_tu"])
for K in (5, 8, 10, 12):
    common = {norm(w) for w, c in cnt_sp.items() if c >= 10 and len(ho_of.get(w, ())) >= K}
    out = []
    for h in rules:
        ho = h["ma_ho"]
        req = tok(h["tu_bat_buoc"]) | by_ho_head[ho]
        for g_ in (h.get("nhom_dau_danh_tu") or "").split(";"):
            req |= grp.get(g_.strip(), set())
        axes = [r for r in truc if r["ma_ho"] == ho]
        allpat = set().union(*[tok(r["mau_nhan_dien"]) for r in axes]) if axes else set()
        left = tok(h["ten_ho"]) - req - allpat - common
        if left:
            out.append((ho, "(họ)", h["ten_ho"], sorted(left)))
        seen = {}
        for r in axes:
            seen.setdefault((r["ma_truc"], r["ma_gia_tri"]), (r["ten_gia_tri"], set()))[1].update(tok(r["mau_nhan_dien"]))
        for (tr, gv), (nm, pat) in seen.items():
            left = tok(nm) - pat - req - common
            if left:
                out.append((ho, f"{tr}.{gv}", nm, sorted(left)))
    print(f"\n=== K={K}: từ chung {len(common)}; vi phạm {len(out)}")
    for o in out:
        print("  ", o)
