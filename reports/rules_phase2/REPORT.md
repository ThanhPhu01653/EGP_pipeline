# Pha 2 kiểm kê luật (24/11/2026)

Nguồn: `docs/prompts/task_2411_rules_phase2.md`. Mốc so sánh: Silver run `20261123_125221_299319` (bản sao đọc: `data/silver_baseline_20261123_125221_299319`). Silver chạy lại MỘT lần: run `20261123_231420_184449`. `gold_load.py --sample 24` chạy (42/42); Gold đầy đủ KHÔNG chạy. Nhãn M4/M5 là của trợ lý AI, chủ dự án đã chốt dùng; ghi trong bảng quyết định là "Phú Thanh (duyệt 24/11, theo nhãn AI)".

## 1. Kết luận
- Tái tạo trước khi thêm mục 2, 3, 4, 6: **đạt 100%**. Tắt mọi mục pha 2, bộ luật mới cho kết quả trùng Silver run mốc ở **44.368/44.368** giá trị hãng và **187.310/187.310** giá trị model (`attribute_predicted.py`); 115/115 cụm dựng lại chỉ từ bảng quyết định trùng `alias_clusters.csv`; alias sau khi gộp bảng = alias trước (1.818/1.818) (`recreate_check.json`).
- Silver mới so với run mốc: **mọi khác biệt về `manufacturer_key`, `model_status`, `comparison_key` (1.158 dòng) đều quy được về mục 2, 3, 4, 6**; không có dòng nào không quy được (`compare_runs.py`, `compare_runs_rows.csv`).
- `M4_extra.csv`: **0 key ngoài 75**. Luật bắt đúng 75/75 key kiểm thử, không bắt thêm key nào, nên không dừng.
- Test: **356 OK** (339 trước pha 2, thêm `tests/test_rules_phase2.py`, sửa 1 test cũ về `mua tại`).

## 2. So sánh hai run (`compare_runs.json`)
| Chỉ số | Run mốc | Run mới |
|---|---|---|
| Số dòng | 1.030.452 | 1.030.452 |
| identified | 669.471 (64,9687%) | 669.158 (64,9383%) |
| `comparison_key` phân biệt | 212.088 | 211.876 |
| `manufacturer_key` phân biệt | 20.455 | 20.350 |
| Dòng trong key ≥ 10 dòng | 311.273 (30,2074% tổng; 46,4954% identified) | 311.254 (30,2056% tổng; 46,5143% identified) |
| Số key ≥ 10 / ≥ 100 | 11.734 / 318 | 11.730 / 318 |
| `Chưa phân loại` (nhóm hàng) | 14,3574% | 14,3578% |

identified giảm 313 dòng: các giá trị model/hãng nay là câu tham chiếu (mục 4, 6a) nên mất khỏi identified.

## 3. Số dòng theo từng mục (dòng đổi; `manufacturer_key`/trạng thái hãng, `model_status`)
| Mục | Giá trị hãng đổi | Dòng hãng đổi | Giá trị model đổi | Dòng model đổi |
|---|---|---|---|---|
| 2. Luật chung lỗi gõ token pháp nhân (M4) | 63 | 114 | 0 | 0 |
| 3a. 32 alias viết tắt (M5, nhãn D) + đổi đích 2 alias cũ (gồm 17 giá trị của T.N.E) | 85 | 474 | 0 | 0 |
| 3b. Token pháp nhân `SE`, `SAE` | 28 | 203 | 0 | 0 |
| 4. Cụm `mua tại` (cờ riêng) | 1 | 28 | 1 | 21 |
| 6a. Cụm `chi tiết theo`, `theo biểu` | 20 | 147 | 85 | 306 |
| 6b. Alias `erba lachemma` → `erba lachema` | 1 | 17 | 0 | 0 |
| Tổng (hãng) | | **983** | | **327** (model) |

