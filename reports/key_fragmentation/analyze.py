"""Chẩn đoán vì sao cùng một sản phẩm chỉ trùng vài lần: CHỈ ĐỌC Silver run 20261031_222552_210629, config/payload_template.json, src/.

Không sửa src/config/dữ liệu. Chỉ báo số và ví dụ, không đề xuất sửa quy tắc.
Ghi: reports/key_fragmentation/REPORT.md + các CSV cùng thư mục. Nhận xét viết tay (nếu có) đọc từ conclusions.md cùng thư mục.

Chạy:  .venv-docker/bin/python reports/key_fragmentation/analyze.py     (Windows: .\\.venv\\Scripts\\python.exe ...)
"""
import csv
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402

import duckdb  # noqa: E402
import gold_load as gl  # noqa: E402   (chỉ dùng parse_locations, load_province_map)
import numpy as np  # noqa: E402
from rapidfuzz import fuzz, process  # noqa: E402

try:
    sys.stdout.reconfigure(encoding="utf-8")
except (AttributeError, ValueError):
    pass

RUN = "20261031_222552_210629"
ROOT = project_root()
OUT = ROOT / "reports/key_fragmentation"
SILVER_GLOB = (ROOT / "data/silver/equipments/**/*.parquet").as_posix()
PAYLOAD = ROOT / "config/payload_template.json"
HANG_CUTOFF = 85          # ngưỡng ratio (0-100) để liệt kê cặp hãng giống nhau
MODEL_CUTOFF = 88         # ngưỡng ratio để liệt kê cặp model giống nhau trong cùng hãng
MODEL_MAX_PER_BRAND = 8000
T0 = time.time()
md = []                   # các dòng của REPORT.md


def log(msg):
    print(f"[{time.time() - T0:6.1f}s] {msg}", flush=True)


def fmt(n):
    return f"{n:,}".replace(",", ".") if isinstance(n, int) else str(n)


def pct(a, b):
    return f"{100.0 * a / b:.2f}%" if b else "n/a"


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    for r in rows:
        out.append("| " + " | ".join(str(c).replace("|", "\\|").replace("\r", " ").replace("\n", " ") if c is not None else "" for c in r) + " |")
    return out


def write_csv(name, headers, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)


con = duckdb.connect()
con.execute("SET memory_limit='2GB'")
con.execute("SET threads=2")
con.execute(f"create view s as select * from read_parquet('{SILVER_GLOB}', union_by_name=true)")
runs = [r[0] for r in con.execute("select distinct transform_run_id from s").fetchall()]
if runs != [RUN]:
    raise SystemExit(f"DỪNG: Silver không chỉ có run {RUN}: {runs}")
con.execute("""create table t as select source_id, lower(trim(regexp_replace(equipment_name, '\\s+', ' ', 'g'))) eq, equipment_name,
    manufacturer_key, manufacturer_status, manufacturer_raw, model, model_raw, model_loose, unit_raw, unit_compare, base_unit,
    comparison_key, identity_tier, hs_code_raw, category_raw, buyer_code, published_date, locations_raw from s""")
q = lambda sql, *a: con.execute(sql, list(a)).fetchall()
n_all, n_id, n_keys = q("select count(*), count(*) filter (where identity_tier='identified'), count(distinct comparison_key) from t")[0]
log(f"Silver: {n_all} dòng, identified {n_id}, comparison_key {n_keys}")

md += ["# Vì sao cùng một sản phẩm chỉ trùng vài lần — chẩn đoán (chỉ đọc)", "",
       f"Nguồn: Silver run `{RUN}` ({fmt(n_all)} dòng; identified {fmt(n_id)}; {fmt(n_keys)} `comparison_key`), `config/payload_template.json`, `src/`. "
       "Sinh bởi `reports/key_fragmentation/analyze.py`. Chỉ báo số và ví dụ, không đề xuất sửa quy tắc. "
       "`comparison_key` = `manufacturer_key|model_loose|unit_compare`, chỉ cho dòng `identified`.", ""]

# ============================ A. Phạm vi: có thuốc không ============================
md += ["## A. Phạm vi dữ liệu: có thuốc không?", "", "### A1. Crawler lấy loại nào (đọc `config/payload_template.json`, `src/equipments_crawl.py`)", ""]
payload = json.loads(PAYLOAD.read_text(encoding="utf-8"))[0]["query"][0]
filters = {f["fieldName"]: f for f in payload["filters"]}
md += [f"- Chỉ mục tìm kiếm: `{payload['index']}`; `keyWord` rỗng (không lọc từ khóa); trường tìm: {', '.join('`' + m + '`' for m in payload['matchFields'])}.",
       f"- Bộ lọc cố định: `type` = {filters['type']['fieldValues']}, `tab` = {filters['tab']['fieldValues']}, khoảng ngày theo `{filters['ngay_dang_tai_kqlcnt']['fieldName']}` (crawler chỉ thay `from`/`to` và `pageNumber`, `src/equipments_crawl.py` hàm `edit_payload`).",
       "- Nghĩa: crawler lấy mục hàng hóa (`HANG_HOA`) của **tab `THIET_BI_VAT_TU_Y_TE`** trên Mua sắm công. Mã nguồn **không** có chỗ lấy tab thuốc; "
       "nhưng việc hệ thống nguồn xếp mặt hàng nào vào tab này là do phía nguồn quyết, đọc code không chứng minh được tab chỉ có thiết bị/vật tư. Phần A2 kiểm bằng dữ liệu.", ""]

