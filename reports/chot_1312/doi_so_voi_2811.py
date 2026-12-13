"""task_1312_sau_luot_chot.md, Việc 1: bảng "đổi so với mốc 28/11" cho các số báo cáo đang dùng + mục Gold của mốc 13/12; ghi reports/chot_1312/doi_so_voi_2811.md
và nối vào docs/report_facts.md (giữa hai dòng đánh dấu; chạy lại thì thay phần cũ). CHỈ ĐỌC Silver (data/silver/equipments) và Gold (PostgreSQL).
Chạy SAU build_report_facts.py: PGHOST=host.docker.internal PYTHONPATH=src:reports/powerbi_check .venv-docker/bin/python reports/chot_1312/doi_so_voi_2811.py
Số mốc 28/11 chép từ docs/bao_cao/thay_doi_v2_0512.md (cột v2) và các dòng `[CẬP NHẬT 13/12]` của khung_*.md; cột nguồn ghi rõ. Số mốc 13/12 do script này tính (định nghĩa ở cột cuối).
Định nghĩa của vài số không có trong repo được suy ra và kiểm trên Silver 23/11 (data/silver_ref_20261123_231420_184449): ghi ở cột cuối."""
import json
import re
from pathlib import Path

import duckdb

import pgq

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
S = "data/silver/equipments"
con = duckdb.connect()
con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
con.execute(f"create view s as select * from read_parquet('{ROOT / S}/**/*.parquet', union_by_name=true)")
q = lambda sql: con.execute(sql).fetchall()
one = lambda sql: con.execute(sql).fetchone()[0]
pg = lambda sql: pgq.q(sql)[1]
rec = json.load(open(sorted(p for p in (ROOT / "reports" / "gold_load").glob("reconcile_20261213_*.json") if not p.name.endswith("_sample.json"))[-1], encoding="utf-8"))
run = one("select distinct transform_run_id from s")
vn = lambda n, d=0: f"{n:,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")
pc = lambda a, b, d=2: vn(a / b * 100, d) + "%"

rows_n = one("select count(*) from s")
ident = one("select count(*) from s where identity_tier='identified'")
l1 = dict(q("select product_group_l1, count(*) from s group by 1"))
yearly = {r[0]: r for r in __import__("csv").reader(open(ROOT / "reports/yearly_coverage/yearly_coverage.csv", encoding="utf-8-sig"))}
ycols = next(__import__("csv").reader(open(ROOT / "reports/yearly_coverage/yearly_coverage.csv", encoding="utf-8-sig")))
yr = lambda g, c: yearly[g][ycols.index(c)]
hs = json.load(open(ROOT / "reports/hs_survey/summary.json", encoding="utf-8"))
st = json.load(open(ROOT / "reports/key_strictness/summary.json", encoding="utf-8"))
fl = rec["price_flag_counts"]
fact = pg("select count(*) from gold.fact_trung_thau")[0][0]
n_sp = pg("select count(*) from gold.dim_san_pham where product_key <> -1")[0][0]
n_nt = pg("select count(distinct contractor_key) from gold.fact_trung_thau where contractor_key <> -1")[0][0]
n_lh, cov_lh, cov_rows = pg("""select count(distinct p.loai_hang_key) filter (where p.loai_hang_key <> -1), count(*) filter (where p.loai_hang_key <> -1), count(*) filter (where f.product_key <> -1)
                               from gold.fact_trung_thau f join gold.dim_san_pham p using (product_key)""")[0]
no_prod = pg("select count(*) from gold.fact_trung_thau where product_key = -1")[0][0]
kr = one("select count(distinct manufacturer_raw) from s where model_match_key='kr' and manufacturer_raw is not null")
kr_keys = one("select count(distinct manufacturer_key) from s where model_match_key='kr' and manufacturer_status='accepted'")
rows = []


def add(nhom, chi_so, cu, nguon_cu, moi, cach):
    rows.append((nhom, chi_so, cu, nguon_cu, moi, cach))


