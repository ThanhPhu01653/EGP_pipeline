# Số liệu dùng trong báo cáo đồ án (report_facts)

Sinh bởi `reports/silver_final/build_report_facts.py` ngày 2026-12-13 từ Silver run `20261213_022504_307584` (so sánh với run `20261123_231420_184449`, thư mục `data/silver_ref_20261123_231420_184449`). **Không sửa tay**: mọi mục (kể cả theo năm, mã HS, độ gắt key, nhóm hàng, kiểm chứng quy đổi) do script này tự sinh; script chạy lại các script đo chỉ đọc trên Silver mới.
**Phải chạy lại sau mỗi lần chạy lại Silver.** Các dòng ghi ngày cũ là số từ báo cáo đã lưu (Bronze, khảo sát giá, kiểm tra thủ công).
Quy ước: số kiểu Việt (dấu chấm ngăn nghìn, dấu phẩy thập phân). Coverage ≠ accuracy: số định danh, xuất xứ, nhóm hàng chưa được kiểm chứng độ chính xác bằng lấy mẫu trừ khi có mục "Độ chính xác (soát tay)".

## Quy mô

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 1.041.138 | Số dòng Silver thiết bị (mỗi dòng = một dòng hàng hóa của một gói thầu) | `reports/silver/equipment_run_20261213_022504_307584.json`; `data/silver/equipments/` | 2026-12-13 |
| 1.030.452 (run trước) | Số dòng Silver run trước (mốc so sánh; run mới có thêm dữ liệu Bronze kéo 23/11) | `reports/silver/equipment_run_20261123_231420_184449.json` | 2026-11-23 |
| 1.001.706 | Số dòng Bronze thiết bị khi đo 26/10 (183 file JSONL, 0 dòng lỗi JSON); Bronze kéo 23/11 có 187 file / 1.030.452 dòng | `reports/bronze_price_fields/check_price_fields_output.json` | 2026-10-26 |
| 190 chunk (183 chunk có dữ liệu) | Số chunk đã xử lý (1 file Parquet = 1 file Bronze, khoảng 1 tuần); các chunk còn lại không có dòng nào | `reports/silver/equipment_run_20261213_022504_307584.json` | 2026-12-13 |
| 2023-01-31 → 2026-12-11 | Giai đoạn theo `published_date` (ngày đăng kết quả lựa chọn nhà thầu); chunk Bronze 2023-01-25_2023-01-31 → 2026-12-09_2026-12-16. Năm 2026 chưa đủ năm | `data/silver/equipments/` (run 20261213_022504_307584) | 2026-12-13 |
| 1.912 | Số chủ đầu tư/bên mời thầu khác nhau (`buyer_code` = `maCdt`) trong Silver thiết bị | `data/silver/equipments/` (run 20261213_022504_307584); đối chiếu `reports/contracts_equipment_coverage/summary.json` | 2026-12-13 |

## Theo năm (published_date)

Nguồn: `reports/yearly_coverage/yearly_coverage.csv` (script `reports/yearly_coverage/yearly_coverage.py`, run 20261213_022504_307584). Năm = năm của `published_date`. **Năm 2026 chưa đủ năm: dữ liệu đến 2026-12-11.** Hàng "2023-08..2024-01" chồng lên các năm. "Mặt hàng" = `equipment_name` khác nhau, chưa gộp biến thể. comparison_key chỉ có ở dòng identified; donGia > 0 tính trên tổng dòng.

| Giai đoạn | Số dòng | Đơn vị mua (maCdt) | Mặt hàng | comparison_key | donGia > 0 | identified | Xuất xứ chuẩn hóa | Đơn vị chuẩn hóa | Ngày đăng min → max |
|---|---|---|---|---|---|---|---|---|---|
| 2023 | 175.880 | 1.185 | 98.716 | 0 | 99,9% | 0,0% | 48,23% | 97,92% | 2023-01-31 → 2023-12-31 |
| 2024 | 296.215 | 1.390 | 163.885 | 76.295 | 99,88% | 52,12% | 74,2% | 98,27% | 2024-01-01 → 2024-12-31 |
| 2025 | 308.524 | 1.288 | 165.802 | 115.822 | 99,78% | 91,79% | 96,26% | 98,09% | 2025-01-01 → 2025-12-31 |
| 2026 | 260.519 | 1.114 | 143.305 | 100.043 | 99,85% | 92,77% | 96,36% | 97,81% | 2026-01-01 → 2026-12-11 |
| 2023-08..2024-01 (gộp, chồng lên các năm) | 161.567 | 1.152 | 92.939 | 296 | 99,89% | 0,19% | 48,79% | 97,94% | 2023-08-01 → 2024-01-31 |
| TOÀN KỲ | 1.041.138 | 1.912 | 368.943 | 214.214 | 99,85% | 65,24% | 81,9% | 98,04% | 2023-01-31 → 2026-12-11 |

Tổng số đơn vị mua toàn kỳ: **1.912** (một đơn vị xuất hiện nhiều năm nên số theo năm không cộng được). 1 dòng thiếu `maCdt`; 668 dòng thiếu tên thiết bị. Cả năm 2023 không có dòng identified vì hãng/model vắng ở nguồn (xem "Giới hạn nguồn").

## Mã HS (maHs)

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 466.978 / 1.041.138 = 44,85% | Dòng có maHs hợp lệ (đúng cấu trúc 4/6/8/10 chữ số, đuôi `x`, chương 01–97; chưa đối chiếu biểu thuế); theo năm: 2023 47,22%; 2024 51,29%; 2025 44,5%; 2026 36,35% | `reports/hs_survey/summary.json`; `1a`–`1h` | 2026-12-13 |
| 551 hs4; top 30 hs4 = 97,53% dòng hợp lệ | Phân bố nhóm 4 số | `reports/hs_survey/2b_top30_hs4.csv` | 2026-12-13 |
| 20.600 / 22.839 = 90,2% | Tỷ lệ comparison_key có ≥ 3 dòng có maHs hợp lệ mà mọi dòng cùng hs4 (key theo model_loose) | `reports/hs_survey/summary.json`; `3b_*.csv` | 2026-12-13 |
| 574.160 dòng (55,15%) thiếu maHs hợp lệ | Phần cần bổ sung nếu muốn gán nhóm hàng cho mọi dòng bằng HS | `reports/hs_survey/4_*.csv` | 2026-12-13 |