drug_patterns = {
    "viên nén": "viên nén", "viên nang": "viên nang", "viên bao": "viên bao", "viên sủi": "viên sủi", "thuốc viên": "thuốc viên",
    "siro": "(^|[^\\p{L}])(siro|sirô|si rô)([^\\p{L}]|$)", "thuốc tiêm": "thuốc tiêm", "thuốc nhỏ mắt/mũi/tai": "thuốc nhỏ", "hoạt chất": "hoạt chất",
    "thuốc mỡ / kem bôi": "thuốc mỡ|kem bôi", "hỗn dịch uống/tiêm": "hỗn dịch", "bột pha tiêm / dung dịch tiêm": "bột pha tiêm|dung dịch tiêm|dung dịch uống",
    "gói cốm / thuốc bột": "thuốc cốm|thuốc bột|thuốc gói",
}
rows_a = []
strong_cond = []
for label, pat in drug_patterns.items():
    cond = f"regexp_matches(eq, '{pat}')"
    strong_cond.append(cond)
    rows_a.append((label, fmt(q(f"select count(*) from t where {cond}")[0][0])))
strong = "(" + " or ".join(strong_cond) + ")"
strong_n = q(f"select count(*) from t where {strong}")[0][0]
mg_form = "(regexp_matches(eq, '[0-9] ?(mg|mcg|µg|iu)( |/|$|\\)|,)') and regexp_matches(eq, '(^|[^\\p{L}])(viên|tiêm|uống|nhỏ|bôi|gói|ống|lọ)([^\\p{L}]|$)'))"
mg_n = q(f"select count(*) from t where {mg_form}")[0][0]
thuoc_generic = q("select count(*) from t where regexp_matches(eq, '(^|[^\\p{L}])thuốc([^\\p{L}]|$)') and not regexp_matches(eq, 'thuốc (thử|nhuộm|cản quang|tẩy|sát khuẩn|khử khuẩn|thử nhanh)')")[0][0]
union_n = q(f"select count(*) from t where {strong} or {mg_form}")[0][0]
rows_a += [("-- hợp nhóm dạng bào chế ở trên (A)", fmt(strong_n)), ("hàm lượng (mg/mcg/iu) kèm dạng dùng (B)", fmt(mg_n)),
           ("từ 'thuốc' đứng riêng, trừ thuốc thử/nhuộm/cản quang/tẩy/sát khuẩn (tham khảo, nhiễu)", fmt(thuoc_generic)),
           ("**A hoặc B**", fmt(union_n))]
md += ["### A2. Trên Silver: tên thiết bị chứa từ đặc trưng của thuốc (`equipment_name`, không phân biệt hoa/thường)", "",
       f"Tổng {fmt(n_all)} dòng.", ""] + table(["từ/nhóm từ", "số dòng"], rows_a) + [""]
samples = q(f"select source_id, equipment_name, manufacturer_raw, unit_raw, hs_code_raw from t where {strong} or {mg_form} order by md5(source_id) limit 20")
write_csv("A_drug_samples.csv", ["source_id", "equipment_name", "manufacturer_raw", "unit_raw", "hs_code_raw"], samples)
md += ["20 mẫu (chọn ngẫu nhiên có định thức theo `md5(source_id)` trong nhóm A hoặc B; đủ 20 dòng ở `A_drug_samples.csv`):", ""] + \
      table(["equipment_name", "manufacturer_raw", "unit_raw", "hs_code_raw"], [(r[1][:110], (r[2] or "")[:40], r[3], r[4]) for r in samples]) + [""]
hs = q("""select substr(regexp_replace(hs_code_raw, '[^0-9]', '', 'g'), 1, 4) h4, count(*) from t
          where hs_code_raw is not null and length(regexp_replace(hs_code_raw, '[^0-9]', '', 'g')) >= 4 and regexp_matches(regexp_replace(hs_code_raw, '[^0-9]', '', 'g'), '^30')
          group by 1 order by 2 desc limit 8""")
hs_total = q("select count(*) from t where hs_code_raw is not null and length(regexp_replace(hs_code_raw, '[^0-9]', '', 'g')) >= 4")[0][0]
md += [f"Chéo kiểm bằng mã HS (`hs_code_raw`, chỉ {fmt(hs_total)}/{fmt(n_all)} dòng có từ 4 chữ số). Chương 30 là dược phẩm; nhóm 3004 là thuốc đã đóng gói, "
       "3005/3006 là băng gạc, chỉ khâu, vật liệu y tế (không phải thuốc):", ""] + table(["4 chữ số đầu HS (bắt đầu bằng 30)", "số dòng"], [(a, fmt(b)) for a, b in hs]) + [""]
hs3004 = q("select count(*) from t where regexp_matches(regexp_replace(coalesce(hs_code_raw,''), '[^0-9]', '', 'g'), '^300[34]')")[0][0]
hs_s = q("select equipment_name, manufacturer_raw, hs_code_raw from t where regexp_matches(regexp_replace(coalesce(hs_code_raw,''), '[^0-9]', '', 'g'), '^300[34]') order by md5(source_id) limit 12")
md += [f"- Dòng có HS 3003/3004 (thuốc): {fmt(hs3004)} ({pct(hs3004, n_all)} tổng dòng). 12 mẫu:", ""] + table(["equipment_name", "manufacturer_raw", "hs_code_raw"], [(a[:100], (b or "")[:35], c) for a, b, c in hs_s]) + [""]
act = "paracetamol|amoxicillin|omeprazol|metformin|ibuprofen|diclofenac|cefalexin|ceftriaxon|vitamin|insulin|ringer|lidocain|morphin|atropin|amlodipin"
act_n = q(f"select count(*) from t where regexp_matches(eq, '{act}')")[0][0]
act_s = q(f"select equipment_name, manufacturer_raw, unit_raw from t where regexp_matches(eq, '{act}') order by md5(source_id) limit 15")
md += ["### A3. Tên hoạt chất thuốc phổ biến (kiểm bổ sung, vì thuốc có thể chỉ ghi tên hoạt chất, không có chữ \"viên\"/\"siro\")", "",
       f"Từ khóa: {act.replace('|', ', ')}. Số dòng khớp: {fmt(act_n)} ({pct(act_n, n_all)}). 15 mẫu (chọn có định thức theo `md5(source_id)`):", ""] + \
      table(["equipment_name", "manufacturer_raw", "unit_raw"], [(a_[:100], (b_ or "")[:35], c_) for a_, b_, c_ in act_s]) + [""]