V2 = "thay_doi_v2_0512.md (v2, 28/11)"
add("Quy mô", "Số dòng (fact Gold = Silver)", "1.031.433", "khung_chuong_1 dòng 18; " + V2, vn(fact), "`gold.fact_trung_thau` count(*); bằng Silver run " + run)
add("Quy mô", "Đơn vị mua", "1.905", V2, vn(one("select count(distinct buyer_code) from s")), "Silver count(distinct buyer_code)")
add("Quy mô", "Nhà thầu", "2.741", V2, vn(n_nt), "Gold count(distinct contractor_key) với contractor_key <> -1 (chưa kiểm cách đếm 28/11; dim_nha_thau có %s dòng gồm dòng -1)" % vn(rec["info"]["rows_per_dimension"]["dim_nha_thau"]))
add("Quy mô", "Tệp Silver", "188", "khung_chuong_2 dòng 48", vn(rec["silver_files_total"]), "reconcile_20261213_023011.json silver_files_total")
add("Quy mô", "Ngày dữ liệu mới nhất", "28/11/2026", "khung_chuong_1 dòng 18", "11/12/2026 (published_date lớn nhất); 12/12/2026 (etl.etl_run_log.latest_data_date)", "Silver max(published_date); log ghi ngày kết thúc cửa sổ crawl")
add("Quy mô", "Sản phẩm so sánh (comparison_key identified)", "212.599", "khung_mo_dau dòng 51", vn(n_sp), "Gold dim_san_pham (product_key <> -1) = Silver count(distinct comparison_key) %s" % vn(one("select count(distinct comparison_key) from s")))
add("Định danh", "Dòng identified / toàn kỳ", "64,95%", V2, pc(ident, rows_n), f"{vn(ident)} / {vn(rows_n)}")
add("Định danh", "Dòng chưa định danh (product_key = -1)", "361.501", "khung_chuong_2 dòng 20", vn(no_prod), "Gold fact product_key = -1 (= %s - %s)" % (vn(rows_n), vn(ident)))
for y, old in (("2024", "52,12%"), ("2025", "91,79%"), ("2026", "92,65%")):
    add("Định danh", f"Identified năm {y} (Bảng 1.6)", old, V2, yr(y, "pct_identified").replace(".", ",") + "%", "reports/yearly_coverage/yearly_coverage.csv")
add("Quy mô", "Năm 2026: dòng / đơn vị mua / xuất xứ chuẩn hóa", "250.814 / 1.090 / 96,28%", V2, f"{vn(int(yr('2026', 'so_dong')))} / {vn(int(yr('2026', 'so_don_vi_mua')))} / {yr('2026', 'pct_xuat_xu_chuan_hoa').replace('.', ',')}%" , "reports/yearly_coverage/yearly_coverage.csv (2026 đến 11/12)")
tk = yearly["TOÀN KỲ"]
add("Quy mô", "Toàn kỳ: xuất xứ chuẩn hóa", "81,74%", V2, [tk[i] for i, c in enumerate(ycols) if "origin" in c or "xuat" in c][0].replace(".", ",") + "%", "reports/yearly_coverage/yearly_coverage.csv, hàng TOÀN KỲ")
names = {"Hóa chất, sinh phẩm xét nghiệm": "35,84%", "Vật tư y tế": "33,08%", "Vật tư, vật phẩm khác": "27,37%", "Máy, thiết bị y tế": "3,71%"}
for k, old in names.items():
    add("Nhóm hàng", f"Cấp 1: {k}", old, V2 + " (Silver)", pc(l1.get(k, 0), rows_n), "Silver product_group_l1 / số dòng")
