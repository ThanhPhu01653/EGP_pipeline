"""Luật chung 1 của loại hàng v7 (06/12): SẢN PHẨM LỆCH GIÁ QUÁ XA LOẠI HÀNG THÌ KHÔNG THUỘC LOẠI HÀNG ĐÓ.

Bài toán: luật tên (họ + trục) chỉ nhìn chữ, nên khi tên thiếu một thuộc tính phân biệt giá (đè lưỡi inox, đè lưỡi gỗ) hai loại hàng khác nhau bị gộp
làm một: trung vị chung (280 đ) che được lỗi, nhưng biểu đồ theo hãng thấy 8,68 triệu đ. Giá là bằng chứng độc lập với tên: một sản phẩm có giá
lệch từ 10 lần (hoặc còn từ 0,1 lần) so với loại hàng của nó thì rất có thể không cùng loại hàng.

Quy tắc (một lượt, không lặp):
  - Đơn vị xét: sản phẩm (comparison_key) đã có loại hàng và có >= MIN_CLEAN (3) dòng sạch (trung vị của chính sản phẩm đáng tin).
  - So trung vị giá/đơn vị gốc của sản phẩm với trung vị của cặp (loại hàng, đơn vị gốc) tính trên dòng sạch, MỘT LẦN, trước khi loại bất kỳ sản phẩm nào.
  - Tỷ số >= ratio hoặc <= 1/ratio: sản phẩm không được gán loại hàng đó, lý do không gán `lech_gia_loai_hang`.
  - ratio = ngưỡng price_outlier của Tầng 3 (gold_load.PRICE_OUTLIER_RATIO): cùng một kiểu vấn đề, cùng một ngưỡng. Hàm nhận ratio qua tham số, không ghi cứng số.
  - Bỏ qua cặp (loại hàng, đơn vị gốc) mà đơn vị gốc là BAO BÌ không rõ quy cách (chai, lọ, hộp, bộ, ...: cờ `don_vi_dong_goi` của v_tra_cuu_loai_hang, danh sách `gold_load.packaging_units()`
    từ config/units_rules.json). Giá theo hộp lệch vì mỗi hộp chứa lượng khác nhau, không vì khác loại hàng (mẫu chấm 07/12: Total Protein, lam kính, CRP theo hộp bị loại oan).
Hai cách tính trung vị của cặp (đã đo ở reports/loai_hang_v1/REPORT_v7.md, gold_load.LOAI_HANG_GIA_METHOD chọn một):
  - "row": trung vị theo dòng sạch của mọi sản phẩm trong cặp (như v_tra_cuu_loai_hang).
  - "product": trung vị của các trung vị sản phẩm (sản phẩm có >= MIN_CLEAN dòng sạch), để sản phẩm bán nhiều không lấn át.
Dòng sạch lấy từ gold_load.clean_price_rows_sql() (cùng định nghĩa Gold, chưa cắt cửa sổ thời gian)."""
from typing import NamedTuple

import pyarrow as pa

LY_DO = "lech_gia_loai_hang"
MIN_CLEAN = 3
METHODS = ("row", "product")


class Mismatch(NamedTuple):
    comparison_key: str
    ma_loai_hang: str
    base_unit: str
    n_clean: int
    product_median: float
    pair_median: float
    ratio: float            # product_median / pair_median


def is_far(ratio_value, ratio):
    """Tỷ số lệch quá xa: >= ratio hoặc <= 1/ratio (cùng điều kiện price_outlier của Tầng 3)."""
    return ratio_value >= ratio or ratio_value <= 1.0 / ratio


def find_mismatches(products, pair_median, ratio, min_clean=MIN_CLEAN, skip_units=()):
    """Hàm thuần. products: iterable (comparison_key, ma_loai_hang, base_unit, n_clean, product_median);
    pair_median: {(ma_loai_hang, base_unit): trung vị của cặp}; skip_units: đơn vị gốc bỏ qua (bao bì không rõ quy cách).
    Trả list Mismatch (sắp theo số dòng sạch giảm dần, rồi khóa)."""
    out = []
    skip = set(skip_units)
    for key, ma, unit, n, med in products:
        if unit in skip:
            continue
        pm = pair_median.get((ma, unit))
        if n < min_clean or pm is None or pm <= 0 or med is None:
            continue
        r = med / pm
        if is_far(r, ratio):
            out.append(Mismatch(key, ma, unit, int(n), float(med), float(pm), r))
    return sorted(out, key=lambda m: (-m.n_clean, m.comparison_key))


def price_stats(con, assigned, clean_sql):
    """Thống kê giá của các sản phẩm đã gán loại hàng, tính trong DuckDB.
    assigned: {comparison_key: ma_loai_hang}; clean_sql: truy vấn dòng sạch (comparison_key, base_unit, gia, ...).
    Trả (products, pair_row, pair_product):
      products: [(comparison_key, ma_loai_hang, base_unit, n_clean, product_median)] (chỉ sản phẩm có dòng sạch);
      pair_row / pair_product: {(ma_loai_hang, base_unit): trung vị của cặp} theo hai cách (xem docstring module)."""
    keys = list(assigned)
    con.register("v7_assigned", pa.table({"comparison_key": pa.array(keys, pa.string()), "ma": pa.array([assigned[k] for k in keys], pa.string())}))
    try:
        con.execute(f"""create or replace temp table v7_clean as
            select a.ma, c.comparison_key, c.base_unit, c.gia from ({clean_sql}) c join v7_assigned a on a.comparison_key = c.comparison_key""")
        products = con.execute("select comparison_key, ma, base_unit, count(*), median(gia) from v7_clean group by 1, 2, 3").fetchall()
        pair_row = {(ma, u): m for ma, u, m in con.execute("select ma, base_unit, median(gia) from v7_clean group by 1, 2").fetchall()}
        pair_product = {(ma, u): m for ma, u, m in con.execute(
            f"""select ma, base_unit, median(med) from (select ma, base_unit, comparison_key, median(gia) med, count(*) n from v7_clean group by 1, 2, 3)
                where n >= {MIN_CLEAN} group by 1, 2""").fetchall()}
        con.execute("drop table v7_clean")
    finally:
        con.unregister("v7_assigned")
    return products, pair_row, pair_product


def detect(con, assigned, clean_sql, ratio, method="row", skip_units=()):
    """Luật lệch giá cho các sản phẩm trong `assigned` ({comparison_key: ma_loai_hang}). Trả list Mismatch."""
    if method not in METHODS:
        raise ValueError(f"cách tính trung vị của cặp không hợp lệ: {method}")
    products, pair_row, pair_product = price_stats(con, assigned, clean_sql)
    return find_mismatches(products, pair_row if method == "row" else pair_product, ratio, skip_units=skip_units)