log("A xong")

# ============================ B1. 30 mặt hàng phổ biến ============================
q("create table keysz as select comparison_key ck, count(*) n from t where identity_tier = 'identified' group by 1")
top_items = q("""select eq, count(*) n, count(*) filter (where identity_tier='identified') n_id from t
                 where eq is not null and eq <> '' group by 1 order by n desc limit 30""")
rows_b1, csv_b1 = [], []
for eq, n, n_id_item in top_items:
    nm, nk, big, in_multi = q("""select count(distinct t.manufacturer_key), count(distinct t.comparison_key), max(k.n),
                                        count(*) filter (where k.n >= 2)
                                 from t join keysz k on k.ck = t.comparison_key where t.eq = ? and t.identity_tier = 'identified'""", eq)[0]
    rows_b1.append((eq[:60], fmt(n), fmt(n_id_item), pct(n_id_item, n), fmt(nm or 0), fmt(nk or 0), fmt(big or 0), pct(in_multi or 0, n_id_item)))
    csv_b1.append((eq, n, n_id_item, nm, nk, big, in_multi))
write_csv("B1_top_items.csv", ["equipment_name_lower", "rows", "rows_identified", "manufacturer_keys", "comparison_keys", "largest_key_rows_global", "identified_rows_in_keys_ge2"], csv_b1)
md += ["## B. Vì sao cùng sản phẩm lại ít trùng", "", "### B1. 30 mặt hàng phổ biến nhất (theo `equipment_name` đã hạ chữ thường, gộp khoảng trắng; đúng chuỗi, chưa gộp biến thể)", "",
       "Cột \"key lớn nhất\" là số dòng **toàn tập** của key lớn nhất trong mặt hàng (key có thể chứa cả dòng của tên thiết bị khác). "
       "\"% dòng identified trong key ≥2 dòng\" tính theo cỡ key toàn tập.", ""] + \
      table(["mặt hàng", "dòng", "identified", "% identified", "manufacturer_key", "comparison_key", "dòng của key lớn nhất", "% dòng identified trong key ≥2 dòng"], rows_b1) + [""]
log("B1 xong")

# ============================ B3 chuẩn bị: bảng identified với các định nghĩa khóa ============================
con.execute("""create table idr as select source_id, eq, model, manufacturer_key mk, model_loose ml, unit_compare uc, base_unit bu0,
    coalesce(base_unit, unit_compare) bu, comparison_key ck, manufacturer_raw, model_raw, unit_raw, buyer_code, published_date, locations_raw from t where identity_tier = 'identified'""")
n_bu_null = q("select count(*) from idr where bu0 is null")[0][0]

# ============================ B0. Độ dày dữ liệu theo sản phẩm (toàn kỳ, chỉ identified) ============================
code_to_new, _np = gl.load_province_map(gl.PROVINCE_CSV)
B0_DEFS = [("K0 hiện tại: (hãng, model_loose, unit_compare)", "mk, ml, uc", "mk = ? and ml = ? and uc = ?", "K0"),
           ("K1: (hãng, model_loose, base_unit)", "mk, ml, bu", "mk = ? and ml = ? and bu = ?", "K1"),
           ("K2: (hãng, model_loose), bỏ đơn vị", "mk, ml", "mk = ? and ml = ?", "K2")]
span = q("select min(published_date), max(published_date) from idr")[0]
dens_rows, dens_csv = [], []
b0_md = ["### B0. Độ dày dữ liệu theo sản phẩm (`comparison_key` hiện tại và hai cách gom thử ở B3)", "",
         f"Toàn kỳ ({span[0]} → {span[1]}, không giới hạn 12 tháng); chỉ {fmt(n_id)} dòng identified. \"Sản phẩm\" = một khóa theo định nghĩa ở từng dòng; "
         "\"lượt trúng thầu\" = số dòng của khóa. K1 dùng `base_unit` (NULL thay bằng `unit_compare`).", ""]
tops = {}
for label, cols, where, tag in B0_DEFS:
    sizes = q(f"select count(*) n from idr group by {cols}")
    arr = np.array([r[0] for r in sizes])
    row = [label, fmt(len(arr))]
    csvrow = [tag, len(arr)]
    for th in (10, 50, 100, 500):
        k_n = int((arr >= th).sum())
        r_n = int(arr[arr >= th].sum())
        row.append(f"{fmt(k_n)} sp / {pct(r_n, n_id)} dòng")
        csvrow += [k_n, r_n]
    dens_rows.append(row)
    dens_csv.append(csvrow)
    mode_uc = "mode(uc)"
    top = q(f"""select {cols}, count(*) n, mode(eq) ten, mode(model_raw) model, count(distinct buyer_code) buyers,
                       min(year(published_date)) y0, max(year(published_date)) y1, mode(uc) uc_mode, count(distinct uc) n_uc
                from idr group by {cols} order by n desc, {cols} limit 50""")
    out = []
    for rk, r in enumerate(top, 1):
        keyvals = r[:len(cols.split(", "))]
        locs = q(f"select locations_raw from idr where {where}", *keyvals)
        provs = set()
        for (lr,) in locs:
            for code, _ in gl.parse_locations(lr):
                provs.add(code_to_new.get(code) or "?" + code)
        n, ten, model, buyers, y0, y1, uc_mode, n_uc = r[len(keyvals):]
        unit = uc_mode if tag == "K0" else (f"{keyvals[2]}" if tag == "K1" else f"{uc_mode} (+{n_uc - 1} đơn vị khác)" if n_uc > 1 else uc_mode)
        out.append((rk, (ten or "")[:60], keyvals[0], (model or "")[:35], unit, n, buyers, len(provs), f"{y0}–{y1}"))
    tops[tag] = out
    write_csv(f"B0_top50_{tag}.csv", ["rank", "equipment_name_phổ_biến_nhất", "manufacturer_key", "model_raw_phổ_biến_nhất", "đơn_vị", "dòng", "đơn_vị_mua", "tỉnh_mới", "năm_đầu–cuối"], out)
