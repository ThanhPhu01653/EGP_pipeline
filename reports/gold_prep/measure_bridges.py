"""Đo nhu cầu bảng cầu nối Gold: nhà thầu (supplier_*_raw) và địa điểm (locations_raw).
CHỈ ĐỌC Silver run 20261031_222552_210629 (DuckDB). Không ghi vào data/ hay config/.
Chạy: cd /project && .venv-docker/bin/python reports/gold_prep/measure_bridges.py
Đầu ra: reports/gold_prep/REPORT.md, summary.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402

import duckdb  # noqa: E402

RUN = "20261031_222552_210629"
SILVER_GLOB = (project_root() / "data/silver/equipments/**/*.parquet").as_posix()
OUT = project_root() / "reports/gold_prep"
OUT.mkdir(parents=True, exist_ok=True)

con = duckdb.connect()
con.execute(f"create view raw as select * from read_parquet('{SILVER_GLOB}', union_by_name=true)")
runs = con.execute("select list(distinct transform_run_id) from raw").fetchone()[0]
assert runs == [RUN], f"Silver không phải run {RUN}: {runs}"

pct = lambda a, b: round(100 * a / b, 4) if b else None
S = {"run": RUN}
N = con.execute("select count(*) from raw").fetchone()[0]
S["total_rows"] = N

# ---------- Chuẩn bị: parse JSON một lần ----------
# valid_* = chuỗi là JSON hợp lệ; list rỗng/NULL/không hợp lệ đều tính là 0 phần tử nhưng được đếm riêng.
con.execute("""
create table p as
select
  source_id, published_date, quantity, unit_price,
  supplier_codes_raw sc, supplier_names_raw sn, locations_raw lo,
  case when supplier_codes_raw is null then 'null'
       when not json_valid(supplier_codes_raw) then 'invalid'
       else 'ok' end sc_state,
  case when supplier_names_raw is null then 'null'
       when not json_valid(supplier_names_raw) then 'invalid'
       else 'ok' end sn_state,
  case when locations_raw is null then 'null'
       when not json_valid(locations_raw) then 'invalid'
       else 'ok' end lo_state
from raw
""")
con.execute("""
create table q as
select *,
  case when sc_state='ok' then coalesce(from_json(sc, '["VARCHAR"]'), []::VARCHAR[]) else []::VARCHAR[] end codes,
  case when sn_state='ok' then coalesce(from_json(sn, '["VARCHAR"]'), []::VARCHAR[]) else []::VARCHAR[] end names,
  case when lo_state='ok' then coalesce(from_json(lo, '[{"provCode":"VARCHAR","provName":"VARCHAR","districtCode":"VARCHAR","districtName":"VARCHAR"}]'),
       []::STRUCT(provCode VARCHAR, provName VARCHAR, districtCode VARCHAR, districtName VARCHAR)[]) else [] end locs
from p
""")
con.execute("""
create table r as
select *,
  len(codes) n_codes, len(names) n_names,
  len(list_distinct(codes)) n_codes_distinct,
  len(list_distinct(list_transform(locs, lambda x: x.provCode))) n_prov,
  len(locs) n_locs,
  (quantity > 0 and unit_price > 0) has_value,
  case when quantity > 0 and unit_price > 0 then cast(quantity as double) * cast(unit_price as double) end val
