# Số liệu dùng trong báo cáo đồ án (report_facts)

Sinh bởi `reports/silver_final/build_report_facts.py` ngày 2026-10-31 từ Silver run `20261031_222552_210629` (so sánh với run `20261031_112520_812384`, thư mục `data/silver/equipments_backup_20261031_pre_final`). **Không sửa tay**: mọi mục (kể cả theo năm, mã HS, độ gắt key, nhóm hàng, kiểm chứng quy đổi) do script này tự sinh; script chạy lại các script đo chỉ đọc trên Silver mới.
**Phải chạy lại sau mỗi lần chạy lại Silver.** Các dòng ghi ngày cũ là số từ báo cáo đã lưu (Bronze, khảo sát giá, kiểm tra thủ công).
Quy ước: số kiểu Việt (dấu chấm ngăn nghìn, dấu phẩy thập phân). Coverage ≠ accuracy: số định danh, xuất xứ, nhóm hàng chưa được kiểm chứng độ chính xác bằng lấy mẫu trừ khi có mục "Độ chính xác (soát tay)".

## Quy mô

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 1.001.706 | Số dòng Silver thiết bị (mỗi dòng = một dòng hàng hóa của một gói thầu) | `reports/silver/equipment_run_20261031_222552_210629.json`; `data/silver/equipments/` | 2026-10-31 |
| 1.001.706 (run trước) | Số dòng Silver run trước lần chạy cuối (đối chiếu: không đổi) | `reports/silver/equipment_run_20261031_112520_812384.json` | 2026-10-31 |
| 1.001.706 | Số dòng Bronze thiết bị (183 file JSONL, 0 dòng lỗi JSON) | `reports/bronze_price_fields/check_price_fields_output.json` | 2026-10-26 |
| 183 chunk (176 chunk có dữ liệu) | Số chunk đã xử lý (1 file Parquet = 1 file Bronze, khoảng 1 tuần); các chunk còn lại không có dòng nào | `reports/silver/equipment_run_20261031_222552_210629.json` | 2026-10-31 |
| 2023-01-31 → 2026-10-17 | Giai đoạn theo `published_date` (ngày đăng kết quả lựa chọn nhà thầu); chunk Bronze 2023-01-25_2023-01-31 → 2026-10-17_2026-10-24. Năm 2026 chưa đủ năm | `data/silver/equipments/` (run 20261031_222552_210629) | 2026-10-31 |
| 1.890 | Số chủ đầu tư/bên mời thầu khác nhau (`buyer_code` = `maCdt`) trong Silver thiết bị | `data/silver/equipments/` (run 20261031_222552_210629); đối chiếu `reports/contracts_equipment_coverage/summary.json` | 2026-10-31 |

## Theo năm (published_date)

Nguồn: `reports/yearly_coverage/yearly_coverage.csv` (script `reports/yearly_coverage/yearly_coverage.py`, run 20261031_222552_210629). Năm = năm của `published_date`. **Năm 2026 chưa đủ năm: dữ liệu đến 2026-10-17.** Hàng "2023-08..2024-01" chồng lên các năm. "Mặt hàng" = `equipment_name` khác nhau, chưa gộp biến thể. comparison_key chỉ có ở dòng identified; donGia > 0 tính trên tổng dòng.

| Giai đoạn | Số dòng | Đơn vị mua (maCdt) | Mặt hàng | comparison_key | donGia > 0 | identified | Xuất xứ chuẩn hóa | Đơn vị chuẩn hóa | Ngày đăng min → max |
|---|---|---|---|---|---|---|---|---|---|
| 2023 | 175.880 | 1.185 | 98.716 | 0 | 99,9% | 0,0% | 48,23% | 97,92% | 2023-01-31 → 2023-12-31 |
| 2024 | 296.215 | 1.390 | 163.885 | 81.185 | 99,88% | 52,16% | 74,2% | 98,27% | 2024-01-01 → 2024-12-31 |
| 2025 | 308.524 | 1.288 | 165.802 | 123.891 | 99,78% | 91,83% | 96,26% | 98,09% | 2025-01-01 → 2025-12-31 |
| 2026 | 221.087 | 1.028 | 126.167 | 94.466 | 99,84% | 92,73% | 96,37% | 98,11% | 2026-01-01 → 2026-10-17 |
| 2023-08..2024-01 (gộp, chồng lên các năm) | 161.567 | 1.152 | 92.939 | 296 | 99,89% | 0,19% | 48,79% | 97,94% | 2023-08-01 → 2024-01-31 |
| TOÀN KỲ | 1.001.706 | 1.890 | 359.595 | 222.665 | 99,84% | 64,18% | 81,33% | 98,12% | 2023-01-31 → 2026-10-17 |