write_csv("B0_density.csv", ["definition", "products", "keys_ge10", "rows_ge10", "keys_ge50", "rows_ge50", "keys_ge100", "rows_ge100", "keys_ge500", "rows_ge500"], dens_csv)
b0_md += table(["định nghĩa khóa", "số sản phẩm", "≥10 lượt", "≥50 lượt", "≥100 lượt", "≥500 lượt"], dens_rows) + [""]
for label, cols, where, tag in B0_DEFS:
    b0_md += [f"**Top 50 khóa nhiều dòng nhất — {label}** (tên = `equipment_name` phổ biến nhất; số tỉnh = số tỉnh mới phân biệt trong mọi địa điểm của các dòng, ánh xạ `tinh_cu_moi.csv`; "
              "đơn vị ở K2 = đơn vị phổ biến nhất kèm số đơn vị khác bị gộp; đủ ở `B0_top50_" + tag + ".csv`):", ""] + \
             table(["#", "tên thiết bị", "hãng", "model", "đơn vị", "dòng", "đơn vị mua", "tỉnh", "năm"], tops[tag]) + [""]
yr = q("""select year(published_date) y, count(*), count(*) filter (where manufacturer_status = 'accepted'), count(*) filter (where model_status = 'present'),
                 count(*) filter (where identity_tier = 'identified') from s group by 1 order by 1""")
b0_md += ["Phân bố theo năm đăng kết quả (toàn Silver, để thấy khoảng thời gian có dữ liệu định danh):", ""] + \
         table(["năm", "dòng", "hãng accepted", "% ", "model present", "% ", "identified", "% "],
               [(y, fmt(n), fmt(a_), pct(a_, n), fmt(m_), pct(m_, n), fmt(i_), pct(i_, n)) for y, n, a_, m_, i_ in yr]) + [""]
i_b1 = next(i for i, l in enumerate(md) if l.startswith("### B1."))
md[i_b1:i_b1] = b0_md
log("B0 xong")

# ============================ B4. Hãng giống nhau chưa gộp ============================
b4_start = len(md)
brands = q("""select manufacturer_key, count(*) n_all, count(*) filter (where identity_tier='identified') n_id from t
              where manufacturer_status = 'accepted' and manufacturer_key is not null group by 1 order by 1""")
keys = [b[0] for b in brands]
rows_all = [b[1] for b in brands]
rows_idn = [b[2] for b in brands]
pairs = []
CH = 1500
for a in range(0, len(keys), CH):
    m = process.cdist(keys[a:a + CH], keys[a:], scorer=fuzz.ratio, dtype=np.float32, score_cutoff=HANG_CUTOFF, workers=2)
    ii, jj = np.nonzero(m)
    for i, j in zip(ii, jj):
        gi, gj = a + int(i), a + int(j)
        if gj > gi:
            pairs.append((float(m[i, j]), gi, gj))
log(f"B4: {len(keys)} hãng accepted; {len(pairs)} cặp có ratio >= {HANG_CUTOFF}")
pairs.sort(key=lambda p: (-p[0], -(rows_all[p[1]] + rows_all[p[2]])))
top_pairs_all = [(round(p[0], 2), keys[p[1]], rows_all[p[1]], keys[p[2]], rows_all[p[2]]) for p in pairs[:2000]]
short = [r for r in top_pairs_all if max(len(r[1]), len(r[3])) <= 80]
long_n = sum(1 for p in pairs if p[0] >= 99 and max(len(keys[p[1]]), len(keys[p[2]])) > 80)
top_pairs = short[:500]
cnt = lambda th: sum(1 for p in pairs if p[0] >= th)
md += ["### B4. Hãng: cặp `manufacturer_key` giống nhau nhưng chưa gộp", "",
       f"Phương pháp: `rapidfuzz.fuzz.ratio` (0–100) trên mọi cặp trong {fmt(len(keys))} `manufacturer_key` trạng thái `accepted` (đã qua alias duyệt nên mọi cặp ở đây **chưa** được gộp). "
       f"Ngưỡng liệt kê ≥ {HANG_CUTOFF}. Số cặp: ≥85: {fmt(cnt(85))}; ≥90: {fmt(cnt(90))}; ≥95: {fmt(cnt(95))}; ≥98: {fmt(cnt(98))}. "
       "50 cặp đầu xếp theo điểm giảm dần, hòa thì theo tổng số dòng giảm dần (500 cặp ở `B4_manufacturer_pairs_top.csv`). "
       f"Chỉ xét cặp mà cả hai key dài ≤80 ký tự: có {fmt(long_n)} cặp điểm ≥99 bị loại vì key dài hơn 80 ký tự (thực chất là chuỗi ghép nhiều công ty/cấu hình, không phải tên hãng), không liệt kê. "
       "Lưu ý: điểm cao không chứng minh cùng một hãng (vd tên hãng chỉ khác một ký tự nhưng là hai công ty).", ""]