Dòng khác tính theo dòng (có thể một dòng đổi cả hãng và model): 1.158 dòng khác, quy: 3b 203, 3a 474, 6a 307, 2 114, 4 29, 6b 17, và 14 dòng chỉ đổi `comparison_key` do **cascade đơn vị tương đương** (cùng nhóm hãng, model_loose với dòng đã đổi: 10 dòng do mục 2, 4 dòng do mục 3a). Cột khác ở dòng cascade: `unit_compare` 19 dòng, `base_unit` 19, `product_group_l1` 20, `product_group_l2` 36 (đa số theo nhóm trong key). Không cột nào khác (xuất xứ, đơn vị chuẩn, giá...) có dòng đổi.

## 4. Bảng quyết định `config/review_decisions.csv` (411 dòng)
Cột: `loai, gia_tri_a, gia_tri_b, quyet_dinh, ly_do, bang_chung, nguoi_duyet, ngay`. Mọi khóa theo NỘI DUNG (key hãng, tên nhóm, mã tỉnh), không theo rank.
| Loại | Dòng | Thay cho |
|---|---|---|
| `alias_cap` | 215 (1 `da_xoa`) | NO_MERGE, FORCE_MERGE, nhãn t/check theo cặp |
| `alias_cau_noi` | 7 | BRIDGE_106, BRIDGE_ROCHE |
| `alias_cum` | 136 | 136 alias v1.5 khóa theo rank (Silver áp trực tiếp) |
| `alias_don` | 8 + 33 pha 2 | MANUAL_ALIASES (5), 3 alias tay (`mpv`, `nhựa y tế việt nam mpv`, `poly medicure limidted`); pha 2: 32 viết tắt M5 + `erba lachemma` |
| `ten_tran` | 5 | `FIXED_GENERIC_NAMES` trong `identity_fixes.py` |
| `hs_ngoai_le_n09`, `hs_ngoai_le_n01` | 1 + 5 | `hs_override_n09_for_groups`, `hs_override_n01` trong `product_group_rules.json` |
| `tinh_ghi_de` | 1 | `DUYET_GHI_DE` mã 411 trong `build_tinh_cu_moi.py` |

- FORCE_MERGE rank 79 đã chết (hai key đã trùng nhờ luật chung, 0 dòng đổi, `M1b_override_ablation.csv`): giữ MỘT dòng `da_xoa` ghi lý do, không còn tác dụng.
- Code chỉ đọc bảng: `src/equipment_normalization/review_decisions.py` (nạp + kiểm cột, giá trị, trùng, thiếu lý do/người duyệt); `identity.py` (alias), `identity_fixes.py` (tên trần), `product_groups.py` (ngoại lệ HS), `reports/identity_profile/union_find_aliases.py` (cặp, cầu nối, alias tay), `reports/gold_prep/build_tinh_cu_moi.py` (ghi đè tỉnh). Đã xóa hằng số NO_MERGE, FORCE_MERGE, BRIDGE_106, BRIDGE_ROCHE, MANUAL_ALIASES, `FIXED_GENERIC_NAMES` (nay đọc từ bảng), `DUYET_GHI_DE`, hai khóa HS trong JSON. `manufacturer_aliases.json` còn 1.674 alias (từ điển), bỏ 144 alias đã sang bảng.
- `union_find_aliases.py` đã đổi nhưng KHÔNG chạy lại đầy đủ (cần dữ liệu trung gian cũ); kiểm bằng dựng cụm từ bảng (115/115) và test.
- Cặp alias M5 đổi đích 2 alias cũ để không dây chuyền (`tne`, `sản xuất thương mại dịch vụ thành nhân t n e` → `sản xuất thương mại dịch vụ thành nhân`): `alias_redirects.csv`; thuộc mục 3a.

