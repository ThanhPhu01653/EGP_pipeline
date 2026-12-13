"""Đo thêm (chỉ đo): trong từng loại hàng v7, nhóm sản phẩm có từ vật liệu (inox, nhựa, cao su, silicon) trong TÊN so với nhóm không có; chênh trung vị giá sạch theo cặp (loại hàng, đơn vị gốc), mỗi nhóm >= 3 dòng sạch.
Khác v7_tu_chung_vat_lieu.py: ở đây không loại hàng nào có từ trong TÊN loại hàng (nên luật 2 không áp); đây là rủi ro tiềm ẩn 'loại hàng gộp hai vật liệu khác giá'. Chạy: PYTHONPATH=src:reports/loai_hang_v1 python reports/loai_hang_v1/v7_vat_lieu_tiem_an.py"""
import collections, statistics
import loai_hang_hua as H
from v7_common import *
TOKENS = ["inox", "nhựa", "cao su", "silicon"]
con = connect(); prods = products(con)
res = classify_all(L.default_catalog(ROOT), prods)
clean = collections.defaultdict(list)
for k, u, g in con.execute("select comparison_key, base_unit, gia from clean").fetchall():
    clean[k].append(g)
def has(tok, name):
    w = " ".join(H.words(name)); return f" {tok} " in f" {w} "
out = []
for tok in TOKENS:
    grp = collections.defaultdict(lambda: {"co": [], "khong": [], "sp_co": 0, "sp_khong": 0})
    for k, r in res.items():
        if not r.ma_loai_hang: continue
        g = grp[(r.ma_loai_hang, prods[k][3])]; s = "co" if has(tok, prods[k][0]) else "khong"
        g[s] += clean.get(k, []); g["sp_" + s] += 1
    sp_co = sum(1 for k, r in res.items() if r.ma_loai_hang and has(tok, prods[k][0]))
    lh_co = {key[0] for key, g in grp.items() if g["sp_co"]}
    for (lh, u), g in grp.items():
        if len(g["co"]) >= 3 and len(g["khong"]) >= 3:
            mc, mk = statistics.median(g["co"]), statistics.median(g["khong"])
            out.append({"tu": tok, "loai_hang": lh, "don_vi": u, "sp_co": g["sp_co"], "sp_khong": g["sp_khong"], "dong_co": len(g["co"]), "dong_khong": len(g["khong"]), "tv_co": round(mc, 2), "tv_khong": round(mk, 2), "ty_so": round(max(mc, mk) / min(mc, mk), 2), "chieu": "co_tu_dat_hon" if mc > mk else "co_tu_re_hon"})
    print(tok, "| sản phẩm có từ trong tên (đã gán loại hàng):", sp_co, "| loại hàng chứa:", len(lh_co), "| cặp đủ bằng chứng (>=3 dòng mỗi nhóm):", sum(1 for o in out if o["tu"] == tok), "| cặp chênh >= 3 lần:", sum(1 for o in out if o["tu"] == tok and o["ty_so"] >= 3))
out.sort(key=lambda o: -min(o["dong_co"], o["dong_khong"]))
wr(OUT / "v7_vat_lieu_tiem_an.csv", out)
for o in out[:14]: print(o)
