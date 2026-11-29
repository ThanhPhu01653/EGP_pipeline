# Số liệu dùng trong báo cáo đồ án (report_facts)

Sinh bởi `reports/silver_final/build_report_facts.py` ngày 2026-11-23 từ Silver run `20261123_125221_299319` (so sánh với run `20261031_222552_210629`, thư mục `data/silver_backup_20261031_222552_210629/equipments`). **Không sửa tay**: mọi mục (kể cả theo năm, mã HS, độ gắt key, nhóm hàng, kiểm chứng quy đổi) do script này tự sinh; script chạy lại các script đo chỉ đọc trên Silver mới.
**Phải chạy lại sau mỗi lần chạy lại Silver.** Các dòng ghi ngày cũ là số từ báo cáo đã lưu (Bronze, khảo sát giá, kiểm tra thủ công).
Quy ước: số kiểu Việt (dấu chấm ngăn nghìn, dấu phẩy thập phân). Coverage ≠ accuracy: số định danh, xuất xứ, nhóm hàng chưa được kiểm chứng độ chính xác bằng lấy mẫu trừ khi có mục "Độ chính xác (soát tay)".

## Quy mô

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 1.030.452 | Số dòng Silver thiết bị (mỗi dòng = một dòng hàng hóa của một gói thầu) | `reports/silver/equipment_run_20261123_125221_299319.json`; `data/silver/equipments/` | 2026-11-23 |
| 1.001.706 (run trước) | Số dòng Silver run trước (mốc so sánh; run mới có thêm dữ liệu Bronze kéo 23/11) | `reports/silver/equipment_run_20261031_222552_210629.json` | 2026-10-31 |
| 1.001.706 | Số dòng Bronze thiết bị khi đo 26/10 (183 file JSONL, 0 dòng lỗi JSON); Bronze kéo 23/11 có 187 file / 1.030.452 dòng | `reports/bronze_price_fields/check_price_fields_output.json` | 2026-10-26 |
| 187 chunk (180 chunk có dữ liệu) | Số chunk đã xử lý (1 file Parquet = 1 file Bronze, khoảng 1 tuần); các chunk còn lại không có dòng nào | `reports/silver/equipment_run_20261123_125221_299319.json` | 2026-11-23 |
| 2023-01-31 → 2026-11-22 | Giai đoạn theo `published_date` (ngày đăng kết quả lựa chọn nhà thầu); chunk Bronze 2023-01-25_2023-01-31 → 2026-11-17_2026-11-24. Năm 2026 chưa đủ năm | `data/silver/equipments/` (run 20261123_125221_299319) | 2026-11-23 |
| 1.904 | Số chủ đầu tư/bên mời thầu khác nhau (`buyer_code` = `maCdt`) trong Silver thiết bị | `data/silver/equipments/` (run 20261123_125221_299319); đối chiếu `reports/contracts_equipment_coverage/summary.json` | 2026-11-23 |

## Theo năm (published_date)

Nguồn: `reports/yearly_coverage/yearly_coverage.csv` (script `reports/yearly_coverage/yearly_coverage.py`, run 20261123_125221_299319). Năm = năm của `published_date`. **Năm 2026 chưa đủ năm: dữ liệu đến 2026-11-22.** Hàng "2023-08..2024-01" chồng lên các năm. "Mặt hàng" = `equipment_name` khác nhau, chưa gộp biến thể. comparison_key chỉ có ở dòng identified; donGia > 0 tính trên tổng dòng.

| Giai đoạn | Số dòng | Đơn vị mua (maCdt) | Mặt hàng | comparison_key | donGia > 0 | identified | Xuất xứ chuẩn hóa | Đơn vị chuẩn hóa | Ngày đăng min → max |
|---|---|---|---|---|---|---|---|---|---|
| 2023 | 175.880 | 1.185 | 98.716 | 0 | 99,9% | 0,0% | 48,23% | 97,92% | 2023-01-31 → 2023-12-31 |
| 2024 | 296.215 | 1.390 | 163.885 | 76.362 | 99,88% | 52,16% | 74,2% | 98,27% | 2024-01-01 → 2024-12-31 |
| 2025 | 308.524 | 1.288 | 165.802 | 115.924 | 99,78% | 91,83% | 96,26% | 98,09% | 2025-01-01 → 2025-12-31 |
| 2026 | 249.833 | 1.080 | 137.920 | 96.983 | 99,85% | 92,71% | 96,37% | 97,82% | 2026-01-01 → 2026-11-22 |
| 2023-08..2024-01 (gộp, chồng lên các năm) | 161.567 | 1.152 | 92.939 | 296 | 99,89% | 0,19% | 48,79% | 97,94% | 2023-08-01 → 2024-01-31 |
| TOÀN KỲ | 1.030.452 | 1.904 | 366.084 | 212.088 | 99,85% | 64,97% | 81,75% | 98,05% | 2023-01-31 → 2026-11-22 |