Tổng số đơn vị mua toàn kỳ: **1.890** (một đơn vị xuất hiện nhiều năm nên số theo năm không cộng được). 1 dòng thiếu `maCdt`; 409 dòng thiếu tên thiết bị. Cả năm 2023 không có dòng identified vì hãng/model vắng ở nguồn (xem "Giới hạn nguồn").

## Mã HS (maHs)

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 451.500 / 1.001.706 = 45,07% | Dòng có maHs hợp lệ (đúng cấu trúc 4/6/8/10 chữ số, đuôi `x`, chương 01–97; chưa đối chiếu biểu thuế); theo năm: 2023 47,22%; 2024 51,29%; 2025 44,5%; 2026 35,83% | `reports/hs_survey/summary.json`; `1a`–`1h` | 2026-10-31 |
| 548 hs4; top 30 hs4 = 97,53% dòng hợp lệ | Phân bố nhóm 4 số | `reports/hs_survey/2b_top30_hs4.csv` | 2026-10-31 |
| 19.929 / 22.023 = 90,49% | Tỷ lệ comparison_key có ≥ 3 dòng có maHs hợp lệ mà mọi dòng cùng hs4 (key theo model_loose) | `reports/hs_survey/summary.json`; `3b_*.csv` | 2026-10-31 |
| 550.206 dòng (54,93%) thiếu maHs hợp lệ | Phần cần bổ sung nếu muốn gán nhóm hàng cho mọi dòng bằng HS | `reports/hs_survey/4_*.csv` | 2026-10-31 |

## Chất lượng chuẩn hóa

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 98,1158% (trước: 98,1158%) | Độ phủ đơn vị = (accepted + mapped + package_parsed + auto_corrected) / tổng dòng | `reports/silver/equipment_run_20261031_222552_210629.json`; `reports/silver/equipment_run_20261031_112520_812384.json` | 2026-10-31 |
| accepted 951.852, mapped 27.286, unmapped 17.551, package_parsed 3.641, needs_review 751, missing 453, invalid 119, auto_corrected 53 | Phân bố `unit_status` (run mới) | `reports/silver/equipment_run_20261031_222552_210629.json` | 2026-10-31 |
| 81,3281% (trước: 81,3444%) | Độ phủ xuất xứ = (accepted + mapped + auto_corrected + extracted_single) / tổng dòng. Coverage ≠ accuracy: extracted_single là suy luận cấu trúc, chưa xác minh với hồ sơ | `reports/silver/equipment_run_20261031_222552_210629.json`; `reports/silver/equipment_run_20261031_112520_812384.json` | 2026-10-31 |
| accepted 588.571, extracted_single 151.276, needs_review 150.877, mapped 73.759, unmapped 16.641, multiple_candidates 13.814, scoped_origin 5.365, auto_corrected 1.062, missing 341 | Phân bố `origin_status` (run mới) | `reports/silver/equipment_run_20261031_222552_210629.json` | 2026-10-31 |
| accepted 588.571, extracted_single 151.440, needs_review 150.877, mapped 73.759, unmapped 16.641, multiple_candidates 13.650, scoped_origin 5.365, auto_corrected 1.062, missing 341 | Phân bố `origin_status` (run trước) | `reports/silver/equipment_run_20261031_112520_812384.json` | 2026-10-31 |
| 3.641 (trước: 3.641) | Số dòng `packaging_status = parsed` (quy cách trong donViTinh được tách: package, số lượng, đơn vị chứa) | `reports/silver/equipment_run_20261031_222552_210629.json` | 2026-10-31 |
| 170 dòng đổi `origin_status` (nhãn xuất xứ có "/ nước khác" → multiple_candidates); 0 dòng đổi `unit_status` | Số dòng đổi so với run trước lần chạy cuối; chi tiết từng cột ở mục "Lần chạy cuối" | `reports/silver_final/reconcile.json`; `reports/silver_final/measure_1e_origin.py` | 2026-10-31 |