## Chất lượng chuẩn hóa

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 98,0415% (trước: 98,0467%) | Độ phủ đơn vị = (accepted + mapped + package_parsed + auto_corrected) / tổng dòng | `reports/silver/equipment_run_20261213_022504_307584.json`; `reports/silver/equipment_run_20261123_231420_184449.json` | 2026-12-13 |
| accepted 988.730, mapped 28.051, unmapped 19.048, package_parsed 3.913, needs_review 768, missing 456, invalid 119, auto_corrected 53 | Phân bố `unit_status` (run mới) | `reports/silver/equipment_run_20261213_022504_307584.json` | 2026-12-13 |
| 81,8958% (trước: 81,7488%) | Độ phủ xuất xứ = (accepted + mapped + auto_corrected + extracted_single) / tổng dòng. Coverage ≠ accuracy: extracted_single là suy luận cấu trúc, chưa xác minh với hồ sơ | `reports/silver/equipment_run_20261213_022504_307584.json`; `reports/silver/equipment_run_20261123_231420_184449.json` | 2026-12-13 |
| accepted 621.754, extracted_single 151.636, needs_review 151.165, mapped 78.080, unmapped 16.880, multiple_candidates 14.222, scoped_origin 5.882, auto_corrected 1.178, missing 341 | Phân bố `origin_status` (run mới) | `reports/silver/equipment_run_20261213_022504_307584.json` | 2026-12-13 |
| accepted 612.850, extracted_single 151.449, needs_review 151.114, mapped 76.920, unmapped 16.841, multiple_candidates 14.144, scoped_origin 5.630, auto_corrected 1.163, missing 341 | Phân bố `origin_status` (run trước) | `reports/silver/equipment_run_20261123_231420_184449.json` | 2026-11-23 |
| 3.913 (trước: 3.899) | Số dòng `packaging_status = parsed` (quy cách trong donViTinh được tách: package, số lượng, đơn vị chứa) | `reports/silver/equipment_run_20261213_022504_307584.json` | 2026-12-13 |
| 0 dòng đổi `origin_status` (nhãn xuất xứ có "/ nước khác" → multiple_candidates); 0 dòng đổi `unit_status` | Số dòng đổi so với run trước lần chạy cuối; chi tiết từng cột ở mục "Lần chạy cuối" | `reports/silver_final/reconcile.json`; `reports/silver_final/measure_1e_origin.py` | 2026-12-13 |

## Định danh

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 44.902 giá trị hãng → 20.318 `manufacturer_key` accepted (trước lần chạy cuối: 44.368 → 20.081) | Số giá trị hãng khác nhau (cột `manufacturer` đã làm sạch) và số khóa hãng chuẩn hóa còn lại (chỉ trạng thái accepted); lần chạy cuối bỏ nhãn đầu giá trị, lấy phần trước "chủ sở hữu", sửa chữ İ, thêm alias poly medicure | `data/silver/equipments/` (run 20261213_022504_307584) | 2026-12-13 |
| 1.674 alias | Số alias hãng đã duyệt trong `config/manufacturer_aliases.json` (115 cụm Union-Find: 136 alias cụm + 5 alias tay + 2 alias cũ + các alias sửa tay; +1 `poly medicure limidted` ngày 31/10) | `config/manufacturer_aliases.json`; `reports/identity_profile/union_find_output.txt` | 2026-10-31 |
| identified 679.255 (65,24%), unidentified 328.449 (31,55%), pending 33.434 (3,21%) | Phân bố `identity_tier` (run mới): identified = hãng accepted + model present (model_loose khác rỗng) + đơn vị accepted/mapped/package_parsed | `reports/silver/equipment_run_20261213_022504_307584.json` | 2026-12-13 |
| identified 669.158 (64,94%), unidentified 328.112 (31,84%), pending 33.182 (3,22%) | Phân bố `identity_tier` (run trước lần chạy cuối) | `reports/silver/equipment_run_20261123_231420_184449.json` | 2026-11-23 |
| 214.214 (trước: 211.876); từ 2 dòng trở lên: 77.517 (trước: 76.526) | Số `comparison_key` khác nhau = `manufacturer_key\|model_loose\|unit_compare` (chỉ dòng identified); model_loose = model_match_key chỉ giữ chữ/số | `data/silver/equipments/` (run 20261213_022504_307584) | 2026-12-13 |
| accepted 703.764, empty 301.542, needs_review 25.536, country_only 10.296 \| model: present 726.395, empty 303.330, placeholder 11.413 | Phân bố `manufacturer_status` và `model_status` (run mới) | `reports/silver/equipment_run_20261213_022504_307584.json` | 2026-12-13 |
| accepted 693.331, empty 301.542, needs_review 25.306, country_only 10.273 \| model: present 715.785, empty 303.319, placeholder 11.348 | Phân bố `manufacturer_status` và `model_status` (run trước) | `reports/silver/equipment_run_20261123_231420_184449.json` | 2026-11-23 |
| 317 dòng | Dòng model_status = present nhưng model_loose rỗng (model chỉ gồm dấu câu): không identified, không có comparison_key (khác placeholder `-`, `.`) | `data/silver/equipments/` (run 20261213_022504_307584) | 2026-12-13 |

## Định danh — case study KR

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 76 cách ghi hãng thô → 3 khóa hãng → 4 comparison_key (run trước: 3 khóa hãng → 4 comparison_key) | Model `kr` (kẹp rốn): số giá trị `manufacturer_raw` khác nhau → khóa hãng accepted → comparison_key. Các khóa hãng = các công ty khác nhau, không tự gộp | `data/silver/equipments/` (run 20261213_022504_307584); run trước `reports/silver/equipment_run_20261123_231420_184449.json` | 2026-12-13 |
| `nhựa y tế việt nam\|kr\|cái` 365; `nhựa y tế sài gòn\|kr\|cái` 29; `tanaphar\|kr\|cái` 2; `nhựa y tế việt nam\|kr\|cây` 1 | comparison_key của model kr (số dòng), run mới | `data/silver/equipments/` (run 20261213_022504_307584) | 2026-12-13 |
| `nhựa y tế việt nam\|kr\|cái` 358; `nhựa y tế sài gòn\|kr\|cái` 28; `tanaphar\|kr\|cái` 2; `nhựa y tế việt nam\|kr\|cây` 1 | comparison_key của model kr ở run trước | `reports/silver/equipment_run_20261123_231420_184449.json` | 2026-11-23 |

