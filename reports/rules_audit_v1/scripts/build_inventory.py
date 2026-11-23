"""Dựng inventory.csv từ các kết quả đo trong reports/rules_audit_v1 (mỗi mục một dòng) và in số đếm theo loại + danh sách đề xuất pha 2.
Phần phân loại (loai, T1..T5, cơ chế) là NHẬN ĐỊNH CỦA TRỢ LÝ AI, chưa được chủ dự án duyệt. Số dòng đọc từ file đo (cột cach_do ghi nguồn)."""
import csv
import json
from collections import Counter

from audit_common import *


def rd(name):
    return list(csv.DictReader(open(OUT / name, encoding="utf-8-sig")))


abl = rd("a1_identity_ablation.csv")
a2 = json.load(open(OUT / "a2_summary.json", encoding="utf-8"))
m1b = {r["nhom_ghi_de"]: r for r in rd("M1b_override_ablation.csv")}
prov = {r["nguon_goc"]: r for r in rd("a1_alias_provenance.csv")}
pgb = json.load(open(OUT / "PG_branches.json", encoding="utf-8")) if (OUT / "PG_branches.json").exists() else json.load(open(OUT / "PG_summary.json", encoding="utf-8"))["nhanh"]
lh = json.load(open(OUT / "LH_summary.json", encoding="utf-8"))
st = json.load(open(OUT / "stale_summary.json", encoding="utf-8"))
m1b_s = json.load(open(OUT / "M1b_summary.json", encoding="utf-8"))
g = json.load(open(OUT / "G_summary.json", encoding="utf-8"))
sizes = {r["tu_dien"]: r for r in rd("M8_queue_sizes.csv")}


def grp(nhom):
    rows = [r for r in abl if r["nhom"] == nhom]
    return len(rows), max(int(r["so_dong_doi"]) for r in rows), max(rows, key=lambda r: int(r["so_dong_doi"]))["muc"]


def au(nhom, f="a2_units.csv"):
    rows = [r for r in rd(f) if r["nhom"] == nhom]
    return len(rows), sum(int(r["so_dong"] or 0) for r in rows)


C = "config/identity_rules.json"
I = "src/equipment_normalization/identity.py"
F = "src/equipment_normalization/identity_fixes.py"
UF = "reports/identity_profile/union_find_aliases.py"
E = []   # (file, vi_tri, ten, mo_ta, loai, so_muc, T1, T2, T3, T4, T5, dong, cach_do, co_che, rui_ro, cong, uu_tien)


def add(*a):
    E.append(a)


n, mx, top = grp("legal_entity_tokens_latin_suffix")
add(C, "legal_entity_tokens_latin_suffix", "Token pháp nhân Latin cuối tên hãng", "Cắt hậu tố inc/ltd/gmbh... khỏi tên hãng", "tu_dien", n, "mot_phan", "khong", "config_khong_ly_do", "mot_phan", "su_that", mx,
    f"a1_identity_ablation.csv: bỏ riêng từng token; dòng = lớn nhất một mục ({top}); các mục chồng nhau, không cộng", "M4", "Lỗi gõ (limidted) không khớp; M4 đã liệt kê ứng viên", 4, "trung_binh")
n, mx, top = grp("legal_entity_tokens_vn_both_ends")
add(C, "legal_entity_tokens_vn_both_ends", "Token pháp nhân Việt hai đầu", "Cắt công ty/tnhh/cổ phần ở đầu hoặc cuối tên", "tu_dien", n, "mot_phan", "khong", "config_khong_ly_do", "khong", "su_that", mx,
    f"a1_identity_ablation.csv; lớn nhất một mục ({top})", "M8", "Thiếu bộ sinh ứng viên token", 2, "thap")