## Định danh

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 43.462 giá trị hãng → 21.431 `manufacturer_key` accepted (trước lần chạy cuối: 43.463 → 23.478) | Số giá trị hãng khác nhau (cột `manufacturer` đã làm sạch) và số khóa hãng chuẩn hóa còn lại (chỉ trạng thái accepted); lần chạy cuối bỏ nhãn đầu giá trị, lấy phần trước "chủ sở hữu", sửa chữ İ, thêm alias poly medicure | `data/silver/equipments/` (run 20261031_222552_210629) | 2026-10-31 |
| 144 alias | Số alias hãng đã duyệt trong `config/manufacturer_aliases.json` (115 cụm Union-Find: 136 alias cụm + 5 alias tay + 2 alias cũ + các alias sửa tay; +1 `poly medicure limidted` ngày 31/10) | `config/manufacturer_aliases.json`; `reports/identity_profile/union_find_output.txt` | 2026-10-31 |
| identified 642.858 (64,18%), unidentified 326.510 (32,60%), pending 32.338 (3,23%) | Phân bố `identity_tier` (run mới): identified = hãng accepted + model present (model_loose khác rỗng) + đơn vị accepted/mapped/package_parsed | `reports/silver/equipment_run_20261031_222552_210629.json` | 2026-10-31 |
| identified 643.152 (64,21%), unidentified 326.216 (32,57%), pending 32.338 (3,23%) | Phân bố `identity_tier` (run trước lần chạy cuối) | `reports/silver/equipment_run_20261031_112520_812384.json` | 2026-10-31 |
| 222.665 (trước: 238.761); từ 2 dòng trở lên: 77.988 (trước: 78.098) | Số `comparison_key` khác nhau = `manufacturer_key\|model_loose\|unit_compare` (chỉ dòng identified); model_loose = model_match_key chỉ giữ chữ/số | `data/silver/equipments/` (run 20261031_222552_210629) | 2026-10-31 |
| accepted 665.598, empty 301.542, needs_review 24.475, country_only 10.091 \| model: present 687.524, empty 303.312, placeholder 10.870 | Phân bố `manufacturer_status` và `model_status` (run mới) | `reports/silver/equipment_run_20261031_222552_210629.json` | 2026-10-31 |
| accepted 665.598, empty 301.542, needs_review 24.475, country_only 10.091 \| model: present 687.524, empty 303.312, placeholder 10.870 | Phân bố `manufacturer_status` và `model_status` (run trước) | `reports/silver/equipment_run_20261031_112520_812384.json` | 2026-10-31 |
| 316 dòng | Dòng model_status = present nhưng model_loose rỗng (model chỉ gồm dấu câu): không identified, không có comparison_key (khác placeholder `-`, `.`) | `data/silver/equipments/` (run 20261031_222552_210629) | 2026-10-31 |

## Định danh — case study KR

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 76 cách ghi hãng thô → 3 khóa hãng → 5 comparison_key (run trước: 3 khóa hãng → 5 comparison_key) | Model `kr` (kẹp rốn): số giá trị `manufacturer_raw` khác nhau → khóa hãng accepted → comparison_key. Các khóa hãng = các công ty khác nhau, không tự gộp | `data/silver/equipments/` (run 20261031_222552_210629); run trước `reports/silver/equipment_run_20261031_112520_812384.json` | 2026-10-31 |
| `nhựa y tế việt nam\|kr\|cái` 350; `nhựa y tế sài gòn\|kr\|cái` 27; `tanaphar\|kr\|cái` 2; `nhựa y tế việt nam\|kr\|bộ` 2; `nhựa y tế việt nam\|kr\|cây` 1 | comparison_key của model kr (số dòng), run mới | `data/silver/equipments/` (run 20261031_222552_210629) | 2026-10-31 |
| `nhựa y tế việt nam\|kr\|cái` 350; `nhựa y tế sài gòn\|kr\|cái` 27; `tanaphar\|kr\|cái` 2; `nhựa y tế việt nam\|kr\|bộ` 2; `nhựa y tế việt nam\|kr\|cây` 1 | comparison_key của model kr ở run trước | `reports/silver/equipment_run_20261031_112520_812384.json` | 2026-10-31 |

