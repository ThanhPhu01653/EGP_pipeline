"""Mục C của v4 CHƯA ghi vào config (default_rule_v4.py chạy không --write): đo độ phủ nếu tắt các mặc định KHÔNG ĐẠT (SH.vai_tro.THUOC_THU, SH.loai_mau.HUYET_THANH).
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/c_mac_dinh_anh_huong.py"""
import json, collections
import loai_hang as L
from common import ROOT, OUT, connect
con = connect(read_only=True)
rows = con.execute("select p.comparison_key, p.n_rows, p4.ten_hien_thi from prod p join prod4 p4 using(comparison_key)").fetchall()
tot = sum(r[1] for r in rows)
def cover(cat):
    cache, n, d = {}, 0, 0
    for _, nr, name in rows:
        name = name or ""
        if name not in cache:
            cache[name] = bool(cat.classify(name).ma_loai_hang)
        if cache[name]:
            n += 1; d += nr
    return n, d, 100 * d / tot
res = {"hien_tai": cover(L.default_catalog(ROOT))}
for label, off in (("tat_vai_tro", [("SH", "vai_tro")]), ("tat_loai_mau", [("SH", "loai_mau")]), ("tat_ca_hai", [("SH", "vai_tro"), ("SH", "loai_mau")])):
    cat = L.default_catalog(ROOT)
    for ho, truc in off:
        cat.family(ho).axes[truc].default = None
    res[label] = cover(cat)
print(json.dumps(res, indent=1))