add(C, "legal_entity_phrases", "Cụm pháp nhân nhiều từ (s.a.)", "Cắt cụm pháp nhân có dấu chấm", "tu_dien", 1, "khong", "khong", "config_khong_ly_do", "khong", "su_that", 1526, "a1_identity_ablation.csv", "giu_nguyen", "thấp", 0, "thap")
n, mx, top = grp("singular_common_words")
add(C, "singular_common_words", "Từ chung số nhiều → số ít", "Gộp instruments/instrument... trong key hãng", "tu_dien", n, "mot_phan", "khong", "config_khong_ly_do", "khong", "su_that", mx, f"a1_identity_ablation.csv; lớn nhất một mục ({top})", "M2", "Từ chung mới không tự vào; M2 đo theo tần suất thay cho danh sách", 3, "thap")
add(C, "oem_markers", "Dấu hiệu OEM", "'sản xuất cho' → lấy phần trước/sau", "tu_dien", 3, "mot_phan", "khong", "config_khong_ly_do", "khong", "su_that", 24009, "a1_identity_ablation.csv: 24.009 dòng đổi key, 0 dòng identified", "giu_nguyen", "thấp", 0, "thap")
add(C, "reference_phrases", "Cụm tham chiếu (8 cụm) và quyết định bỏ 'mua tại'", "Gắn needs_review khi giá trị hãng/model là câu tham chiếu", "tu_dien", 8, "khong", "khong", "config_khong_ly_do", "khong", "su_that", 1424,
    "M6_result.json: 85 giá trị / 1.424 dòng hiện bị gắn; M6 bỏ gắn 81 giá trị (1.262 dòng) vì còn token riêng (đa số là câu tham chiếu thật)", "M6", "M6 chỉ nên dùng cho cụm yếu như 'mua tại'; chưa có nhãn người", 3, "thap")
add(C, "model_placeholders", "5 placeholder model", "'-', 'không có', '0', '.', 'không áp dụng' → model rỗng", "tu_dien", 5, "mot_phan", "khong", "config_khong_ly_do", "co", "su_that", a2["placeholder_rows_by_rule"]["model_placeholder_v1"],
    "a2_summary.json placeholder_rows_by_rule", "M8", "M8: 173 giá trị ngắn lặp ≥ 50 dòng là ứng viên (22.612 dòng, chưa nhãn)", 3, "thap")
add(F, "FIXED_GENERIC_NAMES (identity_fixes.py:49)", "Tập cố định tên trần {prime, biotech, demo, suture, sản xuất thương mại}", "Key đúng bằng một trong 5 từ bị coi là tên trần (needs_review)", "va", 5, "khong", "khong", "code", "khong", "chua_loi", 361,
    f"a2_summary.json fixed_generic {a2['fixed_generic']}", "M3", "M3 không đạt (kéo thêm tên công ty thật); đề xuất chuyển 5 mục sang bảng quyết định có lý do", 2, "trung_binh")
add(F, "PLACE_NAMES (identity_fixes.py:29)", "Gazetteer địa danh (196)", "Key một từ trùng địa danh bị coi là tên trần", "tu_dien", 196, "mot_phan", "khong", "code", "co", "su_that", a2["place_names_rows"],
    f"a2_place_names.csv: {a2['place_names_with_rows']}/196 mục có dòng; ứng viên: dia_danh_ung_vien.csv (174, duyệt trống)", "khac", "Danh sách nằm trong .py; nên chuyển sang config/reference. Chưa nhãn người cho ứng viên", 2, "thap")
add(F, "COMPOUND_TOKENS (identity_fixes.py:64)", "Dấu hiệu ghép (csh, nsx, oem, cho, hoặc)", "Key chứa dấu hiệu ghép bị coi là câu mô tả", "tu_dien", 5, "mot_phan", "khong", "code", "khong", "su_that", a2["compound_rows"], "a2_summary.json compound_keys 835 / 2.323 dòng", "khac", "Nằm trong code; chuyển config", 1, "thap")
add(I, "_SEPARATED_FORMS (identity.py:189)", "Dạng pháp nhân viết rời (s a s → sas)", "Gộp 'S.A.S' viết rời thành token", "tu_dien", 52, "mot_phan", "khong", "code", "khong", "su_that", sum(int(r["so_dong_doi"]) for r in rd("a2_separated_forms.csv")), "a2_separated_forms.csv", "khac", "Nằm trong code", 1, "thap")
add(I, "_clean_text: replace('İ','I') (identity.py:35)", "Xử lý riêng chữ İ", "Thay İ bằng I trước casefold", "va", 1, "mot_phan", "khong", "code", "khong", "chua_loi", a2["chu_I_cham"]["dong_doi"],
    f"a2_summary.json chu_I_cham: {a2['chu_I_cham']['gia_tri_chua_I_cham']} giá trị / {a2['chu_I_cham']['dong']} dòng chứa İ; bỏ xử lý riêng thì {a2['chu_I_cham']['gia_tri_doi_key_neu_bo_xu_ly_rieng']} giá trị / {a2['chu_I_cham']['dong_doi']} dòng đổi key", "khac",
    "Vá một ký tự; cần quy tắc Unicode chung (NFD, bỏ U+0307 sau i). Chưa mô phỏng quy tắc chung", 1, "thap")