write_csv("B4_manufacturer_pairs_top.csv", ["ratio", "key_a", "rows_a", "key_b", "rows_b"], top_pairs)
md += table(["#", "ratio", "manufacturer_key A", "dòng A", "manufacturer_key B", "dòng B"], [(i + 1, r[0], r[1], fmt(r[2]), r[3], fmt(r[4])) for i, r in enumerate(top_pairs[:50])]) + [""]
rows_in_pairs = len({g for p in pairs if p[0] >= 90 for g in (p[1], p[2])})
md += [f"Số hãng nằm trong ít nhất một cặp ratio ≥90: {fmt(rows_in_pairs)}/{fmt(len(keys))} ({pct(rows_in_pairs, len(keys))}); chiếm {fmt(sum(rows_all[g] for g in {x for p in pairs if p[0] >= 90 for x in (p[1], p[2])}))} dòng.", ""]
brand_idx = {k: i for i, k in enumerate(keys)}
near_brand = {}
for sc, i, j in pairs:
    if sc >= 90:
        near_brand[i] = near_brand.get(i, 0) + 1
        near_brand[j] = near_brand.get(j, 0) + 1
near_brand_keys = {keys[i] for i in near_brand}   # hãng có ít nhất một hãng khác ratio >= 90
b4_md = md[b4_start:]
del md[b4_start:]
log("B4 xong")

# ============================ B2. 10 hãng lớn nhất trong 30 mặt hàng ============================
names_sql = ", ".join("'" + e.replace("'", "''") + "'" for e, _, _ in top_items)
top_brands = q(f"""select mk, count(*) n from idr where eq in ({names_sql}) group by 1 order by n desc limit 10""")
con.execute("""create table mm as select mk, ml, count(*) rows_n, count(distinct ck) n_keys, count(distinct bu0) n_bu0, count(distinct bu) n_bu,
    count(*) filter (where bu0 is null) rows_bu_null, list(distinct uc) ucs, mode(model_raw) model_raw, mode(manufacturer_raw) manufacturer_raw from idr group by 1, 2""")
rows_b2, csv_b2 = [], []
for mk, n_items_rows in top_brands:
    nm, nk, rows_n, m1, m2, m3, rows_m2 = q("""select count(*), sum(n_keys), sum(rows_n), count(*) filter (where n_keys = 1), count(*) filter (where n_keys = 2),
                                               count(*) filter (where n_keys >= 3), sum(rows_n) filter (where n_keys >= 2) from mm where mk = ?""", mk)[0]
    same_bu, diff_bu = q("""select count(*) filter (where n_keys >= 2 and n_bu = 1), count(*) filter (where n_keys >= 2 and n_bu >= 2) from mm where mk = ?""", mk)[0]
    # mô hình gần giống trong cùng hãng tính ở B5 (điền sau); số hãng gần giống từ B4
    rows_b2.append([mk, fmt(n_items_rows), fmt(rows_n), fmt(nm), fmt(nk), f"{nk / nm:.2f}", fmt(m1), fmt(m2), fmt(m3), pct(rows_m2 or 0, rows_n), fmt(same_bu), fmt(diff_bu),
                    fmt(near_brand.get(brand_idx.get(mk), 0))])
    csv_b2.append([mk, n_items_rows, rows_n, nm, nk, m1, m2, m3, rows_m2, same_bu, diff_bu, near_brand.get(brand_idx.get(mk), 0)])
write_csv("B2_top_manufacturers.csv", ["manufacturer_key", "rows_in_top30_items", "rows_identified", "model_loose", "comparison_keys", "models_1_key", "models_2_keys",
                                       "models_3plus_keys", "rows_in_models_with_2plus_keys", "split_models_same_base_unit", "split_models_diff_base_unit", "other_brands_ratio_ge90"], csv_b2)
md += ["### B2. 10 hãng lớn nhất trong 30 mặt hàng ở B1 (xếp theo số dòng identified thuộc 30 mặt hàng đó)", "",
       "Mọi số liệu cột 3 trở đi tính trên **toàn bộ dòng identified của hãng**. Một `(hãng, model_loose)` chỉ có thể tách thành nhiều `comparison_key` theo `unit_compare` "
       "(hãng và `model_loose` đã nằm trong key). Hai cột \"tách\" phân loại các model có ≥2 key: `base_unit` (đơn vị gốc; NULL thay bằng `unit_compare`) giống hay khác nhau. "
       "Tách vì **model ghi khác** nằm ở B5 (cột cuối B2 là số hãng khác ratio ≥90 từ B4).", ""] + \
      table(["manufacturer_key", "dòng trong 30 mặt hàng", "dòng identified", "model_loose", "comparison_key", "key/model", "model 1 key", "model 2 key", "model ≥3 key",
             "% dòng trong model ≥2 key", "model tách: cùng base_unit", "model tách: khác base_unit", "hãng khác ratio ≥90"], rows_b2) + [""]
# 15 ví dụ cụ thể: model có >=2 key của 10 hãng, theo số dòng giảm dần, xen kẽ hãng
brand_list = [b[0] for b in top_brands]
ex_pool = {}
for mk in brand_list:
    ex_pool[mk] = q("select ml from mm where mk = ? and n_keys >= 2 order by rows_n desc limit 3", mk)
examples = []
for rnd in range(3):
    for mk in brand_list:
        if len(examples) < 15 and rnd < len(ex_pool[mk]):
            examples.append((mk, ex_pool[mk][rnd][0]))