miss = one("select count(*) from s where manufacturer_status='empty' and model_status='empty'")
add("Giới hạn nguồn", "Thiếu cả hãng và model", "29,23%", V2, f"{pc(miss, rows_n)} ({vn(miss)} dòng)", "Silver manufacturer_status='empty' và model_status='empty'")
reg = one("select count(*) from s where registration_number_raw is not null and trim(registration_number_raw)<>''")
cat = one("select count(*) from s where category_raw is not null and trim(category_raw)<>''")
add("Giới hạn nguồn", "Số lưu hành không rỗng", "5,94%", V2, pc(reg, rows_n), "registration_number_raw không rỗng")
add("Giới hạn nguồn", "Chủng loại (category_raw) không rỗng", "3,00%", V2, pc(cat, rows_n), "category_raw không rỗng (định nghĩa suy ra; trên Silver 23/11 cho 2,99%)")
add("Giới hạn nguồn", "Mã HS hợp lệ", "44,98%", V2, f"{str(hs['valid_pct']).replace('.', ',')}%", "reports/hs_survey/summary.json")
add("Định danh", "Cách ghi hãng (giá trị hãng sau làm sạch)", "44.592", V2, vn(one("select count(distinct manufacturer) from s where manufacturer is not null")), "Silver count(distinct manufacturer)")
add("Định danh", "Khóa hãng (accepted)", "20.186 (23/11)", "khung_chuong_1 dòng 201", vn(one("select count(distinct manufacturer_key) from s where manufacturer_status='accepted'")), "Silver count(distinct manufacturer_key) với accepted; Gold dim_hang %s dòng gồm dòng -1" % vn(rec["info"]["rows_per_dimension"]["dim_hang"]))
add("Định danh", "Model 'KR': cách ghi hãng → khóa hãng", "76 → 3 (23/11)", "khung_chuong_1 dòng 201", f"{kr} → {kr_keys}", "Silver, model_match_key = 'kr'")
nm = one("select count(*) from s where identity_tier='identified' and model_nhieu_ma")
add("Định danh", "Model nhiều mã (trên dòng identified)", "10,53%", V2, pc(nm, ident), "model_nhieu_ma và identified / identified (định nghĩa suy ra; trên Silver 23/11 cho 10,57%)")
add("Định danh", "Dòng thuộc cặp (hãng, model) có nhiều đơn vị", "52,71%", V2, str(st["pct_dong_identified"]).replace(".", ",") + "%", "reports/key_strictness/summary.json `pct_dong_identified`")
nr = one("select count(*) from s where origin_status='needs_review' and origin_reason like 'Có ứng viên nhưng cấu trúc chưa đủ%'")
add("Chuẩn hóa", "Xuất xứ dạng dài chưa tự gán", "100.219", V2, vn(nr), "origin_status = needs_review, origin_reason 'Có ứng viên nhưng cấu trúc chưa đủ điều kiện tự gán' (khớp: Silver 23/11 cho 100.199)")
nl = one("select count(*) from s where equipment_name_raw like '%'||chr(10)||'%'")
add("Chuẩn hóa", "Tên ngắt nhiều dòng", "6.919", V2, vn(nl), "equipment_name_raw chứa xuống dòng (khớp đúng: Silver 23/11 cũng cho 6.919)")
t300, nd = q("select (select sum(n) from (select count(*) n from s where equipment_name is not null group by equipment_name order by 1 desc limit 300)), count(distinct equipment_name) from s")[0]
add("Chuẩn hóa", "300 tên phổ biến nhất: phủ số dòng", "8,77%", V2, pc(t300, rows_n), "top 300 `equipment_name` / số dòng (Silver 23/11 cho 8,76%)")
add("Chuẩn hóa", "Số tên khác nhau (equipment_name)", "367.023", V2, vn(nd), "count(distinct equipment_name)")
big = one("select count(*) from s where quantity >= 1000000")
add("Chuẩn hóa", "Khối lượng ≥ 1 triệu", "2.266", V2, vn(big) + " (KHÔNG so được)", "quantity ≥ 1.000.000 trên Silver; định nghĩa 28/11 không tái dựng được (Silver 23/11 cho 2.313, lớn hơn 2.266 của 28/11)")
tot_f = sum(fl.values())
add("Giá", "Cờ none", "472.164", "khung_chuong_2 dòng 111 (Gold 29/11)", vn(fl["none"]), "reconcile price_flag_counts")
add("Giá", "Cờ price_outlier", "756", "khung_chuong_2 dòng 111", vn(fl["price_outlier"]), "reconcile price_flag_counts")
add("Giá", "Cờ suspected_total", "70", "khung_chuong_2 dòng 111", vn(fl["suspected_total"]), "reconcile price_flag_counts")
add("Giá", "Cờ no_group", "196.126", "khung_chuong_2 dòng 111", vn(fl["no_group"]), "reconcile price_flag_counts")
add("Giá", "Cờ not_evaluated", "362.317", "khung_chuong_2 dòng 111", vn(fl["not_evaluated"]), "reconcile price_flag_counts")
add("Giá", "Dòng sạch (none) / toàn bộ", "45,8%", "khung_chuong_2 dòng 111", pc(fl["none"], tot_f, 1), f"{vn(fl['none'])} / {vn(tot_f)}")
add("Loại hàng", "Số loại hàng có sản phẩm", "176 (v6, Gold 29/11 là v5)", "khung_mo_dau dòng 173", vn(n_lh), "Gold: count(distinct loai_hang_key <> -1) của sản phẩm có trong fact (v7 + luật bao bì)")
add("Loại hàng", "Phủ loại hàng / dòng identified", "18,07% (v6, đo trên Silver 23/11)", "khung_mo_dau dòng 173", pc(cov_lh, cov_rows), f"Gold: {vn(cov_lh)} dòng fact có loại hàng / {vn(cov_rows)} dòng identified (mẫu số khác v6 vì Silver khác; v7 đo 17,85% trên Silver 06/12)")
add("Loại hàng", "Sản phẩm bị luật lệch giá loại", "—", "REPORT_v7 (161 sản phẩm, trước luật bao bì)", f"{rec['loai_hang_lech_gia']['san_pham_bi_loai']} sản phẩm / {rec['loai_hang_lech_gia']['loai_hang_anh_huong']} loại hàng", "reconcile `loai_hang_lech_gia`; 38 sản phẩm được giữ nhờ bỏ qua đơn vị bao bì")
add("Vận hành", "Thời gian lượt tự động", "18 phút 21 giây (29/11: crawl 494 s, Silver 307 s, Gold 298 s)", "khung_mo_dau dòng 55", "19 phút 15 giây (13/12: crawl 480 s, Silver 307 s, Gold 365 s)", "logs/pipeline_20261213_021701.log; etl.etl_run_log 02:17:01 → 02:36:16")
extra = ROOT / "reports" / "chot_1312" / "viec2.json"
if extra.exists():
    for r in json.load(open(extra, encoding="utf-8")):
        add(*r)