add(I, "strip_manufacturer_labels", "Bỏ nhãn đầu giá trị hãng / cắt phần sau 'chủ sở hữu'", "label, owner, label+owner", "tong_quat", 3, "co", "khong", "code", "khong", "su_that", 7912, "D_labels.json: label 4.331 + owner 1.444 + label+owner 2.137 dòng", "giu_nguyen", "thấp", 0, "thap")
add(I, "model_mo_ta (≥3 từ có dấu, ≥60% trùng tên, 'không có'/'theo'/'các cỡ')", "Heuristic phát hiện model là mô tả", "Gắn model_mo_ta, model không dùng làm định danh", "tong_quat", 3, "co", "khong", "code", "khong", "tham_so", a2["model_mo_ta_rows"],
    f"a2_summary.json model_mo_ta_by_first_matching_branch {a2['model_mo_ta_by_first_matching_branch']}; tái hiện 100% Silver", "giu_nguyen", "Ngưỡng 3 từ/60% chưa có nhãn người", 0, "thap")
# alias hãng
add("config/manufacturer_aliases.json", "cum_v4b_v5_union_find", "Alias từ cụm v4b/v5 (1.672 + 2 dịch đích, gồm An Phú)", "Alias key hãng → key đích, sinh bởi union-find theo nội dung + duyệt", "quyet_dinh_duyet", 1672 + 2, "mot_phan", "khong", "config_khong_ly_do", "co", "quyet_dinh",
    int(prov["cum_v4b_v5_union_find"]["so_dong"]) + int(prov["cum_v4b_v5_union_find_dich_doi"]["so_dong"]), "a1_alias_provenance.csv; alias_candidates.csv (fuzzy) là bộ sinh ứng viên", "M1", "Alias không có cột lý do/người duyệt", 6, "trung_binh")
add("config/manufacturer_aliases.json", "cum_v15_union_find_rank", "Alias từ cụm v1.5 khóa theo rank", "136 alias sinh từ quyết định theo vị trí (rank)", "va", 136, "khong", "co", "config_khong_ly_do", "khong", "chua_loi", int(prov["cum_v15_union_find_rank"]["so_dong"]),
    f"a1_alias_provenance.csv: {prov['cum_v15_union_find_rank']['so_alias_khong_con_dong']} alias không còn dòng nào", "M1", "7 alias lỗi thời; nguồn theo rank", 3, "cao")
add("config/manufacturer_aliases.json", "tay_khac_hoac_goc_v14 (mpv, nhựa y tế việt nam mpv, poly medicure limidted)", "3 alias gõ tay", "Viết tắt trong ngoặc (mpv) và lỗi gõ token pháp nhân (limidted)", "va", 3, "khong", "khong", "config_khong_ly_do", "khong", "chua_loi", int(prov["tay_khac_hoac_goc_v14"]["so_dong"]),
    "a1_alias_provenance.csv", "M4", "Hai dạng lỗi (viết tắt, lỗi gõ) đều tổng quát hóa được: M4 (75 key), M5 (44 cặp)", 2, "trung_binh")
add(UF, "NO_MERGE = {73,78,128,211,89} (union_find_aliases.py)", "Ghi đè rank → không gộp", "5 cặp fuzzy bị chủ dự án quyết không gộp, khóa theo rank", "va", 5, "khong", "co", "code", "khong", "quyet_dinh", int(m1b["bo NO_MERGE (5 cặp bị gộp lại)"]["so_dong_manufacturer_key_doi"]),
    "M1b_override_ablation.csv: bỏ ghi đè thì 12 key đổi cụm (dòng của các key đó = cận trên)", "M1", "Rank đổi khi sinh lại ứng viên", 2, "cao")
