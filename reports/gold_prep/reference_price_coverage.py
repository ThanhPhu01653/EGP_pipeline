"""Độ phủ cho trang "giá tham khảo 12 tháng". CHỈ ĐỌC Silver run 20261031_222552_210629.
Chạy: cd /project && .venv-docker/bin/python reports/gold_prep/reference_price_coverage.py
Đầu ra (reports/gold_prep/): REFERENCE_PRICE_COVERAGE.md, reference_price_coverage.json

Định nghĩa
  - mốc = max(published_date) toàn Silver; cửa sổ = (mốc - 12 tháng, mốc], tức published_date > mốc - 12 tháng và <= mốc.
  - phạm vi dòng: identity_tier = 'identified' và unit_price > 0 và trong cửa sổ.
  - mức gom (a): comparison_key (không NULL);
    (b): manufacturer_key | model_loose | base_unit (cả ba khác NULL/rỗng);
    (c): product_group_l1 + product_group_l2 (mức nhóm hàng, không phải sản phẩm; tính cả/không tính 'Chưa phân loại').
  - "kết quả" = số dòng (một dòng Silver = một kết quả trúng thầu) trong nhóm; "sản phẩm" = một nhóm theo mức gom.
  - 'đơn vị mua' = buyer_code phân biệt (NULL không tính).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402

import duckdb  # noqa: E402

RUN = "20261031_222552_210629"
ROOT = project_root()
OUT = ROOT / "reports/gold_prep"
SILVER_GLOB = (ROOT / "data/silver/equipments/**/*.parquet").as_posix()
con = duckdb.connect()
con.execute(f"create view s as select * from read_parquet('{SILVER_GLOB}', union_by_name=true)")
assert con.execute("select list(distinct transform_run_id) from s").fetchone()[0] == [RUN]

anchor = con.execute("select max(published_date) from s").fetchone()[0]
start = con.execute("select cast(? as date) - interval 12 month", [anchor]).fetchone()[0].date()
S = {"run": RUN, "anchor": str(anchor), "window_start_exclusive": str(start)}
pct = lambda a, b: round(100 * a / b, 2) if b else None

con.execute("""create table w as
  select source_id, buyer_code, comparison_key ck, manufacturer_key mk, model_loose ml, base_unit bu,
         product_group_l1 g1, product_group_l2 g2, unit_price, published_date
  from s where identity_tier = 'identified' and unit_price > 0 and published_date > ? and published_date <= ?""", [start, anchor])
W = con.execute("select count(*) from w").fetchone()[0]
S["rows_in_window"] = W
S["rows_identified_all_time"] = con.execute("select count(*) from s where identity_tier='identified'").fetchone()[0]
S["rows_identified_price_pos_all_time"] = con.execute("select count(*) from s where identity_tier='identified' and unit_price>0").fetchone()[0]
S["rows_all_in_window_any_tier"] = con.execute("select count(*) from s where published_date > ? and published_date <= ?", [start, anchor]).fetchone()[0]
S["rows_price_pos_in_window_any_tier"] = con.execute("select count(*) from s where unit_price>0 and published_date > ? and published_date <= ?", [start, anchor]).fetchone()[0]


def level(name, key_expr, where):
    con.execute("drop table if exists g")
    con.execute(f"""create table g as select {key_expr} k, count(*) n, count(distinct buyer_code) nb from w where {where} group by 1""")
    scope_rows = con.execute(f"select count(*) from w where {where}").fetchone()[0]
    prods = con.execute("select count(*) from g").fetchone()[0]
    res = {"name": name, "rows_in_scope": scope_rows, "pct_of_window_rows": pct(scope_rows, W), "products": prods, "thresholds": {}}
    for t in (1, 3, 5):
        p, r = con.execute("select count(*), coalesce(sum(n),0) from g where n >= ?", [t]).fetchone()
        res["thresholds"][f">={t}"] = {"products": p, "pct_products": pct(p, prods), "rows": int(r), "pct_rows_of_scope": pct(r, scope_rows),
                                       "pct_rows_of_window": pct(r, W)}
    buyers = {}
    for t in (1, 3, 5):
        p, r = con.execute("select count(*), coalesce(sum(n),0) from g where nb >= ?", [t]).fetchone()
        buyers[f">={t}"] = {"products": p, "pct_products": pct(p, prods), "rows": int(r), "pct_rows_of_scope": pct(r, scope_rows)}
    res["distinct_buyers_thresholds"] = buyers
    # trung vị/phân vị số dòng mỗi sản phẩm để hình dung đuôi dài
    res["rows_per_product"] = dict(zip(("median", "p90", "max"), con.execute("select median(n), quantile_cont(n, 0.9), max(n) from g").fetchone()))
    return res


S["levels"] = {
    "a_comparison_key": level("(a) comparison_key", "ck", "ck is not null and ck <> ''"),
    "b_mk_modelloose_baseunit": level("(b) manufacturer_key | model_loose | base_unit", "mk || '|' || ml || '|' || bu",
                                      "mk is not null and mk <> '' and ml is not null and ml <> '' and bu is not null and bu <> ''"),
    "c_group_incl_unclassified": level("(c) nhóm cấp 1 + cấp 2 (cả 'Chưa phân loại')", "g1 || ' / ' || g2", "g1 is not null and g2 is not null"),
    "c_group_excl_unclassified": level("(c') nhóm cấp 1 + cấp 2 (bỏ 'Chưa phân loại')", "g1 || ' / ' || g2",
                                       "g1 is not null and g2 is not null and g2 <> 'Chưa phân loại'"),
}
# kiểm tra: số dòng thiếu từng thành phần của (b), và mức (a) có NULL không
S["checks"] = {
    "window_rows_ck_null": con.execute("select count(*) from w where ck is null or ck=''").fetchone()[0],
    "window_rows_mk_null": con.execute("select count(*) from w where mk is null or mk=''").fetchone()[0],
    "window_rows_ml_null": con.execute("select count(*) from w where ml is null or ml=''").fetchone()[0],
    "window_rows_bu_null": con.execute("select count(*) from w where bu is null or bu=''").fetchone()[0],
    "window_rows_buyer_null": con.execute("select count(*) from w where buyer_code is null").fetchone()[0],
    "window_rows_unclassified": con.execute("select count(*) from w where g2='Chưa phân loại'").fetchone()[0],
    "window_distinct_buyers": con.execute("select count(distinct buyer_code) from w").fetchone()[0],
}
# (a) vs (b) trên cùng tập dòng có đủ cả hai khóa
both = "ck is not null and ck <> '' and mk <> '' and ml <> '' and bu <> '' and mk is not null and ml is not null and bu is not null"
a_n = con.execute(f"select count(distinct ck) from w where {both}").fetchone()[0]
b_n = con.execute(f"select count(distinct mk||'|'||ml||'|'||bu) from w where {both}").fetchone()[0]
S["a_vs_b_same_rows"] = {"rows": con.execute(f"select count(*) from w where {both}").fetchone()[0], "products_a": a_n, "products_b": b_n}
(OUT / "reference_price_coverage.json").write_text(json.dumps(S, ensure_ascii=False, indent=2), encoding="utf-8")


def fmt(x):
    return f"{int(round(x)):,}".replace(",", ".")


def pc(x):
    return "—" if x is None else f"{x:.2f}".replace(".", ",") + "%"


L = []
L.append("# Độ phủ cho trang \"giá tham khảo 12 tháng\"\n")
L.append(f"Chỉ đọc Silver run `{RUN}`. Script `reports/gold_prep/reference_price_coverage.py`; số máy đọc `reference_price_coverage.json`. Chưa sửa config/src/dữ liệu.\n")
L.append("## Định nghĩa\n")
L.append(f"- Mốc = `published_date` lớn nhất = **{anchor}**. Cửa sổ 12 tháng = `published_date` trong ({start}, {anchor}] (không tính ngày {start}).")
L.append("- Phạm vi dòng: `identity_tier = 'identified'` và `unit_price > 0` và trong cửa sổ. Một dòng Silver = một kết quả.")
L.append("- \"Sản phẩm\" = một nhóm theo mức gom. \"≥k\" = nhóm có ít nhất k dòng trong cửa sổ.")
L.append("- % dòng = tỷ lệ dòng nằm trong các nhóm có ≥k dòng, so với (i) dòng thuộc phạm vi của mức đó và (ii) toàn bộ dòng đủ điều kiện trong cửa sổ.\n")
L.append(f"Dòng trong cửa sổ, đủ điều kiện (identified, giá > 0): **{fmt(W)}**. Để so: mọi dòng trong cửa sổ {fmt(S['rows_all_in_window_any_tier'])}; có giá > 0 (mọi tầng) {fmt(S['rows_price_pos_in_window_any_tier'])}. Toàn kỳ: identified {fmt(S['rows_identified_all_time'])} ({fmt(S['rows_identified_price_pos_all_time'])} có giá > 0).\n")
L.append("## Kết quả\n")
for key, lv in S["levels"].items():
    L.append(f"### {lv['name']}\n")
    rp = lv["rows_per_product"]
    L.append(f"Phạm vi: {fmt(lv['rows_in_scope'])} dòng ({pc(lv['pct_of_window_rows'])} dòng đủ điều kiện); **{fmt(lv['products'])} sản phẩm**; số dòng/sản phẩm: trung vị {fmt(rp['median'])}, P90 {fmt(rp['p90'])}, lớn nhất {fmt(rp['max'])}.\n")
    L.append("| Ngưỡng | Sản phẩm | % sản phẩm | Dòng | % dòng trong phạm vi | % dòng đủ điều kiện (toàn cửa sổ) |\n|---|---:|---:|---:|---:|---:|")
    for t, v in lv["thresholds"].items():
        L.append(f"| {t.replace('>=', '≥')} kết quả | {fmt(v['products'])} | {pc(v['pct_products'])} | {fmt(v['rows'])} | {pc(v['pct_rows_of_scope'])} | {pc(v['pct_rows_of_window'])} |")
    if key == "a_comparison_key":
        L.append("\nThêm cho mức (a) — số đơn vị mua (`buyer_code`) phân biệt trong nhóm:\n")
        L.append("| Ngưỡng | Sản phẩm | % sản phẩm | Dòng | % dòng trong phạm vi |\n|---|---:|---:|---:|---:|")
        for t, v in lv["distinct_buyers_thresholds"].items():
            L.append(f"| ≥{t[2:]} đơn vị mua khác nhau | {fmt(v['products'])} | {pc(v['pct_products'])} | {fmt(v['rows'])} | {pc(v['pct_rows_of_scope'])} |")
    L.append("")
c = S["checks"]
ab = S["a_vs_b_same_rows"]
L.append("## Kiểm tra và lưu ý\n")
L.append(f"- Trong cửa sổ: thiếu `comparison_key` {fmt(c['window_rows_ck_null'])}; thiếu `manufacturer_key` {fmt(c['window_rows_mk_null'])}, `model_loose` {fmt(c['window_rows_ml_null'])}, `base_unit` {fmt(c['window_rows_bu_null'])} dòng; dòng 'Chưa phân loại' {fmt(c['window_rows_unclassified'])}; thiếu `buyer_code` {fmt(c['window_rows_buyer_null'])}; {fmt(c['window_distinct_buyers'])} đơn vị mua phân biệt.")
L.append(f"- Trên cùng {fmt(ab['rows'])} dòng có đủ cả hai khóa: mức (a) cho {fmt(ab['products_a'])} sản phẩm, mức (b) cho {fmt(ab['products_b'])} sản phẩm. Khác biệt do (a) dùng `model_match_key` + `unit_compare`, (b) dùng `model_loose` + `base_unit`.")
L.append("- Mức (c) là nhóm hàng (vài chục nhóm), không phải sản phẩm: ≥k gần như luôn đạt; chỉ cho ngữ cảnh, không phải giá tham khảo của một mặt hàng.")
L.append("- 'Có ≥k kết quả' mới là độ phủ số lượng; chưa đo mức đồng nhất giá trong nhóm (xem `reports/key_strictness`: model_loose có thể gộp mặt hàng khác nhau) và chưa lọc `price_outlier`/`suspected_total`.")
(OUT / "REFERENCE_PRICE_COVERAGE.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("OK")