Tổng số đơn vị mua toàn kỳ: **1.904** (một đơn vị xuất hiện nhiều năm nên số theo năm không cộng được). 1 dòng thiếu `maCdt`; 534 dòng thiếu tên thiết bị. Cả năm 2023 không có dòng identified vì hãng/model vắng ở nguồn (xem "Giới hạn nguồn").

## Mã HS (maHs)

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 462.609 / 1.030.452 = 44,89% | Dòng có maHs hợp lệ (đúng cấu trúc 4/6/8/10 chữ số, đuôi `x`, chương 01–97; chưa đối chiếu biểu thuế); theo năm: 2023 47,22%; 2024 51,29%; 2025 44,5%; 2026 36,16% | `reports/hs_survey/summary.json`; `1a`–`1h` | 2026-11-23 |
| 551 hs4; top 30 hs4 = 97,52% dòng hợp lệ | Phân bố nhóm 4 số | `reports/hs_survey/2b_top30_hs4.csv` | 2026-11-23 |
| 20.302 / 22.517 = 90,16% | Tỷ lệ comparison_key có ≥ 3 dòng có maHs hợp lệ mà mọi dòng cùng hs4 (key theo model_loose) | `reports/hs_survey/summary.json`; `3b_*.csv` | 2026-11-23 |
| 567.843 dòng (55,11%) thiếu maHs hợp lệ | Phần cần bổ sung nếu muốn gán nhóm hàng cho mọi dòng bằng HS | `reports/hs_survey/4_*.csv` | 2026-11-23 |

## Chất lượng chuẩn hóa

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 98,0467% (trước: 98,1158%) | Độ phủ đơn vị = (accepted + mapped + package_parsed + auto_corrected) / tổng dòng | `reports/silver/equipment_run_20261123_125221_299319.json`; `reports/silver/equipment_run_20261031_222552_210629.json` | 2026-11-23 |
| accepted 978.555, mapped 27.817, unmapped 18.792, package_parsed 3.899, needs_review 764, missing 453, invalid 119, auto_corrected 53 | Phân bố `unit_status` (run mới) | `reports/silver/equipment_run_20261123_125221_299319.json` | 2026-11-23 |
| 81,7488% (trước: 81,3281%) | Độ phủ xuất xứ = (accepted + mapped + auto_corrected + extracted_single) / tổng dòng. Coverage ≠ accuracy: extracted_single là suy luận cấu trúc, chưa xác minh với hồ sơ | `reports/silver/equipment_run_20261123_125221_299319.json`; `reports/silver/equipment_run_20261031_222552_210629.json` | 2026-11-23 |
| accepted 612.850, extracted_single 151.449, needs_review 151.114, mapped 76.920, unmapped 16.841, multiple_candidates 14.144, scoped_origin 5.630, auto_corrected 1.163, missing 341 | Phân bố `origin_status` (run mới) | `reports/silver/equipment_run_20261123_125221_299319.json` | 2026-11-23 |
| accepted 588.571, extracted_single 151.276, needs_review 150.877, mapped 73.759, unmapped 16.641, multiple_candidates 13.814, scoped_origin 5.365, auto_corrected 1.062, missing 341 | Phân bố `origin_status` (run trước) | `reports/silver/equipment_run_20261031_222552_210629.json` | 2026-10-31 |
| 3.899 (trước: 3.641) | Số dòng `packaging_status = parsed` (quy cách trong donViTinh được tách: package, số lượng, đơn vị chứa) | `reports/silver/equipment_run_20261123_125221_299319.json` | 2026-11-23 |
| 0 dòng đổi `origin_status` (nhãn xuất xứ có "/ nước khác" → multiple_candidates); 0 dòng đổi `unit_status` | Số dòng đổi so với run trước lần chạy cuối; chi tiết từng cột ở mục "Lần chạy cuối" | `reports/silver_final/reconcile.json`; `reports/silver_final/measure_1e_origin.py` | 2026-11-23 |

