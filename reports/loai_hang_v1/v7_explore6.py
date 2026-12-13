"""Thăm dò v7 bước 6 (lỗi mẫu 24): tên SH có dấu hiệu nước tiểu/dịch não tủy VÀ token 'mau' (sau bỏ dấu): bao nhiêu là 'máu', bao nhiêu là 'mẫu'/'màu'."""
import collections
import re
import unicodedata

from loai_hang import norm
from v7_common import *

con = connect()
prods = products(con)
cat = catalog_from(git_config_dir("HEAD"))
res6 = classify_all(cat, prods)
cnt = collections.Counter()
ex = collections.defaultdict(list)
for k, (name, hang, model, unit, nrow, ncl) in prods.items():
    r = res6[k]
    if not r.ma_ho or not r.ma_ho.startswith("SH"):
        continue
    t = norm(name)
    if not re.search(r"(?<![a-z0-9])(nieu|urine|nuoc tieu|urinary|dich nao tuy|csf|nao tuy)(?![a-z0-9])", t):
        continue
    for m in re.finditer(r"(?<![a-z0-9])mau(?![a-z0-9])", t):
        pass
    if not re.search(r"(?<![a-z0-9])mau(?![a-z0-9])", t):
        cnt["không có 'mau'"] += 1
        continue
    raw = unicodedata.normalize("NFC", name.lower())
    kinds = set()
    if re.search(r"(?<![^\W_])máu(?![^\W_])", raw): kinds.add("máu")
    if re.search(r"(?<![^\W_])mẫu(?![^\W_])", raw): kinds.add("mẫu")
    if re.search(r"(?<![^\W_])màu(?![^\W_])", raw): kinds.add("màu")
    if re.search(r"(?<![^\W_])mau(?![^\W_])", raw): kinds.add("mau(không dấu)")
    key = "+".join(sorted(kinds)) or "khác"
    cnt[(key, r.ma_loai_hang.split('.')[-1])] += 1
    if len(ex[key]) < 6:
        ex[key].append((name[:100], r.ma_loai_hang))
for k, v in sorted(cnt.items(), key=lambda kv: -kv[1]):
    print(v, k)
for k, v in ex.items():
    print("\n", k)
    for e in v:
        print("   ", e)
print()
print("họ có trục loai_mau:", sorted({r["ma_ho"] for r in rd(CFG / "loai_hang_truc.csv") if r["ma_truc"] == "loai_mau"}))
print([ (r["ma_ho"], r["ma_gia_tri"], r["mau_nhan_dien"], r["khi_nhieu_gia_tri"]) for r in rd(CFG / "loai_hang_truc.csv") if r["ma_truc"] == "loai_mau"])
