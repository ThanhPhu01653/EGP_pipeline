"""Luật 2 (v7): với mỗi từ tên loại hàng hứa mà luật không đòi (src/loai_hang_hua.check_config), đo giá để chọn (a) đổi tên hay (b) thêm vào điều kiện.
Quy tắc chọn (task 06/12): nhóm CÓ từ và nhóm KHÔNG có từ (sản phẩm của họ/giá trị, theo tên hiển thị) chênh trung vị giá sạch từ 3 lần trở lên -> (b); còn lại -> (a).
Đo trên luật v6 (commit 38ad878) và Silver hiện hành, TRƯỚC luật lệch giá (luật 1): nếu đo sau luật 1, các sản phẩm lệch giá đã bị loại nên sự chênh biến mất và mọi ca đều rơi vào (a).
Cặp dùng để quyết: trong các cặp (loại hàng, đơn vị gốc) mà CẢ HAI nhóm có >= 3 dòng sạch, chọn cặp có min(số dòng sạch hai nhóm) lớn nhất (bằng chứng nhiều nhất); không có cặp nào -> (a), ghi 'không đủ dữ liệu'.
Ngoại lệ ghi rõ: 'biến thể chính tả' = từ trong tên bắt đầu bằng một từ mà luật đã đòi (citrat -> citrate, acetylen -> acetylene): không phải thuộc tính mới nên không quyết bằng giá; sửa bằng cách thêm biến thể vào mẫu (b').
Ghi reports/loai_hang_v1/v7_hua_thuoc_tinh.csv (14 dòng = 14 vi phạm của config v6 lúc chạy 06/12, TRƯỚC khi áp v7_apply_config.py; sau khi áp, check_config trả 0 vi phạm nên chạy lại script này sẽ không còn dòng nào).
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/v7_hua_thuoc_tinh.py"""
import collections
import statistics
import unicodedata

import loai_hang_hua as H
from loai_hang import norm
from v7_common import *

MIN_SIDE = 3
RATIO = 3.0

con = connect()
prods = products(con)
res6 = classify_all(catalog_from(git_config_dir("38ad878")), prods)
clean = collections.defaultdict(list)
for k, unit, gia in con.execute("select comparison_key, base_unit, gia from clean").fetchall():
    clean[k].append(gia)
rules = {r["ma_ho"]: r for r in rd(CFG / "loai_hang_rules.csv")}
truc = rd(CFG / "loai_hang_truc.csv")
out = []
for v in H.check_config(CFG):
    ho, vt, tok = v["ma_ho"], v["vi_tri"], v["token"]
    code = None if vt == "(họ)" else vt.split(".", 1)[1]
    scope = [k for k, r in res6.items() if r.ma_ho == ho and (code is None or code in r.ma_loai_hang.split(".")[1:])]
    has = lambda k: tok in H.words(prods[k][0])
    groups = collections.defaultdict(lambda: {"co": [], "khong": [], "sp_co": 0, "sp_khong": 0})
    for k in scope:
        g = groups[(res6[k].ma_loai_hang, prods[k][3])]
        side = "co" if has(k) else "khong"
        g[side] += clean.get(k, [])
        g["sp_" + side] += 1
    n_sp_co = sum(1 for k in scope if has(k))
    best = None
    for key, g in groups.items():
        if len(g["co"]) >= MIN_SIDE and len(g["khong"]) >= MIN_SIDE:
            ev = min(len(g["co"]), len(g["khong"]))
            if best is None or ev > best[0]:
                best = (ev, key, g)
    # biến thể chính tả: từ có tiền tố là một từ luật đã đòi (citrat/citrate, acetylen/acetylene)
    required = H.norm_tokens(rules[ho]["tu_bat_buoc"]) | set().union(*[H.norm_tokens(r["mau_nhan_dien"]) for r in truc if r["ma_ho"] == ho]) if True else set()
    variant = next((w for w in required if len(w) >= 4 and norm(tok) != w and norm(tok).startswith(w) and len(norm(tok)) - len(w) <= 2), None)
    row = {"ma_ho": ho, "vi_tri": vt, "ten_loai_hang": v["ten"], "tu_hua": tok, "so_san_pham_pham_vi": len(scope), "so_san_pham_co_tu": n_sp_co, "so_san_pham_khong_co_tu": len(scope) - n_sp_co}
    if variant:
        row.update(cap_quyet_dinh="", so_dong_sach_co="", so_dong_sach_khong="", trung_vi_co="", trung_vi_khong="", ty_so="", quyet_dinh="(b') biến thể chính tả", ly_do=f"'{tok}' là cách viết khác của '{variant}' mà luật đã đòi nhưng mẫu chỉ khớp '{variant}' nguyên từ: thêm biến thể vào mẫu")
    elif best:
        ev, key, g = best
        mc, mk = statistics.median(g["co"]), statistics.median(g["khong"])
        ratio = max(mc, mk) / min(mc, mk)
        row.update(cap_quyet_dinh=f"{key[0]} / {key[1]}", so_dong_sach_co=len(g["co"]), so_dong_sach_khong=len(g["khong"]), trung_vi_co=round(mc, 2), trung_vi_khong=round(mk, 2), ty_so=round(ratio, 2),
                   quyet_dinh="(b) thêm vào điều kiện" if ratio >= RATIO else "(a) đổi tên", ly_do=f"chênh {ratio:.2f} lần {'>=' if ratio >= RATIO else '<'} {RATIO:g}")
    else:
        row.update(cap_quyet_dinh="", so_dong_sach_co="", so_dong_sach_khong="", trung_vi_co="", trung_vi_khong="", ty_so="", quyet_dinh="(a) đổi tên", ly_do="không có cặp (loại hàng, đơn vị) nào đủ >= 3 dòng sạch ở cả hai nhóm: không có bằng chứng giá")
    out.append(row)
    print(ho, vt, tok, "|", row["quyet_dinh"], "|", row["ly_do"], "|", row["cap_quyet_dinh"], row["so_dong_sach_co"], row["so_dong_sach_khong"], row["trung_vi_co"], row["trung_vi_khong"])
wr(OUT / "v7_hua_thuoc_tinh.csv", out)
