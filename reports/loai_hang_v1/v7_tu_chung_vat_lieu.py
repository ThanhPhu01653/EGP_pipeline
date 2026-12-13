"""Đo (CHƯA SỬA gì): từ trong tên loại hàng mà luật không đòi và chỉ thoát kiểm luật 2 vì nằm trong danh sách từ chung (config/loai_hang_tu_chung.csv: inox, nhựa, ...).
Cách làm: chạy check_config trên bản sao config có danh sách từ chung RỖNG; các vi phạm đó là các từ bị danh sách từ chung che. Với mỗi từ đo như v7_hua_thuoc_tinh.py ('gỗ'):
nhóm CÓ từ / KHÔNG có từ (sản phẩm của họ hoặc giá trị trục, theo tên hiển thị), chênh trung vị giá sạch theo cặp (loại hàng, đơn vị gốc) mà cả hai nhóm có >= 3 dòng sạch.
Luật v7 hiện hành (config trong thư mục config/), TRƯỚC luật lệch giá (luật 1), Silver hiện hành (bảng làm việc 06/12). Ngưỡng tham chiếu 3 lần (b) như luật 2.
Ghi v7_tu_chung_vat_lieu.csv (mọi từ bị che) và in bảng riêng cho từ vật liệu.
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/v7_tu_chung_vat_lieu.py"""
import collections
import shutil
import statistics
import tempfile
from pathlib import Path

import loai_hang_hua as H
from v7_common import *

MIN_SIDE = 3
RATIO = 3.0
VAT_LIEU = {"inox", "nhựa", "nhua", "thép", "cao", "su", "silicon", "silicone", "latex", "nitrile", "thủy", "tinh", "nhôm", "vải", "giấy", "gỗ", "titan", "kim", "loại", "đồng",
            "sắt", "gốm", "pvc", "pp", "pe", "nylon", "cotton", "bông", "composite", "carbon", "sợi", "da", "thuỷ", "sứ", "cao su", "hợp", "kim loại", "kẽm", "bạc", "vàng"}

tmp = Path(tempfile.mkdtemp())
for f in CFG.glob("loai_hang_*.csv"):
    shutil.copy(f, tmp / f.name)
(tmp / "loai_hang_tu_chung.csv").write_bytes("\ufefftu,so_san_pham,so_ho,nguon\r\n".encode("utf-8"))
hidden = H.check_config(tmp)
assert not H.check_config(CFG), "config hiện hành phải sạch vi phạm"
common = {r["tu"] for r in rd(CFG / "loai_hang_tu_chung.csv")}

con = connect()
prods = products(con)
res = classify_all(L.default_catalog(ROOT), prods)
clean = collections.defaultdict(list)
for k, unit, gia in con.execute("select comparison_key, base_unit, gia from clean").fetchall():
    clean[k].append(gia)

out = []
for v in hidden:
    ho, vt, tok = v["ma_ho"], v["vi_tri"], v["token"]
    code = None if vt == "(họ)" else vt.split(".", 1)[1]
    scope = [k for k, r in res.items() if r.ma_ho == ho and (code is None or code in r.ma_loai_hang.split(".")[1:])]
    has = lambda k: tok in H.words(prods[k][0])
    n_co = sum(1 for k in scope if has(k))
    groups = collections.defaultdict(lambda: {"co": [], "khong": []})
    for k in scope:
        groups[(res[k].ma_loai_hang, prods[k][3])]["co" if has(k) else "khong"] += clean.get(k, [])
    cap = []
    for key, g in groups.items():
        if len(g["co"]) >= MIN_SIDE and len(g["khong"]) >= MIN_SIDE:
            mc, mk = statistics.median(g["co"]), statistics.median(g["khong"])
            cap.append((min(len(g["co"]), len(g["khong"])), key, len(g["co"]), len(g["khong"]), mc, mk, max(mc, mk) / min(mc, mk)))
    cap.sort(key=lambda x: -x[0])
    row = {"ma_ho": ho, "vi_tri": vt, "ten_loai_hang": v["ten"], "tu": tok, "vat_lieu": "x" if tok in VAT_LIEU else "", "tu_chung_so_ho": next((r["so_ho"] for r in rd(CFG / "loai_hang_tu_chung.csv") if r["tu"] == tok), ""),
           "so_san_pham_pham_vi": len(scope), "so_san_pham_co_tu": n_co, "so_san_pham_khong_co_tu": len(scope) - n_co, "so_cap_du_bang_chung": len(cap), "so_cap_chenh_>=3": sum(1 for c in cap if c[6] >= RATIO)}
    if cap:
        ev, key, nc, nk, mc, mk, ratio = cap[0]
        row.update(cap_nhieu_bang_chung_nhat=f"{key[0]} / {key[1]}", dong_sach_co=nc, dong_sach_khong=nk, trung_vi_co=round(mc, 2), trung_vi_khong=round(mk, 2), ty_so=round(ratio, 2), chieu="co_tu_dat_hon" if mc > mk else "co_tu_re_hon")
        # gộp mọi cặp đủ bằng chứng: trung vị của các tỷ số có hướng (có/không) cho biết chiều chung
        dirs = [c[4] / c[5] for c in cap]
        row["trung_vi_ty_so_co_tren_khong_cac_cap"] = round(statistics.median(dirs), 2)
    else:
        row.update(cap_nhieu_bang_chung_nhat="", dong_sach_co="", dong_sach_khong="", trung_vi_co="", trung_vi_khong="", ty_so="", chieu="", trung_vi_ty_so_co_tren_khong_cac_cap="")
    out.append(row)
out.sort(key=lambda r: (r["vat_lieu"] != "x", -r["so_san_pham_co_tu"]))
wr(OUT / "v7_tu_chung_vat_lieu.csv", out)
print("từ bị danh sách từ chung che (vi phạm khi bỏ danh sách):", len(out), "| từ khác nhau:", len({r["tu"] for r in out}))
cols = ["ma_ho", "vi_tri", "ten_loai_hang", "tu", "so_san_pham_pham_vi", "so_san_pham_co_tu", "so_cap_du_bang_chung", "so_cap_chenh_>=3", "dong_sach_co", "dong_sach_khong", "trung_vi_co", "trung_vi_khong", "ty_so", "chieu"]
for r in out:
    print(("VL " if r["vat_lieu"] else "   ") + " | ".join(str(r[c]) for c in cols))
