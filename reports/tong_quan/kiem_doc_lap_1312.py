"""Bản mốc 13/12 của kiem_doc_lap.py (task_1312_sau_luot_chot.md): cùng phép tính độc lập bằng pandas, nhưng số mong đợi KHÔNG ghi cứng mà lấy từ dap_an_tong_quan_ketqua.txt
(chay_dap_an.py chạy trên Gold 13/12) và tên nhóm là tên Nhóm 1–9 mới (nhom_cap_2 không còn mã N0x). Bản gốc giữ nguyên cho mốc 28/11. CHỈ ĐỌC.
PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/tong_quan/kiem_doc_lap_1312.py
Kéo dòng thô từ gold về pandas rồi tính lại bằng phương pháp khác với SQL (hạng trung bình + Pearson của hạng; groupby + quantile tuyến tính)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "reports" / "powerbi_check"))
import pgq  # noqa: E402


def ketqua(tag):
    """Đọc khối `## <tag> ...` trong dap_an_tong_quan_ketqua.txt: trả (tên cột, các dòng)."""
    text = (HERE / "dap_an_tong_quan_ketqua.txt").read_text(encoding="utf-8")
    blk = text.split(f"## {tag} ", 1)[1].split("\n## ", 1)[0].splitlines()[1:]
    cols = [c.strip() for c in blk[0].split("|")]
    return cols, [[c.strip() for c in l.split("|")] for l in blk[1:] if l.strip()]


def df(sql):
    return pgq.con.execute("select * from postgres_query('pg', " + pgq.g.sql_literal(sql) + ")").df()


def main():
    moc = df("select max(d.ngay) m from gold.fact_trung_thau f join gold.dim_thoi_gian d using (date_key)")["m"][0]
    lo = (pd.Timestamp(moc) - pd.DateOffset(months=36)).date()
    print("ngày mốc", moc, "cửa sổ 36 tháng từ", lo)
    ok = True

    # --- T6 ---
    d = df(f"""select f.product_key, f.so_luong::double precision q, f.gia_don_vi_goc::double precision gia from gold.fact_trung_thau f join gold.dim_thoi_gian t using (date_key)
               where f.product_key <> -1 and f.price_flag = 'none' and f.base_unit is not null and f.gia_don_vi_goc > 0 and f.so_luong > 0 and t.ngay >= '{lo}'""")
    g = d.groupby("product_key").agg(n=("q", "size"), nq=("q", "nunique"))
    elig = g[(g.n >= 10) & (g.nq >= 3)].index
    sub = d[d.product_key.isin(elig)].copy()
    sub["rq"] = sub.groupby("product_key").q.rank(method="average")
    sub["rg"] = sub.groupby("product_key").gia.rank(method="average")
    rho = sub.groupby("product_key").apply(lambda x: x.rq.corr(x.rg), include_groups=False)
    print(f"T6: sản phẩm đủ điều kiện {len(elig)}; hệ số NaN {rho.isna().sum()}; có hệ số {rho.notna().sum()}; trung vị {rho.median():.4f}; "
          f"<= -0,3: {(rho <= -0.3).sum()} ({100 * (rho <= -0.3).sum() / rho.notna().sum():.2f}%); >= 0,3: {(rho >= 0.3).sum()} ({100 * (rho >= 0.3).sum() / rho.notna().sum():.2f}%)")
    chk = pd.Series({"du_dieu_kien": len(elig), "nan": int(rho.isna().sum()), "am": int((rho <= -0.3).sum()), "duong": int((rho >= 0.3).sum())})
    c6, r6 = ketqua("T6.1")
    e6 = [int(float(r6[0][c6.index(k)])) for k in ("du_dieu_kien", "he_so_null_bo_di")] + [int(float(r6[0][-2])), int(float(r6[0][-1]))]
    print("  mong đợi theo SQL (dap_an_tong_quan_ketqua.txt):", ", ".join(map(str, e6)), "->", "KHỚP" if list(chk) == e6 else "LỆCH " + str(list(chk)))
    ok &= list(chk) == e6

    # --- T4(b) ---
    d4 = df(f"""select f.product_key, f.gia_don_vi_goc::double precision gia from gold.fact_trung_thau f join gold.dim_thoi_gian t using (date_key)
                where f.product_key <> -1 and f.price_flag = 'none' and f.base_unit is not null and f.gia_don_vi_goc > 0 and t.ngay >= '{lo}'""")
    q = d4.groupby("product_key").gia.agg(n="size", p25=lambda s: s.quantile(.25), p75=lambda s: s.quantile(.75))
    q = q[q.n >= 10]
    ratio = q.p75 / q.p25
    print(f"T4(b): sản phẩm đủ điều kiện {len(q)}; trung vị P75/P25 {ratio.median():.4f}; P25 {ratio.quantile(.25):.4f}; P75 {ratio.quantile(.75):.4f}")
    c4, r4 = ketqua("T4.1")
    c43, r43 = ketqua("T4.3")
    tat = [r for r in r43 if r[0] == "TẤT CẢ"][0]
    print(f"  mong đợi theo SQL: {r4[0][c4.index('san_pham_du_dieu_kien')]} sản phẩm, trung vị {tat[c43.index('ty_so_trung_vi')]}, P25 {tat[c43.index('ty_so_p25_cac_sp')]}, P75 {tat[c43.index('ty_so_p75_cac_sp')]}")
    ok &= len(q) == int(r4[0][c4.index("san_pham_du_dieu_kien")]) and abs(round(ratio.median(), 2) - float(tat[c43.index("ty_so_trung_vi")])) < 1e-9

    # --- T3: HHI cho vài nhóm ---
    d3 = df(f"""select g.nhom_cap_2, f.contractor_key, f.ma_tbmt, f.price_flag, f.gia_tri_uoc_tinh::double precision gv
                from gold.fact_trung_thau f join gold.dim_nhom_hang g using (group_key) join gold.dim_thoi_gian t using (date_key)
                where t.ngay >= '{lo}' and f.contractor_key <> -1""")
    v = d3[d3.gv.notna() & ~d3.price_flag.isin(["price_outlier", "suspected_total"])]
    c3, r3 = ketqua("T3.1")
    want = {}
    for r in r3:
        g = r[0]
        if g.startswith("Nhóm 3:") or g.startswith("Nhóm 9:") or g in ("Hóa chất, sinh phẩm xét nghiệm", "Khí y tế"):
            want[g] = (int(float(r[c3.index("hhi_gia_tri")])), int(float(r[c3.index("hhi_lan_trung")])))
    assert len(want) == 4, want
    for grp, (exp_v, exp_c) in want.items():
        sv = v[v.nhom_cap_2 == grp].groupby("contractor_key").gv.sum()
        sc = d3[d3.nhom_cap_2 == grp].groupby("contractor_key").size()
        hv, hc = ((100 * sv / sv.sum()) ** 2).sum(), ((100 * sc / sc.sum()) ** 2).sum()
        print(f"T3 {grp}: HHI giá trị {hv:.0f} (SQL {exp_v}), HHI lần trúng {hc:.0f} (SQL {exp_c}), tổng thị phần {100 * (sv / sv.sum()).sum():.4f}, trong [0;10000]: {0 <= hv <= 10000 and 0 <= hc <= 10000}")
        ok &= round(hv) == exp_v
        ok &= round(hc) == exp_c

    # --- T0 ---
    a = df("select fact_id, ma_tbmt, gia_tri_uoc_tinh::double precision gv from gold.fact_trung_thau where gia_tri_uoc_tinh is not null and price_flag not in ('price_outlier','suspected_total')")
    top = a.sort_values(["gv", "fact_id"], ascending=[False, True]).head(10)
    print(f"T0: top 10 = {100 * top.gv.sum() / a.gv.sum():.2f}% tổng ({a.gv.sum() / 1e9:.1f} tỷ); TBMT: {sorted(top.ma_tbmt.unique())}")
    c0, r0 = ketqua("T0.2")
    exp0 = float(r0[0][c0.index("top10_pct_tong")])
    print(f"  mong đợi theo SQL: top 10 = {exp0}% tổng")
    ok &= abs(100 * top.gv.sum() / a.gv.sum() - exp0) < 0.05
    print("KẾT LUẬN:", "TẤT CẢ KHỚP" if ok else "CÓ LỆCH")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