ex_rows, ex_csv = [], []
for mk, ml in examples:
    ks = q("""select ck, uc, bu0, count(*) n, mode(manufacturer_raw), mode(model_raw), mode(unit_raw) from idr where mk = ? and ml = ?
              group by 1, 2, 3 order by n desc""", mk, ml)
    for ck, uc, bu0, n, mraw, modraw, uraw in ks:
        ex_rows.append((mk, ml, uc, bu0 if bu0 is not None else "(NULL)", fmt(n), (mraw or "")[:35], (modraw or "")[:35], (uraw or "")[:30]))
        ex_csv.append((mk, ml, ck, uc, bu0, n, mraw, modraw, uraw))
write_csv("B2_examples.csv", ["manufacturer_key", "model_loose", "comparison_key", "unit_compare", "base_unit", "rows", "manufacturer_raw", "model_raw", "unit_raw"], ex_csv)
md += ["#### 15 ví dụ cụ thể (model có ≥2 key; mỗi dòng là một `comparison_key`; raw = giá trị gốc phổ biến nhất của key đó)", ""] + \
      table(["manufacturer_key", "model_loose", "unit_compare", "base_unit", "dòng", "manufacturer_raw", "model_raw", "unit_raw"], ex_rows) + [""]
log("B2 xong")

# ============================ B3. Phân rã theo định nghĩa khóa ============================
defs = [("K0 hiện tại: (hãng, model_loose, unit_compare)", "mk, ml, uc"),
        ("K1: (hãng, model_loose, base_unit) [NULL -> unit_compare]", "mk, ml, bu"),
        ("K2: (hãng, model_loose), bỏ đơn vị", "mk, ml")]
rows_b3, csv_b3 = [], []
for label, cols in defs:
    nkeys = q(f"select count(*) from (select 1 from idr group by {cols})")[0][0]
    kmed, k90 = q(f"select median(n), quantile_cont(n, 0.9) from (select count(*) n from idr group by {cols})")[0]
    rmed, r90 = q(f"select median(n), quantile_cont(n, 0.9) from (select count(*) over (partition by {cols}) n from idr)")[0]
    sh = q(f"""select count(*) filter (where n >= 2), count(*) filter (where n >= 3), count(*) filter (where n >= 10), count(*) filter (where n >= 100)
               from (select count(*) over (partition by {cols}) n from idr)""")[0]
    kk = q(f"""select count(*) filter (where n = 1), count(*) filter (where n >= 2), count(*) filter (where n >= 10), count(*) filter (where n >= 100)
               from (select count(*) n from idr group by {cols})""")[0]
    rows_b3.append((label, fmt(nkeys), f"{kmed:g}", f"{k90:g}", f"{rmed:g}", f"{r90:g}", pct(sh[0], n_id), pct(sh[1], n_id), pct(sh[2], n_id), pct(sh[3], n_id),
                    pct(kk[0], nkeys), pct(kk[1], nkeys)))
    csv_b3.append((label, nkeys, kmed, k90, rmed, r90, *sh, *kk))
    # phân bố cỡ key
buckets = []
for label, cols in defs:
    b = q(f"""select count(*) filter (where n = 1), count(*) filter (where n = 2), count(*) filter (where n = 3), count(*) filter (where n between 4 and 9),
                     count(*) filter (where n between 10 and 99), count(*) filter (where n >= 100)
              from (select count(*) over (partition by {cols}) n from idr)""")[0]
    buckets.append((label, *[pct(x, n_id) for x in b]))
write_csv("B3_distribution.csv", ["definition", "keys", "key_median", "key_p90", "row_median_keysize", "row_p90_keysize", "rows_in_keys_ge2", "rows_in_keys_ge3",
                                  "rows_in_keys_ge10", "rows_in_keys_ge100", "keys_size1", "keys_size_ge2", "keys_size_ge10", "keys_size_ge100"], csv_b3)
md += ["### B3. Phân rã trên toàn tập identified: đổi định nghĩa khóa thì phân bố số dòng thay đổi thế nào", "",
       f"Tập: {fmt(n_id)} dòng identified (cùng một tập cho mọi định nghĩa; đây là mô phỏng chỉ đọc, không thay `comparison_key` trong Silver). "
       f"{fmt(n_bu_null)} dòng ({pct(n_bu_null, n_id)}) có `base_unit` NULL: ở K1 các dòng này dùng `unit_compare` thay thế (không gộp thêm). "
       "\"Theo key\" = thống kê trên danh sách các key; \"theo dòng\" = thống kê trên cỡ key của từng dòng (dòng nằm trong key cỡ bao nhiêu).", ""] + \
      table(["định nghĩa khóa", "số key", "trung vị cỡ key", "P90 cỡ key", "trung vị theo dòng", "P90 theo dòng", "% dòng trong key ≥2", "≥3", "≥10", "≥100", "% key chỉ 1 dòng", "% key ≥2 dòng"], rows_b3) + [""] + \
      ["Phân bố % dòng theo cỡ key:", ""] + table(["định nghĩa khóa", "key 1 dòng", "key 2 dòng", "key 3 dòng", "key 4–9", "key 10–99", "key ≥100"], buckets) + [""]
log("B3 xong")
md += b4_md

# ============================ B5. Model ============================
md += ["### B5. Model", ""]
pat_list = "[,;]"
pat_slash = "/"
pat_conj = "( và | & | and | hoặc | or )"
pat_range = "(^|[^0-9A-Za-z.])[0-9]{1,4}([.,][0-9]+)? ?[-–~] ?[0-9]{1,4}([.,][0-9]+)?($|[^0-9A-Za-z])"
pat_range_w = "(từ .+ đến|[0-9] đến [0-9])"
checks = [("danh sách bằng dấu phẩy/chấm phẩy", pat_list), ("có dấu /", pat_slash), ("nối bằng và, &, and, hoặc, or", pat_conj),
          ("khoảng số (a-b, a~b, số nhỏ ≤4 chữ số mỗi vế)", pat_range), ("khoảng bằng chữ (từ … đến …)", pat_range_w)]