## Định danh

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 44.368 giá trị hãng → 20.186 `manufacturer_key` accepted (trước lần chạy cuối: 43.462 → 21.431) | Số giá trị hãng khác nhau (cột `manufacturer` đã làm sạch) và số khóa hãng chuẩn hóa còn lại (chỉ trạng thái accepted); lần chạy cuối bỏ nhãn đầu giá trị, lấy phần trước "chủ sở hữu", sửa chữ İ, thêm alias poly medicure | `data/silver/equipments/` (run 20261123_125221_299319) | 2026-11-23 |
| 1.818 alias | Số alias hãng đã duyệt trong `config/manufacturer_aliases.json` (115 cụm Union-Find: 136 alias cụm + 5 alias tay + 2 alias cũ + các alias sửa tay; +1 `poly medicure limidted` ngày 31/10) | `config/manufacturer_aliases.json`; `reports/identity_profile/union_find_output.txt` | 2026-10-31 |
| identified 669.471 (64,97%), unidentified 327.807 (31,81%), pending 33.174 (3,22%) | Phân bố `identity_tier` (run mới): identified = hãng accepted + model present (model_loose khác rỗng) + đơn vị accepted/mapped/package_parsed | `reports/silver/equipment_run_20261123_125221_299319.json` | 2026-11-23 |
| identified 642.858 (64,18%), unidentified 326.510 (32,60%), pending 32.338 (3,23%) | Phân bố `identity_tier` (run trước lần chạy cuối) | `reports/silver/equipment_run_20261031_222552_210629.json` | 2026-10-31 |
| 212.088 (trước: 222.665); từ 2 dòng trở lên: 76.576 (trước: 77.988) | Số `comparison_key` khác nhau = `manufacturer_key\|model_loose\|unit_compare` (chỉ dòng identified); model_loose = model_match_key chỉ giữ chữ/số | `data/silver/equipments/` (run 20261123_125221_299319) | 2026-11-23 |
| accepted 693.506, empty 301.542, needs_review 25.131, country_only 10.273 \| model: present 716.112, empty 303.319, placeholder 11.021 | Phân bố `manufacturer_status` và `model_status` (run mới) | `reports/silver/equipment_run_20261123_125221_299319.json` | 2026-11-23 |
| accepted 665.598, empty 301.542, needs_review 24.475, country_only 10.091 \| model: present 687.524, empty 303.312, placeholder 10.870 | Phân bố `manufacturer_status` và `model_status` (run trước) | `reports/silver/equipment_run_20261031_222552_210629.json` | 2026-10-31 |
| 317 dòng | Dòng model_status = present nhưng model_loose rỗng (model chỉ gồm dấu câu): không identified, không có comparison_key (khác placeholder `-`, `.`) | `data/silver/equipments/` (run 20261123_125221_299319) | 2026-11-23 |

## Định danh — case study KR

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 76 cách ghi hãng thô → 3 khóa hãng → 4 comparison_key (run trước: 3 khóa hãng → 5 comparison_key) | Model `kr` (kẹp rốn): số giá trị `manufacturer_raw` khác nhau → khóa hãng accepted → comparison_key. Các khóa hãng = các công ty khác nhau, không tự gộp | `data/silver/equipments/` (run 20261123_125221_299319); run trước `reports/silver/equipment_run_20261031_222552_210629.json` | 2026-11-23 |
| `nhựa y tế việt nam\|kr\|cái` 358; `nhựa y tế sài gòn\|kr\|cái` 28; `tanaphar\|kr\|cái` 2; `nhựa y tế việt nam\|kr\|cây` 1 | comparison_key của model kr (số dòng), run mới | `data/silver/equipments/` (run 20261123_125221_299319) | 2026-11-23 |
| `nhựa y tế việt nam\|kr\|cái` 350; `nhựa y tế sài gòn\|kr\|cái` 27; `tanaphar\|kr\|cái` 2; `nhựa y tế việt nam\|kr\|bộ` 2; `nhựa y tế việt nam\|kr\|cây` 1 | comparison_key của model kr ở run trước | `reports/silver/equipment_run_20261031_222552_210629.json` | 2026-10-31 |

