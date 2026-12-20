"""Kiểm độc lập các số của Việc 3 và 5 bằng đường khác với đường tính chính (DuckDB SQL trực tiếp trên bảng gốc của cache và pandas/numpy), không dùng hàm của dg_eval/dg_backtest.
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/danh_gia_1912/kiem_doc_lap.py   (ghi kiem_doc_lap.md)"""
import sys, unicodedata
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
import duckdb, numpy as np, pandas as pd
from dg_core import ROOT, OUT, CACHE, MOC, doc_bo_de, nfc_lower, unit_std
from dateutil.relativedelta import relativedelta
from datetime import date

con = duckdb.connect(str(CACHE), read_only=True); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
L, bad = ["# Kiểm độc lập (SQL / pandas) các số của Việc 3 và 5", ""], 0
def ghi(ok, s):
    global bad; bad += 0 if ok else 1; L.append(("- KHỚP: " if ok else "- **LỆCH**: ") + s)

# ---- Việc 3: mỗi bộ đề ----
a_rows = con.execute("select f.ngay, f.don_gia, f.unit_standard, lower(nfc_normalize(s.name_raw)) n from f2 f join sv s using (source_id) where f.ngay >= DATE '2025-12-11'").df()
for ten, path in (("trong_mau", "bo_de_50.xlsx"), ("ngoai_mau", "bo_de_50_ngoai_mau.xlsx")):
    items = doc_bo_de(OUT / path); r3 = pd.read_csv(OUT / f"viec3_{ten}.csv"); n_ok = 0
    # (a) cách A bằng pandas (str.contains literal), 12 tháng từ 11/12/2025
    for it, (_, r) in zip(items, r3.iterrows()):
        kw = nfc_lower(it["ten"]).strip(); sub = a_rows[a_rows.n.str.contains(kw, regex=False)]; pr = sub[sub.don_gia > 0].don_gia
        med = float(np.median(pr)) if len(pr) else None
        ok = len(pr) == int(r.A_so_dong_gia_duong) and ((med is None and pd.isna(r.A_trung_vi)) or (med is not None and abs(med - r.A_trung_vi) <= 1e-6 * max(1, med))) and len(sub) == int(r.A_so_dong_tat_ca)
        n_ok += ok
        if not ok: ghi(False, f"[{ten}] cách A stt {it['stt']} {it['ten']}: pandas n={len(pr)}/{len(sub)} med={med}, chính n={r.A_so_dong_gia_duong}/{r.A_so_dong_tat_ca} med={r.A_trung_vi}")
    ghi(n_ok == len(items), f"[{ten}] cách A: {n_ok}/{len(items)} mặt hàng khớp về số dòng (có giá > 0, tất cả) và trung vị (pandas str.contains so với DuckDB contains)")
    # (b) cách B và tầng sản phẩm bằng SQL trực tiếp trên f2/sp/tc (không qua bảng base)
    ok_b = ok_sp = ok_tot = 0; n_pair = 0
    for it, (_, r) in zip(items, r3.iterrows()):
        if not it["ma"] or not it["bu"]: continue
        t = con.execute("select cua_so_thang, so_dong_sach, p25, trung_vi, p75 from tc where ma_loai_hang = ? and don_vi_goc = ?", [it["ma"], it["bu"]]).fetchall()
        if not t: continue
        n_pair += 1; cs, n, p25, med, p75 = t[0]
        if r.B_kenh == "loại hàng": ok_b += (int(r.B_so_dong) == n and int(r.B_cua_so_thang) == cs and abs(r.B_trung_vi - med) <= 1e-6 * max(1, med))
        elif n < 3: ok_b += 1
        c = con.execute(f"""select coalesce(max(c), 0) from (select count(*) c from f2 f join sp p using (product_key) where p.ma_loai_hang = ? and f.base_unit = ? and f.price_flag = 'none' and f.gia > 0
                           and f.ngay >= DATE '2026-12-11' - to_months({cs}) group by f.product_key)""", [it["ma"], it["bu"]]).fetchall()[0][0]
        ok_sp += ((c >= 3) == bool(r.B_xuong_san_pham)) if n >= 3 else (not r.B_xuong_san_pham or r.B_kenh != "loại hàng")
    ghi(ok_b == n_pair and ok_sp == n_pair, f"[{ten}] cách B: {ok_b}/{n_pair} cặp khớp gold.v_tra_cuu_loai_hang (số dòng, cửa sổ, trung vị); {ok_sp}/{n_pair} khớp tầng sản phẩm (SQL max dòng sạch/sản phẩm >= 3)")
    # (c) độ phủ từ bảng kết quả bằng pandas
    J = pd.read_json(OUT / f"viec3_{ten}_tong_hop.json")["tong_hop"]["tat_ca"]["B"]
    tien = r3.thanh_tien.sum(); cov = r3.B_co_gia_tang_loai_hang | r3.B_kenh.eq("chỉ theo sản phẩm")
    ok = abs(J["ch1a_gia_tang_loai_hang"] - r3.B_co_gia_tang_loai_hang.mean()) < 1e-9 and abs(J["ch2a_mat_hang_co_gia"] - cov.mean()) < 1e-9 and abs(J["ch2b_ti_le_thanh_tien"] - r3.thanh_tien[cov].sum() / tien) < 1e-9 and abs(J["ch1b_xuong_tang_san_pham"] - (r3.B_co_gia_tang_loai_hang & r3.B_xuong_san_pham).mean()) < 1e-9
    ghi(ok, f"[{ten}] độ phủ ch1a={J['ch1a_gia_tang_loai_hang']:.3f}, ch1b={J['ch1b_xuong_tang_san_pham']:.3f}, ch2a={J['ch2a_mat_hang_co_gia']:.3f}, ch2b={J['ch2b_ti_le_thanh_tien']:.3f} đếm lại từ CSV bằng pandas")