## Độ gắt của comparison_key

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 1 dòng: 64,98% key / 22,51% dòng; 2 dòng: 14,21% key / 9,85% dòng; 3–4: 9,41% / 10,96%; 5–9: 6,56% / 14,62%; ≥10: 4,84% / 42,07% | Phân bố số dòng identified trên mỗi comparison_key (toàn kỳ, 222.665 key, 642.858 dòng identified); theo năm xem CSV | `reports/key_strictness/1_phan_bo_dong_moi_key.csv`; `summary.json` | 2026-10-31 |
| 1 dòng: 67,29% key / 24,98% dòng; ≥10: 4,31% key / 39,83% dòng (238.761 key) | Cùng phép đo ở run trước lần chạy cuối (key dùng model_match_key, chưa nới dấu câu) | `reports/key_strictness/summary_20261031_112520_812384.json` | 2026-10-31 |
| 134.113 dòng (20,86%); trong key 1 dòng: 35,14% (phần còn lại: 19,18%) | Dòng identified có model dạng danh sách/khoảng (`,` `;` `/` " đến " `xx` hoặc ≥ 2 token có chữ số) và tỷ lệ nằm trong key 1 dòng; hạn chế: xử lý tiếp ở Gold | `reports/key_strictness/2a_model_dang_danh_sach.csv` | 2026-10-31 |
| 0 key gộp thêm khi nới dấu câu một lần nữa (kỳ vọng 0 sau khi comparison_key đã dùng model_loose) | Kiểm chứng: số key còn gộp được khi bỏ mọi ký tự không phải chữ/số của model_match_key trong cùng hãng + unit_compare | `reports/key_strictness/summary.json` | 2026-10-31 |
| 14.853 key gộp thêm; 16.974 dòng (2,64% identified) chuyển từ key 1–2 dòng sang ≥3 dòng; trung vị tỷ lệ giá giữa 2 model gộp: 1,053 | Đo mô phỏng nới dấu câu trên Silver trước lần chạy cuối (cơ sở quyết định áp model_loose) | `reports/key_strictness/summary_20261031_112520_812384.json` | 2026-10-31 |
| 28.039 nhóm (hãng, model), 352.505 dòng (54,83% identified) | Cùng (manufacturer_key, model_match_key) nhưng nhiều unit_compare: dòng "hộp" không ghi quy cách không quy đổi được (quy cách trong cauHinh là v2) | `reports/key_strictness/4_top20_to_hop_don_vi.csv` | 2026-10-31 |

## Giá quy đổi đơn vị gốc

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 981.375 / 1.001.706 = 97,97% dòng có `price_per_base_unit` | Dòng có đơn vị chuẩn hóa (accepted/mapped/package_parsed) và donGia > 0: price_per_base_unit = donGia / base_factor (làm tròn rõ ràng 15 chữ số thập phân) | `data/silver/equipments/` (run 20261031_222552_210629) | 2026-10-31 |
| 642.064 dòng identified có giá quy đổi (99,88% identified); 25.376 dòng có base_factor > 1 | Phạm vi dùng được cho so sánh giá theo đơn vị gốc | `data/silver/equipments/` (run 20261031_222552_210629) | 2026-10-31 |
| cái 330.582, hộp 172.889, ml 108.304, test 75.101, bộ 56.347, lọ 34.382, cuộn 24.873, sợi 19.257 | Phân bố `base_unit` (8 giá trị nhiều nhất) | `data/silver/equipments/` (run 20261031_222552_210629) | 2026-10-31 |
| 246 dòng bị làm tròn (phép chia không chính xác trong 15 chữ số thập phân) | Làm tròn ROUND_HALF_EVEN về 15 chữ số, đếm tường minh trong báo cáo lượt chạy | `reports/silver/equipment_run_20261031_222552_210629.json` | 2026-10-31 |
| trung vị (giá dòng quy cách / giá dòng đơn vị nội dung) / amount = 1,0 trên 894 nhóm | Bằng chứng donGia của dòng quy cách là giá cả bao (xem mục kiểm chứng quy đổi) | `reports/package_base_check/summary.json` | 2026-10-31 |