add(UF, "FORCE_MERGE = {79}", "Ghi đè rank 79 → gộp", "Gộp cặp rank 79 (sentinel ch s p a / spa)", "va", 1, "khong", "co", "code", "khong", "quyet_dinh", 0, "M1b: hai key cuối của cặp đã trùng nhau (luật chung đã gộp), ghi đè không còn tác dụng", "M1", "Ghi đè chết; có thể xóa", 0.5, "cao")
add(UF, "BRIDGE_106 = [107,126,136,151,162,213]", "Cầu nối rank → cụm của rank 106", "6 rank được nối vào cụm 106", "va", 6, "khong", "co", "code", "khong", "quyet_dinh", int(m1b["bo BRIDGE_106"]["so_dong_manufacturer_key_doi"]), "M1b_override_ablation.csv (cận trên)", "M1", "Khóa theo rank", 2, "cao")
add(UF, "BRIDGE_ROCHE = [55,83,91]", "Cầu nối rank → roche diagnostic", "3 rank nối vào hãng roche diagnostic", "va", 3, "khong", "co", "code", "khong", "quyet_dinh", int(m1b["bo BRIDGE_ROCHE"]["so_dong_manufacturer_key_doi"]), "M1b_override_ablation.csv: 4 key đổi cụm; 34.694 dòng là toàn bộ dòng của hãng roche (cận trên)", "M1", "Khóa theo rank", 2, "cao")
add(UF, "MANUAL_ALIASES (union_find_aliases.py:64)", "5 alias tay Nhựa y tế Việt Nam", "nhựa y tế vn, cố phần..., viêt nam... → nhựa y tế việt nam", "va", 5, "khong", "khong", "code", "khong", "chua_loi", int(prov["tay_union_find_MANUAL_ALIASES"]["so_dong"]),
    "a1_alias_provenance.csv: 94 dòng được alias; M1b: 14.411 dòng ở key đích (cận trên)", "M5", "Dạng lỗi chính tả; M4/M5 một phần", 1, "trung_binh")
add("reports/identity_profile/alias_candidates_reviewed_v1.csv + identity_fix_sim/v3/merge_review_v3.csv", "228 cặp + 363 cụm", "Quyết định duyệt hãng (theo nội dung)", "Nhãn chủ dự án cho cặp và cụm hãng", "quyet_dinh_duyet", 228 + 363, "mot_phan", "khong", "config_khong_ly_do", "co", "quyet_dinh", 0,
    f"stale_summary.json: cụm v3 lỗi thời {st['b_merge_review_v3']['theo_verdict_va_trang_thai'].get('dong_y|key_hai_phia_da_khac', 0)}/363; cặp không còn key {st['c_alias_pairs_resolved'].get('cạnh|khong_con', 0)}/228", "M1", "Khóa theo nội dung nhưng cột lý do nằm trong ghi chú tự do", 4, "thap")
add("config/alias_representative_rules.json", "location_words", "Từ chỉ địa điểm khi chọn tên đại diện cụm", "Bỏ tên chứa từ địa điểm khi chọn tên đại diện", "tu_dien", len(read_json(ROOT / "config/alias_representative_rules.json")["location_words"]), "mot_phan", "khong", "config_khong_ly_do", "khong", "su_that", "chua_do",
    "chua_do: cần dựng lại cụm (reports/identity_fix_sim/v5_rep/regen_aliases.py), không đo rẻ trên Silver", "M8", "Ảnh hưởng tên đại diện, không ảnh hưởng key", 1, "thap")
add("config/manufacturer_display_overrides.csv", "200 ghi đè tên hiển thị", "Tên hiển thị hãng theo key", "Ghi đè tên hiển thị cho key hãng (22 tự động chưa duyệt)", "quyet_dinh_duyet", 200, "khong", "khong", "config_khong_ly_do", "co", "quyet_dinh", m1b_s["display_overrides_dong"],
    "M1b_summary.json; 0 key không còn trong Silver (stale_summary.json)", "M1", "Có cột duyet; chưa có cột lý do", 1, "thap")
# đơn vị
n, r = au("unit_aliases")
add("config/units_rules.json", "unit_aliases", "Alias đơn vị (cai→cái...)", "Ánh xạ đơn vị viết sai/viết tắt → đơn vị chuẩn", "tu_dien", n, "mot_phan", "khong", "config_khong_ly_do", "khong", "su_that", r,
    f"a2_units.csv; 0 alias không có dòng; hàng chờ: {sizes['don_vi']['so_gia_tri_hang_cho_uoc_tinh']} giá trị / {sizes['don_vi']['so_dong']} dòng unmapped (M8_queue_sizes.csv)", "M8", "Không có bộ sinh ứng viên đơn vị", 4, "trung_binh")