## Độ gắt của comparison_key

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 1 dòng: 63,81% key / 20,12% dòng; 2 dòng: 14,18% key / 8,94% dòng; 3–4: 9,57% / 10,19%; 5–9: 6,87% / 14,0%; ≥10: 5,56% / 46,75% | Phân bố số dòng identified trên mỗi comparison_key (toàn kỳ, 214.214 key, 679.255 dòng identified); theo năm xem CSV | `reports/key_strictness/1_phan_bo_dong_moi_key.csv`; `summary.json` | 2026-12-13 |
| 143.770 dòng (21,17%); trong key 1 dòng: 32,53% (phần còn lại: 16,79%) | Dòng identified có model dạng danh sách/khoảng (`,` `;` `/` " đến " `xx` hoặc ≥ 2 token có chữ số) và tỷ lệ nằm trong key 1 dòng; hạn chế: xử lý tiếp ở Gold | `reports/key_strictness/2a_model_dang_danh_sach.csv` | 2026-12-13 |
| 0 key gộp thêm khi nới dấu câu một lần nữa (kỳ vọng 0 sau khi comparison_key đã dùng model_loose) | Kiểm chứng: số key còn gộp được khi bỏ mọi ký tự không phải chữ/số của model_match_key trong cùng hãng + unit_compare | `reports/key_strictness/summary.json` | 2026-12-13 |
| 26.123 nhóm (hãng, model), 358.132 dòng (52,72% identified) | Cùng (manufacturer_key, model_match_key) nhưng nhiều unit_compare: dòng "hộp" không ghi quy cách không quy đổi được (quy cách trong cauHinh là v2) | `reports/key_strictness/4_top20_to_hop_don_vi.csv` | 2026-12-13 |

## Giá quy đổi đơn vị gốc

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 1.019.255 / 1.041.138 = 97,90% dòng có `price_per_base_unit` | Dòng có đơn vị chuẩn hóa (accepted/mapped/package_parsed) và donGia > 0: price_per_base_unit = donGia / base_factor (làm tròn rõ ràng 15 chữ số thập phân) | `data/silver/equipments/` (run 20261213_022504_307584) | 2026-12-13 |
| 678.437 dòng identified có giá quy đổi (99,88% identified); 26.262 dòng có base_factor > 1 | Phạm vi dùng được cho so sánh giá theo đơn vị gốc | `data/silver/equipments/` (run 20261213_022504_307584) | 2026-12-13 |
| cái 349.710, hộp 176.686, ml 111.535, test 77.532, bộ 58.781, lọ 35.278, cuộn 25.920, chai 19.091 | Phân bố `base_unit` (8 giá trị nhiều nhất) | `data/silver/equipments/` (run 20261213_022504_307584) | 2026-12-13 |
| 266 dòng bị làm tròn (phép chia không chính xác trong 15 chữ số thập phân) | Làm tròn ROUND_HALF_EVEN về 15 chữ số, đếm tường minh trong báo cáo lượt chạy | `reports/silver/equipment_run_20261213_022504_307584.json` | 2026-12-13 |
| trung vị (giá dòng quy cách / giá dòng đơn vị nội dung) / amount = 1,0 trên 1.169 nhóm | Bằng chứng donGia của dòng quy cách là giá cả bao (xem mục kiểm chứng quy đổi) | `reports/package_base_check/summary.json` | 2026-12-13 |

## Nhóm hàng

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| Hóa chất, sinh phẩm xét nghiệm 372.559 (35,78%), Vật tư y tế 345.132 (33,15%), Vật tư, vật phẩm khác 284.813 (27,36%), Máy, thiết bị y tế 38.634 (3,71%) | Phân bố `product_group_l1` (HS quyết định cấp 1; khung theo `config/product_group_rules.json`) | `data/silver/equipments/` (run 20261213_022504_307584); `reports/silver/equipment_run_20261213_022504_307584.json` | 2026-12-13 |
| Hóa chất, sinh phẩm xét nghiệm / Hóa chất, sinh phẩm xét nghiệm: 372.559 (35,78%); Vật tư, vật phẩm khác / Chưa phân loại: 149.011 (14,31%); Vật tư y tế / N07: 95.092 (9,13%); Vật tư y tế / N03: 67.912 (6,52%); Vật tư y tế / N05: 42.008 (4,03%); Vật tư y tế / N04: 41.719 (4,01%); Máy, thiết bị y tế / Máy, thiết bị y tế: 38.634 (3,71%); Vật tư, vật phẩm khác / Vật tư phòng xét nghiệm: 36.558 (3,51%); Vật tư y tế / N06: 33.334 (3,20%); Vật tư y tế / N02: 33.219 (3,19%); Vật tư, vật phẩm khác / Dung dịch rửa máy, khử khuẩn dụng cụ: 29.780 (2,86%); Vật tư, vật phẩm khác / Dụng cụ phẫu thuật, thủ thuật: 22.051 (2,12%); Vật tư y tế / N01: 18.791 (1,80%); Vật tư, vật phẩm khác / Linh kiện, phụ kiện máy: 17.296 (1,66%); Vật tư, vật phẩm khác / Phim, giấy in: 14.682 (1,41%); Vật tư y tế / N08: 12.716 (1,22%); Vật tư, vật phẩm khác / Đồ vải, trang phục: 8.382 (0,81%); Vật tư, vật phẩm khác / Khác: 5.149 (0,49%); Vật tư, vật phẩm khác / Khí y tế: 1.904 (0,18%); Vật tư y tế / N09: 341 (0,03%) | Phân bố cấp 2 (`product_group_l2`): N01–N09 theo Phụ lục 01 TT 04/2017/TT-BYT (hợp nhất 14/VBHN-BYT 2025) | `data/silver/equipments/` (run 20261213_022504_307584) | 2026-12-13 |
| keyword 464.676 (44,63%), hs 320.685 (30,80%), unclassified 149.011 (14,31%), keyword_fallback 59.713 (5,74%), key_majority 47.053 (4,52%) | Nguồn gán (`product_group_source`): hs = maHs hợp lệ thuộc mã chắc chắn; keyword = từ khóa trên tên; key_majority = nhóm đa số ≥ 60% trong comparison_key (key ≥ 2 dòng đã gán); unclassified = Chưa phân loại | `data/silver/equipments/` (run 20261213_022504_307584) | 2026-12-13 |
| 2023: 18,08%; 2024: 15,08%; 2025: 12,71%; 2026: 12,79% | Tỷ lệ Chưa phân loại theo năm `published_date` | `data/silver/equipments/` (run 20261213_022504_307584) | 2026-12-13 |
| trên 320.685 dòng gán theo HS: từ khóa khớp 72,74%; trong số khớp, trùng cấp 1 94,99%, trùng cấp 2 94,3% | Độ nhất quán HS ↔ từ khóa (không phải độ chính xác); tính lại bằng cùng module trên Silver mới | `reports/product_group_sim/v2/summary.json` | 2026-12-13 |
| 0 dòng lệch giữa mô phỏng và cột Silver | Kiểm tra: chạy lại module nhóm hàng trên Silver mới phải trùng cột product_group_* đã ghi | `reports/product_group_sim/v2/summary.json` | 2026-12-13 |
| 19/20 mục có mức thanh toán BHYT khớp dữ liệu (14.544 dòng khác nhau, bản mô phỏng 31/10); 279/351 mục Phụ lục 01 có ≥ 1 dòng khớp từ khóa đầu mục | Chỉ đếm, ứng viên cho phần mở rộng (so sánh giá với mức thanh toán BHYT) | `reports/product_group_sim/REPORT.md` (mục 5) | 2026-10-31 |