## Độ gắt của comparison_key

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 1 dòng: 63,89% key / 20,24% dòng; 2 dòng: 14,16% key / 8,97% dòng; 3–4: 9,51% / 10,16%; 5–9: 6,9% / 14,13%; ≥10: 5,53% / 46,5% | Phân bố số dòng identified trên mỗi comparison_key (toàn kỳ, 212.088 key, 669.471 dòng identified); theo năm xem CSV | `reports/key_strictness/1_phan_bo_dong_moi_key.csv`; `summary.json` | 2026-11-23 |
| 1 dòng: 64,98% key / 22,51% dòng; ≥10: 4,84% key / 42,07% dòng (222.665 key) | Cùng phép đo ở run trước lần chạy cuối (key dùng model_match_key, chưa nới dấu câu) | `reports/key_strictness/summary_20261031_222552_210629.json` | 2026-10-31 |
| 141.833 dòng (21,19%); trong key 1 dòng: 32,55% (phần còn lại: 16,93%) | Dòng identified có model dạng danh sách/khoảng (`,` `;` `/` " đến " `xx` hoặc ≥ 2 token có chữ số) và tỷ lệ nằm trong key 1 dòng; hạn chế: xử lý tiếp ở Gold | `reports/key_strictness/2a_model_dang_danh_sach.csv` | 2026-11-23 |
| 0 key gộp thêm khi nới dấu câu một lần nữa (kỳ vọng 0 sau khi comparison_key đã dùng model_loose) | Kiểm chứng: số key còn gộp được khi bỏ mọi ký tự không phải chữ/số của model_match_key trong cùng hãng + unit_compare | `reports/key_strictness/summary.json` | 2026-11-23 |
| 0 key gộp thêm; 0 dòng (0,0% identified) chuyển từ key 1–2 dòng sang ≥3 dòng; trung vị tỷ lệ giá giữa 2 model gộp: 1,053 | Đo mô phỏng nới dấu câu trên Silver trước lần chạy cuối (cơ sở quyết định áp model_loose) | `reports/key_strictness/summary_20261031_222552_210629.json` | 2026-10-31 |
| 25.932 nhóm (hãng, model), 352.182 dòng (52,61% identified) | Cùng (manufacturer_key, model_match_key) nhưng nhiều unit_compare: dòng "hộp" không ghi quy cách không quy đổi được (quy cách trong cauHinh là v2) | `reports/key_strictness/4_top20_to_hop_don_vi.csv` | 2026-11-23 |

## Giá quy đổi đơn vị gốc

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 1.008.846 / 1.030.452 = 97,90% dòng có `price_per_base_unit` | Dòng có đơn vị chuẩn hóa (accepted/mapped/package_parsed) và donGia > 0: price_per_base_unit = donGia / base_factor (làm tròn rõ ràng 15 chữ số thập phân) | `data/silver/equipments/` (run 20261123_125221_299319) | 2026-11-23 |
| 668.656 dòng identified có giá quy đổi (99,88% identified); 26.038 dòng có base_factor > 1 | Phạm vi dùng được cho so sánh giá theo đơn vị gốc | `data/silver/equipments/` (run 20261123_125221_299319) | 2026-11-23 |
| cái 346.105, hộp 175.032, ml 110.318, test 76.749, bộ 58.289, lọ 34.982, cuộn 25.677, chai 18.892 | Phân bố `base_unit` (8 giá trị nhiều nhất) | `data/silver/equipments/` (run 20261123_125221_299319) | 2026-11-23 |
| 265 dòng bị làm tròn (phép chia không chính xác trong 15 chữ số thập phân) | Làm tròn ROUND_HALF_EVEN về 15 chữ số, đếm tường minh trong báo cáo lượt chạy | `reports/silver/equipment_run_20261123_125221_299319.json` | 2026-11-23 |
| trung vị (giá dòng quy cách / giá dòng đơn vị nội dung) / amount = 1,0 trên 1.160 nhóm | Bằng chứng donGia của dòng quy cách là giá cả bao (xem mục kiểm chứng quy đổi) | `reports/package_base_check/summary.json` | 2026-11-23 |

