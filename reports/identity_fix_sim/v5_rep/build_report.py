"""Ghi reports/identity_fix_sim/v5_rep/REPORT.md từ các CSV/JSON đã sinh (không tính lại số)."""
import csv, json
from pathlib import Path
D = Path(__file__).parent
fmt = lambda n: f"{int(n):,}".replace(",", ".")
rd = lambda n: list(csv.DictReader(open(D / n, encoding="utf-8-sig", newline="")))
b, a = json.loads((D / "metrics_before.json").read_text()), json.loads((D / "metrics_after.json").read_text())
top, sus, ch = rd("rep_top30_old_new.csv"), rd("rep_suspect_old_new.csv"), rd("rep_changes.csv")
L = ["# Luật chọn tên đại diện cụm hãng (quyết định 15/11, Phú Thanh) — kết quả áp dụng", "",
"Luật: đại diện = thành viên có nhiều dòng identified nhất, **bỏ qua** tên chứa từ chỉ địa điểm sản xuất (`factory, plant, office, facility, division, operations, manufacturing, nhà máy, chi nhánh`; danh sách ở `config/alias_representative_rules.json`, khớp nguyên token). Mọi tên của cụm đều chứa các từ này thì giữ luật cũ. Hòa: theo thứ tự chữ. Code: `identity_fixes.choose_representative` (+ `load_representative_rules`, `has_location_word`); sinh lại alias: `regen_aliases.py` (đã chạy với `--write`).", "",
f"Silver chạy lại: run **`{a['runs'][0]}`** (thay run trung gian `20261115_142158_233364`, cùng ngày). Kiểm bất biến (so hai bộ Parquet cùng truy vấn DuckDB 1GB, 1 luồng):", "",
"| chỉ số | trước (run 20261115_142158_233364) | sau (run 20261115_145502_505214) | |", "|---|---|---|---|"]
for lab, k in (("dòng Silver", "rows"), ("identified", "identified"), ("số `comparison_key`", "keys"), ("key chỉ 1 dòng", "keys_1row"), ("key ≥10 dòng", "keys_ge10"), ("dòng ở key ≥10", "rows_ge10"), ("% dòng identified ở key ≥10", "pct_rows_ge10"), ("key ≥100 dòng", "keys_ge100"), ("key lớn nhất (dòng)", "largest_key"), ("`manufacturer_key` accepted", "manufacturer_keys_accepted"), ("dòng identified có cờ `model_mo_ta`", "model_mo_ta_identified")):
    f = (lambda v: str(v).replace(".", ",")) if k.startswith("pct") else fmt
    L.append(f"| {lab} | {f(b[k])} | {f(a[k])} | {'giữ nguyên' if b[k] == a[k] else 'LỆCH'} |")
L += ["", "Đối chiếu từng dòng (ghép `source_id`, `verify_label_only.txt`): 0 dòng đổi `identity_tier`, `unit_compare`, `model_loose`, `model_mo_ta`, `product_group_*`; 22.078 dòng đổi `manufacturer_key` (nhãn), 21.351 dòng đổi `comparison_key` (chỉ phần hãng); 0 dòng đổi `comparison_key` mà không đổi `manufacturer_key`; không có nhãn mới nào nhận từ hai nhãn cũ khác nhau (không gộp thêm). 27 cặp nhãn cũ → mới: `silver_label_changes.csv`.", "",
f"## Số cụm đổi đại diện: **{len(ch)} / 1.079** cụm (v4b/B_clusters_v4b.csv)", "",
f"Alias v4b {fmt(1675)} → v5 {fmt(1675)} (số khóa nguồn không đổi, 83 dòng alias đổi khóa hoặc đích); 9 alias gốc (trong 144) phải đổi đích vì đích cũ là tên nhà máy: `config_retargeted_base_aliases.csv`; config vẫn 1.819 alias, không dây chuyền, không tự trỏ (assert + test). Danh sách đầy đủ 27 cụm: `rep_changes.csv`.", "",
"## 30 cụm lớn nhất (theo tổng dòng): đại diện cũ → mới", "", "| # | số tên | tổng dòng | đại diện cũ | đại diện mới |", "|---|---|---|---|---|"]
for r in top: L.append(f"| {r['hang']} | {r['so_ten']} | {fmt(r['tong_dong'])} | {r['dai_dien_cu']} | {r['dai_dien_moi'] if r['doi'] else '(giữ)'} |")
L += ["", f"Trong 30 cụm lớn nhất có {sum(1 for r in top if r['doi'])} cụm đổi.", "",
f"## Cụm trong `v4b/rep_names_suspect.csv`: {sum(1 for r in sus if r['ket_qua']=='ĐỔI')} / {len(sus)} đổi", "", "| cụm v4b | số tên | tổng dòng | đại diện cũ | đại diện mới |", "|---|---|---|---|---|"]
for r in sus:
    if r["ket_qua"] == "ĐỔI": L.append(f"| {r['cum_v4b']} | {r['so_ten']} | {fmt(r['tong_dong'])} | {r['dai_dien_cu']} | {r['dai_dien_moi']} |")