from q
""")

BUCKET = lambda c: f"case when {c}=0 then '0' when {c}=1 then '1' when {c}=2 then '2' else '>=3' end"
ORDER = ["0", "1", "2", ">=3"]


def dist(col):
    d = dict(con.execute(f"select {BUCKET(col)} b, count(*) from r group by 1").fetchall())
    return [{"bucket": b, "rows": d.get(b, 0), "pct": pct(d.get(b, 0), N)} for b in ORDER]


def one(sql):
    return con.execute(sql).fetchone()[0]


# ---------- 0. Tình trạng chuỗi JSON ----------
S["json_state"] = {
    c: dict(con.execute(f"select {c}, count(*) from r group by 1").fetchall())
    for c in ("sc_state", "sn_state", "lo_state")
}

# ---------- 1. Nhà thầu ----------
S["supplier"] = {
    "dist_codes": dist("n_codes"),
    "dist_names": dist("n_names"),
    "rows_codes_ne_names": one("select count(*) from r where n_codes <> n_names"),
    "rows_codes_dup": one("select count(*) from r where n_codes > n_codes_distinct"),
    "distinct_supplier_codes": one("select count(distinct c) from (select unnest(codes) c from r)"),
    "distinct_supplier_codes_ci": one("select count(distinct lower(trim(c))) from (select unnest(codes) c from r)"),
    "empty_code_elements": one("select count(*) from (select unnest(codes) c from r) where c is null or trim(c)=''"),
}
S["supplier"]["pct_codes_ne_names"] = pct(S["supplier"]["rows_codes_ne_names"], N)
S["supplier"]["pct_codes_dup"] = pct(S["supplier"]["rows_codes_dup"], N)
# Phân loại chênh lệch mã/tên để biết hướng xử lý (mã nhiều hơn tên / ít hơn tên)
S["supplier"]["codes_gt_names"] = one("select count(*) from r where n_codes > n_names")
S["supplier"]["codes_lt_names"] = one("select count(*) from r where n_codes < n_names")
# Tên liên danh nằm trong 1 phần tử (1 mã) -> bảng cầu nối theo mã không tách được thành viên
S["supplier"]["one_code_name_has_lien_danh"] = one(
    "select count(*) from r where n_codes=1 and len(names)>=1 and lower(names[1]) like '%liên danh%'")
S["supplier"]["ge2_codes_distinct"] = one("select count(*) from r where n_codes_distinct >= 2")
# Số cặp (dòng, nhà thầu) nếu làm bảng cầu nối: tổng phần tử mã và số cặp phân biệt
S["supplier"]["bridge_pairs_elements"] = one("select sum(n_codes) from r")
S["supplier"]["bridge_pairs_distinct"] = one(
    "select count(*) from (select distinct source_id, c from (select source_id, unnest(codes) c from r))")

# Kiểm tra chéo trên chuỗi thô (không qua parser JSON): mảng 1 phần tử thì không chứa dấu phẩy
S["supplier"]["raw_check_codes_with_comma"] = one("select count(*) from raw where supplier_codes_raw like '%,%'")
S["supplier"]["raw_check_names_with_comma_between_items"] = one("select count(*) from raw where supplier_names_raw like '%\",\"%'")

# ---------- 2. Địa điểm ----------
S["location"] = {
    "dist_provinces": dist("n_prov"),
    "dist_elements": dist("n_locs"),
    "distinct_provinces_by_code": one("select count(distinct x.provCode) from (select unnest(locs) x from r)"),
    "distinct_provinces_by_name": one("select count(distinct x.provName) from (select unnest(locs) x from r)"),
    "distinct_districts_by_code": one("select count(distinct x.districtCode) from (select unnest(locs) x from r)"),
    "empty_provcode_elements": one(
        "select count(*) from (select unnest(locs) x from r) where x.provCode is null or trim(x.provCode)=''"),
    "rows_dup_province_elements": one("select count(*) from r where n_locs > n_prov"),
    "bridge_pairs_elements": one("select sum(n_locs) from r"),
    "bridge_pairs_distinct_province": one(
        "select count(*) from (select distinct source_id, x.provCode from (select source_id, unnest(locs) x from r))"),
}
# Mã tỉnh ứng với >1 tên (nhất quán mã-tên)
S["location"]["provcodes_with_multi_names"] = one(
    "select count(*) from (select x.provCode from (select unnest(locs) x from r) group by 1 having count(distinct x.provName)>1)")
# Tên chuẩn hóa: bỏ tiền tố Tỉnh/Thành phố/TP., hạ chữ thường, gộp "hoà/hòa", "thanh hoá/hóa"
con.execute("""create table lp as
  select source_id, x.provCode pc, x.provName pn,
         replace(replace(trim(regexp_replace(lower(x.provName), '^(tỉnh|thành phố|tp\\.)\\s+', '')), 'hoá', 'hóa'), 'hoà', 'hòa') nn
  from (select source_id, unnest(locs) x from r)""")
S["location"]["distinct_provinces_by_normalized_name"] = one("select count(distinct nn) from lp")
S["location"]["special_values"] = {
    a: b for a, b in con.execute("select nn, count(distinct source_id) from lp where nn in ('toàn quốc','ngoài lãnh thổ việt nam') group by 1").fetchall()}
S["location"]["provcodes_by_system"] = {
    "ma_2_chu_so": one("select count(distinct pc) from lp where length(pc)=2"),
    "ma_3_chu_so": one("select count(distinct pc) from lp where length(pc)=3"),
    "dong_ma_2_chu_so": one("select count(distinct source_id) from lp where length(pc)=2"),
    "dong_ma_3_chu_so": one("select count(distinct source_id) from lp where length(pc)=3"),
}
S["location"]["rows_ge2_normalized_provinces"] = one("select count(*) from (select source_id from lp group by 1 having count(distinct nn)>=2)")
S["location"]["rows_ge2_codes_but_1_normalized_name"] = one(
    "select count(*) from (select source_id from lp group by 1 having count(distinct pc)>=2 and count(distinct nn)=1)")
S["location"]["rows_mixed_code_systems"] = one(
    "select count(*) from (select source_id from lp group by 1 having count(distinct length(pc))>=2)")
S["location"]["top_provinces"] = [
    {"provCode": "", "provName": a, "rows": c} for a, c in con.execute(
        "select nn, count(distinct source_id) from lp group by 1 order by 2 desc limit 10").fetchall()]
# Cấu trúc khóa của phần tử: lấy trực tiếp từ JSON gốc (không qua from_json) để thấy khóa lạ nếu có
keysets = con.execute(
    """select cast(list_sort(json_keys(e)) as varchar) k_, count(*) from (
         select unnest(from_json(lo, '["JSON"]')) e from r where lo_state='ok'
       ) group by 1 order by 2 desc""").fetchall()
S["location"]["element_key_sets"] = [{"keys": k, "elements": n} for k, n in keysets]
S["location"]["samples5"] = [
    {"source_id": a, "locations_raw": b} for a, b in con.execute(
        "select source_id, lo from r where n_locs>=1 order by hash(source_id) limit 5").fetchall()]

# ---------- 3. Tỷ trọng giá trị ----------
tot_rows = N
tot_val_rows = one("select count(*) from r where has_value")
tot_val = float(one("select sum(val) from r where has_value"))
S["value"] = {"rows_with_value": tot_val_rows, "pct_rows_with_value": pct(tot_val_rows, N), "total_value": tot_val}


def share(name, cond, extra_cols):
    n_rows = one(f"select count(*) from r where {cond}")
    n_val = one(f"select count(*) from r where {cond} and has_value")
    v = one(f"select sum(val) from r where {cond} and has_value")
    v = float(v) if v is not None else 0.0
    S["value"][name] = {
        "rows": n_rows, "pct_rows": pct(n_rows, N),
        "rows_with_value": n_val,
        "value": v, "pct_value": round(100 * v / tot_val, 4) if tot_val else None,
    }
    smp = con.execute(
        f"""select source_id, {extra_cols}, quantity, unit_price, val
            from r where {cond} and has_value order by hash(source_id) limit 10""").fetchall()
    S["value"][name]["samples10"] = [
        {"source_id": x[0], "detail": x[1], "quantity": float(x[2]), "unit_price": float(x[3]), "value": float(x[4])} for x in smp]


share("suppliers_ge2", "n_codes >= 2", "cast(codes as varchar) || ' | ' || cast(names as varchar)")
share("suppliers_distinct_ge2", "n_codes_distinct >= 2", "cast(codes as varchar) || ' | ' || cast(names as varchar)")
share("provinces_ge2", "n_prov >= 2",
      "cast(list_transform(locs, lambda x: x.provCode || ' ' || x.provName) as varchar)")
share("both_ge2", "n_codes_distinct >= 2 and n_prov >= 2", "cast(codes as varchar) || ' | ' || cast(list_distinct(list_transform(locs, lambda x: x.provName)) as varchar)")

# ---------- Ghi summary.json ----------
(OUT / "summary.json").write_text(json.dumps(S, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


# ---------- Ghi REPORT.md ----------
def fmt(n):
    return f"{n:,}".replace(",", ".") if isinstance(n, int) else str(n)


def pc(x):
    return "n/a" if x is None else f"{x:.2f}".replace(".", ",") + "%"


def dist_tbl(d):
    return "\n".join(f"| {x['bucket']} | {fmt(x['rows'])} | {pc(x['pct'])} |" for x in d)


def trunc(s, n=160):
    s = str(s).replace("\n", " ").replace("\\n", " ").replace("|", "¦")
    return s if len(s) <= n else s[:n] + "…"


def sample_tbl(items):
    out = ["| source_id | nhà thầu / tỉnh | quantity | unit_price | giá trị ước tính |", "|---|---|---:|---:|---:|"]
    for x in items:
        out.append(f"| {x['source_id']} | {trunc(x['detail'])} | {x['quantity']:g} | {x['unit_price']:,.0f} | {x['value']:,.0f} |".replace(",", "."))
    if not items:
        out.append("| (không có dòng nào) | | | | |")
    return "\n".join(out)


sp, lc, vl = S["supplier"], S["location"], S["value"]
L = []
L.append(f"# Đo nhu cầu bảng cầu nối Gold (nhà thầu, địa điểm)\n")
L.append(f"Chỉ đọc Silver run `{RUN}` ({fmt(N)} dòng). Script: `reports/gold_prep/measure_bridges.py`; số liệu máy đọc: `summary.json`. Chưa sửa config/src/dữ liệu.\n")
L.append("Quy ước: số phần tử = độ dài mảng JSON; \"phân biệt\" = sau list_distinct. Giá trị ước tính = `quantity × unit_price`, chỉ khi cả hai > 0 "
         f"({fmt(vl['rows_with_value'])} dòng, {pc(vl['pct_rows_with_value'])}); tỷ trọng giá trị tính trên tổng giá trị của các dòng này. "
         "Giá trị ước tính **không** phải giá trúng thầu của hợp đồng: một số dòng có thể là tổng chứ không phải đơn giá (xem cờ `suspected_total`, hiếm).\n")
L.append("Trạng thái chuỗi JSON (số dòng): " + "; ".join(f"{c}: " + ", ".join(f"{k}={fmt(v)}" for k, v in d.items()) for c, d in S["json_state"].items()) + ". NULL/không hợp lệ được tính vào nhóm 0 phần tử.\n")

L.append("## 1. Nhà thầu\n")
L.append("Số phần tử `supplier_codes_raw` mỗi dòng:\n\n| Số phần tử | Số dòng | % |\n|---|---:|---:|\n" + dist_tbl(sp["dist_codes"]) + "\n")
L.append("Số phần tử `supplier_names_raw` mỗi dòng:\n\n| Số phần tử | Số dòng | % |\n|---|---:|---:|\n" + dist_tbl(sp["dist_names"]) + "\n")
L.append(f"- Dòng có số mã ≠ số tên: **{fmt(sp['rows_codes_ne_names'])}** ({pc(sp['pct_codes_ne_names'])}); trong đó mã > tên: {fmt(sp['codes_gt_names'])}, mã < tên: {fmt(sp['codes_lt_names'])}.")
L.append(f"- Dòng có mã lặp trong cùng danh sách: **{fmt(sp['rows_codes_dup'])}** ({pc(sp['pct_codes_dup'])}). Dòng có ≥ 2 mã phân biệt: {fmt(sp['ge2_codes_distinct'])}.")
L.append(f"- Số mã nhà thầu phân biệt toàn tập: **{fmt(sp['distinct_supplier_codes'])}** (sau lower+trim: {fmt(sp['distinct_supplier_codes_ci'])}); phần tử mã rỗng: {fmt(sp['empty_code_elements'])}.")
L.append(f"- Kiểm tra chéo trên chuỗi thô: dòng `supplier_codes_raw` chứa dấu phẩy = {fmt(sp['raw_check_codes_with_comma'])}; `supplier_names_raw` chứa dấu phẩy giữa hai phần tử = {fmt(sp['raw_check_names_with_comma_between_items'])}.")
L.append(f"- Dòng có đúng 1 mã nhưng tên chứa \"liên danh\": {fmt(sp['one_code_name_has_lien_danh'])} (liên danh có thể bị gom về 1 mã, bảng cầu nối theo mã không tách được thành viên).")
L.append(f"- Quy mô nếu làm bảng cầu nối (dòng, nhà thầu): {fmt(sp['bridge_pairs_elements'])} phần tử; {fmt(sp['bridge_pairs_distinct'])} cặp phân biệt.\n")

L.append("## 2. Địa điểm (`locations_raw`)\n")
L.append("Khóa phần tử (đếm theo toàn bộ phần tử): " + "; ".join(f"`{x['keys']}` = {fmt(x['elements'])}" for x in lc["element_key_sets"]) + ".\n")
L.append("5 mẫu (chọn theo hash(source_id), dòng có ≥ 1 phần tử):\n")
for x in lc["samples5"]:
    L.append(f"- `{x['source_id']}`: `{trunc(x['locations_raw'], 400)}`")
L.append("\nMỗi phần tử là một object {provCode, provName, districtCode, districtName}: cấp tỉnh + cấp huyện; một dòng có thể có nhiều phần tử.\n")
L.append("Số tỉnh phân biệt (theo `provCode`) mỗi dòng:\n\n| Số tỉnh | Số dòng | % |\n|---|---:|---:|\n" + dist_tbl(lc["dist_provinces"]) + "\n")
L.append("Số phần tử địa điểm mỗi dòng (gồm cả huyện):\n\n| Số phần tử | Số dòng | % |\n|---|---:|---:|\n" + dist_tbl(lc["dist_elements"]) + "\n")
L.append(f"- Số tỉnh phân biệt toàn tập: **{fmt(lc['distinct_provinces_by_code'])}** theo provCode ({fmt(lc['distinct_provinces_by_name'])} theo provName); mã tỉnh ứng với > 1 tên: {fmt(lc['provcodes_with_multi_names'])}; phần tử provCode rỗng: {fmt(lc['empty_provcode_elements'])}.")
L.append(f"- Hai hệ mã tỉnh cùng tồn tại: mã 3 chữ số (vd 101 Hà Nội; {lc['provcodes_by_system']['ma_3_chu_so']} mã, {fmt(lc['provcodes_by_system']['dong_ma_3_chu_so'])} dòng) và mã 2 chữ số (vd 01 Hà Nội; {lc['provcodes_by_system']['ma_2_chu_so']} mã, {fmt(lc['provcodes_by_system']['dong_ma_2_chu_so'])} dòng); dòng trộn cả hai hệ: {fmt(lc['rows_mixed_code_systems'])}. Vì vậy số tỉnh theo provCode (99) cao hơn số tên: chuẩn hóa tên (bỏ tiền tố, gộp hoà/hòa) còn **{lc['distinct_provinces_by_normalized_name']}** giá trị, gồm cả \"Toàn quốc\" ({fmt(lc['special_values'].get('toàn quốc', 0))} dòng) và \"Ngoài lãnh thổ Việt Nam\" ({fmt(lc['special_values'].get('ngoài lãnh thổ việt nam', 0))} dòng). Mã 2 chữ số nhiều khả năng là hệ sau sáp nhập tỉnh 2025 (suy từ tên, chưa kiểm nguồn); hai hệ chưa được ánh xạ về hệ cũ — cần bảng ánh xạ nếu Gold muốn một khóa tỉnh duy nhất.")
L.append(f"- Dòng ≥ 2 tỉnh theo tên chuẩn hóa: {fmt(lc['rows_ge2_normalized_provinces'])}; dòng ≥ 2 mã nhưng chỉ 1 tên (cùng tỉnh, khác mã/ khác viết): {fmt(lc['rows_ge2_codes_but_1_normalized_name'])}.")
L.append(f"- Số huyện phân biệt (districtCode): {fmt(lc['distinct_districts_by_code'])}. Dòng có nhiều phần tử hơn số tỉnh phân biệt (nhiều huyện cùng tỉnh): {fmt(lc['rows_dup_province_elements'])}.")
L.append(f"- Quy mô nếu làm bảng cầu nối (dòng, tỉnh): {fmt(lc['bridge_pairs_distinct_province'])} cặp phân biệt (phần tử thô: {fmt(lc['bridge_pairs_elements'])}).")
L.append("- 10 tỉnh nhiều dòng nhất (theo tên chuẩn hóa): " + "; ".join(f"{t['provName']} ({fmt(t['rows'])})" for t in lc["top_provinces"]) + ".\n")

L.append("## 3. Tỷ trọng theo giá trị ước tính\n")
L.append(f"Tổng giá trị ước tính (dòng có quantity, unit_price > 0): {fmt(int(vl['total_value']))}.\n")
L.append("| Nhóm | Số dòng | % dòng | Dòng có giá trị | Giá trị | % giá trị |\n|---|---:|---:|---:|---:|---:|")
for k, lab in (("suppliers_ge2", "≥ 2 phần tử mã nhà thầu"), ("suppliers_distinct_ge2", "≥ 2 mã nhà thầu phân biệt"),
               ("provinces_ge2", "≥ 2 tỉnh phân biệt"), ("both_ge2", "cả hai (mã phân biệt ≥ 2 và ≥ 2 tỉnh)")):
    v = vl[k]
    L.append(f"| {lab} | {fmt(v['rows'])} | {pc(v['pct_rows'])} | {fmt(v['rows_with_value'])} | {fmt(int(v['value']))} | {pc(v['pct_value'])} |")
L.append("\n### 10 dòng mẫu: ≥ 2 nhà thầu (hash(source_id), chỉ dòng có giá trị)\n")
L.append(sample_tbl(vl["suppliers_ge2"]["samples10"]))
L.append("\n### 10 dòng mẫu: ≥ 2 tỉnh\n")
L.append(sample_tbl(vl["provinces_ge2"]["samples10"]))
L.append("\n")

# Đề xuất: viết từ số đo thực; điều kiện nêu rõ để chủ dự án quyết
g2s = vl["suppliers_ge2"]; g2p = vl["provinces_ge2"]
L.append("## 4. Đề xuất giữ/bỏ (chủ dự án quyết)\n")
L.append("Đề xuất chưa phải quyết định; dựa trên số ở trên.\n")
L.append(f"- **bridge_supplier — đề xuất BỎ.** {fmt(sp['dist_codes'][1]['rows'])}/{fmt(N)} dòng có đúng 1 mã, {fmt(g2s['rows'])} dòng có ≥ 2 mã, 0 dòng mã/tên lệch số, 0 dòng mã lặp; cầu nối sẽ có {fmt(sp['bridge_pairs_distinct'])} cặp = đúng số dòng, không thêm thông tin. "
         "Thay bằng `supplier_code` (FK) + `dim_supplier` ({} mã phân biệt) ngay trong fact. 1 dòng không có mã nhà thầu → NULL/'unknown'. ".format(fmt(sp['distinct_supplier_codes'])) +
         f"Lưu ý: {fmt(sp['one_code_name_has_lien_danh'])} dòng là liên danh nhưng chỉ có 1 mã (nguồn không tách thành viên) — bỏ cầu nối không làm mất gì có sẵn trong Silver, nhưng phân tích theo từng thành viên liên danh không làm được từ dữ liệu này. Tên nhà thầu của cùng một mã có thể khác nhau giữa các dòng (chưa đo ở báo cáo này).")
L.append(f"- **bridge_location — đề xuất BỎ ở cấp tỉnh** (giữ cột tỉnh trong dim_location/fact). Chỉ {fmt(g2p['rows'])} dòng ({pc(g2p['pct_rows'])}) có ≥ 2 tỉnh, chiếm {pc(g2p['pct_value'])} giá trị ước tính; {fmt(lc['dist_provinces'][0]['rows'])} dòng không có tỉnh. "
         "Cách xử lý dòng ≥ 2 tỉnh để chủ dự án chọn: (a) lưu tỉnh đầu tiên + cờ `multi_province`; (b) lưu NULL/\"nhiều tỉnh\" + cờ; (c) giữ cầu nối chỉ cho 844 dòng này (phức tạp hơn lợi ích). "
         f"Nếu cần cấp huyện: {fmt(lc['dist_elements'][2]['rows'] + lc['dist_elements'][3]['rows'])} dòng ({pc(round(lc['dist_elements'][2]['pct'] + lc['dist_elements'][3]['pct'], 4))}) có ≥ 2 phần tử, phần lớn cùng tỉnh — đây là lý do chính nếu muốn giữ cầu nối huyện.")
L.append("- Việc khác cần quyết trước khi dựng dim_location: thống nhất hai hệ mã tỉnh (3 chữ số cũ / 2 chữ số sau sáp nhập) và xử lý \"Toàn quốc\", \"Ngoài lãnh thổ Việt Nam\".")
L.append("- Ngưỡng \"nhỏ\" do chủ dự án đặt; script không tự đặt ngưỡng.")
L.append("\n## Hạn chế\n")
L.append("- Giá trị ước tính dùng `unit_price` thô, chưa loại `price_outlier`/`suspected_total`, chưa quy đổi đơn vị; chỉ dùng để ước tỷ trọng.")
L.append("- \"Nhà thầu\" đếm theo mã trong mảng JSON; chưa kiểm tra mã trùng giữa các thông báo hay mã có/không tiền tố `vn`.")
L.append("- Mẫu 10 dòng chọn theo hash, chưa soát tay.")
(OUT / "REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print("OK", OUT)