## Nhóm hàng

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| Hóa chất, sinh phẩm xét nghiệm 368.761 (35,79%), Vật tư y tế 341.755 (33,17%), Vật tư, vật phẩm khác 282.054 (27,37%), Máy, thiết bị y tế 37.882 (3,68%) | Phân bố `product_group_l1` (HS quyết định cấp 1; khung theo `config/product_group_rules.json`) | `data/silver/equipments/` (run 20261123_125221_299319); `reports/silver/equipment_run_20261123_125221_299319.json` | 2026-11-23 |
| Hóa chất, sinh phẩm xét nghiệm / Hóa chất, sinh phẩm xét nghiệm: 368.761 (35,79%); Vật tư, vật phẩm khác / Chưa phân loại: 147.946 (14,36%); Vật tư y tế / N07: 94.251 (9,15%); Vật tư y tế / N03: 67.298 (6,53%); Vật tư y tế / N05: 41.376 (4,02%); Vật tư y tế / N04: 41.364 (4,01%); Máy, thiết bị y tế / Máy, thiết bị y tế: 37.882 (3,68%); Vật tư, vật phẩm khác / Vật tư phòng xét nghiệm: 36.109 (3,50%); Vật tư y tế / N02: 33.023 (3,20%); Vật tư y tế / N06: 32.976 (3,20%); Vật tư, vật phẩm khác / Dung dịch rửa máy, khử khuẩn dụng cụ: 29.467 (2,86%); Vật tư, vật phẩm khác / Dụng cụ phẫu thuật, thủ thuật: 21.709 (2,11%); Vật tư y tế / N01: 18.583 (1,80%); Vật tư, vật phẩm khác / Linh kiện, phụ kiện máy: 17.093 (1,66%); Vật tư, vật phẩm khác / Phim, giấy in: 14.473 (1,40%); Vật tư y tế / N08: 12.546 (1,22%); Vật tư, vật phẩm khác / Đồ vải, trang phục: 8.265 (0,80%); Vật tư, vật phẩm khác / Khác: 5.103 (0,50%); Vật tư, vật phẩm khác / Khí y tế: 1.889 (0,18%); Vật tư y tế / N09: 338 (0,03%) | Phân bố cấp 2 (`product_group_l2`): N01–N09 theo Phụ lục 01 TT 04/2017/TT-BYT (hợp nhất 14/VBHN-BYT 2025) | `data/silver/equipments/` (run 20261123_125221_299319) | 2026-11-23 |
| keyword 459.242 (44,57%), hs 318.157 (30,88%), unclassified 147.946 (14,36%), keyword_fallback 59.020 (5,73%), key_majority 46.087 (4,47%) | Nguồn gán (`product_group_source`): hs = maHs hợp lệ thuộc mã chắc chắn; keyword = từ khóa trên tên; key_majority = nhóm đa số ≥ 60% trong comparison_key (key ≥ 2 dòng đã gán); unclassified = Chưa phân loại | `data/silver/equipments/` (run 20261123_125221_299319) | 2026-11-23 |
| 2023: 18,08%; 2024: 15,08%; 2025: 12,71%; 2026: 12,91% | Tỷ lệ Chưa phân loại theo năm `published_date` | `data/silver/equipments/` (run 20261123_125221_299319) | 2026-11-23 |
| trên 318.157 dòng gán theo HS: từ khóa khớp 72,74%; trong số khớp, trùng cấp 1 95,0%, trùng cấp 2 94,31% | Độ nhất quán HS ↔ từ khóa (không phải độ chính xác); tính lại bằng cùng module trên Silver mới | `reports/product_group_sim/v2/summary.json` | 2026-11-23 |
| 0 dòng lệch giữa mô phỏng và cột Silver | Kiểm tra: chạy lại module nhóm hàng trên Silver mới phải trùng cột product_group_* đã ghi | `reports/product_group_sim/v2/summary.json` | 2026-11-23 |
| 19/20 mục có mức thanh toán BHYT khớp dữ liệu (14.544 dòng khác nhau, bản mô phỏng 31/10); 279/351 mục Phụ lục 01 có ≥ 1 dòng khớp từ khóa đầu mục | Chỉ đếm, ứng viên cho phần mở rộng (so sánh giá với mức thanh toán BHYT) | `reports/product_group_sim/REPORT.md` (mục 5) | 2026-10-31 |

## Kiểm chứng quy đổi quy cách

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 1.160 nhóm (hãng, model) có cả dòng quy cách và dòng đơn vị nội dung; trung vị tỷ lệ/amount 1,0 (p25 0,971, p75 1,042) | Tỷ lệ = trung vị giá dòng package_parsed / trung vị giá dòng có unit_standard = content_unit; ≈ amount nghĩa là donGia dòng quy cách là giá cả bao | `reports/package_base_check/summary.json`; `REPORT.md` | 2026-11-23 |
| 69 nhóm có ≥ 3 dòng mỗi phía, trong đó 66 nhóm khớp mô hình giá cả bao | Nhóm chắc hơn và số nhóm theo mô hình "giá cả bao" | `reports/package_base_check/summary.json` | 2026-11-23 |
| ml~lít: 845 nhóm, tỷ lệ giá trung vị 0,0010; g~kg: 95 nhóm, 0,0010 | Quan hệ quy đổi hệ số 1000 (đo mô phỏng U7, dẫn lại) | `reports/rules_tuning_v1/sim/REPORT_AB.md` | 2026-10-30 |