## Nhóm hàng

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| Hóa chất, sinh phẩm xét nghiệm 346.695 (34,61%), Vật tư y tế 314.258 (31,37%), Vật tư, vật phẩm khác 307.717 (30,72%), Máy, thiết bị y tế 33.036 (3,30%) | Phân bố `product_group_l1` (HS quyết định cấp 1; khung theo `config/product_group_rules.json`) | `data/silver/equipments/` (run 20261031_222552_210629); `reports/silver/equipment_run_20261031_222552_210629.json` | 2026-10-31 |
| Hóa chất, sinh phẩm xét nghiệm / Hóa chất, sinh phẩm xét nghiệm: 346.695 (34,61%); Vật tư, vật phẩm khác / Chưa phân loại: 192.416 (19,21%); Vật tư y tế / N07: 83.255 (8,31%); Vật tư y tế / N03: 59.245 (5,91%); Vật tư y tế / N05: 39.539 (3,95%); Vật tư y tế / N04: 38.169 (3,81%); Máy, thiết bị y tế / Máy, thiết bị y tế: 33.036 (3,30%); Vật tư y tế / N06: 31.697 (3,16%); Vật tư y tế / N02: 30.923 (3,09%); Vật tư, vật phẩm khác / Vật tư phòng xét nghiệm: 28.451 (2,84%); Vật tư, vật phẩm khác / Dung dịch rửa máy, khử khuẩn dụng cụ: 27.166 (2,71%); Vật tư y tế / N01: 18.135 (1,81%); Vật tư, vật phẩm khác / Linh kiện, phụ kiện máy: 16.612 (1,66%); Vật tư, vật phẩm khác / Dụng cụ phẫu thuật, thủ thuật: 16.429 (1,64%); Vật tư, vật phẩm khác / Phim, giấy in: 13.645 (1,36%); Vật tư y tế / N08: 12.964 (1,29%); Vật tư, vật phẩm khác / Đồ vải, trang phục: 7.049 (0,70%); Vật tư, vật phẩm khác / Khác: 4.642 (0,46%); Vật tư, vật phẩm khác / Khí y tế: 1.307 (0,13%); Vật tư y tế / N09: 331 (0,03%) | Phân bố cấp 2 (`product_group_l2`): N01–N09 theo Phụ lục 01 TT 04/2017/TT-BYT (hợp nhất 14/VBHN-BYT 2025) | `data/silver/equipments/` (run 20261031_222552_210629) | 2026-10-31 |
| keyword 445.466 (44,47%), hs 310.433 (30,99%), unclassified 192.416 (19,21%), key_majority 53.391 (5,33%) | Nguồn gán (`product_group_source`): hs = maHs hợp lệ thuộc mã chắc chắn; keyword = từ khóa trên tên; key_majority = nhóm đa số ≥ 60% trong comparison_key (key ≥ 2 dòng đã gán); unclassified = Chưa phân loại | `data/silver/equipments/` (run 20261031_222552_210629) | 2026-10-31 |
| 2023: 24,23%; 2024: 19,91%; 2025: 17,21%; 2026: 17,07% | Tỷ lệ Chưa phân loại theo năm `published_date` | `data/silver/equipments/` (run 20261031_222552_210629) | 2026-10-31 |
| trên 310.433 dòng gán theo HS: từ khóa khớp 72,53%; trong số khớp, trùng cấp 1 94,94%, trùng cấp 2 94,25% | Độ nhất quán HS ↔ từ khóa (không phải độ chính xác); tính lại bằng cùng module trên Silver mới | `reports/product_group_sim/v2/summary.json` | 2026-10-31 |
| 0 dòng lệch giữa mô phỏng và cột Silver | Kiểm tra: chạy lại module nhóm hàng trên Silver mới phải trùng cột product_group_* đã ghi | `reports/product_group_sim/v2/summary.json` | 2026-10-31 |
| 19/20 mục có mức thanh toán BHYT khớp dữ liệu (14.544 dòng khác nhau, bản mô phỏng 31/10); 279/351 mục Phụ lục 01 có ≥ 1 dòng khớp từ khóa đầu mục | Chỉ đếm, ứng viên cho phần mở rộng (so sánh giá với mức thanh toán BHYT) | `reports/product_group_sim/REPORT.md` (mục 5) | 2026-10-31 |

## Kiểm chứng quy đổi quy cách

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 894 nhóm (hãng, model) có cả dòng quy cách và dòng đơn vị nội dung; trung vị tỷ lệ/amount 1,0 (p25 0,957, p75 1,053) | Tỷ lệ = trung vị giá dòng package_parsed / trung vị giá dòng có unit_standard = content_unit; ≈ amount nghĩa là donGia dòng quy cách là giá cả bao | `reports/package_base_check/summary.json`; `REPORT.md` | 2026-10-31 |
| 49 nhóm có ≥ 3 dòng mỗi phía, trong đó 49 nhóm khớp mô hình giá cả bao | Nhóm chắc hơn và số nhóm theo mô hình "giá cả bao" | `reports/package_base_check/summary.json` | 2026-10-31 |
| ml~lít: 845 nhóm, tỷ lệ giá trung vị 0,0010; g~kg: 95 nhóm, 0,0010 | Quan hệ quy đổi hệ số 1000 (đo mô phỏng U7, dẫn lại) | `reports/rules_tuning_v1/sim/REPORT_AB.md` | 2026-10-30 |

## Lần chạy cuối so với lần trước

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 1.001.706/1.001.706 dòng cùng `source_id`; cột mới: base_unit, base_factor, price_per_base_unit, model_loose, product_group_l1, product_group_l2, product_group_source | Đối chiếu id và cột mới của lần chạy cuối | `reports/silver_final/reconcile.json` | 2026-10-31 |
| equipment_name 8; model 80; brand 18; manufacturer 3; category 5; origin 12; origin_standard 170; origin_status 170; origin_rule 170; origin_reason 170; manufacturer_key 7.492; manufacturer_rule 1.841; model_match_key 82; comparison_key 337.547; identity_tier 294 | Số dòng đổi giá trị theo từng cột so với run trước (cột không liệt kê = không đổi) | `reports/silver_final/reconcile.json` | 2026-10-31 |
| 48 cột nguồn/làm sạch giữ nguyên hoàn toàn | Gồm 22 cột raw, quantity, unit_price, ngày; kiểm tra tự động | `reports/silver_final/reconcile.json` | 2026-10-31 |