L += ["", f"{sum(1 for r in sus if r['ket_qua']!='ĐỔI')} cụm còn lại giữ đại diện: tên dài nhưng không chứa từ trong danh sách (vd tên dài chỉ vì ghi đủ pháp nhân), hoặc mọi tên đều chứa từ → giữ luật cũ. Bảng đầy đủ: `rep_suspect_old_new.csv`.", "",
"## Điểm cần chủ dự án để ý (luật đã áp đúng chữ, chưa chỉnh)", "",
"- Cụm 96: `medtronic puerto rico operations` (649) → `medtronic sofamor danek deggendorf` (97): cả 3 tên còn lại của cụm có chữ `operations` (bị bỏ qua) trừ `medtronic sofamor danek deggendorf` (97 dòng), nên tên đó (một nhà máy ở Đức, không có tên trần `medtronic`) thành đại diện.",
"- Cụm 377: `smiths healthcare manufacturing de c v` → `smiths medical asd`; cụm 721: → `arthrex inc hoặc pearsalls` (tên ghép \"hoặc\" còn nằm trong cụm).",
"- Cụm 283: đại diện mới `chi công ty tnhh dược phẩm quốc tế ...` (5 dòng, biến thể gõ thiếu chữ \"nhánh\" của tên cũ \"chi nhánh công ty ... tại long an\" 233 dòng; không khớp cụm \"chi nhánh\" nên không bị bỏ qua).",
"- Cụm 28: `ashitaka factory of terumo` → `terumo việt nam` (không có tên trần `terumo` trong cụm).",
"- `fujifilm material manufacturing` không còn là đại diện nên thành khóa nguồn alias; 8 dòng `needs_review`/pending (`oem_relationship_v1`) vẫn giữ nhãn cũ (`manufacturer_rule` = oem_relationship_v1, không qua alias; chưa tìm hiểu sâu cơ chế). Không ảnh hưởng `comparison_key` vì chỉ dòng identified có key.", "",
"## Gold mẫu và test", "",
"- `gold_load.py --sample 24` chạy KHÔNG truyền `--silver-run`: in `Run Silver: 20261115_145502_505214 (tự lấy: run duy nhất trong Silver)`, 18/18 điều kiện đạt, 25.041 dòng (`gold_sample24_output.txt`, `reports/gold_load/reconcile_20261115_150434_sample.json`).",
"- Test: `python -m unittest discover -s tests` → 225 test OK (trước 210 + 1 fail). Test `dược phẩm dhg mtv` qua mà không sửa test: đại diện mới `dược phẩm dhg`.",
"- Silver chạy 444,9 s (7,4 phút); RAM đỉnh tiến trình 1.212 MB (`silver_run_output.txt`)."]
(D / "REPORT.md").write_text("\n".join(L) + "\n", encoding="utf-8")
print(len(L))
