"""Sinh docs/report_facts.md: toàn bộ con số dùng trong báo cáo đồ án (con số, định nghĩa, nguồn, ngày). KHÔNG dán tay.

Chạy lại SAU MỖI LẦN chạy lại Silver:
  cd /project && PYTHONPATH=src .venv-docker/bin/python reports/silver_final/build_report_facts.py [OLD_SILVER_DIR] [OLD_RUN_ID]
Mặc định: Silver mới = data/silver/equipments; Silver cũ để so sánh = data/silver/equipments_backup_20261031_pre_final
(run 20261031_112520_812384, trước lần chạy cuối).

Script (1) chạy lại các script đo chỉ đọc trên Silver mới: yearly_coverage, hs_survey, key_strictness, package_base_check,
product_group_sim/sim_v2, silver_final/reconcile; (2) đọc kết quả + đo trực tiếp từ Parquet (DuckDB); (3) ghi docs/report_facts.md.
Mục "độ chính xác" lấy từ reports/accuracy_sample_v1/accuracy_result*.csv nếu đã có kết quả soát tay (chạy evaluate_accuracy.py trước).
Summary của lần đo trước được lưu thành summary_<run>.json cạnh summary.json.
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
import csv
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import duckdb

ROOT = project_root()
NEW_DIR = ROOT / "data" / "silver" / "equipments"
OLD_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "silver" / "equipments_backup_20261031_pre_final"
OLD_RUN = sys.argv[2] if len(sys.argv) > 2 else "20261031_112520_812384"
OUT = ROOT / "docs" / "report_facts.md"
PY = sys.executable  # chạy script con bằng đúng interpreter đang dùng (Docker hoặc Windows)
ENV = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
STANDARDIZED_UNIT = ("accepted", "mapped", "package_parsed", "auto_corrected")
STANDARDIZED_ORIGIN = ("accepted", "mapped", "auto_corrected", "extracted_single")


def vn(n, digits=0):
    s = f"{n:,.{digits}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def pct(a, b, digits=4):
    return vn(a / b * 100, digits) + "%" if b else "n/a"


def run_script(path, *args):
    result = subprocess.run([PY, str(ROOT / path), *args], cwd=ROOT, env=ENV, capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(f"{path} lỗi:\n{result.stdout[-1500:]}\n{result.stderr[-3000:]}")


def archive_summary(directory, run):
    """Giữ summary của lần đo trước (run khác) thành summary_<run>.json trước khi script đo ghi đè."""
    path = ROOT / directory / "summary.json"
    if path.exists():
        old_run = json.loads(path.read_text(encoding="utf-8")).get("run")
        target = path.with_name(f"summary_{old_run}.json")
        if old_run and old_run != run and not target.exists():
            shutil.copy(path, target)


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def read_csv(path):
    with (ROOT / path).open(encoding="utf-8-sig") as stream:
        return list(csv.DictReader(stream))


def metrics(directory):
    con = duckdb.connect()
    con.execute(f"create view s as select * from read_parquet('{Path(directory).as_posix()}/**/*.parquet', union_by_name=true)")
    q = lambda sql: con.execute(sql).fetchall()
    one = lambda sql: con.execute(sql).fetchone()[0]
    cols = {r[0] for r in con.execute("describe s").fetchall()}
    key_model = "model_loose" if "model_loose" in cols else "model_match_key"
    m = {"cols": cols, "key_model": key_model}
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
    if "base_unit" in cols:
        m["price_rows"] = one("select count(*) from s where price_per_base_unit is not null")
        m["base_rows"] = one("select count(*) from s where base_unit is not null")
        m["price_pos_rows"] = one("select count(*) from s where unit_price > 0")
        m["price_identified"] = one("select count(*) from s where price_per_base_unit is not null and identity_tier='identified'")
        m["base_top"] = q("select base_unit, count(*) from s where base_unit is not null group by 1 order by 2 desc limit 8")
        m["factor_gt1"] = one("select count(*) from s where base_factor > 1")
        m["pg_l1"] = q("select product_group_l1, count(*) from s group by 1 order by 2 desc")
        m["pg_l2"] = q("select product_group_l1, product_group_l2, count(*) from s group by 1, 2 order by 3 desc")
        m["pg_source"] = q("select product_group_source, count(*) from s group by 1 order by 2 desc")
        m["pg_year"] = q("select year(published_date), product_group_source, count(*) from s group by 1, 2 order by 1, 2")
        m["model_loose_null_with_match"] = one("select count(*) from s where model_status='present' and model_loose is null")
    return m


# ---- 1. chạy lại các script đo trên Silver mới ----
new = metrics(NEW_DIR)
new_run = new["run_ids"][-1]
assert len(new["run_ids"]) == 1, new["run_ids"]
for directory in ("reports/yearly_coverage", "reports/hs_survey", "reports/key_strictness", "reports/package_base_check", "reports/product_group_sim/v2"):
    archive_summary(directory, new_run)
for script in ("reports/yearly_coverage/yearly_coverage.py", "reports/hs_survey/hs_survey.py", "reports/key_strictness/key_strictness.py",
               "reports/package_base_check/package_base_check.py", "reports/product_group_sim/sim_v2.py"):
    run_script(script)
reconcile_path = ROOT / "reports/silver_final/reconcile.json"
run_script("reports/silver_final/reconcile.py", str(NEW_DIR), str(OLD_DIR), str(reconcile_path))

old = metrics(OLD_DIR)
new_date = f"{new_run[:4]}-{new_run[4:6]}-{new_run[6:8]}"
old_date = f"{OLD_RUN[:4]}-{OLD_RUN[4:6]}-{OLD_RUN[6:8]}"
NEW_REPORT = f"`reports/silver/equipment_run_{new_run}.json`"
OLD_REPORT = f"`reports/silver/equipment_run_{OLD_RUN}.json`"
bronze = read_json("reports/bronze_price_fields/check_price_fields_output.json")
price = read_json("reports/survey_price_reg/summary.json")
recon = json.loads(reconcile_path.read_text(encoding="utf-8"))
aliases = json.loads((ROOT / "config/manufacturer_aliases.json").read_text(encoding="utf-8-sig"))
yearly = read_csv("reports/yearly_coverage/yearly_coverage.csv")
yearly_sum = read_json("reports/yearly_coverage/summary.json")
hs = read_json("reports/hs_survey/summary.json")
strict = read_json("reports/key_strictness/summary.json")
strict_old_path = ROOT / f"reports/key_strictness/summary_{OLD_RUN}.json"
strict_old = json.loads(strict_old_path.read_text(encoding="utf-8")) if strict_old_path.exists() else None
pkg = read_json("reports/package_base_check/summary.json")
pgsim = read_json("reports/product_group_sim/v2/summary.json")
run_report = read_json(f"reports/silver/equipment_run_{new_run}.json")
old_report = read_json(f"reports/silver/equipment_run_{OLD_RUN}.json")
SAMPLE_RUN = "20261031_112520_812384"   # run Silver mà mẫu 150 dòng được rút (draw_sample.py, trước lần chạy cuối)
PG_SAMPLE_RUN = json.loads((ROOT / "reports/accuracy_sample_v1/product_group_sample_summary.json").read_text(encoding="utf-8"))["run"]
acc_main = ROOT / "reports/accuracy_sample_v1/accuracy_result.csv"
acc_pg = ROOT / "reports/accuracy_sample_v1/accuracy_result_product_group.csv"

sections = []   # (tiêu đề, [dòng markdown])
rows_by_group = {}


def add(group, value, definition, source, date):
    rows_by_group.setdefault(group, []).append((value, definition, source, date))


def cell(x):
    return str(x).replace("|", "\\|").replace("\n", " ")


order = ["Quy mô", "Chất lượng chuẩn hóa", "Định danh", "Định danh — case study KR", "Độ gắt của comparison_key", "Giá quy đổi đơn vị gốc",
         "Nhóm hàng", "Kiểm chứng quy đổi quy cách", "Lần chạy cuối so với lần trước", "Giới hạn nguồn", "Kiểm tra thủ công", "Độ chính xác (soát tay)", "Khảo sát giá"]

# ---- Quy mô ----
add("Quy mô", vn(new["rows"]), "Số dòng Silver thiết bị (mỗi dòng = một dòng hàng hóa của một gói thầu)", f"{NEW_REPORT}; `data/silver/equipments/`", new_date)
add("Quy mô", vn(old["rows"]) + " (run trước)", "Số dòng Silver run trước (mốc so sánh; run mới có thêm dữ liệu Bronze kéo 23/11)", OLD_REPORT, old_date)
add("Quy mô", vn(bronze["valid_rows"]), f"Số dòng Bronze thiết bị khi đo 26/10 ({bronze['files']} file JSONL, {bronze['invalid_rows']} dòng lỗi JSON); Bronze kéo 23/11 có 187 file / 1.030.452 dòng", "`reports/bronze_price_fields/check_price_fields_output.json`", "2026-10-26")
add("Quy mô", f"{len(run_report['files'])} chunk ({new['chunks']} chunk có dữ liệu)", "Số chunk đã xử lý (1 file Parquet = 1 file Bronze, khoảng 1 tuần); các chunk còn lại không có dòng nào", NEW_REPORT, new_date)
add("Quy mô", f"{new['published_min']} → {new['published_max']}", f"Giai đoạn theo `published_date` (ngày đăng kết quả lựa chọn nhà thầu); chunk Bronze {new['chunk_min']} → {new['chunk_max']}. Năm 2026 chưa đủ năm", f"`data/silver/equipments/` (run {new_run})", new_date)
add("Quy mô", vn(new["buyers"]), "Số chủ đầu tư/bên mời thầu khác nhau (`buyer_code` = `maCdt`) trong Silver thiết bị", f"`data/silver/equipments/` (run {new_run}); đối chiếu `reports/contracts_equipment_coverage/summary.json`", new_date)

# ---- Chất lượng chuẩn hóa ----
add("Chất lượng chuẩn hóa", f"{pct(new['unit_std_rows'], new['rows'])} (trước: {pct(old['unit_std_rows'], old['rows'])})", "Độ phủ đơn vị = (accepted + mapped + package_parsed + auto_corrected) / tổng dòng", f"{NEW_REPORT}; {OLD_REPORT}", new_date)
add("Chất lượng chuẩn hóa", ", ".join(f"{k} {vn(v)}" for k, v in new["unit_status"].items()), "Phân bố `unit_status` (run mới)", NEW_REPORT, new_date)
add("Chất lượng chuẩn hóa", f"{pct(new['origin_std_rows'], new['rows'])} (trước: {pct(old['origin_std_rows'], old['rows'])})", "Độ phủ xuất xứ = (accepted + mapped + auto_corrected + extracted_single) / tổng dòng. Coverage ≠ accuracy: extracted_single là suy luận cấu trúc, chưa xác minh với hồ sơ", f"{NEW_REPORT}; {OLD_REPORT}", new_date)
add("Chất lượng chuẩn hóa", ", ".join(f"{k} {vn(v)}" for k, v in new["origin_status"].items()), "Phân bố `origin_status` (run mới)", NEW_REPORT, new_date)
add("Chất lượng chuẩn hóa", ", ".join(f"{k} {vn(v)}" for k, v in old["origin_status"].items()), "Phân bố `origin_status` (run trước)", OLD_REPORT, old_date)
add("Chất lượng chuẩn hóa", f"{vn(new['packaging_parsed_rows'])} (trước: {vn(old['packaging_parsed_rows'])})", "Số dòng `packaging_status = parsed` (quy cách trong donViTinh được tách: package, số lượng, đơn vị chứa)", NEW_REPORT, new_date)
d = recon["rows_differing_by_column"]
add("Chất lượng chuẩn hóa", f"{vn(d.get('origin_status', 0))} dòng đổi `origin_status` (nhãn xuất xứ có \"/ nước khác\" → multiple_candidates); {vn(d.get('unit_status', 0))} dòng đổi `unit_status`", "Số dòng đổi so với run trước lần chạy cuối; chi tiết từng cột ở mục \"Lần chạy cuối\"", "`reports/silver_final/reconcile.json`; `reports/silver_final/measure_1e_origin.py`", new_date)

# ---- Định danh ----
add("Định danh", f"{vn(new['manufacturer_values_clean'])} giá trị hãng → {vn(new['manufacturer_keys_accepted'])} `manufacturer_key` accepted (trước lần chạy cuối: {vn(old['manufacturer_values_clean'])} → {vn(old['manufacturer_keys_accepted'])})", "Số giá trị hãng khác nhau (cột `manufacturer` đã làm sạch) và số khóa hãng chuẩn hóa còn lại (chỉ trạng thái accepted); lần chạy cuối bỏ nhãn đầu giá trị, lấy phần trước \"chủ sở hữu\", sửa chữ İ, thêm alias poly medicure", f"`data/silver/equipments/` (run {new_run})", new_date)
add("Định danh", f"{vn(len(aliases))} alias", "Số alias hãng đã duyệt trong `config/manufacturer_aliases.json` (115 cụm Union-Find: 136 alias cụm + 5 alias tay + 2 alias cũ + các alias sửa tay; +1 `poly medicure limidted` ngày 31/10)", "`config/manufacturer_aliases.json`; `reports/identity_profile/union_find_output.txt`", "2026-10-31")
tier_line = lambda m: ", ".join(f"{k} {vn(v)} ({pct(v, m['rows'], 2)})" for k, v in m["identity_tier"].items())
add("Định danh", tier_line(new), "Phân bố `identity_tier` (run mới): identified = hãng accepted + model present (model_loose khác rỗng) + đơn vị accepted/mapped/package_parsed", NEW_REPORT, new_date)
add("Định danh", tier_line(old), "Phân bố `identity_tier` (run trước lần chạy cuối)", OLD_REPORT, old_date)
add("Định danh", f"{vn(new['comparison_keys'])} (trước: {vn(old['comparison_keys'])}); từ 2 dòng trở lên: {vn(new['comparison_keys_ge2'])} (trước: {vn(old['comparison_keys_ge2'])})", "Số `comparison_key` khác nhau = `manufacturer_key|model_loose|unit_compare` (chỉ dòng identified); model_loose = model_match_key chỉ giữ chữ/số", f"`data/silver/equipments/` (run {new_run})", new_date)
add("Định danh", ", ".join(f"{k} {vn(v)}" for k, v in new["manufacturer_status"].items()) + " | model: " + ", ".join(f"{k} {vn(v)}" for k, v in new["model_status"].items()), "Phân bố `manufacturer_status` và `model_status` (run mới)", NEW_REPORT, new_date)
add("Định danh", ", ".join(f"{k} {vn(v)}" for k, v in old["manufacturer_status"].items()) + " | model: " + ", ".join(f"{k} {vn(v)}" for k, v in old["model_status"].items()), "Phân bố `manufacturer_status` và `model_status` (run trước)", OLD_REPORT, old_date)
add("Định danh", f"{vn(new['model_loose_null_with_match'])} dòng", "Dòng model_status = present nhưng model_loose rỗng (model chỉ gồm dấu câu): không identified, không có comparison_key (khác placeholder `-`, `.`)", f"`data/silver/equipments/` (run {new_run})", new_date)
kn, ko = new["kr"], old["kr"]
add("Định danh — case study KR", f"{vn(kn['distinct_manufacturer_raw'])} cách ghi hãng thô → {len(kn['manufacturer_keys'])} khóa hãng → {len(kn['comparison_keys'])} comparison_key (run trước: {len(ko['manufacturer_keys'])} khóa hãng → {len(ko['comparison_keys'])} comparison_key)", "Model `kr` (kẹp rốn): số giá trị `manufacturer_raw` khác nhau → khóa hãng accepted → comparison_key. Các khóa hãng = các công ty khác nhau, không tự gộp", f"`data/silver/equipments/` (run {new_run}); run trước {OLD_REPORT}", new_date)
add("Định danh — case study KR", "; ".join(f"`{k}` {vn(v)}" for k, v in kn["comparison_keys"].items()), "comparison_key của model kr (số dòng), run mới", f"`data/silver/equipments/` (run {new_run})", new_date)
add("Định danh — case study KR", "; ".join(f"`{k}` {vn(v)}" for k, v in ko["comparison_keys"].items()), "comparison_key của model kr ở run trước", OLD_REPORT, old_date)

# ---- Độ gắt ----
s1 = strict["toan_ky"]
add("Độ gắt của comparison_key", f"1 dòng: {pct(s1['1'][0], strict['tong_key'], 2)} key / {pct(s1['1'][2], strict['identified_rows'], 2)} dòng; 2 dòng: {s1['2'][1]}% key / {s1['2'][3]}% dòng; 3–4: {s1['3-4'][1]}% / {s1['3-4'][3]}%; 5–9: {s1['5-9'][1]}% / {s1['5-9'][3]}%; ≥10: {s1['>=10'][1]}% / {s1['>=10'][3]}%".replace(".", ","),
    f"Phân bố số dòng identified trên mỗi comparison_key (toàn kỳ, {vn(strict['tong_key'])} key, {vn(strict['identified_rows'])} dòng identified); theo năm xem CSV", "`reports/key_strictness/1_phan_bo_dong_moi_key.csv`; `summary.json`", new_date)
if strict_old:
    so = strict_old["toan_ky"]
    add("Độ gắt của comparison_key", f"1 dòng: {pct(so['1'][0], strict_old['tong_key'], 2)} key / {str(so['1'][3]).replace('.', ',')}% dòng; ≥10: {str(so['>=10'][1]).replace('.', ',')}% key / {str(so['>=10'][3]).replace('.', ',')}% dòng ({vn(strict_old['tong_key'])} key)", "Cùng phép đo ở run trước lần chạy cuối (key dùng model_match_key, chưa nới dấu câu)", f"`reports/key_strictness/summary_{OLD_RUN}.json`", old_date)
ml = strict["model_list"]
add("Độ gắt của comparison_key", f"{vn(ml['rows'])} dòng ({str(ml['pct']).replace('.', ',')}%); trong key 1 dòng: {str(ml['in_key1_pct']).replace('.', ',')}% (phần còn lại: {str(ml['rest_in_key1_pct']).replace('.', ',')}%)", "Dòng identified có model dạng danh sách/khoảng (`,` `;` `/` \" đến \" `xx` hoặc ≥ 2 token có chữ số) và tỷ lệ nằm trong key 1 dòng; hạn chế: xử lý tiếp ở Gold", "`reports/key_strictness/2a_model_dang_danh_sach.csv`", new_date)
add("Độ gắt của comparison_key", f"{vn(strict['key_gop_them'])} key gộp thêm khi nới dấu câu một lần nữa (kỳ vọng 0 sau khi comparison_key đã dùng model_loose)", "Kiểm chứng: số key còn gộp được khi bỏ mọi ký tự không phải chữ/số của model_match_key trong cùng hãng + unit_compare", "`reports/key_strictness/summary.json`", new_date)
if strict_old:
    add("Độ gắt của comparison_key", f"{vn(strict_old['key_gop_them'])} key gộp thêm; {vn(strict_old['dong_chuyen_tu_key_1_2_sang_key_ge3'])} dòng ({str(strict_old['pct_tren_identified']).replace('.', ',')}% identified) chuyển từ key 1–2 dòng sang ≥3 dòng; trung vị tỷ lệ giá giữa 2 model gộp: {str(round(float(strict_old['ty_le_gia_max/min']['trung_vi']), 3)).replace('.', ',')}", "Đo mô phỏng nới dấu câu trên Silver trước lần chạy cuối (cơ sở quyết định áp model_loose)", f"`reports/key_strictness/summary_{OLD_RUN}.json`", old_date)
add("Độ gắt của comparison_key", f"{vn(strict['nhom_hang_model_nhieu_unit_compare'])} nhóm (hãng, model), {vn(strict['dong_trong_cac_nhom_do'])} dòng ({str(strict['pct_dong_identified']).replace('.', ',')}% identified)", "Cùng (manufacturer_key, model_match_key) nhưng nhiều unit_compare: dòng \"hộp\" không ghi quy cách không quy đổi được (quy cách trong cauHinh là v2)", "`reports/key_strictness/4_top20_to_hop_don_vi.csv`", new_date)

# ---- Giá quy đổi ----
add("Giá quy đổi đơn vị gốc", f"{vn(new['price_rows'])} / {vn(new['rows'])} = {pct(new['price_rows'], new['rows'], 2)} dòng có `price_per_base_unit`", "Dòng có đơn vị chuẩn hóa (accepted/mapped/package_parsed) và donGia > 0: price_per_base_unit = donGia / base_factor (làm tròn rõ ràng 15 chữ số thập phân)", f"`data/silver/equipments/` (run {new_run})", new_date)
add("Giá quy đổi đơn vị gốc", f"{vn(new['price_identified'])} dòng identified có giá quy đổi ({pct(new['price_identified'], new['identified'], 2)} identified); {vn(new['factor_gt1'])} dòng có base_factor > 1", "Phạm vi dùng được cho so sánh giá theo đơn vị gốc", f"`data/silver/equipments/` (run {new_run})", new_date)
add("Giá quy đổi đơn vị gốc", ", ".join(f"{k} {vn(v)}" for k, v in new["base_top"]), "Phân bố `base_unit` (8 giá trị nhiều nhất)", f"`data/silver/equipments/` (run {new_run})", new_date)
rb = run_report.get("price_per_base_unit_counts", {})
add("Giá quy đổi đơn vị gốc", f"{vn(rb.get('price_per_base_unit_rounded_rows', 0))} dòng bị làm tròn (phép chia không chính xác trong 15 chữ số thập phân)", "Làm tròn ROUND_HALF_EVEN về 15 chữ số, đếm tường minh trong báo cáo lượt chạy", NEW_REPORT, new_date)
add("Giá quy đổi đơn vị gốc", f"trung vị (giá dòng quy cách / giá dòng đơn vị nội dung) / amount = {str(round(pkg['tong']['trung_vi_ty_le/amount'], 3)).replace('.', ',')} trên {vn(pkg['tong']['so_nhom'])} nhóm", "Bằng chứng donGia của dòng quy cách là giá cả bao (xem mục kiểm chứng quy đổi)", "`reports/package_base_check/summary.json`", new_date)

# ---- Nhóm hàng ----
l1_line = ", ".join(f"{k} {vn(v)} ({pct(v, new['rows'], 2)})" for k, v in new["pg_l1"])
add("Nhóm hàng", l1_line, "Phân bố `product_group_l1` (HS quyết định cấp 1; khung theo `config/product_group_rules.json`)", f"`data/silver/equipments/` (run {new_run}); {NEW_REPORT}", new_date)
add("Nhóm hàng", "; ".join(f"{a} / {b}: {vn(n)} ({pct(n, new['rows'], 2)})" for a, b, n in new["pg_l2"]), "Phân bố cấp 2 (`product_group_l2`): N01–N09 theo Phụ lục 01 TT 04/2017/TT-BYT (hợp nhất 14/VBHN-BYT 2025)", f"`data/silver/equipments/` (run {new_run})", new_date)
src_total = sum(n for _, n in new["pg_source"])
add("Nhóm hàng", ", ".join(f"{k} {vn(v)} ({pct(v, src_total, 2)})" for k, v in new["pg_source"]), "Nguồn gán (`product_group_source`): hs = maHs hợp lệ thuộc mã chắc chắn; keyword = từ khóa trên tên; key_majority = nhóm đa số ≥ 60% trong comparison_key (key ≥ 2 dòng đã gán); unclassified = Chưa phân loại", f"`data/silver/equipments/` (run {new_run})", new_date)
by_year = {}
for y, s_, n in new["pg_year"]:
    by_year.setdefault(y, {})[s_] = n
add("Nhóm hàng", "; ".join(f"{y}: {pct(v.get('unclassified', 0), sum(v.values()), 2)}" for y, v in sorted(by_year.items())), "Tỷ lệ Chưa phân loại theo năm `published_date`", f"`data/silver/equipments/` (run {new_run})", new_date)
ag = pgsim["agree"]
add("Nhóm hàng", f"trên {vn(ag['hs_rows'])} dòng gán theo HS: từ khóa khớp {str(ag['keyword_coverage_pct']).replace('.', ',')}%; trong số khớp, trùng cấp 1 {str(ag['l1_pct_of_matched']).replace('.', ',')}%, trùng cấp 2 {str(ag['l2_pct_of_matched']).replace('.', ',')}%", "Độ nhất quán HS ↔ từ khóa (không phải độ chính xác); tính lại bằng cùng module trên Silver mới", "`reports/product_group_sim/v2/summary.json`", new_date)
cons = pgsim.get("silver_consistency")
if cons is not None:
    add("Nhóm hàng", f"{vn(cons['mismatch_rows'])} dòng lệch giữa mô phỏng và cột Silver", "Kiểm tra: chạy lại module nhóm hàng trên Silver mới phải trùng cột product_group_* đã ghi", "`reports/product_group_sim/v2/summary.json`", new_date)
add("Nhóm hàng", "19/20 mục có mức thanh toán BHYT khớp dữ liệu (14.544 dòng khác nhau, bản mô phỏng 31/10); 279/351 mục Phụ lục 01 có ≥ 1 dòng khớp từ khóa đầu mục", "Chỉ đếm, ứng viên cho phần mở rộng (so sánh giá với mức thanh toán BHYT)", "`reports/product_group_sim/REPORT.md` (mục 5)", "2026-10-31")

# ---- Kiểm chứng quy đổi ----
add("Kiểm chứng quy đổi quy cách", f"{vn(pkg['nhom_co_dong_don_vi_noi_dung'])} nhóm (hãng, model) có cả dòng quy cách và dòng đơn vị nội dung; trung vị tỷ lệ/amount {str(round(pkg['tong']['trung_vi_ty_le/amount'], 3)).replace('.', ',')} (p25 {str(round(pkg['tong']['p25'], 3)).replace('.', ',')}, p75 {str(round(pkg['tong']['p75'], 3)).replace('.', ',')})", "Tỷ lệ = trung vị giá dòng package_parsed / trung vị giá dòng có unit_standard = content_unit; ≈ amount nghĩa là donGia dòng quy cách là giá cả bao", "`reports/package_base_check/summary.json`; `REPORT.md`", new_date)
add("Kiểm chứng quy đổi quy cách", f"{vn(pkg['nhom_>=3_dong_moi_phia'])} nhóm có ≥ 3 dòng mỗi phía, trong đó {vn(sum(v for k, v in pkg['tong_>=3_dong_moi_phia']['phan_loai'].items() if k.startswith('≈1: donGia dòng quy cách là giá cả bao')))} nhóm khớp mô hình giá cả bao", "Nhóm chắc hơn và số nhóm theo mô hình \"giá cả bao\"", "`reports/package_base_check/summary.json`", new_date)
add("Kiểm chứng quy đổi quy cách", "ml~lít: 845 nhóm, tỷ lệ giá trung vị 0,0010; g~kg: 95 nhóm, 0,0010", "Quan hệ quy đổi hệ số 1000 (đo mô phỏng U7, dẫn lại)", "`reports/rules_tuning_v1/sim/REPORT_AB.md`", "2026-10-30")

# ---- Lần chạy cuối so với lần trước ----
add("Lần chạy cuối so với lần trước", f"{vn(recon['same_ids'])}/{vn(recon['rows_new'])} dòng cùng `source_id`; cột mới: {', '.join(recon['new_only_columns'])}", "Đối chiếu id và cột mới của lần chạy cuối", "`reports/silver_final/reconcile.json`", new_date)
add("Lần chạy cuối so với lần trước", "; ".join(f"{k} {vn(v)}" for k, v in recon["rows_differing_by_column"].items()), "Số dòng đổi giá trị theo từng cột so với run trước (cột không liệt kê = không đổi)", "`reports/silver_final/reconcile.json`", new_date)
add("Lần chạy cuối so với lần trước", f"{len(recon['unchanged_columns'])} cột nguồn/làm sạch giữ nguyên hoàn toàn", "Gồm 22 cột raw, quantity, unit_price, ngày; kiểm tra tự động", "`reports/silver_final/reconcile.json`", new_date)

# ---- Giới hạn nguồn ----
add("Giới hạn nguồn", f"{pct(new['missing_both_period'], new['rows_period'], 2)} trong 2023-08→2024-01; {pct(new['missing_both_outside'], new['rows_outside'], 2)} ngoài giai đoạn ({vn(new['missing_both'])} dòng thiếu cả hãng và model = {pct(new['missing_both'], new['rows'], 2)} tổng)", "Dòng có hãng và model cùng rỗng (trường vắng hẳn khỏi JSON nguồn) theo `published_date`; chủ dự án kiểm tra trên web: nguyên nhân do nguồn, không do crawler", "`reports/identity_missing/REPORT.md`; đo lại trên `data/silver/equipments/`", new_date)
add("Giới hạn nguồn", f"2023: {yearly[0]['pct_identified']}% identified (hãng/model vắng ở nguồn); 2024: {yearly[1]['pct_identified']}%; 2025: {yearly[2]['pct_identified']}%; 2026: {yearly[3]['pct_identified']}%".replace(".", ","), "Tỷ lệ identified theo năm đăng kết quả: câu hỏi giá theo mặt hàng/hãng nên dùng từ giữa 2024", "`reports/yearly_coverage/yearly_coverage.csv`", new_date)
add("Giới hạn nguồn", "603.207 chỉ donGia; 396.934 có cả hai (bằng nhau 100%); 1.565 thiếu cả hai; 0 chỉ donGiaDuThau", "Bốn tổ hợp có/không của `donGia` và `donGiaDuThau` trong Bronze → dự án chỉ dùng `donGia`", "`reports/bronze_price_fields/check_price_fields_output.json`", "2026-10-26")
add("Giới hạn nguồn", f"{vn(new['reg_nonempty'])}/{vn(new['rows'])} = {pct(new['reg_nonempty'], new['rows'], 2)}", "Tỷ lệ dòng có số lưu hành (`soLuuHanh`) không rỗng; 0% trước 2023-09; số dùng chung theo nhà nhập khẩu → không dùng để ghép sản phẩm", f"`data/silver/equipments/` (run {new_run}); `reports/survey_price_reg/REPORT.md`", new_date)
add("Giới hạn nguồn", f"Câu 1: {vn(new['identified'])} dòng identified (giá > 0: {vn(new['identified_price_pos'])}); câu 2, 3: toàn bộ {vn(new['rows'])} dòng", "Phạm vi dữ liệu theo câu hỏi phân tích: câu 1 chỉ dùng identity_tier = identified; câu 2, 3 dùng toàn giai đoạn", f"`data/silver/equipments/` (run {new_run})", new_date)

# ---- Kiểm tra thủ công ----
add("Kiểm tra thủ công", "228 cặp: 161 cạnh gộp, 46 đã gộp bởi quy tắc, 21 không gộp; 3 gợi ý fuzzy sai điển hình", "Chủ dự án duyệt từng cặp key hãng gợi ý (fuzzy >= 90): 161 cạnh alias, 46 cặp trùng key sau quy tắc, 21 không gộp (16 `f` + 5 ghi đè). Gợi ý sai điển hình: vital~ideal healthcare, asanus~signus, venusa~npa", "`reports/identity_profile/alias_candidates_reviewed_v1.csv`; `union_find_output.txt`", "2026-10-25")
add("Kiểm tra thủ công", "115 cụm alias: chủ dự án đã soát tất cả, kể cả 45 cụm gắn cờ, xác nhận đều đúng", "Cụm > 5 member hoặc có member khác từ đầu với đích được gắn cờ (45 cụm); chủ dự án đã soát từng cụm, kể cả cụm gắn cờ, và xác nhận đều đúng", "`reports/identity_profile/alias_clusters.csv`; xác nhận của chủ dự án", "2026-10-25")
add("Kiểm tra thủ công", f"150 dòng mẫu tầng 4 (rút từ run {SAMPLE_RUN}) + 60 dòng mẫu nhóm hàng (rút từ run {PG_SAMPLE_RUN}), seed 20261031", "Mẫu phân tầng: 60 identified, 30 alias hãng, 10 O1 + 10 O1b, 20 package_parsed, 20 extracted_single rule cũ; nhóm hàng 20 hs + 25 keyword + 15 key_majority. Kết quả ở mục Độ chính xác", "`reports/accuracy_sample_v1/README.md`; `sample_to_review.csv`; `product_group_sample.csv`", new_date)
add("Kiểm tra thủ công", "5 mẫu lỗi khi soát top key hãng; 5 lỗi từ soát mẫu tầng 4 (BOM, chữ İ, nhãn đầu hãng, alias poly medicure, xuất xứ \"nước/nước khác\")", "Hãng kèm nước; cột hãng chỉ ghi tên nước; viết tắt pháp nhân tiếng Việt; tên viết tắt trong ngoặc (MPV); quan hệ gia công OEM; các sửa lỗi lần chạy cuối — cách xử lý ở `docs/data_rules.md`", "`docs/data_rules.md`; `reports/silver_final/`", new_date)

# ---- Độ chính xác ----
def _pg(x):
    return str(x).replace(".", ",")


def _source_counts(path):
    from collections import Counter
    return Counter(r["nguon_danh_gia"] for r in read_csv(str(path.relative_to(ROOT))))


if acc_main.exists() or acc_pg.exists():
    sample_main = ROOT / "reports/accuracy_sample_v1/sample_to_review.csv"
    sample_pg = ROOT / "reports/accuracy_sample_v1/product_group_sample.csv"
    for path, sample, run_of, label in ((acc_main, sample_main, SAMPLE_RUN, "Tầng 4 (mẫu rút từ run %s)" % SAMPLE_RUN),
                                        (acc_pg, sample_pg, PG_SAMPLE_RUN, "Nhóm hàng (mẫu rút từ run %s)" % PG_SAMPLE_RUN)):
        if not path.exists():
            continue
        cnt = _source_counts(sample)
        add("Độ chính xác (soát tay)", "; ".join(f"{k} {v}" for k, v in cnt.most_common()),
            f"Nguồn đánh giá của file `{sample.name}` (cột `nguon_danh_gia`): `claude` = AI điền, chưa đánh dấu soát; `user+claude` = chủ dự án sửa/bổ sung trực tiếp; `claude+user` = AI điền trước, chủ dự án soát lại toàn bộ (mẫu nhóm hàng: 31/10)",
            f"`reports/accuracy_sample_v1/{sample.name}`", new_date)
        for r in read_csv(str(path.relative_to(ROOT))):
            if not r["do_chinh_xac_pct"]:
                continue
            n = int(r["dung"]) + int(r["sai"])
            tier = r["tang_mau"]
            scope = ("suy rộng được cho tầng này (mẫu ngẫu nhiên đều)" if tier in ("A_identified_bat_ky", "hs", "key_majority", "keyword")
                     else "chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích)")
            if tier == "TẤT_CẢ_TẦNG":
                scope = ("cả mẫu nhóm hàng: chỉ mô tả mẫu, KHÔNG suy rộng (mẫu phân tầng đều theo nguồn gán, chưa gia quyền theo tỷ lệ nguồn)"
                         if path == acc_pg else "gộp các tầng: chỉ mô tả mẫu, KHÔNG suy rộng")
            add("Độ chính xác (soát tay)", f"{_pg(r['do_chinh_xac_pct'])}% ({r['dung']}/{n}; KTC Wilson 95% {_pg(r['wilson95_thap'])}–{_pg(r['wilson95_cao'])}%)",
                f"{label}: tầng `{tier}`, cột `{r['cot']}`, Đ/(Đ+S); {r['khong_chac']} dòng `?` loại khỏi mẫu số, {r['chua_dien']} ô trống/không áp dụng; {scope}",
                f"`reports/accuracy_sample_v1/{path.name}`", new_date)
    add("Độ chính xác (soát tay)", "3 trong 4 lỗi có hệ thống đã sửa ở run 20261031_222552_210629; lỗi còn lại chuyển sang kiểm tra ở Gold",
        f"Số liệu tầng 4 đo trên run {SAMPLE_RUN}, trước khi sửa. Đã sửa ở run {new_run}: (1) nhãn đầu giá trị hãng (\"hãng sản xuất:\", \"hãng, nước chủ sở hữu\"); (2) gộp sót hãng (alias `poly medicure limidted`, chữ İ; hai cách ghi IVF Prime tên đầy đủ/viết tắt vẫn khác key); (3) xuất xứ \"nước/nước khác\" (170 dòng chuyển sang multiple_candidates). Chưa sửa: (4) model là dòng sản phẩm/thương hiệu gộp nhiều sản phẩm (ví dụ ECO) → kiểm ở Tầng 3 tại Gold. Chưa đo lại độ chính xác trên Silver mới",
        "`reports/accuracy_sample_v1/sample_to_review.csv` (cột `ghi_chu`); `docs/data_rules.md`", new_date)
else:
    add("Độ chính xác (soát tay)", "chưa có", "Chưa có kết quả soát tay: chạy `reports/accuracy_sample_v1/evaluate_accuracy.py`, rồi chạy lại script này. Coverage ≠ accuracy", "`reports/accuracy_sample_v1/`", new_date)

# ---- Khảo sát giá ----
pc = price["C"]
add("Khảo sát giá", f"suspected_total {vn(pc['suspected_total'])} dòng ({str(pc['suspected_total_pct_of_evaluated']).replace('.', ',')}% dòng đánh giá); price_outlier {vn(pc['price_outlier'])} dòng ({str(pc['price_outlier_pct_of_evaluated']).replace('.', ',')}%)", f"Quần thể {vn(pc['P_population(identified, qty>1, price>0)'])} dòng (identified, quantity > 1, giá > 0); chỉ nhóm comparison_key có >= 3 dòng ({vn(pc['groups_ge3'])} nhóm, {vn(pc['evaluated_rows(groups>=3 trong P)'])} dòng được đánh giá). Đo trên Silver run 26/10, trước các đợt sửa quy tắc sau đó; Gold tính lại theo quy tắc bên dưới", "`reports/survey_price_reg/summary.json`; `REPORT.md`", "2026-10-30")
add("Khảo sát giá", "Gold: price_outlier khi giá/trung vị >= 10 hoặc <= 0,1; suspected_total khi thêm quantity >= 3 và sai lệch giữa giá/trung vị và quantity <= 10%", "Quyết định của chủ dự án (31/10), chưa triển khai: không tự sửa giá; dòng gắn cờ bị loại khỏi thống kê giá mặc định; báo cáo dùng trung vị. Gold nên so sánh giá theo `price_per_base_unit`", "`docs/project_context.md` (Quyết định đã chốt); `docs/data_rules.md`", "2026-10-31")

lines = [
    "# Số liệu dùng trong báo cáo đồ án (report_facts)",
    "",
    f"Sinh bởi `reports/silver_final/build_report_facts.py` ngày {new_date} từ Silver run `{new_run}` (so sánh với run `{OLD_RUN}`, thư mục `{OLD_DIR.relative_to(ROOT)}`). **Không sửa tay**: mọi mục (kể cả theo năm, mã HS, độ gắt key, nhóm hàng, kiểm chứng quy đổi) do script này tự sinh; script chạy lại các script đo chỉ đọc trên Silver mới.",
    "**Phải chạy lại sau mỗi lần chạy lại Silver.** Các dòng ghi ngày cũ là số từ báo cáo đã lưu (Bronze, khảo sát giá, kiểm tra thủ công).",
    "Quy ước: số kiểu Việt (dấu chấm ngăn nghìn, dấu phẩy thập phân). Coverage ≠ accuracy: số định danh, xuất xứ, nhóm hàng chưa được kiểm chứng độ chính xác bằng lấy mẫu trừ khi có mục \"Độ chính xác (soát tay)\".",
]
for g in order:
    if g in rows_by_group:
        lines += ["", f"## {g}", "", "| Con số | Định nghĩa | Nguồn | Ngày |", "|---|---|---|---|"]
        lines += [f"| {cell(v)} | {cell(df)} | {cell(src)} | {cell(dt)} |" for v, df, src, dt in rows_by_group[g]]
    if g == "Quy mô":
        # bảng theo năm ngay sau Quy mô
        lines += ["", "## Theo năm (published_date)", "",
                  f"Nguồn: `reports/yearly_coverage/yearly_coverage.csv` (script `reports/yearly_coverage/yearly_coverage.py`, run {yearly_sum['run']}). Năm = năm của `published_date`. **Năm 2026 chưa đủ năm: dữ liệu đến {yearly[3]['ngay_dang_max']}.** "
                  "Hàng \"2023-08..2024-01\" chồng lên các năm. \"Mặt hàng\" = `equipment_name` khác nhau, chưa gộp biến thể. comparison_key chỉ có ở dòng identified; donGia > 0 tính trên tổng dòng.", "",
                  "| Giai đoạn | Số dòng | Đơn vị mua (maCdt) | Mặt hàng | comparison_key | donGia > 0 | identified | Xuất xứ chuẩn hóa | Đơn vị chuẩn hóa | Ngày đăng min → max |", "|---|---|---|---|---|---|---|---|---|---|"]
        for r in yearly:
            lines.append(f"| {r['giai_doan']} | {vn(int(r['so_dong']))} | {vn(int(r['so_don_vi_mua']))} | {vn(int(r['so_mat_hang']))} | {vn(int(r['so_comparison_key']))} | {r['pct_don_gia_duong'].replace('.', ',')}% | {r['pct_identified'].replace('.', ',')}% | {r['pct_xuat_xu_chuan_hoa'].replace('.', ',')}% | {r['pct_don_vi_chuan_hoa'].replace('.', ',')}% | {r['ngay_dang_min']} → {r['ngay_dang_max']} |")
        lines += ["", f"Tổng số đơn vị mua toàn kỳ: **{vn(yearly_sum['tong_don_vi_mua_toan_ky'])}** (một đơn vị xuất hiện nhiều năm nên số theo năm không cộng được). {vn(yearly_sum['dong_buyer_code_null'])} dòng thiếu `maCdt`; {vn(yearly_sum['dong_equipment_name_null'])} dòng thiếu tên thiết bị. "
                  "Cả năm 2023 không có dòng identified vì hãng/model vắng ở nguồn (xem \"Giới hạn nguồn\")."]
        # mã HS
        lines += ["", "## Mã HS (maHs)", "", "| Con số | Định nghĩa | Nguồn | Ngày |", "|---|---|---|---|"]
        hs_rows = read_csv("reports/hs_survey/1b_theo_nam.csv")
        lines += [f"| {vn(hs['valid_rows'])} / {vn(hs['rows'])} = {str(hs['valid_pct']).replace('.', ',')}% | Dòng có maHs hợp lệ (đúng cấu trúc 4/6/8/10 chữ số, đuôi `x`, chương 01–97; chưa đối chiếu biểu thuế); theo năm: " + "; ".join(f"{r['nam']} {str(r['pct_hop_le']).replace('.', ',')}%" for r in hs_rows) + " | `reports/hs_survey/summary.json`; `1a`–`1h` | " + new_date + " |",
                  f"| {vn(hs['distinct_hs4'])} hs4; top 30 hs4 = {str(hs['top30_hs4_cover_pct_of_valid']).replace('.', ',')}% dòng hợp lệ | Phân bố nhóm 4 số | `reports/hs_survey/2b_top30_hs4.csv` | {new_date} |",
                  f"| {vn(hs['consistency']['all_same_hs4'])} / {vn(hs['consistency']['keys_ge3_rows_with_valid_hs (chuan chinh)'])} = {str(hs['consistency']['pct_same']).replace('.', ',')}% | Tỷ lệ comparison_key có ≥ 3 dòng có maHs hợp lệ mà mọi dòng cùng hs4 (key theo model_loose) | `reports/hs_survey/summary.json`; `3b_*.csv` | {new_date} |",
                  f"| {vn(hs['missing_rows'])} dòng ({str(hs['missing_pct']).replace('.', ',')}%) thiếu maHs hợp lệ | Phần cần bổ sung nếu muốn gán nhóm hàng cho mọi dòng bằng HS | `reports/hs_survey/4_*.csv` | {new_date} |"]
lines.append("")
OUT.write_bytes("\n".join(lines).encode("utf-8"))
print("ghi", OUT, sum(len(v) for v in rows_by_group.values()), "dòng")