## Giới hạn nguồn

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 99,76% trong 2023-08→2024-01; 16,70% ngoài giai đoạn (301.497 dòng thiếu cả hãng và model = 30,10% tổng) | Dòng có hãng và model cùng rỗng (trường vắng hẳn khỏi JSON nguồn) theo `published_date`; chủ dự án kiểm tra trên web: nguyên nhân do nguồn, không do crawler | `reports/identity_missing/REPORT.md`; đo lại trên `data/silver/equipments/` | 2026-10-31 |
| 2023: 0,0% identified (hãng/model vắng ở nguồn); 2024: 52,16%; 2025: 91,83%; 2026: 92,73% | Tỷ lệ identified theo năm đăng kết quả: câu hỏi giá theo mặt hàng/hãng nên dùng từ giữa 2024 | `reports/yearly_coverage/yearly_coverage.csv` | 2026-10-31 |
| 603.207 chỉ donGia; 396.934 có cả hai (bằng nhau 100%); 1.565 thiếu cả hai; 0 chỉ donGiaDuThau | Bốn tổ hợp có/không của `donGia` và `donGiaDuThau` trong Bronze → dự án chỉ dùng `donGia` | `reports/bronze_price_fields/check_price_fields_output.json` | 2026-10-26 |
| 58.585/1.001.706 = 5,85% | Tỷ lệ dòng có số lưu hành (`soLuuHanh`) không rỗng; 0% trước 2023-09; số dùng chung theo nhà nhập khẩu → không dùng để ghép sản phẩm | `data/silver/equipments/` (run 20261031_222552_210629); `reports/survey_price_reg/REPORT.md` | 2026-10-31 |
| Câu 1: 642.858 dòng identified (giá > 0: 642.064); câu 2, 3: toàn bộ 1.001.706 dòng | Phạm vi dữ liệu theo câu hỏi phân tích: câu 1 chỉ dùng identity_tier = identified; câu 2, 3 dùng toàn giai đoạn | `data/silver/equipments/` (run 20261031_222552_210629) | 2026-10-31 |

## Kiểm tra thủ công

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| 228 cặp: 161 cạnh gộp, 46 đã gộp bởi quy tắc, 21 không gộp; 3 gợi ý fuzzy sai điển hình | Chủ dự án duyệt từng cặp key hãng gợi ý (fuzzy >= 90): 161 cạnh alias, 46 cặp trùng key sau quy tắc, 21 không gộp (16 `f` + 5 ghi đè). Gợi ý sai điển hình: vital~ideal healthcare, asanus~signus, venusa~npa | `reports/identity_profile/alias_candidates_reviewed_v1.csv`; `union_find_output.txt` | 2026-10-25 |
| 115 cụm alias: chủ dự án đã soát tất cả, kể cả 45 cụm gắn cờ, xác nhận đều đúng | Cụm > 5 member hoặc có member khác từ đầu với đích được gắn cờ (45 cụm); chủ dự án đã soát từng cụm, kể cả cụm gắn cờ, và xác nhận đều đúng | `reports/identity_profile/alias_clusters.csv`; xác nhận của chủ dự án | 2026-10-25 |
| 150 dòng mẫu tầng 4 (rút từ run 20261031_112520_812384) + 60 dòng mẫu nhóm hàng (rút từ run 20261031_222552_210629), seed 20261031 | Mẫu phân tầng: 60 identified, 30 alias hãng, 10 O1 + 10 O1b, 20 package_parsed, 20 extracted_single rule cũ; nhóm hàng 20 hs + 25 keyword + 15 key_majority. Kết quả ở mục Độ chính xác | `reports/accuracy_sample_v1/README.md`; `sample_to_review.csv`; `product_group_sample.csv` | 2026-10-31 |
| 5 mẫu lỗi khi soát top key hãng; 5 lỗi từ soát mẫu tầng 4 (BOM, chữ İ, nhãn đầu hãng, alias poly medicure, xuất xứ "nước/nước khác") | Hãng kèm nước; cột hãng chỉ ghi tên nước; viết tắt pháp nhân tiếng Việt; tên viết tắt trong ngoặc (MPV); quan hệ gia công OEM; các sửa lỗi lần chạy cuối — cách xử lý ở `docs/data_rules.md` | `docs/data_rules.md`; `reports/silver_final/` | 2026-10-31 |