conds = {}
rows_b5 = []
for label, pat in checks:
    cond = f"regexp_matches(lower(model), '{pat}')"
    conds[label] = cond
    nn = q(f"select count(*) from t where identity_tier='identified' and {cond}")[0][0]
    rows_b5.append((label, fmt(nn), pct(nn, n_id)))
list_cond = "(" + " or ".join(conds[l] for l in ("danh sách bằng dấu phẩy/chấm phẩy", "nối bằng và, &, and, hoặc, or", "khoảng số (a-b, a~b, số nhỏ ≤4 chữ số mỗi vế)", "khoảng bằng chữ (từ … đến …)")) + ")"
any_n = q(f"select count(*) from t where identity_tier='identified' and {list_cond}")[0][0]
rows_b5.append(("**hợp nhóm: phẩy/chấm phẩy, và/&/or, khoảng số, khoảng chữ (không tính dấu /)**", fmt(any_n), pct(any_n, n_id)))
md += ["#### B5a. Dòng identified có model dạng danh sách hoặc khoảng (heuristic trên cột `model`, chưa phải phân loại đã soát tay)", ""] + table(["dạng", "số dòng identified", "% identified"], rows_b5) + [""]
sm = q(f"select model, manufacturer_raw, equipment_name from t where identity_tier='identified' and {list_cond} order by md5(source_id) limit 10")
md += ["10 mẫu của nhóm hợp (chọn có định thức theo `md5(source_id)`):", ""] + table(["model", "manufacturer_raw", "equipment_name"], [(a[:90], (b or "")[:30], (c or "")[:50]) for a, b, c in sm]) + [""]
write_csv("B5_model_list_range_samples.csv", ["model", "manufacturer_raw", "equipment_name"], q(f"select model, manufacturer_raw, equipment_name from t where identity_tier='identified' and {list_cond} order by md5(source_id) limit 200"))

# Model gần giống trong cùng hãng
models_by_brand = {}
for mk, ml, rows_n, model_raw in q("select mk, ml, rows_n, model_raw from mm order by mk, ml"):
    models_by_brand.setdefault(mk, []).append((ml, rows_n, model_raw))
too_big = {mk: len(v) for mk, v in models_by_brand.items() if len(v) > MODEL_MAX_PER_BRAND}
model_pairs = []     # (ratio, kind, mk, ml_a, rows_a, raw_a, ml_b, rows_b, raw_b)
has_near = {}        # (mk, ml) -> True
for mk, lst in models_by_brand.items():
    if len(lst) < 2 or mk in too_big:
        continue
    mls = [x[0] for x in lst]
    m = process.cdist(mls, mls, scorer=fuzz.ratio, dtype=np.uint8, score_cutoff=MODEL_CUTOFF, workers=2)
    ii, jj = np.nonzero(np.triu(m, 1))
    for i, j in zip(ii, jj):
        a, b = lst[i], lst[j]
        if min(len(a[0]), len(b[0])) < 4:
            continue
        da, db = re.sub(r"\d", "", a[0]), re.sub(r"\d", "", b[0])
        la, lb = re.sub(r"[^\d]", "", a[0]), re.sub(r"[^\d]", "", b[0])
        if a[0].startswith(b[0]) or b[0].startswith(a[0]) or a[0].endswith(b[0]) or b[0].endswith(a[0]):
            kind = "tiền tố/hậu tố"
        elif da == db:
            kind = "chỉ khác chữ số"
        elif la == lb:
            kind = "chỉ khác chữ cái"
        else:
            kind = "khác cả chữ và số"
        model_pairs.append((int(m[i, j]), kind, mk, a[0], a[1], a[2], b[0], b[1], b[2]))
        has_near[(mk, a[0])] = True
        has_near[(mk, b[0])] = True
log(f"B5: {len(model_pairs)} cặp model gần giống (ratio >= {MODEL_CUTOFF}) trong cùng hãng; hãng bỏ qua do quá nhiều model: {too_big}")
kinds = {}
for p in model_pairs:
    kinds[p[1]] = kinds.get(p[1], 0) + 1
n_models = sum(len(v) for v in models_by_brand.values())
rows_with_near = q("select mk, ml, rows_n from mm")
near_models = sum(1 for r in rows_with_near if (r[0], r[1]) in has_near)
near_rows = sum(r[2] for r in rows_with_near if (r[0], r[1]) in has_near)
md += [f"#### B5b. Model gần giống nhau trong cùng một hãng (khác `model_loose`, nên đang là key khác nhau)", "",
       f"Phương pháp: với mỗi `manufacturer_key`, so mọi cặp `model_loose` khác nhau bằng `fuzz.ratio` ≥ {MODEL_CUTOFF} (bỏ cặp có model ngắn hơn 4 ký tự). "
       f"`model_loose` đã bỏ dấu cách, dấu câu nên các biến thể chỉ khác khoảng trắng/dấu gạch **không** còn xuất hiện ở đây. "
       f"Hãng bỏ qua vì quá {fmt(MODEL_MAX_PER_BRAND)} model: {fmt(len(too_big))}" + (f" ({', '.join(f'{k}: {v}' for k, v in too_big.items())})" if too_big else "") + ".", "",
       f"- Tổng {fmt(len(model_pairs))} cặp; model nằm trong ≥1 cặp: {fmt(near_models)}/{fmt(n_models)} ({pct(near_models, n_models)}), chiếm {fmt(near_rows)} dòng identified ({pct(near_rows, n_id)}).",
       "- Theo kiểu khác biệt: " + "; ".join(f"{k}: {fmt(v)}" for k, v in sorted(kinds.items(), key=lambda kv: -kv[1])) + ".",
       "- Lưu ý: \"chỉ khác chữ số\" và hậu tố cỡ có thể là **sản phẩm khác thật** (kích thước, phiên bản), không nhất thiết là cùng sản phẩm viết khác.", ""]
