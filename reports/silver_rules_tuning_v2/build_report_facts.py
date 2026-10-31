"""Sinh docs/report_facts.md: bảng con số dùng trong báo cáo đồ án (con số, định nghĩa, nguồn, ngày).

Chạy lại SAU MỖI LẦN chạy lại Silver:
  cd /project && .venv-docker/bin/python reports/silver_rules_tuning_v2/build_report_facts.py [OLD_SILVER_DIR] [OLD_RUN_ID]
Mặc định: Silver mới = data/silver/equipments; Silver cũ để so sánh = data/silver/equipments_backup_20261031
(run 20261026_001547_109203). Số đo trực tiếp từ Parquet (DuckDB, chỉ đọc) hoặc từ file báo cáo đã lưu;
các dòng tĩnh ghi rõ nguồn. Chỉ ghi docs/report_facts.md (LF như các tài liệu khác).
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
import json
import sys
from pathlib import Path

import duckdb

ROOT = project_root()
NEW_DIR = ROOT / "data" / "silver" / "equipments"
OLD_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "silver" / "equipments_backup_20261031"
OLD_RUN = sys.argv[2] if len(sys.argv) > 2 else "20261026_001547_109203"
OUT = ROOT / "docs" / "report_facts.md"
STANDARDIZED_UNIT = ("accepted", "mapped", "package_parsed", "auto_corrected")
STANDARDIZED_ORIGIN = ("accepted", "mapped", "auto_corrected", "extracted_single")


def vn(n, digits=0):
    s = f"{n:,.{digits}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def pct(a, b, digits=4):
    return vn(a / b * 100, digits) + "%"


def metrics(directory):
    con = duckdb.connect()
    con.execute(f"create view s as select * from read_parquet('{Path(directory).as_posix()}/**/*.parquet', union_by_name=true)")
    q = lambda sql: con.execute(sql).fetchall()
    one = lambda sql: con.execute(sql).fetchone()[0]
    m = {}
    m["rows"] = one("select count(*) from s")
    m["chunks"] = one("select count(distinct source_chunk) from s")
    m["run_ids"] = [r[0] for r in q("select distinct transform_run_id from s order by 1")]
    m["published_min"], m["published_max"] = [str(x) for x in con.execute("select min(published_date), max(published_date) from s").fetchone()]
    m["chunk_min"], m["chunk_max"] = con.execute("select min(source_chunk), max(source_chunk) from s").fetchone()
    m["buyers"] = one("select count(distinct buyer_code) from s")
    for name in ("unit_status", "origin_status", "manufacturer_status", "model_status", "identity_tier", "packaging_status"):
        m[name] = dict(q(f"select {name}, count(*) from s group by 1 order by 2 desc"))
    m["unit_std_rows"] = sum(m["unit_status"].get(k, 0) for k in STANDARDIZED_UNIT)
    m["origin_std_rows"] = sum(m["origin_status"].get(k, 0) for k in STANDARDIZED_ORIGIN)
    m["identified"] = m["identity_tier"].get("identified", 0)
    m["comparison_keys"] = one("select count(distinct comparison_key) from s")
    m["comparison_keys_ge2"] = one("select count(*) from (select comparison_key from s where comparison_key is not null group by 1 having count(*) >= 2)")
    m["manufacturer_values_clean"] = one("select count(distinct manufacturer) from s where manufacturer is not null")
    m["manufacturer_keys_accepted"] = one("select count(distinct manufacturer_key) from s where manufacturer_status='accepted'")
    m["manufacturer_rule_counts"] = dict(q("select manufacturer_rule, count(*) from s group by 1 order by 2 desc"))
    m["packaging_parsed_rows"] = m["packaging_status"].get("parsed", 0)
    kr = {}
    kr["distinct_manufacturer_raw"] = one("select count(distinct manufacturer_raw) from s where model_match_key='kr' and manufacturer_raw is not null")
    kr["manufacturer_keys"] = dict(q("select manufacturer_key, count(*) from s where model_match_key='kr' and manufacturer_status='accepted' group by 1 order by 2 desc"))
    kr["comparison_keys"] = dict(q("select comparison_key, count(*) from s where comparison_key is not null and model_match_key='kr' group by 1 order by 2 desc"))
    m["kr"] = kr
    m["missing_both"] = one("select count(*) from s where manufacturer_status='empty' and model_status='empty'")
    m["missing_both_period"] = one("select count(*) from s where manufacturer_status='empty' and model_status='empty' and published_date between date '2023-08-01' and date '2024-01-31'")
    m["rows_period"] = one("select count(*) from s where published_date between date '2023-08-01' and date '2024-01-31'")
    m["missing_both_outside"] = m["missing_both"] - m["missing_both_period"]
    m["rows_outside"] = m["rows"] - m["rows_period"]
    m["reg_nonempty"] = one("select count(*) from s where registration_number_raw is not null and trim(registration_number_raw) <> ''")
    m["identified_price_pos"] = one("select count(*) from s where identity_tier='identified' and unit_price > 0")
    return m


new = metrics(NEW_DIR)
old = metrics(OLD_DIR)
new_run = new["run_ids"][-1] if new["run_ids"] else "?"
new_date = f"{new_run[:4]}-{new_run[4:6]}-{new_run[6:8]}"
old_date = f"{OLD_RUN[:4]}-{OLD_RUN[4:6]}-{OLD_RUN[6:8]}"
NEW_REPORT = f"`reports/silver/equipment_run_{new_run}.json`"
OLD_REPORT = f"`reports/silver/equipment_run_{OLD_RUN}.json`"
bronze = json.loads((ROOT / "reports/bronze_price_fields/check_price_fields_output.json").read_text(encoding="utf-8"))
price = json.loads((ROOT / "reports/survey_price_reg/summary.json").read_text(encoding="utf-8"))
sim_b = json.loads((ROOT / "reports/rules_tuning_v1/sim/B_summary.json").read_text(encoding="utf-8"))
sim_cov = {x["scenario"]: x["coverage_after_pct"] for x in sim_b["scenarios"]}
recon_path = ROOT / "reports/silver_rules_tuning_v2/reconcile.json"
recon = json.loads(recon_path.read_text(encoding="utf-8")) if recon_path.exists() else {}
aliases = json.loads((ROOT / "config/manufacturer_aliases.json").read_text(encoding="utf-8-sig"))
ref_path = ROOT / "reports/identity_reference_phrases/after_summary.json"
ref = json.loads(ref_path.read_text(encoding="utf-8")) if ref_path.exists() else {}

rows = []


def add(group, value, definition, source, date):
    rows.append((group, value, definition, source, date))


add("Quy mô", vn(new["rows"]), "Số dòng Silver thiết bị (mỗi dòng = một dòng hàng hóa của một gói thầu)", f"{NEW_REPORT}; `data/silver/equipments/`", new_date)
add("Quy mô", vn(old["rows"]) + " (run trước)", "Số dòng Silver run trước đợt sửa quy tắc (đối chiếu: không đổi)", OLD_REPORT, old_date)
add("Quy mô", vn(bronze["valid_rows"]), f"Số dòng Bronze thiết bị ({bronze['files']} file JSONL, {bronze['invalid_rows']} dòng lỗi JSON)", "`reports/bronze_price_fields/check_price_fields_output.json`", "2026-10-26")
run_report = json.loads((ROOT / f"reports/silver/equipment_run_{new_run}.json").read_text(encoding="utf-8"))
add("Quy mô", f"{len(run_report['files'])} chunk ({new['chunks']} chunk có dữ liệu)", "Số chunk đã xử lý (1 file Parquet = 1 file Bronze, khoảng 1 tuần); các chunk còn lại không có dòng nào", NEW_REPORT, new_date)
add("Quy mô", f"{new['published_min']} → {new['published_max']}", f"Giai đoạn theo `published_date` (ngày đăng kết quả lựa chọn nhà thầu); chunk Bronze {new['chunk_min']} → {new['chunk_max']}", f"`data/silver/equipments/` (run {new_run})", new_date)
add("Quy mô", vn(new["buyers"]), "Số chủ đầu tư/bên mời thầu khác nhau (`buyer_code` = `maCdt`) trong Silver thiết bị", f"`data/silver/equipments/` (run {new_run}); đối chiếu `reports/contracts_equipment_coverage/summary.json` (`equipment_investors_total`)", new_date)

add("Chất lượng chuẩn hóa", f"{pct(new['unit_std_rows'], new['rows'])} (trước: {pct(old['unit_std_rows'], old['rows'])})", "Độ phủ đơn vị = (accepted + mapped + package_parsed + auto_corrected) / tổng dòng; `package_parsed` mới từ đợt 31/10", f"{NEW_REPORT}; {OLD_REPORT}", new_date)
add("Chất lượng chuẩn hóa", ", ".join(f"{k} {vn(v)}" for k, v in new["unit_status"].items()), "Phân bố `unit_status` (run mới)", NEW_REPORT, new_date)
add("Chất lượng chuẩn hóa", ", ".join(f"{k} {vn(v)}" for k, v in old["unit_status"].items()), "Phân bố `unit_status` (run trước)", OLD_REPORT, old_date)
add("Chất lượng chuẩn hóa", f"{pct(new['origin_std_rows'], new['rows'])} (trước đợt sửa: {pct(old['origin_std_rows'], old['rows'])})", "Độ phủ xuất xứ = (accepted + mapped + auto_corrected + extracted_single) / tổng dòng. Coverage ≠ accuracy: extracted_single là suy luận cấu trúc, chưa xác minh với hồ sơ", f"{NEW_REPORT}; {OLD_REPORT}", new_date)
add("Chất lượng chuẩn hóa", f"{str(sim_cov['COMBINED(O1-O4)']).replace('.', ',')}% (mô phỏng O1–O4, chưa gồm O1b)", "Độ phủ dự kiến theo mô phỏng chỉ đọc, để đối chiếu với run thật", "`reports/rules_tuning_v1/sim/B_summary.json`", "2026-10-30")
add("Chất lượng chuẩn hóa", ", ".join(f"{k} {vn(v)}" for k, v in new["origin_status"].items()), "Phân bố `origin_status` (run mới)", NEW_REPORT, new_date)
add("Chất lượng chuẩn hóa", ", ".join(f"{k} {vn(v)}" for k, v in old["origin_status"].items()), "Phân bố `origin_status` (run trước)", OLD_REPORT, old_date)
add("Chất lượng chuẩn hóa", f"{vn(new['packaging_parsed_rows'])} (trước: {vn(old['packaging_parsed_rows'])})", "Số dòng `packaging_status = parsed` (quy cách trong donViTinh được tách: package, số lượng, đơn vị chứa)", NEW_REPORT, new_date)
if recon:
    add("Chất lượng chuẩn hóa", f"{vn(recon['origin_status_transitions_total_changed'])} dòng đổi `origin_status`; {vn(recon['unit_status_transitions_total_changed'])} dòng đổi `unit_status`", "Số dòng đổi trạng thái so với run trước (chi tiết cặp trạng thái trong file đối chiếu)", "`reports/silver_rules_tuning_v2/reconcile.json`", new_date)

add("Định danh", f"{vn(new['manufacturer_values_clean'])} giá trị hãng → {vn(new['manufacturer_keys_accepted'])} `manufacturer_key` accepted (trước đợt sửa: {vn(old['manufacturer_values_clean'])} → {vn(old['manufacturer_keys_accepted'])})", "Số giá trị hãng khác nhau (cột `manufacturer` đã làm sạch) và số khóa hãng chuẩn hóa còn lại (chỉ trạng thái accepted)", f"`data/silver/equipments/` (run {new_run}); lịch sử v1.5: `reports/identity_profile/summary.json`", new_date)
add("Định danh", f"{vn(len(aliases))} alias; 115 cụm", "Số alias hãng đã duyệt trong `config/manufacturer_aliases.json` (115 cụm Union-Find: 136 alias cụm + 5 alias tay + 2 alias cũ)", "`config/manufacturer_aliases.json`; `reports/identity_profile/union_find_output.txt`", "2026-10-25")
tier_line = lambda m: ", ".join(f"{k} {vn(v)} ({pct(v, m['rows'], 2)})" for k, v in m["identity_tier"].items())
add("Định danh", tier_line(new), "Phân bố `identity_tier` (run mới): identified = hãng accepted + model present + đơn vị accepted/mapped/package_parsed", NEW_REPORT, new_date)
add("Định danh", tier_line(old), "Phân bố `identity_tier` (run trước đợt sửa)", OLD_REPORT, old_date)
add("Định danh", f"{vn(new['comparison_keys'])} (trước: {vn(old['comparison_keys'])}); từ 2 dòng trở lên: {vn(new['comparison_keys_ge2'])} (trước: {vn(old['comparison_keys_ge2'])})", "Số `comparison_key` khác nhau = `manufacturer_key|model_match_key|unit_compare` (chỉ dòng identified)", f"`data/silver/equipments/` (run {new_run})", new_date)
add("Định danh", ", ".join(f"{k} {vn(v)}" for k, v in new["manufacturer_status"].items()) + " | model: " + ", ".join(f"{k} {vn(v)}" for k, v in new["model_status"].items()), "Phân bố `manufacturer_status` và `model_status` (run mới)", NEW_REPORT, new_date)
add("Định danh", ", ".join(f"{k} {vn(v)}" for k, v in old["manufacturer_status"].items()) + " | model: " + ", ".join(f"{k} {vn(v)}" for k, v in old["model_status"].items()), "Phân bố `manufacturer_status` và `model_status` (run trước)", OLD_REPORT, old_date)
add("Định danh", f"hãng: {vn(new['manufacturer_rule_counts'].get('manufacturer_reference_v1', 0))} dòng; model: {vn(ref['model_reference_rows']) if 'model_reference_rows' in ref else 'xem after_summary.json'} dòng", "Số dòng bị gắn câu tham chiếu hồ sơ (\"Tham chiếu bảng chào giá\"…): hãng → needs_review (`manufacturer_reference_v1`); model → placeholder (`model_reference_v1`)", "`reports/identity_reference_phrases/`", new_date)
kn, ko = new["kr"], old["kr"]
add("Định danh — case study KR", f"{vn(kn['distinct_manufacturer_raw'])} cách ghi hãng thô → {len(kn['manufacturer_keys'])} khóa hãng → {len(kn['comparison_keys'])} comparison_key (run trước: {len(ko['manufacturer_keys'])} khóa hãng → {len(ko['comparison_keys'])} comparison_key)", "Model `kr` (kẹp rốn): số giá trị `manufacturer_raw` khác nhau (trước chuẩn hóa) → khóa hãng accepted (sau v1.5) → comparison_key (sau đợt sửa). Ba khóa hãng = ba công ty (Nhựa y tế Việt Nam, Nhựa y tế Sài Gòn, Tanaphar), không tự gộp", f"`data/silver/equipments/` (run {new_run}); run trước {OLD_REPORT}", new_date)
add("Định danh — case study KR", "; ".join(f"`{k}` {vn(v)}" for k, v in kn["comparison_keys"].items()), "comparison_key của model kr sau đợt sửa (số dòng)", f"`data/silver/equipments/` (run {new_run})", new_date)
add("Định danh — case study KR", "; ".join(f"`{k}` {vn(v)}" for k, v in ko["comparison_keys"].items()), "comparison_key của model kr ở run trước (sau v1.5, trước đợt sửa)", OLD_REPORT, old_date)

add("Giới hạn nguồn", f"{pct(new['missing_both_period'], new['rows_period'], 2)} trong 2023-08→2024-01; {pct(new['missing_both_outside'], new['rows_outside'], 2)} ngoài giai đoạn ({vn(new['missing_both'])} dòng thiếu cả hãng và model = {pct(new['missing_both'], new['rows'], 2)} tổng)", "Dòng có hãng và model cùng rỗng (trường vắng hẳn khỏi JSON nguồn) theo `published_date`; chủ dự án kiểm tra trên web: nguyên nhân do nguồn, không do crawler", "`reports/identity_missing/REPORT.md`; đo lại trên `data/silver/equipments/`", new_date)
add("Giới hạn nguồn", "603.207 chỉ donGia; 396.934 có cả hai (bằng nhau 100%); 1.565 thiếu cả hai; 0 chỉ donGiaDuThau", "Bốn tổ hợp có/không của `donGia` và `donGiaDuThau` trong Bronze → dự án chỉ dùng `donGia`", "`reports/bronze_price_fields/check_price_fields_output.json`", "2026-10-26")
add("Giới hạn nguồn", f"{vn(new['reg_nonempty'])}/{vn(new['rows'])} = {pct(new['reg_nonempty'], new['rows'], 2)}", "Tỷ lệ dòng có số lưu hành (`soLuuHanh`) không rỗng; 0% trước 2023-09; số dùng chung theo nhà nhập khẩu → không dùng để ghép sản phẩm", f"`data/silver/equipments/` (run {new_run}); `reports/survey_price_reg/REPORT.md`", new_date)
add("Giới hạn nguồn", f"Câu 1: {vn(new['identified'])} dòng identified (giá > 0: {vn(new['identified_price_pos'])}); câu 2, 3: toàn bộ {vn(new['rows'])} dòng", "Phạm vi dữ liệu theo câu hỏi phân tích: câu 1 chỉ dùng identity_tier = identified; câu 2, 3 dùng toàn giai đoạn", f"`data/silver/equipments/` (run {new_run})", new_date)

add("Kiểm tra thủ công", "228 cặp: 161 cạnh gộp, 46 đã gộp bởi quy tắc, 21 không gộp; 3 gợi ý fuzzy sai điển hình", "Chủ dự án duyệt từng cặp key hãng gợi ý (fuzzy >= 90): 161 cạnh alias, 46 cặp trùng key sau quy tắc, 21 không gộp (16 `f` + 5 ghi đè). Gợi ý sai điển hình: vital~ideal healthcare, asanus~signus, venusa~npa", "`reports/identity_profile/alias_candidates_reviewed_v1.csv`; `union_find_output.txt`", "2026-10-25")
add("Kiểm tra thủ công", "115 cụm alias; 45 gắn cờ chưa duyệt lại", "Cụm > 5 member hoặc có member khác từ đầu với đích được gắn cờ; chưa soát lại từng cụm", "`reports/identity_profile/alias_clusters.csv`", "2026-10-25")
add("Kiểm tra thủ công", "20 dòng mẫu O1 (seed 20261026)", "20 giá trị xuất xứ ngẫu nhiên do quy tắc nhãn O1 gán, xem trước khi duyệt; là xem mẫu, chưa phải đo độ chính xác thống kê", "`reports/rules_tuning_v1/sim/B_samples.csv`", "2026-10-30")
add("Kiểm tra thủ công", "5 mẫu lỗi khi soát top key hãng", "Hãng kèm nước; cột hãng chỉ ghi tên nước; viết tắt pháp nhân tiếng Việt; tên viết tắt trong ngoặc (MPV); quan hệ gia công OEM — cách xử lý ở `docs/data_rules.md`", "`docs/data_rules.md` (mục Kiểm tra thủ công); `reports/identity_profile/top200_manufacturer_keys.csv`", "2026-10-25")

pc = price["C"]
add("Khảo sát giá", f"suspected_total {vn(pc['suspected_total'])} dòng ({str(pc['suspected_total_pct_of_evaluated']).replace('.', ',')}% dòng đánh giá); price_outlier {vn(pc['price_outlier'])} dòng ({str(pc['price_outlier_pct_of_evaluated']).replace('.', ',')}%)", f"Quần thể {vn(pc['P_population(identified, qty>1, price>0)'])} dòng (identified, quantity > 1, giá > 0); chỉ nhóm comparison_key có >= 3 dòng ({vn(pc['groups_ge3'])} nhóm, {vn(pc['evaluated_rows(groups>=3 trong P)'])} dòng được đánh giá). Đo trên Silver run 26/10, trước đợt sửa quy tắc; Gold tính lại theo quy tắc bên dưới", "`reports/survey_price_reg/summary.json`; `REPORT.md`", "2026-10-30")
add("Khảo sát giá", "Gold: price_outlier khi giá/trung vị >= 10 hoặc <= 0,1; suspected_total khi thêm quantity >= 3 và sai lệch giữa giá/trung vị và quantity <= 10%", "Quyết định của chủ dự án (31/10), chưa triển khai: không tự sửa giá; dòng gắn cờ bị loại khỏi thống kê giá mặc định; báo cáo dùng trung vị", "`docs/project_context.md` (Quyết định đã chốt); `docs/data_rules.md`", "2026-10-31")

lines = [
    "# Số liệu dùng trong báo cáo đồ án (report_facts)",
    "",
    f"Sinh bởi `reports/silver_rules_tuning_v2/build_report_facts.py` ngày {new_date} từ Silver run `{new_run}` (so sánh với run `{OLD_RUN}`).",
    "**Phải cập nhật sau mỗi lần chạy lại Silver:** chạy lại script này; các dòng ghi ngày cũ là số từ báo cáo đã lưu, kiểm tra còn đúng nếu quy tắc đổi.",
    "Quy ước: số kiểu Việt (dấu chấm ngăn nghìn, dấu phẩy thập phân). Coverage ≠ accuracy: số định danh và xuất xứ chưa được kiểm chứng độ chính xác bằng lấy mẫu.",
]
group = None
for g, value, definition, source, date in rows:
    if g != group:
        group = g
        lines += ["", f"## {g}", "", "| Con số | Định nghĩa | Nguồn | Ngày |", "|---|---|---|---|"]
    cell = lambda x: str(x).replace("|", "\\|").replace("\n", " ")
    lines.append(f"| {cell(value)} | {cell(definition)} | {cell(source)} | {cell(date)} |")
lines.append("")
OUT.write_bytes("\n".join(lines).encode("utf-8"))
print("ghi", OUT, len(rows), "dòng")