## 5. Từng mục
- **Việc 1 (İ)**: không làm, không đổi code. `inventory.csv` R12 ghi lại loại `tu_dien` (chữ İ là sự thật Unicode: casefold tiếng Thổ sinh "i" + U+0307; quy tắc hiện tại đã áp cho mọi giá trị).
- **Mục 2 (M4)**: `legal_entity_typo` {min_legal_chars 6, max_distance 1} trong `identity_rules.json`; token CUỐI của key, chữ Latin thuần, không phải token pháp nhân, cách một token pháp nhân Latin ≥ 6 ký tự (`corporation`, `company`, `limited`, `private`) không quá 1 sửa thì bị cắt; không cắt khi chỉ còn một token. 75/75 key kiểm thử bị bắt; 0 key ngoài 75. 19 alias lẻ cũ (vd `zeta coporation → zeta`) nay là alias chết (stale report).
- **Mục 3 (M5)**: 35 dòng D: 32 thành alias (`alias_don`, `pha2-M5:`), 3 không cần: `MPV` (alias sẵn có), `iVascular` (nguồn đã có alias cùng đích), `SAE` (hết trùng nhờ token SAE). Dòng S (6) và ? (3) KHÔNG gộp. `SE`, `SAE` thêm vào `legal_entity_tokens_latin_suffix` (từ điển token pháp nhân).
- **Mục 4 (`mua tại`)**: thêm vào `reference_phrases` kèm `reference_phrase_options: {"mua tại": {"chi_khi_chiem_phan_chinh": true}}` và `reference_residual_ignore_tokens`; chỉ tính là câu tham chiếu khi sau khi bỏ mọi cụm tham chiếu, từ nối, tên nước, số thì không còn token riêng. 8 cụm cũ giữ hành vi cũ. 5 ví dụ đã biết (`Harris/ Mua tại Việt Nam`, `Hilbro-Pakistan / Mua tại Việt Nam`, `Micare (Mua tại Việt Nam)`, `Hãng sản xuất: Omron ... Mua tại Việt Nam`, Advantech) vẫn là tên hãng (có test). Khác M6: danh sách "từ chung theo tần suất" của M6 phụ thuộc dữ liệu nên Silver dùng bộ từ nối cố định; kết quả trên dữ liệu: bắt đúng 1 giá trị hãng (28 dòng) và 1 giá trị model (21 dòng), cùng số với M6.
- **Mục 6**: `chi tiết theo`, `theo biểu` vào `reference_phrases` (không cờ). **Danh sách MỌI giá trị bị bắt mới**: `reference_new_values.csv` (107 giá trị, cột `duyet` để chủ dự án đánh dấu bắt nhầm), tóm tắt `reference_new_summary.json`: hãng `chi tiết theo` 17 giá trị/53 dòng, `theo biểu` 3/94, `mua tại` 1/28; model `chi tiết theo` 80/210, `theo biểu` 5/96, `mua tại` 1/21. **Khả năng bắt nhầm tôi thấy khi đọc danh sách (chưa duyệt)**: giá trị hãng `rudolf riester gmbh công ty tnhh vietnew99 honsun (nantong) co., ltd ningbo hanyue medical` (có tên hãng thật); khoảng 20 giá trị model dạng danh sách mã kèm câu "chi tiết theo..." hoặc "Mã viết tắt nhà thầu đề xuất: H7493..." (ví dụ `HBS-100X05AP, ... (chi tiết theo ...)`), nay thành placeholder nên mất mã thật. `erba lachemma` → `erba lachema`: một dòng `alias_don` có lý do (17 dòng so với 6.362 dòng `erba lachema`).
- **Ba luật chỉ đo** (`de_xuat_model.csv`; KHÔNG áp; mỗi luật 20 mẫu ngẫu nhiên seed 20261124): model trùng/chứa tên hãng: trùng cả key 369 giá trị/1.023 dòng, trùng một token 87/297, chứa cả key 838/1.662; model chỉ là quy cách (số ≤ 4 chữ số + đơn vị): 315 giá trị/1.065 dòng (mẫu có `24g`, `21l` là cỡ kim, không phải quy cách đóng gói: luật cần chỉnh nếu áp); key hãng chứa `tkhq số <số>`: 9 giá trị/11 dòng. Lưu ý R1a có cả câu tham chiếu trùng chính nó (nay một phần đã bị cụm tham chiếu bắt).
- **Việc 5 (M1 100% + báo cáo lỗi thời)**: `src/review_decisions_stale.py`, gọi cuối mỗi lượt Silver (chỉ đọc, bọc try/except, không chặn). Báo cáo run mới: `reports/silver/stale_decisions/stale_decisions_20261123_231420_184449.csv`: 33 dòng (28 alias hết dòng: 20 trong JSON + 8 trong bảng, 5 cặp `khong_con`). Phần lớn là alias lẻ đã thừa vì mục 2 và 3b (`zeta coporation`, `kls martin se`, `eppendorf se`...), chưa tự xóa. Quyết định theo `docs/prompts` chỉ yêu cầu báo cáo.