# 20 ví dụ: 5 mỗi kiểu (cặp có số dòng nhỏ-nhất lớn nhất), đủ ở CSV
model_pairs.sort(key=lambda p: -min(p[4], p[7]))
examples5 = []
for kind in ("tiền tố/hậu tố", "chỉ khác chữ số", "chỉ khác chữ cái", "khác cả chữ và số"):
    examples5 += [p for p in model_pairs if p[1] == kind][:5]
write_csv("B5_model_pairs_top.csv", ["ratio", "kind", "manufacturer_key", "model_loose_a", "rows_a", "model_raw_a", "model_loose_b", "rows_b", "model_raw_b"], model_pairs[:500])
md += ["20 ví dụ (tối đa 5 mỗi kiểu, chọn các cặp có số dòng của bên nhỏ hơn lớn nhất; 500 cặp ở `B5_model_pairs_top.csv`):", ""] + \
      table(["kiểu", "hãng", "model_raw A (dòng)", "model_raw B (dòng)", "model_loose A", "model_loose B", "ratio"],
            [(p[1], p[2], f"{(p[5] or '')[:40]} ({fmt(p[4])})", f"{(p[8] or '')[:40]} ({fmt(p[7])})", p[3][:30], p[6][:30], p[0]) for p in examples5]) + [""]
# hoàn thiện cột B2 về model gần giống (số model trong hãng có hàng xóm gần)
rows_b2_extra = []
for mk, _ in top_brands:
    lst = models_by_brand.get(mk, [])
    nn = sum(1 for ml, _, _ in lst if (mk, ml) in has_near)
    rows_b2_extra.append((mk, fmt(len(lst)), fmt(nn) if mk not in too_big else f"(bỏ qua, >{MODEL_MAX_PER_BRAND} model)", pct(nn, len(lst)) if lst and mk not in too_big else "n/a"))
md += ["#### B5c. Trong 10 hãng của B2: model có model gần giống (ratio ≥ " + str(MODEL_CUTOFF) + ") cùng hãng", ""] + \
      table(["manufacturer_key", "model_loose", "model có hàng xóm gần giống", "%"], rows_b2_extra) + [""]
log("B5 xong")

# ============================ B6. Key 1 dòng: phần nào giải thích được ============================
sing = q("""select mk, ml, any_value(model) from (select mk, ml, uc, count(*) n, any_value(model) model from idr group by 1, 2, 3 having count(*) = 1)
            group by mk, ml, uc, model""") if False else None
sing = q("select mk, ml, uc, any_value(model) model from idr group by mk, ml, uc having count(*) = 1")
nkeys_mm = {(r[0], r[1]): r[2] for r in q("select mk, ml, n_keys from mm")}
list_re = re.compile(r"[,;]|( và | & | and | hoặc | or )|(^|[^0-9a-z.])[0-9]{1,4}([.,][0-9]+)? ?[-–~] ?[0-9]{1,4}([.,][0-9]+)?($|[^0-9a-z])|từ .+ đến|[0-9] đến [0-9]")
c_unit = c_list = c_nearm = c_nearb = c_none = 0
for mk, ml, uc, model in sing:
    f_unit = nkeys_mm[(mk, ml)] >= 2
    f_list = bool(list_re.search((model or "").lower()))
    f_nearm = (mk, ml) in has_near
    f_nearb = mk in near_brand_keys
    c_unit += f_unit
    c_list += f_list
    c_nearm += f_nearm
    c_nearb += f_nearb
    c_none += not (f_unit or f_list or f_nearm or f_nearb)
ns = len(sing)
md += ["### B6. Key chỉ có 1 dòng: phần nào có dấu hiệu bị phân mảnh", "",
       f"Có {fmt(ns)} key (hãng, model_loose, unit_compare) chỉ 1 dòng ({pct(ns, n_keys)} số key; {pct(ns, n_id)} số dòng identified). Mỗi cột đếm độc lập (một key có thể thuộc nhiều nhóm); "
       "dấu hiệu chỉ là gợi ý, chưa chứng minh cùng sản phẩm:", ""] + \
      table(["dấu hiệu của key 1 dòng", "số key", "% key 1 dòng"],
            [("cùng (hãng, model_loose) còn xuất hiện với `unit_compare` khác (K2 sẽ gộp)", fmt(c_unit), pct(c_unit, ns)),
             ("model dạng danh sách/khoảng (cùng heuristic B5a)", fmt(c_list), pct(c_list, ns)),
             (f"có model_loose khác gần giống (ratio ≥{MODEL_CUTOFF}) cùng hãng (B5b)", fmt(c_nearm), pct(c_nearm, ns)),
             ("hãng có hãng khác gần giống ratio ≥90 (B4)", fmt(c_nearb), pct(c_nearb, ns)),
             ("**không có dấu hiệu nào trong 4 nhóm trên**", fmt(c_none), pct(c_none, ns))]) + [""]
log("B6 xong")

# ============================ Kết luận viết tay (nếu có) ============================
concl = OUT / "conclusions.md"
if concl.exists():
    md += [concl.read_text(encoding="utf-8").rstrip(), ""]
(OUT / "REPORT.md").write_text("\n".join(md) + "\n", encoding="utf-8")
log(f"ghi {OUT / 'REPORT.md'}")