n, r = au("accepted_units")
add("config/units_rules.json", "accepted_units", "Đơn vị chuẩn", "Danh sách đơn vị được chấp nhận", "tu_dien", n, "mot_phan", "khong", "config_khong_ly_do", "khong", "su_that", r, "a2_units.csv", "M8", "Như trên", 0, "thap")
add("config/unit_equivalence_rules.json", "count_units + ngưỡng 0,77–1,3", "Đơn vị đếm tương đương theo bằng chứng giá", "Cái/chiếc/cây/sợi/bộ/ống coi là một khi tỉ lệ giá trung vị trong [0,77; 1,3]", "tong_quat", 6, "co", "khong", "config_khong_ly_do", "khong", "tham_so", g["don_vi_tuong_duong_dong_doi_unit_compare"],
    "G_summary.json: dòng có unit_compare ≠ unit_standard trong nhóm đơn vị đếm; danh sách 6 đơn vị là tu_dien nhỏ do chủ dự án duyệt 12/11", "giu_nguyen", "Danh sách 6 đơn vị cố định", 0, "thap")
add("src/equipment_normalization/units.py", "BASE_UNIT_CONVERSION (units.py:272)", "lít→ml, kg→g hệ số 1000", "Quy đổi giá về đơn vị gốc", "tu_dien", 2, "mot_phan", "khong", "code", "khong", "su_that", m1b_s["dong_don_vi_lit_kg"], "M1b_summary.json: dòng có unit_standard lít/kg", "khac", "Nằm trong code, bằng chứng ở reports/rules_tuning_v1", 1, "thap")
# xuất xứ
n, r = au("accepted", "a2_origins.csv")
add("config/origin_rules.json", "accepted", "Tên nước/vùng chuẩn", "Danh sách xuất xứ chuẩn", "tu_dien", n, "mot_phan", "khong", "config_khong_ly_do", "khong", "su_that", r, "a2_origins.csv", "M8", "Không có bộ sinh ứng viên xuất xứ", 4, "trung_binh")
n, r = au("aliases", "a2_origins.csv")
add("config/origin_rules.json", "aliases (gồm 'ch sec', 'greece'; quyết định không thêm 'monaco')", "Alias xuất xứ", "Biến thể tên nước → tên chuẩn", "tu_dien", n, "mot_phan", "khong", "config_khong_ly_do", "khong", "su_that", r,
    f"a2_origins.csv; alias không có dòng khớp: {a2['origin_alias_zero_exact_rows']}; hàng chờ {sizes['xuat_xu']['so_gia_tri_hang_cho_uoc_tinh']} giá trị / {sizes['xuat_xu']['so_dong']} dòng", "M8", "Không có bộ sinh ứng viên", 4, "trung_binh")
add("config/origin_rules.json", "territory_rules (O3)", "Lãnh thổ + Trung Quốc → lãnh thổ", "{đài loan, hồng kông} + trung quốc → lãnh thổ", "tu_dien", 2, "co", "khong", "config_khong_ly_do", "khong", "su_that", a2["origin_territory_rule_rows"],
    "origins.py:_territory_origin đọc ORIGIN_RULES['territory_rules'] (M7: đã đọc từ config, KHÔNG phải va)", "M7", "Không", 0, "thap")
add("src/equipment_normalization/origins.py", "origin_rule (13 luật cấu trúc: exact, labeled O1, manufacturer_suffix, ...)", "Luật trích xuất xuất xứ", "Cấu trúc nhãn/hậu tố/ngoặc", "tong_quat", 13, "co", "khong", "code", "khong", "su_that", au("origin_rule", "a2_origins.csv")[1], "a2_origins.csv nhóm origin_rule (đếm dòng theo từng luật)", "giu_nguyen", "Chưa nhãn người cho độ chính xác từng luật", 0, "thap")
# nhóm hàng
add("config/product_group_rules.json", "override_n09_for / override_n01_for / override_n01_phrases", "Ngoại lệ HS → N09 / N01", "Khi HS cho nhóm X nhưng tên chứa cụm thì đổi sang N09/N01", "va", 2, "khong", "khong", "config_khong_ly_do", "khong", "chua_loi", pgb.get("hs:hs+n01", 0) + pgb.get("hs:hs+n09", 0),
    f"PG_branches.csv: +n01 {pgb.get('hs:hs+n01', 0)} dòng, +n09 {pgb.get('hs:hs+n09', 0)} dòng (đổi nhóm chính xác nếu bỏ ngoại lệ)", "M1", "Ngoại lệ cho luật HS; cần cột lý do", 2, "trung_binh")