def first_num(s):
    m = re.search(r"\d[\d\.]*(?:,\d+)?", str(s))
    if not m or "KHÔNG so được" in str(s):
        return None
    try:
        return float(m.group(0).replace(".", "").replace(",", "."))
    except ValueError:
        return None


md = ["| Nhóm | Chỉ số | Mốc 28/11 | Nguồn số cũ | Mốc 13/12 | Đổi (số đầu tiên của ô) | Cách đếm / ghi chú |", "|---|---|---|---|---|---|---|"]
for r in rows:
    simple = all(re.fullmatch(r"[\d\.,]+%?", str(x)) for x in (r[2], r[4]))      # chỉ tính đổi cho ô là một con số hoặc một tỷ lệ; ô ghép nhiều số thì để —
    a, b = (first_num(r[2]), first_num(r[4])) if simple else (None, None)
    ch = "—" if a in (None, 0) or b is None else f"{(b - a) / a * 100:+.1f}%" + (" **> 5%**" if abs((b - a) / a) > 0.05 else "")
    if "%" in str(r[2]) and "%" in str(r[4]) and a is not None and b is not None:        # số đã là tỷ lệ: đổi tính bằng điểm phần trăm
        ch = f"{b - a:+.2f} điểm"
    md.append("| " + " | ".join(str(x).replace("|", "\\|") for x in (*r[:5], ch, r[5])) + " |")