# ---- Việc 5: cờ giá và thống kê huấn luyện bằng pandas ở vài (T, cặp) ----
f2 = con.execute("select f.fact_id, f.ngay, f.product_key, f.don_gia, f.gia, f.base_unit, f.price_flag, f.quantity, f.identity_tier, p.ma_loai_hang ma from f2 f left join sp p using (product_key)").df()
f2["ngay"] = pd.to_datetime(f2.ngay)
def flags_pd(T):
    d = f2[f2.ngay < pd.Timestamp(T)]; idf = d[(d.identity_tier == "identified") & (d.don_gia > 0) & (d.product_key != -1)]
    st = idf.groupby("product_key").don_gia.agg(["count", "median"]).rename(columns={"count": "n", "median": "med"})
    x = d.join(st, on="product_key"); fl = pd.Series("none", index=x.index)
    ne = (x.identity_tier != "identified") | x.don_gia.isna() | (x.don_gia <= 0) | (x.product_key == -1) | x.n.isna()
    fl[(x.n < 3)] = "no_group"
    fl[(x.quantity >= 3) & ((x.don_gia / x.med / x.quantity - 1).abs() <= 0.1) & (x.n >= 3)] = "suspected_total"
    fl[((x.don_gia / x.med >= 10) | (x.don_gia / x.med <= 0.1)) & (x.n >= 3) & (fl == "none")] = "price_outlier"
    fl[ne] = "not_evaluated"; x["flag_t"] = fl; return x
main = pd.read_csv(OUT / "viec5_theo_cap.csv"); rng = np.random.default_rng(7)
for T in (date(2025, 7, 1), date(2026, 7, 1)):
    x = flags_pd(T); clean = x[(x.flag_t == "none") & (x.gia > 0) & x.base_unit.notna() & x.ma.notna()]
    test = f2[(f2.ngay >= pd.Timestamp(T)) & (f2.ngay < pd.Timestamp(T) + pd.DateOffset(months=3)) & (f2.gia > 0) & f2.base_unit.notna() & f2.ma.notna()]
    pairs = [k for k, g in clean.groupby(["ma", "base_unit"]) if len(g) >= 3]
    chon = [pairs[i] for i in rng.choice(len(pairs), 12, replace=False)]; ok = 0; tot = 0; hit_p = hit_c = nt = 0
    for ma, bu in chon:
        g = clean[(clean.ma == ma) & (clean.base_unit == bu)]
        for m in (12, 24, 36):
            w = g[g.ngay >= pd.Timestamp(T) - pd.DateOffset(months=m)]
            if len(w) >= 3 or m == 36: break
        q = np.percentile(w.gia, [25, 50, 75]); tt = test[(test.ma == ma) & (test.base_unit == bu)]
        hit_p += int(((tt.gia >= q[0]) & (tt.gia <= q[2])).sum()); nt += len(tt)
    # so với đường chính: tính lại bằng chính viec5 cho cùng T và cùng 12 cặp
    sys.path.insert(0, str(OUT)); from dg_backtest import test_rows
    from dg_core import connect
    c2 = connect(); import dg_core
    dg_core.build_base(c2)
    df, pr = test_rows(c2, T)
    for ma, bu in chon:
        tt = df[(df.ma == ma) & (df.base_unit == bu)]; hit_c += int(((tt.gia >= tt.p25) & (tt.gia <= tt.p75)).sum())
    ghi(hit_p == hit_c, f"backtest T={T}: 12 cặp ngẫu nhiên (seed 7), pandas tính lại cờ giá + cửa sổ + P25–P75: {hit_p} dòng kiểm trong P25–P75 trên {nt} dòng; đường chính: {hit_c} trên {sum(len(df[(df.ma == a) & (df.base_unit == b)]) for a, b in chon)}")
L += ["", f"Tổng: {'TẤT CẢ KHỚP' if bad == 0 else str(bad) + ' LỆCH'}."]
(OUT / "kiem_doc_lap.md").write_text("\n".join(L) + "\n", encoding="utf-8"); print("\n".join(L))