## Kiểm chứng quy đổi quy cách

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 1.169 nhóm (hãng, model) có cả dòng quy cách và dòng đơn vị nội dung; trung vị tỷ lệ/amount 1,0 (p25 0,971, p75 1,047) | Tỷ lệ = trung vị giá dòng package_parsed / trung vị giá dòng có unit_standard = content_unit; ≈ amount nghĩa là donGia dòng quy cách là giá cả bao | `reports/package_base_check/summary.json`; `REPORT.md` | 2026-12-13 |
| 69 nhóm có ≥ 3 dòng mỗi phía, trong đó 66 nhóm khớp mô hình giá cả bao | Nhóm chắc hơn và số nhóm theo mô hình "giá cả bao" | `reports/package_base_check/summary.json` | 2026-12-13 |
| ml~lít: 845 nhóm, tỷ lệ giá trung vị 0,0010; g~kg: 95 nhóm, 0,0010 | Quan hệ quy đổi hệ số 1000 (đo mô phỏng U7, dẫn lại) | `reports/rules_tuning_v1/sim/REPORT_AB.md` | 2026-10-30 |

## Lần chạy cuối so với lần trước

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 1.025.203/1.041.138 dòng cùng `source_id`; cột mới:  | Đối chiếu id và cột mới của lần chạy cuối | `reports/silver_final/reconcile.json` | 2026-12-13 |
| unit_compare 274; base_unit 274; comparison_key 274; product_group_l1 297; product_group_l2 460; product_group_source 460; source_line 19.891 | Số dòng đổi giá trị theo từng cột so với run trước (cột không liệt kê = không đổi) | `reports/silver_final/reconcile.json` | 2026-12-13 |
| 66 cột nguồn/làm sạch giữ nguyên hoàn toàn | Gồm 22 cột raw, quantity, unit_price, ngày; kiểm tra tự động | `reports/silver_final/reconcile.json` | 2026-12-13 |

## Giới hạn nguồn

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 99,76% trong 2023-08→2024-01; 15,95% ngoài giai đoạn (301.497 dòng thiếu cả hãng và model = 28,96% tổng) | Dòng có hãng và model cùng rỗng (trường vắng hẳn khỏi JSON nguồn) theo `published_date`; chủ dự án kiểm tra trên web: nguyên nhân do nguồn, không do crawler | `reports/identity_missing/REPORT.md`; đo lại trên `data/silver/equipments/` | 2026-12-13 |
| 2023: 0,0% identified (hãng/model vắng ở nguồn); 2024: 52,12%; 2025: 91,79%; 2026: 92,77% | Tỷ lệ identified theo năm đăng kết quả: câu hỏi giá theo mặt hàng/hãng nên dùng từ giữa 2024 | `reports/yearly_coverage/yearly_coverage.csv` | 2026-12-13 |
| 603.207 chỉ donGia; 396.934 có cả hai (bằng nhau 100%); 1.565 thiếu cả hai; 0 chỉ donGiaDuThau | Bốn tổ hợp có/không của `donGia` và `donGiaDuThau` trong Bronze → dự án chỉ dùng `donGia` | `reports/bronze_price_fields/check_price_fields_output.json` | 2026-10-26 |
| 62.246/1.041.138 = 5,98% | Tỷ lệ dòng có số lưu hành (`soLuuHanh`) không rỗng; 0% trước 2023-09; số dùng chung theo nhà nhập khẩu → không dùng để ghép sản phẩm | `data/silver/equipments/` (run 20261213_022504_307584); `reports/survey_price_reg/REPORT.md` | 2026-12-13 |
| Câu 1: 679.255 dòng identified (giá > 0: 678.437); câu 2, 3: toàn bộ 1.041.138 dòng | Phạm vi dữ liệu theo câu hỏi phân tích: câu 1 chỉ dùng identity_tier = identified; câu 2, 3 dùng toàn giai đoạn | `data/silver/equipments/` (run 20261213_022504_307584) | 2026-12-13 |

## Kiểm tra thủ công

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 228 cặp: 161 cạnh gộp, 46 đã gộp bởi quy tắc, 21 không gộp; 3 gợi ý fuzzy sai điển hình | Chủ dự án duyệt từng cặp key hãng gợi ý (fuzzy >= 90): 161 cạnh alias, 46 cặp trùng key sau quy tắc, 21 không gộp (16 `f` + 5 ghi đè). Gợi ý sai điển hình: vital~ideal healthcare, asanus~signus, venusa~npa | `reports/identity_profile/alias_candidates_reviewed_v1.csv`; `union_find_output.txt` | 2026-10-25 |
| 115 cụm alias: chủ dự án đã soát tất cả, kể cả 45 cụm gắn cờ, xác nhận đều đúng | Cụm > 5 member hoặc có member khác từ đầu với đích được gắn cờ (45 cụm); chủ dự án đã soát từng cụm, kể cả cụm gắn cờ, và xác nhận đều đúng | `reports/identity_profile/alias_clusters.csv`; xác nhận của chủ dự án | 2026-10-25 |
| 150 dòng mẫu tầng 4 (rút từ run 20261031_112520_812384) + 60 dòng mẫu nhóm hàng (rút từ run 20261031_222552_210629), seed 20261031 | Mẫu phân tầng: 60 identified, 30 alias hãng, 10 O1 + 10 O1b, 20 package_parsed, 20 extracted_single rule cũ; nhóm hàng 20 hs + 25 keyword + 15 key_majority. Kết quả ở mục Độ chính xác | `reports/accuracy_sample_v1/README.md`; `sample_to_review.csv`; `product_group_sample.csv` | 2026-12-13 |
| 5 mẫu lỗi khi soát top key hãng; 5 lỗi từ soát mẫu tầng 4 (BOM, chữ İ, nhãn đầu hãng, alias poly medicure, xuất xứ "nước/nước khác") | Hãng kèm nước; cột hãng chỉ ghi tên nước; viết tắt pháp nhân tiếng Việt; tên viết tắt trong ngoặc (MPV); quan hệ gia công OEM; các sửa lỗi lần chạy cuối — cách xử lý ở `docs/data_rules.md` | `docs/data_rules.md`; `reports/silver_final/` | 2026-12-13 |

