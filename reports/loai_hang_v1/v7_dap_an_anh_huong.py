"""v7: khối nào của reports/powerbi_check/dap_an.md sẽ đổi số vì v7? Tính lại 15 dòng (5 loại hàng x đơn vị gốc) của bảng đáp án trên Silver HIỆN HÀNH, cạnh nhau: v6 (Gold 06/12) và v7.
Không sửa dap_an.md (phần kiểm Power BI đang được làm lại để tự sinh đáp án). Cửa sổ: 12 tháng từ mốc dữ liệu, dưới 3 dòng sạch thì 24, rồi 36 (như sql/gold/03_loai_hang.sql).
Ghi reports/loai_hang_v1/v7_dap_an_anh_huong.csv. Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/v7_dap_an_anh_huong.py"""
from datetime import date

import gold_load as g
import loai_hang_gia as G
from v7_common import *

con = connect()
prods = products(con)
catA = catalog_from(git_config_dir("38ad878"))
L.FEATURES["khop_dai_nhat"] = False
resA = classify_all(catA, prods)
L.FEATURES["khop_dai_nhat"] = True
resD = classify_all(L.default_catalog(ROOT), prods)
codesD = {k: v.ma_loai_hang for k, v in resD.items() if v.ma_loai_hang}
dropE = {m.comparison_key for m in G.detect(con, codesD, "select comparison_key, base_unit, gia from clean", g.PRICE_OUTLIER_RATIO, g.LOAI_HANG_GIA_METHOD)}
codesE = {k: v for k, v in codesD.items() if k not in dropE}
codesA = {k: v.ma_loai_hang for k, v in resA.items() if v.ma_loai_hang}
moc = con.execute("select max(published_date) from clean").fetchone()[0]
rows = con.execute("select comparison_key, base_unit, gia, published_date from clean").fetchall()


def pct(xs, p):
    xs = sorted(xs)
    h = (len(xs) - 1) * p
    lo = int(h)
    return xs[lo] + (xs[min(lo + 1, len(xs) - 1)] - xs[lo]) * (h - lo)


def months_ago(d, m):
    y, mo = d.year, d.month - m
    while mo <= 0:
        y, mo = y - 1, mo + 12
    day = min(d.day, [31, 29 if y % 4 == 0 else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][mo - 1])
    return date(y, mo, day)


def block(codes, ma, unit):
    rs = [(k, gia, d) for k, u, gia, d in rows if u == unit and codes.get(k) == ma]
    n12 = sum(1 for _, _, d in rs if d >= months_ago(moc, 12))
    n24 = sum(1 for _, _, d in rs if d >= months_ago(moc, 24))
    win = 12 if n12 >= 3 else (24 if n24 >= 3 else 36)
    sel = [(k, gia) for k, gia, d in rs if d >= months_ago(moc, win)]
    if not sel:
        return {"cua_so": win, "n12": n12, "n24": n24, "so_lan_trung": 0, "so_san_pham": 0, "p25": None, "trung_vi": None, "p75": None}
    xs = [x for _, x in sel]
    return {"cua_so": win, "n12": n12, "n24": n24, "so_lan_trung": len(sel), "so_san_pham": len({k for k, _ in sel}), "p25": round(pct(xs, .25), 2), "trung_vi": round(pct(xs, .5), 2), "p75": round(pct(xs, .75), 2)}


targets = [("SH.CHOL.THUOC_THU", u) for u in ("ml", "hộp", "test", "lọ")] + [("SH.GLU.THUOC_THU", u) for u in ("ml", "hộp", "test", "lọ", "cái")] \
    + [("GT.KHAM", u) for u in ("đôi", "hộp", "cái")] + [("GIUONG-BN", "cái")] + [("DIEN-CHAM", "cái"), ("DIEN-CHAM", "máy")]
out = []
for ma, unit in targets:
    a, e = block(codesA, ma, unit), block(codesE, ma, unit)
    changed = a != e
    out.append({"loai_hang": ma, "don_vi_goc": unit, "doi_so": "CÓ" if changed else "không", **{f"v6_{k}": v for k, v in a.items()}, **{f"v7_{k}": v for k, v in e.items()}})
    print(ma, unit, "ĐỔI" if changed else "giữ", "| v6", a, "| v7", e if changed else "")
wr(OUT / "v7_dap_an_anh_huong.csv", out)
print("mốc dữ liệu:", moc)