## Lần chạy cuối so với lần trước

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 999.335/1.030.452 dòng cùng `source_id`; cột mới: manufacturer_nhieu_hang, model_mo_ta, model_nhieu_ma | Đối chiếu id và cột mới của lần chạy cuối | `reports/silver_final/reconcile.json` | 2026-11-23 |
| unit_compare 10.514; base_unit 10.514; manufacturer_key 103.758; manufacturer_rule 99.072; comparison_key 108.750; product_group_l1 36.124; product_group_l2 52.683; product_group_source 62.544; source_line 30.797 | Số dòng đổi giá trị theo từng cột so với run trước (cột không liệt kê = không đổi) | `reports/silver_final/reconcile.json` | 2026-11-23 |
| 61 cột nguồn/làm sạch giữ nguyên hoàn toàn | Gồm 22 cột raw, quantity, unit_price, ngày; kiểm tra tự động | `reports/silver_final/reconcile.json` | 2026-11-23 |

## Giới hạn nguồn

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 99,76% trong 2023-08→2024-01; 16,15% ngoài giai đoạn (301.497 dòng thiếu cả hãng và model = 29,26% tổng) | Dòng có hãng và model cùng rỗng (trường vắng hẳn khỏi JSON nguồn) theo `published_date`; chủ dự án kiểm tra trên web: nguyên nhân do nguồn, không do crawler | `reports/identity_missing/REPORT.md`; đo lại trên `data/silver/equipments/` | 2026-11-23 |
| 2023: 0,0% identified (hãng/model vắng ở nguồn); 2024: 52,16%; 2025: 91,83%; 2026: 92,71% | Tỷ lệ identified theo năm đăng kết quả: câu hỏi giá theo mặt hàng/hãng nên dùng từ giữa 2024 | `reports/yearly_coverage/yearly_coverage.csv` | 2026-11-23 |
| 603.207 chỉ donGia; 396.934 có cả hai (bằng nhau 100%); 1.565 thiếu cả hai; 0 chỉ donGiaDuThau | Bốn tổ hợp có/không của `donGia` và `donGiaDuThau` trong Bronze → dự án chỉ dùng `donGia` | `reports/bronze_price_fields/check_price_fields_output.json` | 2026-10-26 |
| 61.107/1.030.452 = 5,93% | Tỷ lệ dòng có số lưu hành (`soLuuHanh`) không rỗng; 0% trước 2023-09; số dùng chung theo nhà nhập khẩu → không dùng để ghép sản phẩm | `data/silver/equipments/` (run 20261123_125221_299319); `reports/survey_price_reg/REPORT.md` | 2026-11-23 |
| Câu 1: 669.471 dòng identified (giá > 0: 668.656); câu 2, 3: toàn bộ 1.030.452 dòng | Phạm vi dữ liệu theo câu hỏi phân tích: câu 1 chỉ dùng identity_tier = identified; câu 2, 3 dùng toàn giai đoạn | `data/silver/equipments/` (run 20261123_125221_299319) | 2026-11-23 |

## Kiểm tra thủ công

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 228 cặp: 161 cạnh gộp, 46 đã gộp bởi quy tắc, 21 không gộp; 3 gợi ý fuzzy sai điển hình | Chủ dự án duyệt từng cặp key hãng gợi ý (fuzzy >= 90): 161 cạnh alias, 46 cặp trùng key sau quy tắc, 21 không gộp (16 `f` + 5 ghi đè). Gợi ý sai điển hình: vital~ideal healthcare, asanus~signus, venusa~npa | `reports/identity_profile/alias_candidates_reviewed_v1.csv`; `union_find_output.txt` | 2026-10-25 |
| 115 cụm alias: chủ dự án đã soát tất cả, kể cả 45 cụm gắn cờ, xác nhận đều đúng | Cụm > 5 member hoặc có member khác từ đầu với đích được gắn cờ (45 cụm); chủ dự án đã soát từng cụm, kể cả cụm gắn cờ, và xác nhận đều đúng | `reports/identity_profile/alias_clusters.csv`; xác nhận của chủ dự án | 2026-10-25 |
| 150 dòng mẫu tầng 4 (rút từ run 20261031_112520_812384) + 60 dòng mẫu nhóm hàng (rút từ run 20261031_222552_210629), seed 20261031 | Mẫu phân tầng: 60 identified, 30 alias hãng, 10 O1 + 10 O1b, 20 package_parsed, 20 extracted_single rule cũ; nhóm hàng 20 hs + 25 keyword + 15 key_majority. Kết quả ở mục Độ chính xác | `reports/accuracy_sample_v1/README.md`; `sample_to_review.csv`; `product_group_sample.csv` | 2026-11-23 |
| 5 mẫu lỗi khi soát top key hãng; 5 lỗi từ soát mẫu tầng 4 (BOM, chữ İ, nhãn đầu hãng, alias poly medicure, xuất xứ "nước/nước khác") | Hãng kèm nước; cột hãng chỉ ghi tên nước; viết tắt pháp nhân tiếng Việt; tên viết tắt trong ngoặc (MPV); quan hệ gia công OEM; các sửa lỗi lần chạy cuối — cách xử lý ở `docs/data_rules.md` | `docs/data_rules.md`; `reports/silver_final/` | 2026-11-23 |