add("config/product_group_rules.json", "hs4 / hs6 / conditional", "Ánh xạ mã HS → nhóm", "hs6 454 dòng, hs4 237.320, hs4_conditional 5.278", "tu_dien", 28, "mot_phan", "khong", "config_khong_ly_do", "khong", "su_that", pgb.get("hs:hs4", 0) + pgb.get("hs:hs6", 0) + pgb.get("hs:hs4_conditional", 0), "PG_branches.csv (tái hiện 100% nguồn nhóm Silver)", "giu_nguyen", "Không", 0, "thap")
add("config/product_group_rules.json", "keywords (+phu_luc_01)", "Từ khóa nhóm hàng (Phụ lục 01 BHYT + bổ sung)", "Từ khóa → nhóm cấp 2", "tu_dien", 0, "mot_phan", "khong", "config_khong_ly_do", "co", "su_that", pgb.get("keyword", 0) + pgb.get("hs:hs+phu_luc_01", 0),
    "PG_branches.csv: keyword + hs+phu_luc_01; build_product_group_rules.py sinh từ reference CSV", "giu_nguyen", "Nhóm hàng chưa phân loại 14,36%", 0, "thap")
add("config/product_group_rules.json", "keywords_fallback (186) + keyword_start_only_fallback (12)", "Từ khóa dự phòng nhóm hàng", "Gán nhóm khi hs và keyword không khớp; nhãn do trợ lý AI chấm 39/0/11", "tu_dien", 198, "mot_phan", "khong", "config_khong_ly_do", "co", "su_that", pgb.get("keyword_fallback", 0),
    "PG_branches.csv keyword_fallback 59.020 dòng; bộ sinh: reports/silver_rerun_prep (quét từ khóa theo tần suất)", "M8", "Nhãn AI chưa duyệt", 0, "thap")
add("src/equipment_normalization/product_groups.py + product_group_rules.json", "key_majority (threshold, min_rows)", "Gán nhóm theo đa số của key", "Dòng chưa nhóm lấy nhóm đa số của comparison_key", "tong_quat", 2, "co", "khong", "config_khong_ly_do", "khong", "tham_so", 46087, "PG_summary.json / Silver product_group_source", "giu_nguyen", "Không", 0, "thap")
add("reports/gold_prep/build_tinh_cu_moi.py", "DUYET_GHI_DE (build_tinh_cu_moi.py:90)", "Mã 411 → Thành phố Huế", "Ghi đè tên tỉnh mới của mã 411 (NQ 175/2024)", "va", 1, "khong", "khong", "code", "khong", "quyet_dinh", st["e_duyet_ghi_de_411"]["so_dong_chua_ma_411"], "stale_summary.json: số dòng có mã 411 trong locations_raw", "M1", "Quyết định nằm trong .py", 1, "trung_binh")
add("reports/gold_prep/build_tinh_cu_moi.py", "NGHI_QUYET (75 chuỗi) + KHONG_SAP_XEP (22) + SPECIAL (6)", "Bảng tỉnh cũ → mới theo Nghị quyết", "Dữ liệu NQ gõ tay (đã đối chiếu 34 đơn vị)", "tu_dien", 103, "khong", "khong", "code", "khong", "su_that", "chua_do", "chua_do: sinh ra config/reference/tinh_cu_moi.csv; số dòng Gold chưa đo ở task này", "giu_nguyen", "Không", 0, "thap")
# Gold
add("src/gold_load.py + sql/gold/*.sql", "GENERIC_MODEL_MIN_MANUFACTURERS=3; ngưỡng cờ giá (n≥3, 10×/0,1×, dung sai 0,1)", "Ngưỡng Gold", "Model chung (≥3 hãng); cờ no_group/suspected_total/price_outlier", "tong_quat", 5, "co", "khong", "code", "khong", "tham_so", g["co_so"]["no_group"] + g["co_so"]["suspected_total"] + g["co_so"]["price_outlier"],
    "G_thresholds.csv: độ nhạy 27 tổ hợp; cơ sở trùng reconcile 23/11 (no_group 195.387; suspected_total 71; price_outlier 774)", "giu_nguyen", "Ngưỡng là tham số có chủ ý; chưa nhãn người cho đúng/sai của cờ", 0, "thap")