sec = ["", "<!-- BAT_DAU_MOC_1312 -->", "", "## Mốc 13/12: Gold và lượt chốt", "",
       f"Mốc cuối của báo cáo: Silver run `{run}` ({vn(rows_n)} dòng; `published_date` lớn nhất 2026-12-11; ngày dữ liệu trong `etl.etl_run_log` 2026-12-12), Gold lượt tự động `20261213_021701` (reconcile `passed_swapped`, {sum(1 for c in rec['checks'] if c['ok'])}/{len(rec['checks'])} điều kiện đạt). Xác nhận chi tiết: `reports/chot_1312/moc_1312.md`.", "",
       "| Con số | Định nghĩa | Nguồn | Ngày |", "|---|---|---|---|",
       f"| {vn(fact)} | Số dòng fact Gold (bằng số dòng Silver) | `gold.fact_trung_thau`; `reports/gold_load/reconcile_20261213_023011.json` | 2026-12-13 |",
       f"| {vn(n_sp)} | Số sản phẩm so sánh (`dim_san_pham`, trừ dòng -1) | `gold.dim_san_pham` | 2026-12-13 |",
       "| " + "; ".join(f"{k} {vn(v)}" for k, v in rec['info']['rows_per_dimension'].items()) + " | Số dòng mỗi bảng chiều (gồm dòng -1) | reconcile `info.rows_per_dimension` | 2026-12-13 |",
       f"| {vn(rec['loai_hang']['loai_hang_co_san_pham'])} loại hàng có sản phẩm; {vn(rec['loai_hang']['dong_thong_ke_loai_hang'])} dòng thống kê loại hàng; {vn(rec['loai_hang']['cap_khoang_gia_chua_dong_nhat'])} cặp khoảng giá chưa đồng nhất; {vn(rec['loai_hang']['cap_don_vi_dong_goi'])} cặp đơn vị đóng gói | Loại hàng v7 và luật bao bì | reconcile `loai_hang` | 2026-12-13 |",
       "| " + ", ".join(f"{k} {vn(v)}" for k, v in fl.items()) + f" | Cờ giá (`price_flag`); dòng sạch = none = {pc(fl['none'], tot_f, 1)} | reconcile `price_flag_counts` | 2026-12-13 |",
       f"| {pc(cov_lh, cov_rows)} | Dòng identified có loại hàng ({vn(cov_lh)} / {vn(cov_rows)}) | `gold.fact_trung_thau` join `dim_san_pham` | 2026-12-13 |",
       "| 19 phút 15 giây (crawl 480 s, Silver 307 s, Gold 365 s) | Thời gian lượt tự động 13/12 02:17:01 → 02:36:16 | `logs/pipeline_20261213_021701.log` | 2026-12-13 |", "",
       "## Đổi so với mốc 28/11", "",
       "Dùng để thay số tô vàng (`[CẬP NHẬT 13/12]`) trong `docs/bao_cao/khung_*.md`. Cột \"Mốc 28/11\" chép từ file ghi ở cột nguồn; cột \"Mốc 13/12\" do `reports/chot_1312/doi_so_voi_2811.py` tính. Số dòng ghi \"KHÔNG so được\" thì định nghĩa cũ không tái dựng được.", ""] + md + ["", "<!-- KET_THUC_MOC_1312 -->", ""]
(OUT / "doi_so_voi_2811.md").write_text("\n".join(md) + "\n", encoding="utf-8")
p = ROOT / "docs" / "report_facts.md"
t = p.read_text(encoding="utf-8")
t = re.sub(r"\n<!-- BAT_DAU_MOC_1312 -->.*?<!-- KET_THUC_MOC_1312 -->\n", "\n", t, flags=re.S).rstrip("\n") + "\n"
p.write_text(t + "\n".join(sec), encoding="utf-8")
print("\n".join(md))