## 6. Việc cần chủ dự án xem
1. `reference_new_values.csv`: đánh dấu bắt nhầm (đặc biệt các model dạng danh sách mã + "chi tiết theo").
2. 28 alias hết dòng trong báo cáo lỗi thời: có xóa không (không tự xóa).
3. `de_xuat_model.csv`: 3 luật chỉ đo, chưa áp.
4. Gold PostgreSQL vẫn là lượt nạp trước pha 2 (Silver cũ). Sau task loại hàng v4 chủ dự án nạp lại Gold đầy đủ.

## 7. Đề xuất commit (tiếng Anh, không `git add -A`; CSV trong `reports/` bị `.gitignore`, chỉ `.md`/`.py` vào được)
```
git add config/review_decisions.csv config/manufacturer_aliases.json config/identity_rules.json config/product_group_rules.json
git add src/equipment_normalization/review_decisions.py src/equipment_normalization/identity.py src/equipment_normalization/identity_fixes.py src/equipment_normalization/product_groups.py
git add src/review_decisions_stale.py src/equipments_silver.py tests/test_rules_phase2.py tests/test_rules_tuning_v2.py
git commit -m "feat: move review decisions to a content-keyed table and add legal-typo, SE/SAE, abbreviation and reference-phrase rules"

git add "reports/rules_phase2/*.py" reports/rules_phase2/REPORT.md reports/identity_profile/union_find_aliases.py reports/gold_prep/build_tinh_cu_moi.py reports/silver_final/build_product_group_rules.py
git commit -m "feat: add phase-2 rules audit scripts and read decisions from the table in generators"

git add docs/data_rules.md docs/learning.md docs/progress.md
git commit -m "docs: record phase-2 rules audit and Silver re-run"
```
Các thay đổi cũ chưa commit, tách khối riêng (theo `end_session.md`):
```
git add config/identity_rules.json   # đã nằm khối trên; phần còn lại:
git add src/equipment_normalization/identity_fixes.py src/equipments_silver.py config/manufacturer_aliases.json config/product_group_rules.json tests/test_silver_rerun_2311.py tests/test_identity_fixes.py tests/test_identity_rules.py reports/silver_final/build_product_group_rules.py "reports/silver_rerun_prep/*.md" "reports/silver_rerun_prep/*.py"
git commit -m "feat: re-run Silver on new Bronze with An Phu fix, multi-code flags and fallback product-group keywords"

git add reports/rules_audit_v1/REPORT.md reports/rules_audit_v1/PROGRESS.md "reports/rules_audit_v1/scripts/*.py"
git commit -m "feat: add read-only rules audit with inventory scripts"

git add src/loai_hang.py src/display_names.py src/gold_load.py config/loai_hang_rules.csv config/loai_hang_truc.csv config/loai_hang_phu_kien.csv config/loai_hang_dau_danh_tu.csv config/loai_hang_tu_mo_dau.csv config/loai_hang_tu_viet.csv config/origin_regions.csv config/manufacturer_display_overrides.csv sql/gold tests/test_loai_hang_rules.py tests/test_display_names.py tests/test_gold_load.py tests/test_check_quotes.py reports/tra_danh_muc/check_quotes.py reports/tra_danh_muc/stats_from_work.py
git commit -m "feat: add product-type layer v2/v3 to Gold with display names and origin regions"

git add "reports/loai_hang_v1/*.md" "reports/loai_hang_v1/*.py"
git commit -m "docs: add product-type v2/v3 reports and evaluation scripts"
```
Không commit: `AGENTS.md`, `docs/prompts/`, `logs/`, `data/` (gồm `data/silver_baseline_*`), `reports/loai_hang_v1/input/vidu.xlsx`. Khối "loại hàng v2/v3" nên soát lại danh sách file trước khi `git add` vì task v4 sẽ sửa tiếp nhiều file trong đó.