## Độ chính xác (soát tay)

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| claude+user 150 | Nguồn đánh giá của file `sample_to_review.csv` (cột `nguon_danh_gia`): `claude` = AI điền, chưa đánh dấu soát; `user+claude` = chủ dự án sửa/bổ sung trực tiếp; `claude+user` = AI điền trước, chủ dự án soát lại toàn bộ (mẫu nhóm hàng: 31/10) | `reports/accuracy_sample_v1/sample_to_review.csv` | 2026-10-31 |
| 95,0% (57/60; KTC Wilson 95% 86,3–98,3%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `A_identified_bat_ky`, cột `hang_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 100,0% (60/60; KTC Wilson 95% 94,0–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `A_identified_bat_ky`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 100,0% (58/58; KTC Wilson 95% 93,8–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `A_identified_bat_ky`, cột `xuat_xu_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 2 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 94,9% (37/39; KTC Wilson 95% 83,1–98,6%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `A_identified_bat_ky`, cột `nhom_dong_nhat`, Đ/(Đ+S); 4 dòng `?` loại khỏi mẫu số, 17 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 100,0% (28/28; KTC Wilson 95% 87,9–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `B_identified_alias_hang`, cột `hang_dung`, Đ/(Đ+S); 2 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 100,0% (30/30; KTC Wilson 95% 88,6–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `B_identified_alias_hang`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 100,0% (30/30; KTC Wilson 95% 88,6–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `B_identified_alias_hang`, cột `xuat_xu_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 100,0% (24/24; KTC Wilson 95% 86,2–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `B_identified_alias_hang`, cột `nhom_dong_nhat`, Đ/(Đ+S); 3 dòng `?` loại khỏi mẫu số, 3 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 100,0% (9/9; KTC Wilson 95% 70,1–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `C1_nhan_xuat_xu_O1`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 1 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 100,0% (8/8; KTC Wilson 95% 67,6–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `C1_nhan_xuat_xu_O1`, cột `xuat_xu_dung`, Đ/(Đ+S); 2 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 100,0% (10/10; KTC Wilson 95% 72,2–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `C2_nhan_xuat_xu_O1b`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 90,0% (9/10; KTC Wilson 95% 59,6–98,2%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `C2_nhan_xuat_xu_O1b`, cột `xuat_xu_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 83,3% (10/12; KTC Wilson 95% 55,2–95,3%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `D_quy_cach_package_parsed`, cột `hang_dung`, Đ/(Đ+S); 2 dòng `?` loại khỏi mẫu số, 6 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 100,0% (20/20; KTC Wilson 95% 83,9–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `D_quy_cach_package_parsed`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 100,0% (16/16; KTC Wilson 95% 80,6–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `D_quy_cach_package_parsed`, cột `xuat_xu_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 4 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 100,0% (2/2; KTC Wilson 95% 34,2–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `D_quy_cach_package_parsed`, cột `nhom_dong_nhat`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 18 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 100,0% (4/4; KTC Wilson 95% 51,0–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `E_extracted_single_rule_cu`, cột `hang_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 16 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 100,0% (20/20; KTC Wilson 95% 83,9–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `E_extracted_single_rule_cu`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 100,0% (20/20; KTC Wilson 95% 83,9–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `E_extracted_single_rule_cu`, cột `xuat_xu_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 100,0% (2/2; KTC Wilson 95% 34,2–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `E_extracted_single_rule_cu`, cột `nhom_dong_nhat`, Đ/(Đ+S); 1 dòng `?` loại khỏi mẫu số, 17 ô trống/không áp dụng; chỉ mô tả mẫu, không suy rộng (tầng chọn có chủ đích) | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 95,2% (99/104; KTC Wilson 95% 89,2–97,9%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `TẤT_CẢ_TẦNG`, cột `hang_dung`, Đ/(Đ+S); 4 dòng `?` loại khỏi mẫu số, 42 ô trống/không áp dụng; gộp các tầng: chỉ mô tả mẫu, KHÔNG suy rộng | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 100,0% (149/149; KTC Wilson 95% 97,5–100,0%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `TẤT_CẢ_TẦNG`, cột `don_vi_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 1 ô trống/không áp dụng; gộp các tầng: chỉ mô tả mẫu, KHÔNG suy rộng | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 99,3% (141/142; KTC Wilson 95% 96,1–99,9%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `TẤT_CẢ_TẦNG`, cột `xuat_xu_dung`, Đ/(Đ+S); 2 dòng `?` loại khỏi mẫu số, 6 ô trống/không áp dụng; gộp các tầng: chỉ mô tả mẫu, KHÔNG suy rộng | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| 97,0% (65/67; KTC Wilson 95% 89,8–99,2%) | Tầng 4 (mẫu rút từ run 20261031_112520_812384): tầng `TẤT_CẢ_TẦNG`, cột `nhom_dong_nhat`, Đ/(Đ+S); 8 dòng `?` loại khỏi mẫu số, 75 ô trống/không áp dụng; gộp các tầng: chỉ mô tả mẫu, KHÔNG suy rộng | `reports/accuracy_sample_v1/accuracy_result.csv` | 2026-10-31 |
| claude+user 60 | Nguồn đánh giá của file `product_group_sample.csv` (cột `nguon_danh_gia`): `claude` = AI điền, chưa đánh dấu soát; `user+claude` = chủ dự án sửa/bổ sung trực tiếp; `claude+user` = AI điền trước, chủ dự án soát lại toàn bộ (mẫu nhóm hàng: 31/10) | `reports/accuracy_sample_v1/product_group_sample.csv` | 2026-10-31 |
| 100,0% (19/19; KTC Wilson 95% 83,2–100,0%) | Nhóm hàng (mẫu rút từ run 20261031_222552_210629): tầng `hs`, cột `nhom_dung`, Đ/(Đ+S); 1 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result_product_group.csv` | 2026-10-31 |
| 92,9% (13/14; KTC Wilson 95% 68,5–98,7%) | Nhóm hàng (mẫu rút từ run 20261031_222552_210629): tầng `key_majority`, cột `nhom_dung`, Đ/(Đ+S); 1 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result_product_group.csv` | 2026-10-31 |
| 92,0% (23/25; KTC Wilson 95% 75,0–97,8%) | Nhóm hàng (mẫu rút từ run 20261031_222552_210629): tầng `keyword`, cột `nhom_dung`, Đ/(Đ+S); 0 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; suy rộng được cho tầng này (mẫu ngẫu nhiên đều) | `reports/accuracy_sample_v1/accuracy_result_product_group.csv` | 2026-10-31 |
| 94,8% (55/58; KTC Wilson 95% 85,9–98,2%) | Nhóm hàng (mẫu rút từ run 20261031_222552_210629): tầng `TẤT_CẢ_TẦNG`, cột `nhom_dung`, Đ/(Đ+S); 2 dòng `?` loại khỏi mẫu số, 0 ô trống/không áp dụng; cả mẫu nhóm hàng: chỉ mô tả mẫu, KHÔNG suy rộng (mẫu phân tầng đều theo nguồn gán, chưa gia quyền theo tỷ lệ nguồn) | `reports/accuracy_sample_v1/accuracy_result_product_group.csv` | 2026-10-31 |
| 3 trong 4 lỗi có hệ thống đã sửa ở run 20261031_222552_210629; lỗi còn lại chuyển sang kiểm tra ở Gold | Số liệu tầng 4 đo trên run 20261031_112520_812384, trước khi sửa. Đã sửa ở run 20261031_222552_210629: (1) nhãn đầu giá trị hãng ("hãng sản xuất:", "hãng, nước chủ sở hữu"); (2) gộp sót hãng (alias `poly medicure limidted`, chữ İ; hai cách ghi IVF Prime tên đầy đủ/viết tắt vẫn khác key); (3) xuất xứ "nước/nước khác" (170 dòng chuyển sang multiple_candidates). Chưa sửa: (4) model là dòng sản phẩm/thương hiệu gộp nhiều sản phẩm (ví dụ ECO) → kiểm ở Tầng 3 tại Gold. Chưa đo lại độ chính xác trên Silver mới | `reports/accuracy_sample_v1/sample_to_review.csv` (cột `ghi_chu`); `docs/data_rules.md` | 2026-10-31 |

## Khảo sát giá

| Con số | Định nghĩa | Nguồn | Ngày |
|---|---|---|---|
| suspected_total 166 dòng (0,0422% dòng đánh giá); price_outlier 260 dòng (0,0661%) | Quần thể 597.548 dòng (identified, quantity > 1, giá > 0); chỉ nhóm comparison_key có >= 3 dòng (42.521 nhóm, 393.192 dòng được đánh giá). Đo trên Silver run 26/10, trước các đợt sửa quy tắc sau đó; Gold tính lại theo quy tắc bên dưới | `reports/survey_price_reg/summary.json`; `REPORT.md` | 2026-10-30 |
| Gold: price_outlier khi giá/trung vị >= 10 hoặc <= 0,1; suspected_total khi thêm quantity >= 3 và sai lệch giữa giá/trung vị và quantity <= 10% | Quyết định của chủ dự án (31/10), chưa triển khai: không tự sửa giá; dòng gắn cờ bị loại khỏi thống kê giá mặc định; báo cáo dùng trung vị. Gold nên so sánh giá theo `price_per_base_unit` | `docs/project_context.md` (Quyết định đã chốt); `docs/data_rules.md` | 2026-10-31 |