## Độ chính xác (soát tay)

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| claude+user 150 | Nguồn đánh giá của file `sample_to_review.csv` (cột `nguon_danh_gia`): `claude` = AI điền, chưa đánh dấu soát; `user+claude` = chủ dự án sửa/bổ sung trực tiếp; `claude+user` = AI điền trước, chủ dự án soát lại toàn bộ (mẫu nhóm hàng: 31/10) | `reports/accuracy_sample_v1/sample_to_review.csv` | 2026-12-13 |
| 95,0% (57/60; KTC Wilson 95% 86,3–98,3%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `A_identified_bat_ky`, cột `hang_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 100,0% (60/60; KTC Wilson 95% 94,0–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `A_identified_bat_ky`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 100,0% (58/58; KTC Wilson 95% 93,8–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `A_identified_bat_ky`, cột `xuat_xu_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 2 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 94,9% (37/39; KTC Wilson 95% 83,1–98,6%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `A_identified_bat_ky`, cột `nhom_dong_nhat`, Đ/(Đ+S); 4 dòng `?` loại khỏi mẫu số, 17 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 100,0% (28/28; KTC Wilson 95% 87,9–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `B_identified_alias_hang`, cột `hang_dung`, Đ/(Đ+S); 2 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 100,0% (30/30; KTC Wilson 95% 88,6–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `B_identified_alias_hang`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 100,0% (30/30; KTC Wilson 95% 88,6–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `B_identified_alias_hang`, cột `xuat_xu_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 100,0% (24/24; KTC Wilson 95% 86,2–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `B_identified_alias_hang`, cột `nhom_dong_nhat`, Đ/(Đ+S); 3 dòng `?` loại khỏi mẫu số, 3 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 100,0% (9/9; KTC Wilson 95% 70,1–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `C1_nhan_xuat_xu_O1`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 1 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 100,0% (8/8; KTC Wilson 95% 67,6–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `C1_nhan_xuat_xu_O1`, cột `xuat_xu_dung`, Đ/(Đ+S); 2 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 100,0% (10/10; KTC Wilson 95% 72,2–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `C2_nhan_xuat_xu_O1b`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 90,0% (9/10; KTC Wilson 95% 59,6–98,2%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `C2_nhan_xuat_xu_O1b`, cột `xuat_xu_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 83,3% (10/12; KTC Wilson 95% 55,2–95,3%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `D_quy_cach_package_parsed`, cột `hang_dung`, Đ/(Đ+S); 2 dòng `?` loại khỏi mẫu số, 6 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 100,0% (20/20; KTC Wilson 95% 83,9–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `D_quy_cach_package_parsed`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 100,0% (16/16; KTC Wilson 95% 80,6–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `D_quy_cach_package_parsed`, cột `xuat_xu_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 4 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 100,0% (2/2; KTC Wilson 95% 34,2–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `D_quy_cach_package_parsed`, cột `nhom_dong_nhat`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 18 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 100,0% (4/4; KTC Wilson 95% 51,0–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `E_extracted_single_rule_cu`, cột `hang_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 16 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 100,0% (20/20; KTC Wilson 95% 83,9–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `E_extracted_single_rule_cu`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 100,0% (20/20; KTC Wilson 95% 83,9–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `E_extracted_single_rule_cu`, cột `xuat_xu_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 100,0% (2/2; KTC Wilson 95% 34,2–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `E_extracted_single_rule_cu`, cột `nhom_dong_nhat`, Đ/(Đ+S); 1 dòng `?` loại khỏi mẫu số, 17 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 95,2% (99/104; KTC Wilson 95% 89,2–97,9%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `TẤT_CẢ_TẦNG`, cột `hang_dung`, Đ/(Đ+S); 4 dòng `?` loại khỏi mẫu số, 42 ô trống/không áp dụng; gộp các tầng: chỉ mô tả mẫu, KHÔNG suy rộng | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 100,0% (149/149; KTC Wilson 95% 97,5–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `TẤT_CẢ_TẦNG`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 1 ô trống/không áp dụng; gộp các tầng: chỉ mô tả mẫu, KHÔNG suy rộng | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 99,3% (141/142; KTC Wilson 95% 96,1–99,9%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `TẤT_CẢ_TẦNG`, cột `xuat_xu_dung`, Đ/(Đ+S); 2 dòng `?` loại khỏi mẫu số, 6 ô trống/không áp dụng; gộp các tầng: chỉ mô tả mẫu, KHÔNG suy rộng | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| 97,0% (65/67; KTC Wilson 95% 89,8–99,2%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `TẤT_CẢ_TẦNG`, cột `nhom_dong_nhat`, Đ/(Đ+S); 8 dòng `?` loại khỏi mẫu số, 75 ô trống/không áp dụng; gộp các tầng: chỉ mô tả mẫu, KHÔNG suy rộng | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-12-13 |
| claude+user 60 | Nguồn đánh giá của file `product_group_sample.csv` (cột `nguon_danh_gia`): `claude` = AI điền, chưa đánh dấu soát; `user+claude` = chủ dự án sửa/bổ sung trực tiếp; `claude+user` = AI điền trước, chủ dự án soát lại toàn bộ (mẫu nhóm hàng: 31/10) | `reports/accuracy_sample_v1/product_group_sample.csv` | 2026-12-13 |
| 100,0% (19/19; KTC Wilson 95% 83,2–100,0%) | Nhóm hàng (mẫu rút từ run 20261031_222552_210629): tầng `hs`, cột `nhom_dung`, Đ/(Đ+S); 1 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result_product_group.csv` | 2026-12-13 |
| 92,9% (13/14; KTC Wilson 95% 68,5–98,7%) | Nhóm hàng (mẫu rút từ run 20261031_222552_210629): tầng `key_majority`, cột `nhom_dung`, Đ/(Đ+S); 1 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result_product_group.csv` | 2026-12-13 |
| 92,0% (23/25; KTC Wilson 95% 75,0–97,8%) | Nhóm hàng (mẫu rút từ run 20261031_222552_210629): tầng `keyword`, cột `nhom_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result_product_group.csv` | 2026-12-13 |
| 94,8% (55/58; KTC Wilson 95% 85,9–98,2%) | Nhóm hàng (mẫu rút từ run 20261031_222552_210629): tầng `TẤT_CẢ_TẦNG`, cột `nhom_dung`, Đ/(Đ+S); 2 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; cả mẫu nhóm hàng: chỉ mô tả mẫu, KHÔNG suy rộng (mẫu phân tầng đều theo nguồn gán, chưa gia quyền theo tỷ lệ nguồn) | `reports/accuracy_sample_v1/accuracy_result_product_group.csv` | 2026-12-13 |
| 3 trong 4 lỗi có hệ thống đã sửa ở run 20261031_222552_210629; lỗi còn lại chuyển sang kiểm tra ở Gold | Số liệu tầng 4 đo trên run 20261031_112520_812384, trước khi sửa. Đã sửa ở run 20261213_022504_307584: (1) nhãn đầu giá trị hãng ("hãng sản xuất:", "hãng, nước chủ sở hữu"); (2) gộp sót hãng (alias `poly medicure limidted`, chữ İ; hai cách ghi IVF Prime tên đầy đủ/viết tắt vẫn khác key); (3) xuất xứ "nước/nước khác" (170 dòng chuyển sang multiple_candidates). Chưa sửa: (4) model là dòng sản phẩm/thương hiệu gộp nhiều sản phẩm (ví dụ ECO) → kiểm ở Tầng 3 tại Gold. Chưa đo lại độ chính xác trên Silver mới | `reports/accuracy_sample_v1/sample_to_review.csv` (cột `ghi_chu`); `docs/data_rules.md` | 2026-12-13 |

## Khảo sát giá

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| suspected_total 166 dòng (0,0422% dòng đánh giá); price_outlier 260 dòng (0,0661%) | Quần thể 597.548 dòng (identified, quantity > 1, giá > 0); chỉ nhóm comparison_key có >= 3 dòng (42.521 nhóm, 393.192 dòng được đánh giá). Đo trên Silver run 26/10, trước các đợt sửa quy tắc sau đó; Gold tính lại theo quy tắc bên dưới | `reports/survey_price_reg/summary.json`; `REPORT.md` | 2026-10-30 |
| Gold: price_outlier khi giá/trung vị >= 10 hoặc <= 0,1; suspected_total khi thêm quantity >= 3 và sai lệch giữa giá/trung vị và quantity <= 10% | Quyết định của chủ dự án (31/10), chưa triển khai: không tự sửa giá; dòng gắn cờ bị loại khỏi thống kê giá mặc định; báo cáo dùng trung vị. Gold nên so sánh giá theo `price_per_base_unit` | `docs/project_context.md` (Quyết định đã chốt); `docs/data_rules.md` | 2026-10-31 |

<!-- BAT_DAU_MOC_1312 -->

## Mốc 13/12: Gold và lượt chốt

Mốc cuối của báo cáo: Silver run `20261213_022504_307584` (1.041.138 dòng; `published_date` lớn nhất 2026-12-11; ngày dữ liệu trong `etl.etl_run_log` 2026-12-12 chỉ là dữ kiện của nhật ký; mốc báo cáo từ 19/12 là 2026-12-11 ở mọi nơi), Gold lượt tự động `20261213_021701` (reconcile `passed_swapped`, 46/46 điều kiện đạt). Xác nhận chi tiết: `reports/chot_1312/moc_1312.md`.

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 1.041.138 | Số dòng fact Gold (bằng số dòng Silver) | `gold.fact_trung_thau`; `reports/gold_load/reconcile_20261213_023011.json` | 2026-12-13 |
| 214.214 | Số sản phẩm so sánh (`dim_san_pham`, trừ dòng -1) | `gold.dim_san_pham` | 2026-12-13 |
| dim_thoi_gian 1.412; dim_don_vi_mua 1.913; dim_hang 20.319; dim_nhom_hang 21; dim_xuat_xu 78; dim_nha_thau 2.748; dim_tinh 37; dim_loai_hang 173; dim_san_pham 214.215 | Số dòng mỗi bảng chiều (gồm dòng -1) | reconcile `info.rows_per_dimension` | 2026-12-13 |
| 172 loại hàng có sản phẩm; 431 dòng thống kê loại hàng; 8 cặp khoảng giá chưa đồng nhất; 204 cặp đơn vị đóng gói | Loại hàng v7 và luật bao bì | reconcile `loai_hang` | 2026-12-13 |
| none 480.344, price_outlier 764, suspected_total 69, no_group 197.260, not_evaluated 362.701 | Cờ giá (`price_flag`); dòng sạch = none = 46,1% | reconcile `price_flag_counts` | 2026-12-13 |
| 17,89% | Dòng identified có loại hàng (121.496 / 679.255) | `gold.fact_trung_thau` join `dim_san_pham` | 2026-12-13 |
| 19 phút 15 giây (crawl 480 s, Silver 307 s, Gold 365 s) | Thời gian lượt tự động 13/12 02:17:01 → 02:36:16 | `logs/pipeline_20261213_021701.log` | 2026-12-13 |

## Đổi so với mốc 28/11

Dùng để thay số tô vàng (`[CẬP NHẬT 13/12]`) trong `docs/bao_cao/khung_*.md`. Cột "Mốc 28/11" chép từ file ghi ở cột nguồn; cột "Mốc 13/12" do `reports/chot_1312/doi_so_voi_2811.py` tính. Số dòng ghi "KHÔNG so được" thì định nghĩa cũ không tái dựng được.

| Nhóm | Chỉ số | Mốc 28/11 | Nguồn số cũ | Mốc 13/12 | Đổi (số đầu tiên của ô) | Cách đếm / ghi chú |
|---|---|---|---|---|---|---|
| Quy mô | Số dòng (fact Gold = Silver) | 1.031.433 | khung_chuong_1 dòng 18; thay_doi_v2_0512.md (v2, 28/11) | 1.041.138 | +0.9% | `gold.fact_trung_thau` count(*); bằng Silver run 20261213_022504_307584 |
| Quy mô | Đơn vị mua | 1.905 | thay_doi_v2_0512.md (v2, 28/11) | 1.912 | +0.4% | Silver count(distinct buyer_code) |
| Quy mô | Nhà thầu | 2.741 | thay_doi_v2_0512.md (v2, 28/11) | 2.747 | +0.2% | Gold count(distinct contractor_key) với contractor_key <> -1 (chưa kiểm cách đếm 28/11; dim_nha_thau có 2.748 dòng gồm dòng -1) |
| Quy mô | Tệp Silver | 188 | khung_chuong_2 dòng 48 | 190 | +1.1% | reconcile_20261213_023011.json silver_files_total |
| Quy mô | Ngày dữ liệu mới nhất | 28/11/2026 | khung_chuong_1 dòng 18 | 11/12/2026 (published_date lớn nhất); 12/12/2026 (etl.etl_run_log.latest_data_date) | — | Silver max(published_date); log ghi ngày kết thúc cửa sổ crawl |
| Quy mô | Sản phẩm so sánh (comparison_key identified) | 212.599 | khung_mo_dau dòng 51 | 214.214 | +0.8% | Gold dim_san_pham (product_key <> -1) = Silver count(distinct comparison_key) 214.214 |
| Định danh | Dòng identified / toàn kỳ | 64,95% | thay_doi_v2_0512.md (v2, 28/11) | 65,24% | +0.29 điểm | 679.255 / 1.041.138 |
| Định danh | Dòng chưa định danh (product_key = -1) | 361.501 | khung_chuong_2 dòng 20 | 361.883 | +0.1% | Gold fact product_key = -1 (= 1.041.138 - 679.255) |
| Định danh | Identified năm 2024 (Bảng 1.6) | 52,12% | thay_doi_v2_0512.md (v2, 28/11) | 52,12% | +0.00 điểm | reports/yearly_coverage/yearly_coverage.csv |
| Định danh | Identified năm 2025 (Bảng 1.6) | 91,79% | thay_doi_v2_0512.md (v2, 28/11) | 91,79% | +0.00 điểm | reports/yearly_coverage/yearly_coverage.csv |
| Định danh | Identified năm 2026 (Bảng 1.6) | 92,65% | thay_doi_v2_0512.md (v2, 28/11) | 92,77% | +0.12 điểm | reports/yearly_coverage/yearly_coverage.csv |
| Quy mô | Năm 2026: dòng / đơn vị mua / xuất xứ chuẩn hóa | 250.814 / 1.090 / 96,28% | thay_doi_v2_0512.md (v2, 28/11) | 260.519 / 1.114 / 96,36% | — | reports/yearly_coverage/yearly_coverage.csv (2026 đến 11/12) |
| Quy mô | Toàn kỳ: xuất xứ chuẩn hóa | 81,74% | thay_doi_v2_0512.md (v2, 28/11) | 81,9% | +0.16 điểm | reports/yearly_coverage/yearly_coverage.csv, hàng TOÀN KỲ |
| Nhóm hàng | Cấp 1: Hóa chất, sinh phẩm xét nghiệm | 35,84% | thay_doi_v2_0512.md (v2, 28/11) (Silver) | 35,78% | -0.06 điểm | Silver product_group_l1 / số dòng |
| Nhóm hàng | Cấp 1: Vật tư y tế | 33,08% | thay_doi_v2_0512.md (v2, 28/11) (Silver) | 33,15% | +0.07 điểm | Silver product_group_l1 / số dòng |
| Nhóm hàng | Cấp 1: Vật tư, vật phẩm khác | 27,37% | thay_doi_v2_0512.md (v2, 28/11) (Silver) | 27,36% | -0.01 điểm | Silver product_group_l1 / số dòng |
| Nhóm hàng | Cấp 1: Máy, thiết bị y tế | 3,71% | thay_doi_v2_0512.md (v2, 28/11) (Silver) | 3,71% | +0.00 điểm | Silver product_group_l1 / số dòng |
| Giới hạn nguồn | Thiếu cả hãng và model | 29,23% | thay_doi_v2_0512.md (v2, 28/11) | 28,96% (301.497 dòng) | — | Silver manufacturer_status='empty' và model_status='empty' |
| Giới hạn nguồn | Số lưu hành không rỗng | 5,94% | thay_doi_v2_0512.md (v2, 28/11) | 5,98% | +0.04 điểm | registration_number_raw không rỗng |
| Giới hạn nguồn | Chủng loại (category_raw) không rỗng | 3,00% | thay_doi_v2_0512.md (v2, 28/11) | 2,97% | -0.03 điểm | category_raw không rỗng (định nghĩa suy ra; trên Silver 23/11 cho 2,99%) |
| Giới hạn nguồn | Mã HS hợp lệ | 44,98% | thay_doi_v2_0512.md (v2, 28/11) | 44,85% | -0.13 điểm | reports/hs_survey/summary.json |
| Định danh | Cách ghi hãng (giá trị hãng sau làm sạch) | 44.592 | thay_doi_v2_0512.md (v2, 28/11) | 44.902 | +0.7% | Silver count(distinct manufacturer) |
| Định danh | Khóa hãng (accepted) | 20.186 (23/11) | khung_chuong_1 dòng 201 | 20.318 | — | Silver count(distinct manufacturer_key) với accepted; Gold dim_hang 20.319 dòng gồm dòng -1 |
| Định danh | Model 'KR': cách ghi hãng → khóa hãng | 76 → 3 (23/11) | khung_chuong_1 dòng 201 | 76 → 3 | — | Silver, model_match_key = 'kr' |
| Định danh | Model nhiều mã (trên dòng identified) | 10,53% | thay_doi_v2_0512.md (v2, 28/11) | 10,54% | +0.01 điểm | model_nhieu_ma và identified / identified (định nghĩa suy ra; trên Silver 23/11 cho 10,57%) |
| Định danh | Dòng thuộc cặp (hãng, model) có nhiều đơn vị | 52,71% | thay_doi_v2_0512.md (v2, 28/11) | 52,72% | +0.01 điểm | reports/key_strictness/summary.json `pct_dong_identified` |
| Chuẩn hóa | Xuất xứ dạng dài chưa tự gán | 100.219 | thay_doi_v2_0512.md (v2, 28/11) | 100.220 | +0.0% | origin_status = needs_review, origin_reason 'Có ứng viên nhưng cấu trúc chưa đủ điều kiện tự gán' (khớp: Silver 23/11 cho 100.199) |
| Chuẩn hóa | Tên ngắt nhiều dòng | 6.919 | thay_doi_v2_0512.md (v2, 28/11) | 6.919 | +0.0% | equipment_name_raw chứa xuống dòng (khớp đúng: Silver 23/11 cũng cho 6.919) |
| Chuẩn hóa | 300 tên phổ biến nhất: phủ số dòng | 8,77% | thay_doi_v2_0512.md (v2, 28/11) | 8,75% | -0.02 điểm | top 300 `equipment_name` / số dòng (Silver 23/11 cho 8,76%) |
| Chuẩn hóa | Số tên khác nhau (equipment_name) | 367.023 | thay_doi_v2_0512.md (v2, 28/11) | 368.943 | +0.5% | count(distinct equipment_name) |
| Chuẩn hóa | Khối lượng ≥ 1 triệu | 2.266 | thay_doi_v2_0512.md (v2, 28/11) | 2.336 (KHÔNG so được) | — | quantity ≥ 1.000.000 trên Silver; định nghĩa 28/11 không tái dựng được (Silver 23/11 cho 2.313, lớn hơn 2.266 của 28/11) |
| Giá | Cờ none | 472.164 | khung_chuong_2 dòng 111 (Gold 29/11) | 480.344 | +1.7% | reconcile price_flag_counts |
| Giá | Cờ price_outlier | 756 | khung_chuong_2 dòng 111 | 764 | +1.1% | reconcile price_flag_counts |
| Giá | Cờ suspected_total | 70 | khung_chuong_2 dòng 111 | 69 | -1.4% | reconcile price_flag_counts |
| Giá | Cờ no_group | 196.126 | khung_chuong_2 dòng 111 | 197.260 | +0.6% | reconcile price_flag_counts |
| Giá | Cờ not_evaluated | 362.317 | khung_chuong_2 dòng 111 | 362.701 | +0.1% | reconcile price_flag_counts |
| Giá | Dòng sạch (none) / toàn bộ | 45,8% | khung_chuong_2 dòng 111 | 46,1% | +0.30 điểm | 480.344 / 1.041.138 |
| Loại hàng | Số loại hàng có sản phẩm | 176 (v6, Gold 29/11 là v5) | khung_mo_dau dòng 173 | 172 | — | Gold: count(distinct loai_hang_key <> -1) của sản phẩm có trong fact (v7 + luật bao bì) |
| Loại hàng | Phủ loại hàng / dòng identified | 18,07% (v6, đo trên Silver 23/11) | khung_mo_dau dòng 173 | 17,89% | — | Gold: 121.496 dòng fact có loại hàng / 679.255 dòng identified (mẫu số khác v6 vì Silver khác; v7 đo 17,85% trên Silver 06/12) |
| Loại hàng | Sản phẩm bị luật lệch giá loại | — | REPORT_v7 (161 sản phẩm, trước luật bao bì) | 123 sản phẩm / 31 loại hàng | — | reconcile `loai_hang_lech_gia`; 38 sản phẩm được giữ nhờ bỏ qua đơn vị bao bì |
| Vận hành | Thời gian lượt tự động | 18 phút 21 giây (29/11: crawl 494 s, Silver 307 s, Gold 298 s) | khung_mo_dau dòng 55 | 19 phút 15 giây (13/12: crawl 480 s, Silver 307 s, Gold 365 s) | — | logs/pipeline_20261213_021701.log; etl.etl_run_log 02:17:01 → 02:36:16 |
| Kiểm thử 20 | Trả lời được theo loại hàng | 19/20 | khung_mo_dau dòng 54 | 19/20 (mặt hàng 20 không có loại hàng theo đơn vị này) | — | REPORT_kiem_thu_20.md; so_sanh_moc_1312.md |
| Kiểm thử 20 | Cách A: số dòng cho 20 từ khóa; khác đơn vị | 9.657; 63,4% (6.118) | khung_chuong_1 dòng 172 | 9.661; 63,8% (6.166) | — | REPORT_kiem_thu_20.md; so_sanh_moc_1312.md |
| Kiểm thử 20 | Tỷ số trung vị A/B: trung vị; khoảng | 1,6; 0,32 → 8.500 | khung_chuong_1 dòng 172 | 1,52; 0,32 → 8.587 | — | REPORT_kiem_thu_20.md; so_sanh_moc_1312.md |
| Kiểm thử 20 | Cholesterol: A dòng / trung vị A; B dòng sạch / trung vị B | 2.300 / 992.500 đ; 161 / 5.240 | khung_mo_dau dòng 94 | 2.312 / 1.162.003 đ; 159 / 5.240 | — | kiem_thu_20_ketqua.csv (mốc 11/12/2026) |
| Phân tích mô tả | Độ phân tán P75/P25 theo cặp (loại hàng, đơn vị gốc) | 1,65 (308 cặp; P25–P75 1,35–2,28) | khung_chuong_2 dòng 117 | 1,67 (306 cặp; 1,35–2,34) | — | reports/tong_quan/REPORT.md mục "Kết quả mốc 13/12" (T4.2) |
| Phân tích mô tả | Độ phân tán P75/P25 theo sản phẩm | 1,07 (11.683 sản phẩm) | khung_chuong_2 dòng 117 | 1,07 (11.873 sản phẩm; 1,00–1,21) | — | T4.3 |
| Phân tích mô tả | Top 10 dòng lớn nhất / tổng giá trị (cả dòng chưa kiểm giá) | 88,64% | reports/tong_quan/REPORT.md mục 1 | 88,5% | -0.14 điểm | T0.2; không trích số này làm giá trị thị trường |
| Phân tích mô tả | Giá trị ước tính trên dòng đã kiểm giá (price_flag = none) | — | reports/tong_quan (quy tắc 05/12) | 115.366,9 tỷ đồng (480.343 dòng) | — | truy vấn trong so_sanh_moc_1312.py |

<!-- KET_THUC_MOC_1312 -->
