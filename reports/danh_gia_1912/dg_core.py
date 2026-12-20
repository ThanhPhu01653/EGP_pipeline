"""Hàm dùng chung cho Việc 3–5 (đánh giá mở rộng 19/12). CHỈ ĐỌC trên logs/dg1912_cache.duckdb."""
import csv, sys, unicodedata
from datetime import date
from pathlib import Path
import duckdb, numpy as np
from dateutil.relativedelta import relativedelta

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "danh_gia_1912"
CACHE = ROOT / "logs" / "dg1912_cache.duckdb"
MOC = date(2026, 12, 11)       # ngày mốc duy nhất (ngày đăng lớn nhất của fact Gold 20261213_021701)
FLAG_CLEAN = "none"


def connect():
    con = duckdb.connect(str(CACHE), read_only=True)
    con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
    assert str(con.execute("select max(ngay) from fact").fetchall()[0][0]) == str(MOC)
    return con


def nfc_lower(s): return unicodedata.normalize("NFC", s or "").lower()


def quart(g):
    g = [x for x in g if x is not None]
    return (len(g), *(float(np.percentile(g, p)) for p in (25, 50, 75))) if g else (0, None, None, None)


def window_pick(rows, asof, months_seq=(12, 24, 36), expand=True):
    """rows: [(ngay, gia)]; cửa sổ 12 tháng tính lùi từ asof; dưới 3 dòng thì 24 rồi 36 (nếu expand). Trả (tháng, n, p25, trung vị, p75)."""
    seq = months_seq if expand else months_seq[:1]
    for m in seq:
        lo = asof - relativedelta(months=m)
        g = [x for d, x in rows if d >= lo]
        if len(g) >= 3 or m == seq[-1]:
            return (m, *quart(g))


def flags_sql(T=None):
    """SQL tính lại cờ giá Tầng 3 (sql/gold/02_tang3.sql) chỉ bằng các dòng đăng TRƯỚC ngày T (T=None: mọi dòng): trả bảng (fact_id, flag_t).
    Thống kê mỗi sản phẩm: dòng identified, don_gia > 0, product_key <> -1. Thứ tự ưu tiên no_group > suspected_total > price_outlier > none."""
    cond = "" if T is None else f"and ngay < DATE '{T}'"
    return f"""
    with st as (select product_key, count(*) n, median(don_gia) med from f2 where identity_tier = 'identified' and don_gia > 0 and product_key <> -1 {cond} group by 1)
    select f.fact_id, case
        when f.identity_tier <> 'identified' or f.don_gia is null or f.don_gia <= 0 or f.product_key = -1 then 'not_evaluated'
        when st.n is null then 'not_evaluated'
        when st.n < 3 then 'no_group'
        when f.quantity >= 3 and abs(f.don_gia / st.med / f.quantity - 1) <= 0.1 then 'suspected_total'
        when f.don_gia / st.med >= 10 or f.don_gia / st.med <= 0.1 then 'price_outlier'
        else 'none' end flag_t
    from f2 f left join st on st.product_key = f.product_key {('where f.ngay < DATE ' + repr(str(T))) if T else ''}"""


# ---------------------------------------------------------------- bộ đề và bảng nền
BO_DE_COT = ["stt", "stt_vidu", "ma_ycbg", "nhom_hang_tho", "nguon_nhom", "ten_hang", "don_vi", "khoi_luong", "gia_bao_don_gia_vnd", "cach_tinh_gia", "cu_moi", "cu_moi_chi_tiet", "trong_bo_de_20",
             "ma_loai_hang_tu_dong", "ten_loai_hang_tu_dong", "khop_qua", "ly_do_khong_gan", "don_vi_goc"]


def doc_bo_de(path):
    """Đọc tệp bộ đề (định dạng bo_de_50.xlsx: sheet Bo_de_50). Trả list dict; dùng cho cả bộ trong mẫu và ngoài mẫu."""
    import openpyxl
    ws = openpyxl.load_workbook(path, read_only=True)["Bo_de_50"]
    rows = list(ws.iter_rows(values_only=True)); head = rows[0]
    out = []
    for r in rows[1:]:
        d = dict(zip(head, r))
        if d.get("stt") is None: continue
        out.append(dict(stt=int(d["stt"]), stt_vidu=int(d["stt_vidu"]), ten=d["ten_hang"], don_vi=d["don_vi"] or "", kl=float(d["khoi_luong"]), gia_bao=float(d["gia_bao_don_gia_vnd"]),
                        nhom=d["nhom_hang_tho"], cu_moi=d["cu_moi"], cu_moi_chi_tiet=d.get("cu_moi_chi_tiet") or d["cu_moi"], ma=d["ma_loai_hang_tu_dong"] or None, bu=d["don_vi_goc"] or None))
    return out


def unit_std(dv):
    from equipment_normalization import units as U
    U.load_rules()
    return U.normalize_unit_fields((dv or "").strip().lower())["unit_standard"]


def v7_dropped():
    """{comparison_key: ma_loai_hang} các sản phẩm luật lệch giá v7 loại ở BẢN CUỐI: v7_lech_gia.csv (161, bản 06/12) trừ sua_sau_cham_luat1_duoc_giu.csv (38 được giữ sau sửa 07/12) = 123."""
    r = lambda p: list(csv.DictReader(open(ROOT / "reports/loai_hang_v1" / p, encoding="utf-8-sig")))
    giu = {x["comparison_key"] for x in r("sua_sau_cham_luat1_duoc_giu.csv")}
    return {x["comparison_key"]: x["ma_loai_hang"] for x in r("v7_lech_gia.csv") if x["comparison_key"] not in giu}


def build_base(con):
    """Bảng tạm `base`: mỗi dòng fact Gold + loại hàng, tên hiển thị, tên gốc (NFC chữ thường), khóa thô, loại hàng nếu giữ sản phẩm bị luật v7 loại."""
    d7 = v7_dropped()
    con.register("v7d", __import__("pandas").DataFrame({"ck": list(d7), "ma7": list(d7.values())}))
    con.execute("""create or replace temp table base as
      select f.fact_id, f.source_id, f.ngay, f.product_key, f.don_gia, f.gia, f.base_unit, f.unit_raw_l, f.unit_standard, f.price_flag, f.quantity, f.identity_tier, f.buyer_key,
             p.ma_loai_hang ma, v.ma7, lower(nfc_normalize(p.ten_hien_thi)) tenhl, lower(nfc_normalize(s.name_raw)) name_l,
             lower(nfc_normalize(coalesce(s.name_raw,'')))||'|'||lower(coalesce(s.manufacturer_raw,''))||'|'||lower(coalesce(s.model_raw,''))||'|'||coalesce(f.base_unit,'') rawkey
      from f2 f left join sp p using (product_key) join sv s using (source_id) left join v7d v on v.ck = f.comparison_key""")
    return con.execute("select count(*) from base").fetchall()[0][0], len(d7)