# loại hàng
add("config/loai_hang_rules.csv + loai_hang_truc.csv", "67 họ, 25 trục, 99 giá trị", "Họ hàng + trục thuộc tính", "Khai báo loại hàng bằng cấu hình; nguồn vidu 23 / tan_suat 44", "tu_dien", 67, "co", "khong", "config_co_ly_do", "co", "su_that", "chua_do", "Không đo số dòng: mô phỏng ở reports/loai_hang_v1/REPORT_v2.md (17,94% dòng identified); nhãn: duyệt luật chưa có", "giu_nguyen", "Chủ dự án chưa duyệt luật", 0, "thap")
add("config/loai_hang_rules.csv", "tu_loai_tru (36 họ)", "Từ loại trừ theo họ", "Từ khóa loại trừ để tránh gán nhầm", "tu_dien", lh["so_muc_tu_loai_tru_tong"], "mot_phan", "khong", "config_co_ly_do", "co", "su_that", lh["tong_dong_doi_neu_bo_het_loai_tru(tong_tung_ho)"],
    "LH_exclusions.csv: bỏ riêng cột loại trừ từng họ, đếm sản phẩm đổi loại hàng; đây là cộng theo họ, không loại trừ chồng", "giu_nguyen", "Không", 0, "thap")
add("config/loai_hang_phu_kien.csv", "17 từ phụ kiện", "Từ phụ kiện", "Sản phẩm bắt đầu bằng từ này không gán loại hàng", "tu_dien", lh["so_tu_phu_kien"], "mot_phan", "khong", "config_co_ly_do", "khong", "su_that", lh["so_dong_bi_chan_boi_tu_phu_kien_tong(co_the_trung)"], "LH_accessory_words.csv (cộng theo từ, có thể trùng)", "giu_nguyen", "Không", 0, "thap")
add("reports/loai_hang_v1/rules_def.py, convert_draft_to_families.py", "CHEM, RAPID, SYR, GAUGES, ANALYTES, PHU_KIEN (literal lớn)", "Bản nháp 126 luật (v1) và script chuyển đổi một lần", "Nguồn đã chuyển sang config/loai_hang_*.csv", "tu_dien", 126, "khong", "khong", "code", "khong", "su_that", 0, "Không còn là nguồn chạy (config thay thế); literals_scan.csv", "giu_nguyen", "Không", 0, "thap")
add("reports/rules_audit_v1/literals_scan.csv", "92 literal quét tự động", "Literal trong code còn lại", "Hằng kỹ thuật (FIELD_MAP, TEXT_COLUMNS, trạng thái...) không phải luật nghiệp vụ", "tong_quat", 92, "co", "khong", "code", "khong", "tham_so", 0, "scan_literals.py; đã xem từng nhóm trong literals_scan.csv", "giu_nguyen", "Không", 0, "thap")

COLS = ["id", "file", "vi_tri", "ten_luat", "mo_ta", "loai", "so_muc", "T1", "T2", "T3", "T4", "T5", "dong_anh_huong", "cach_do", "co_che_de_xuat", "rui_ro", "cong_uoc_tinh_gio", "uu_tien"]
rows = [(f"R{i+1:02d}", *e) for i, e in enumerate(E)]
write_csv("inventory.csv", COLS, rows)
loai_i = COLS.index("loai")
cnt = Counter(r[loai_i] for r in rows)
t3i, t2i, di = COLS.index("T3"), COLS.index("T2"), COLS.index("dong_anh_huong")
phase2 = [r for r in rows if r[loai_i] == "va" and (r[t2i] == "co" or r[t3i] == "code" or (isinstance(r[di], int) and r[di] >= 1000))]
print("đếm theo loại:", dict(cnt), "| tổng", len(rows))
print("pha 2:")
for r in sorted(phase2, key=lambda r: -(r[di] if isinstance(r[di], int) else 0)):
    print(" ", r[0], r[COLS.index("ten_luat")][:60], "| dong", r[di], "| T2", r[t2i], "| T3", r[t3i], "| cơ chế", r[COLS.index("co_che_de_xuat")], "| giờ", r[COLS.index("cong_uoc_tinh_gio")])
print("tổng giờ pha 2:", sum(r[COLS.index("cong_uoc_tinh_gio")] for r in phase2))
print("tổng giờ tất cả:", sum(r[COLS.index("cong_uoc_tinh_gio")] for r in rows))
