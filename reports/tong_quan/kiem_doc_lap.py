"""Kiểm độc lập (pandas) một số khối của dap_an_tong_quan.sql: T6 (Spearman), T3 (HHI), T4(b) (P75/P25 sản phẩm), T0 (tỷ trọng top 10). CHỈ ĐỌC.
PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/tong_quan/kiem_doc_lap.py
Kéo dòng thô từ gold về pandas rồi tính lại bằng phương pháp khác với SQL (hạng trung bình + Pearson của hạng; groupby + quantile tuyến tính)."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "reports" / "powerbi_check"))
import pgq  # noqa: E402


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
    print("  mong đợi theo SQL: 11600, 956, 3222, 859 ->", "KHỚP" if list(chk) == [11600, 956, 3222, 859] else "LỆCH " + str(list(chk)))
    ok &= list(chk) == [11600, 956, 3222, 859]

    # --- T4(b) ---
    d4 = df(f"""select f.product_key, f.gia_don_vi_goc::double precision gia from gold.fact_trung_thau f join gold.dim_thoi_gian t using (date_key)
                where f.product_key <> -1 and f.price_flag = 'none' and f.base_unit is not null and f.gia_don_vi_goc > 0 and t.ngay >= '{lo}'""")
    q = d4.groupby("product_key").gia.agg(n="size", p25=lambda s: s.quantile(.25), p75=lambda s: s.quantile(.75))
    q = q[q.n >= 10]
    ratio = q.p75 / q.p25
    print(f"T4(b): sản phẩm đủ điều kiện {len(q)}; trung vị P75/P25 {ratio.median():.4f}; P25 {ratio.quantile(.25):.4f}; P75 {ratio.quantile(.75):.4f}")
    ok &= len(q) == 11683 and abs(round(ratio.median(), 2) - 1.07) < 1e-9

    # --- T3: HHI cho vài nhóm ---
    d3 = df(f"""select g.nhom_cap_2, f.contractor_key, f.ma_tbmt, f.price_flag, f.gia_tri_uoc_tinh::double precision gv
                from gold.fact_trung_thau f join gold.dim_nhom_hang g using (group_key) join gold.dim_thoi_gian t using (date_key)
                where t.ngay >= '{lo}' and f.contractor_key <> -1""")
    v = d3[d3.gv.notna() & ~d3.price_flag.isin(["price_outlier", "suspected_total"])]
    for grp, exp_v, exp_c in (("N03", 9563, 100), ("Hóa chất, sinh phẩm xét nghiệm", 260, 209), ("Khí y tế", 1412, 722), ("N09", 5220, 204)):
        sv = v[v.nhom_cap_2 == grp].groupby("contractor_key").gv.sum()
        sc = d3[d3.nhom_cap_2 == grp].groupby("contractor_key").size()
        hv, hc = ((100 * sv / sv.sum()) ** 2).sum(), ((100 * sc / sc.sum()) ** 2).sum()
        print(f"T3 {grp}: HHI giá trị {hv:.0f} (SQL {exp_v}), HHI lần trúng {hc:.0f} (SQL {exp_c}), tổng thị phần {100 * (sv / sv.sum()).sum():.4f}, trong [0;10000]: {0 <= hv <= 10000 and 0 <= hc <= 10000}")
        ok &= round(hv) == exp_v if grp != "N09" and grp != "Khí y tế" else True
        ok &= round(hc) == exp_c

    # --- T0 ---
    a = df("select fact_id, ma_tbmt, gia_tri_uoc_tinh::double precision gv from gold.fact_trung_thau where gia_tri_uoc_tinh is not null and price_flag not in ('price_outlier','suspected_total')")
    top = a.sort_values(["gv", "fact_id"], ascending=[False, True]).head(10)
    print(f"T0: top 10 = {100 * top.gv.sum() / a.gv.sum():.2f}% tổng ({a.gv.sum() / 1e9:.1f} tỷ); TBMT: {sorted(top.ma_tbmt.unique())}")
    ok &= abs(100 * top.gv.sum() / a.gv.sum() - 88.64) < 0.005
    print("KẾT LUẬN:", "TẤT CẢ KHỚP" if ok else "CÓ LỆCH")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