## Độ chính xác (soát tay)

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| claude+user 150 | Nguồn đánh giá của file `sample_to_review.csv` (cột `nguon_danh_gia`): `claude` = AI điền, chưa đánh dấu soát; `user+claude` = chủ dự án sửa/bổ sung trực tiếp; `claude+user` = AI điền trước, chủ dự án soát lại toàn bộ (mẫu nhóm hàng: 31/10) | `reports/accuracy_sample_v1/sample_to_review.csv` | 2026-11-23 |
| 95,0% (57/60; KTC Wilson 95% 86,3–98,3%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `A_identified_bat_ky`, cột `hang_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 100,0% (60/60; KTC Wilson 95% 94,0–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `A_identified_bat_ky`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 100,0% (58/58; KTC Wilson 95% 93,8–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `A_identified_bat_ky`, cột `xuat_xu_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 2 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 94,9% (37/39; KTC Wilson 95% 83,1–98,6%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `A_identified_bat_ky`, cột `nhom_dong_nhat`, Đ/(Đ+S); 4 dòng `?` loại khỏi mẫu số, 17 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 100,0% (28/28; KTC Wilson 95% 87,9–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `B_identified_alias_hang`, cột `hang_dung`, Đ/(Đ+S); 2 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 100,0% (30/30; KTC Wilson 95% 88,6–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `B_identified_alias_hang`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 100,0% (30/30; KTC Wilson 95% 88,6–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `B_identified_alias_hang`, cột `xuat_xu_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 100,0% (24/24; KTC Wilson 95% 86,2–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `B_identified_alias_hang`, cột `nhom_dong_nhat`, Đ/(Đ+S); 3 dòng `?` loại khỏi mẫu số, 3 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 100,0% (9/9; KTC Wilson 95% 70,1–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `C1_nhan_xuat_xu_O1`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 1 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 100,0% (8/8; KTC Wilson 95% 67,6–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `C1_nhan_xuat_xu_O1`, cột `xuat_xu_dung`, Đ/(Đ+S); 2 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 100,0% (10/10; KTC Wilson 95% 72,2–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `C2_nhan_xuat_xu_O1b`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 90,0% (9/10; KTC Wilson 95% 59,6–98,2%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `C2_nhan_xuat_xu_O1b`, cột `xuat_xu_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 83,3% (10/12; KTC Wilson 95% 55,2–95,3%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `D_quy_cach_package_parsed`, cột `hang_dung`, Đ/(Đ+S); 2 dòng `?` loại khỏi mẫu số, 6 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 100,0% (20/20; KTC Wilson 95% 83,9–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `D_quy_cach_package_parsed`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 100,0% (16/16; KTC Wilson 95% 80,6–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `D_quy_cach_package_parsed`, cột `xuat_xu_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 4 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 100,0% (2/2; KTC Wilson 95% 34,2–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `D_quy_cach_package_parsed`, cột `nhom_dong_nhat`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 18 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 100,0% (4/4; KTC Wilson 95% 51,0–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `E_extracted_single_rule_cu`, cột `hang_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 16 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 100,0% (20/20; KTC Wilson 95% 83,9–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `E_extracted_single_rule_cu`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 100,0% (20/20; KTC Wilson 95% 83,9–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `E_extracted_single_rule_cu`, cột `xuat_xu_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 100,0% (2/2; KTC Wilson 95% 34,2–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `E_extracted_single_rule_cu`, cột `nhom_dong_nhat`, Đ/(Đ+S); 1 dòng `?` loại khỏi mẫu số, 17 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 95,2% (99/104; KTC Wilson 95% 89,2–97,9%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `TẤT_CẢ_TẦNG`, cột `hang_dung`, Đ/(Đ+S); 4 dòng `?` loại khỏi mẫu số, 42 ô trống/không áp dụng; gộp các tầng: chỉ mô tả mẫu, KHÔNG suy rộng | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 100,0% (149/149; KTC Wilson 95% 97,5–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `TẤT_CẢ_TẦNG`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 1 ô trống/không áp dụng; gộp các tầng: chỉ mô tả mẫu, KHÔNG suy rộng | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 99,3% (141/142; KTC Wilson 95% 96,1–99,9%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `TẤT_CẢ_TẦNG`, cột `xuat_xu_dung`, Đ/(Đ+S); 2 dòng `?` loại khỏi mẫu số, 6 ô trống/không áp dụng; gộp các tầng: chỉ mô tả mẫu, KHÔNG suy rộng | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| 97,0% (65/67; KTC Wilson 95% 89,8–99,2%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `TẤT_CẢ_TẦNG`, cột `nhom_dong_nhat`, Đ/(Đ+S); 8 dòng `?` loại khỏi mẫu số, 75 ô trống/không áp dụng; gộp các tầng: chỉ mô tả mẫu, KHÔNG suy rộng | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-11-23 |
| claude+user 60 | Nguồn đánh giá của file `product_group_sample.csv` (cột `nguon_danh_gia`): `claude` = AI điền, chưa đánh dấu soát; `user+claude` = chủ dự án sửa/bổ sung trực tiếp; `claude+user` = AI điền trước, chủ dự án soát lại toàn bộ (mẫu nhóm hàng: 31/10) | `reports/accuracy_sample_v1/product_group_sample.csv` | 2026-11-23 |
| 100,0% (19/19; KTC Wilson 95% 83,2–100,0%) | Nhóm hàng (mẫu rút từ run 20261031_222552_210629): tầng `hs`, cột `nhom_dung`, Đ/(Đ+S); 1 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result_product_group.csv` | 2026-11-23 |
| 92,9% (13/14; KTC Wilson 95% 68,5–98,7%) | Nhóm hàng (mẫu rút từ run 20261031_222552_210629): tầng `key_majority`, cột `nhom_dung`, Đ/(Đ+S); 1 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result_product_group.csv` | 2026-11-23 |
| 92,0% (23/25; KTC Wilson 95% 75,0–97,8%) | Nhóm hàng (mẫu rút từ run 20261031_222552_210629): tầng `keyword`, cột `nhom_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result_product_group.csv` | 2026-11-23 |
| 94,8% (55/58; KTC Wilson 95% 85,9–98,2%) | Nhóm hàng (mẫu rút từ run 20261031_222552_210629): tầng `TẤT_CẢ_TẦNG`, cột `nhom_dung`, Đ/(Đ+S); 2 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; cả mẫu nhóm hàng: chỉ mô tả mẫu, KHÔNG suy rộng (mẫu phân tầng đều theo nguồn gán, chưa gia quyền theo tỷ lệ nguồn) | `reports/accuracy_sample_v1/accuracy_result_product_group.csv` | 2026-11-23 |
| 3 trong 4 lỗi có hệ thống đã sửa ở run 20261031_222552_210629; lỗi còn lại chuyển sang kiểm tra ở Gold | Số liệu tầng 4 đo trên run 20261031_112520_812384, trước khi sửa. Đã sửa ở run 20261123_125221_299319: (1) nhãn đầu giá trị hãng ("hãng sản xuất:", "hãng, nước chủ sở hữu"); (2) gộp sót hãng (alias `poly medicure limidted`, chữ İ; hai cách ghi IVF Prime tên đầy đủ/viết tắt vẫn khác key); (3) xuất xứ "nước/nước khác" (170 dòng chuyển sang multiple_candidates). Chưa sửa: (4) model là dòng sản phẩm/thương hiệu gộp nhiều sản phẩm (ví dụ ECO) → kiểm ở Tầng 3 tại Gold. Chưa đo lại độ chính xác trên Silver mới | `reports/accuracy_sample_v1/sample_to_review.csv` (cột `ghi_chu`); `docs/data_rules.md` | 2026-11-23 |

## Khảo sát giá

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| suspected_total 166 dòng (0,0422% dòng đánh giá); price_outlier 260 dòng (0,0661%) | Quần thể 597.548 dòng (identified, quantity > 1, giá > 0); chỉ nhóm comparison_key có >= 3 dòng (42.521 nhóm, 393.192 dòng được đánh giá). Đo trên Silver run 26/10, trước các đợt sửa quy tắc sau đó; Gold tính lại theo quy tắc bên dưới | `reports/survey_price_reg/summary.json`; `REPORT.md` | 2026-10-30 |
| Gold: price_outlier khi giá/trung vị >= 10 hoặc <= 0,1; suspected_total khi thêm quantity >= 3 và sai lệch giữa giá/trung vị và quantity <= 10% | Quyết định của chủ dự án (31/10), chưa triển khai: không tự sửa giá; dòng gắn cờ bị loại khỏi thống kê giá mặc định; báo cáo dùng trung vị. Gold nên so sánh giá theo `price_per_base_unit` | `docs/project_context.md` (Quyết định đã chốt); `docs/data_rules.md` | 2026-10-31 |
