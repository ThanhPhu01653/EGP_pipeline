"""Backtest (Việc 5): khoảng P25–P75 tính CHỈ từ dữ liệu đăng trước mốc T có dự báo được giá trúng thầu trong 3 tháng sau T không. CHỈ ĐỌC.
Chống dùng thông tin tương lai:
 - cờ giá Tầng 3 TÍNH LẠI chỉ bằng dòng đăng trước T, đúng công thức hiện hành (sql/gold/02_tang3.sql; dg_core.flags_sql; tái hiện 100% cờ Gold ở T = sau ngày mốc: kiểm trong viec5_backtest.py);
 - cửa sổ 12 tháng lùi từ T, dưới 3 dòng sạch thì 24 rồi 36 tháng (luật v_tra_cuu_loai_hang);
 - GÁN LOẠI HÀNG chỉ dựa trên tên nên giữ nguyên (bản Gold hiện hành, không tính lại theo T);
 - GIỚI HẠN: luật lệch giá v7 KHÔNG tính lại theo T (cần gán loại hàng nháp trước khi loại sản phẩm; không có trong Gold). Sản phẩm bị v7 loại ở bản cuối vắng ở mọi T; ảnh hưởng đo bằng cấu hình `v7=False` (dùng 123 sản phẩm bị loại ở bản cuối).
 - GIỚI HẠN: khóa sản phẩm (product_key) và tên hiển thị dựng từ toàn bộ Silver; danh sách sản phẩm không đổi theo T."""
import sys
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parent))
from dg_core import *
import pandas as pd

MOC_T = [date(2025, 1, 1), date(2025, 4, 1), date(2025, 7, 1), date(2025, 10, 1), date(2026, 1, 1), date(2026, 4, 1), date(2026, 7, 1)]
FLAGGED = ("price_outlier", "suspected_total")


def test_rows(con, T, flags=True, expand=True, v7=True, horizon=3):
    """Trả DataFrame các dòng kiểm (đăng trong [T, T+3 tháng), có đơn vị gốc, giá > 0, thuộc cặp (loại hàng, đơn vị gốc) có >= 3 dòng sạch trước T) kèm P25/trung vị/P75 huấn luyện,
    cửa sổ, giá của lần trúng gần nhất trước T (đường cơ sở a)."""
    ma = "coalesce(b.ma, b.ma7)" if not v7 else "b.ma"
    ok = "('none','price_outlier','suspected_total')" if not flags else "('none')"
    Ts = str(T)
    con.execute("create or replace temp table fl as " + flags_sql(T))
    con.execute(f"""create or replace temp table tr as select b.fact_id, b.ngay, b.gia, b.base_unit, {ma} ma from base b join fl using (fact_id)
                    where fl.flag_t in {ok} and b.gia > 0 and b.base_unit is not null and {ma} is not null""")
    cs = "12" if not expand else "case when n12 >= 3 then 12 when n24 >= 3 then 24 else 36 end"
    con.execute(f"""create or replace temp table ps as
        with w as (select ma, base_unit, count(*) filter (where ngay >= DATE '{Ts}' - to_months(12)) n12, count(*) filter (where ngay >= DATE '{Ts}' - to_months(24)) n24 from tr group by 1, 2),
        w2 as (select ma, base_unit, {cs} cs from w)
        select t.ma, t.base_unit, w2.cs, count(*) n, quantile_cont(t.gia, 0.25) p25, quantile_cont(t.gia, 0.5) med, quantile_cont(t.gia, 0.75) p75
        from tr t join w2 using (ma, base_unit) where t.ngay >= DATE '{Ts}' - to_months(w2.cs) group by 1, 2, 3""")
    con.execute("""create or replace temp table lp as select ma, base_unit, arg_max(gia, date_diff('day', DATE '2000-01-01', ngay)::bigint * 10000000000 + fact_id) last_gia, max(ngay) last_ngay from tr group by 1, 2""")
    df = con.execute(f"""select DATE '{Ts}' T, b.fact_id, b.ngay, b.gia, b.price_flag, {ma} ma, b.base_unit, ps.cs, ps.n, ps.p25, ps.med, ps.p75, lp.last_gia, lp.last_ngay
        from base b join ps on ps.ma = {ma} and ps.base_unit = b.base_unit left join lp on lp.ma = {ma} and lp.base_unit = b.base_unit
        where b.ngay >= DATE '{Ts}' and b.ngay < DATE '{Ts}' + to_months({horizon}) and b.gia > 0 and b.base_unit is not null and ps.n >= 3""").df()
    pairs = con.execute("select ma, base_unit, cs, n, p25, med, p75 from ps").df()
    return df, pairs


def danh_gia(df):
    """Thêm cột trúng/dưới/trên và sai số tương đối."""
    d = df.copy()
    d["trong"] = (d.gia >= d.p25) & (d.gia <= d.p75); d["duoi"] = d.gia < d.p25; d["tren"] = d.gia > d.p75
    d["sai_so_med"] = (d.med - d.gia).abs() / d.gia
    d["sai_so_last"] = (d.last_gia - d.gia).abs() / d.gia
    d["co_ca"] = d.price_flag.isin(FLAGGED)
    return d


def tom_tat(d, ten):
    if len(d) == 0: return dict(nhom=ten, so_dong=0)
    return dict(nhom=ten, so_dong=len(d), trong_p25_p75=float(d.trong.mean()), duoi_p25=float(d.duoi.mean()), tren_p75=float(d.tren.mean()),
                mdape_trung_vi=float(d.sai_so_med.median()), mdape_lan_gan_nhat=float(d.sai_so_last.median()) if d.sai_so_last.notna().any() else None)


def wilson(x, n, z=1.959964):
    if n == 0: return (float("nan"), float("nan"))
    p = x / n; dd = 1 + z * z / n; c = (p + z * z / (2 * n)) / dd; h = z * (p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5 / dd
    return (max(0.0, c - h), min(1.0, c + h))


def chay_tat_ca(con, mocs=MOC_T, **opts):
    """Chạy mọi mốc T. Trả (dòng kiểm đã đánh giá, bảng cặp theo T)."""
    dfs, prs = [], []
    for T in mocs:
        df, pr = test_rows(con, T, **opts)
        pr["T"] = T; dfs.append(df); prs.append(pr)
    return danh_gia(pd.concat(dfs, ignore_index=True)), pd.concat(prs, ignore_index=True)


def co_so_tu_khoa(con, kw, T, months=12):
    """Đường cơ sở (b), cách A: P25/trung vị/P75 của đơn giá > 0 các dòng có tên gốc chứa từ khóa, đăng trong 12 tháng trước T (mọi đơn vị, mọi cờ)."""
    lo = T - relativedelta(months=months)
    rows = con.execute("select don_gia from base where contains(name_l, ?) and ngay >= ? and ngay < ? and don_gia > 0", [kw, lo, T]).fetchall()
    return quart([x[0] for x in rows])
