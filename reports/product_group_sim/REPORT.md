# Mô phỏng gán nhóm hàng 2 cấp — Silver run 20261031_112520_812384

Chỉ đọc; không sửa config/src/dữ liệu. Đây là mô phỏng với khung nháp, **chưa kiểm chứng độ chính xác** (độ trùng khớp HS–từ khóa ở mục 2 là chỉ báo nhất quán giữa hai nguồn tín hiệu, không phải độ chính xác).

## Cách làm và file
- `extract_bhyt.py` → `bhyt_phu_luc_01.csv`, `bhyt_extract_check.json`; `build_rules.py` → `product_group_rules_draft.json` (khung + từ khóa từng nhóm + HS + thứ tự); `sim.py` → `assignments.parquet` (mỗi dòng: nhóm, nguồn, chi tiết); `report.py` → các CSV `1*`–`6*`, `summary.json`.
- Khung lưu ở `product_group_rules_draft.json` (đọc trực tiếp bởi `sim.py`): HS chắc chắn, từ khóa từng nhóm (gồm toàn bộ danh sách từ khóa N01–N09 đã dùng), thứ tự ưu tiên, ngưỡng 60%.
- maHs hợp lệ = định nghĩa trong `reports/hs_survey/hs_survey.py` (4/6/8/10 chữ số, đuôi `x` cho phép, chương 01–97). hs6 `300610` xét khi mã ≥ 6 số.
- Khớp từ khóa: theo token nguyên vẹn (casefold, bỏ dấu câu, thống nhất vị trí dấu thanh: hoá/hóa, thuỷ/thủy); nhiều khớp → cụm dài nhất; hòa → theo `priority_tie_break` (N09, Linh kiện, Hóa chất, N01, Dung dịch rửa, Phim, PXN, N02–N08, Đồ vải); nhóm Máy chỉ xét khi tên BẮT ĐẦU bằng máy/hệ thống/giường/xe/nồi hấp và có điểm thấp nhất.
- HS 3926: chỉ gán theo HS khi tên khớp từ khóa Vật tư phòng xét nghiệm; 9018, 3006 (trừ 300610), 9033 và mã ngoài khung đi sang từ khóa. HS Linh kiện (8545, 8539, 4014) mà tên khớp từ khóa N09 → N09.
- Bước 3 (key_majority): nhóm có tỷ lệ ≥ 60% trong các dòng cùng comparison_key đã gán ở bước 1–2 (chỉ cần ≥ 1 dòng làm cơ sở; chưa đặt ngưỡng số dòng tối thiểu).
- "Chưa phân loại" đặt là cấp 2 của "Vật tư, vật phẩm khác" theo khung.

## 0. Trích Phụ lục 01 (`bhyt_phu_luc_01.csv`)
- File PDF thực tế: `docs/references/Văn bản hợp nhất 14_VBHN-BYT 2025 về Danh mục và điều kiện thanh toán vật tư y tế bảo hiểm.pdf` (đường dẫn trong yêu cầu không tồn tại). Trích bằng PyMuPDF cài ở `~/pdfenv` (ngoài dự án, không vào .venv-docker); phạm vi từ trang 11 đến trước "PHỤ LỤC 02".
- **337 mục có STT (1–337, liên tục, đúng kỳ vọng)** + 14 mục con không STT (vd N06.04.051–054 khớp háng/gối/vai, N07.01.401–404 máy tạo nhịp, N07.01.211–212, N04.01.031, N04.02.041, N05.03.041, N06.06.090, N07.06.030) = 351 dòng CSV. Phân bố: N01 7, N02 25, N03 53, N04 33, N05 20, N06 44, N07 121, N08 42, N09 6.
- Kiểm tự động: không trùng mã; không thiếu đơn vị tính; không dòng lỗi trích được ghi nhận (`loi_trich` rỗng). 20 mục có "Mức thanh toán" (cột `muc_thanh_toan_dong`); thêm 7 mục có ghi chú điều kiện thanh toán khác (giữ nguyên ở `ghi_chu`). Chưa đối chiếu từng mục với PDF bằng mắt (chỉ kiểm các mẫu trang 12–14, 22–25); với mục có ghi chú dài qua nhiều trang thứ tự dòng trong `ghi_chu` có thể lệch (vd N07.01.403 "bộ. Mức thanh toán 240.000.000 đồng/1").

## 1. Kết quả gán (1.001.706 dòng) — `1a`–`1f`
| Cấp 1 | Cấp 2 | Dòng | % |
|---|---|---|---|
| Hóa chất, sinh phẩm xét nghiệm | (một nhóm) | 341.047 | 34,05 |
| Vật tư y tế | N01 / N02 / N03 / N04 / N05 / N06 / N07 / N08 / N09 | 8.244 / 34.121 / 51.459 / 21.774 / 17.968 / 82.325 / 25.024 / 14.037 / 360 | 0,82 / 3,41 / 5,14 / 2,17 / 1,79 / 8,22 / 2,50 / 1,40 / 0,04 (cộng 255.312 = 25,49%) |
| Máy, thiết bị y tế | (một nhóm) | 29.644 | 2,96 |
| Vật tư, vật phẩm khác | Dung dịch rửa máy, khử khuẩn dụng cụ | 30.901 | 3,08 |
| | Vật tư phòng xét nghiệm | 26.032 | 2,60 |
| | Linh kiện, phụ kiện máy | 17.374 | 1,73 |
| | Phim, giấy in | 13.846 | 1,38 |
| | Đồ vải, trang phục | 7.450 | 0,74 |
| | **Chưa phân loại** | **280.100** | **27,96** |

Nguồn gán: keyword 322.820 (32,23%); hs 309.708 (30,92%); chưa phân loại 280.100 (27,96%); key_majority 89.078 (8,89%). Theo năm (`1d`, `1e`, `1f`): chưa phân loại 36,65% (2023) → 29,21% (2024) → 24,45% (2025) → 24,27% (2026); key_majority = 0 năm 2023 vì không có comparison_key (2023 không có dòng identified).

## 2. Độ trùng khớp HS ↔ từ khóa (`2a`, `2b`, `2c`)
Trên 309.708 dòng gán theo HS, chạy riêng quy tắc từ khóa: 167.543 dòng khớp từ khóa (54,10%). Trong số đó trùng cấp 2: **146.444 (87,41%)**, trùng cấp 1: **156.731 (93,55%)**. Tính trên mọi dòng HS (dòng không khớp từ khóa tính là không trùng) cấp 2 chỉ 47,28%. Top cặp nhầm (cấp 2, HS → từ khóa) — chi tiết 20 cặp kèm tên mẫu ở `2b`:
1. N06 → N07: 6.746 dòng ("đinh, nẹp, ghim, kim, khóa, ốc, vít, lồng…", đinh kirschner, chuôi khớp/ổ cối không xi măng). HS 9021→N06 vs mục N07.06.040 và N07.06.050 trong Phụ lục.
2. HS Dung dịch rửa (3808/3402) → từ khóa Hóa chất: 2.587 ("hóa chất dung dịch xúc rửa hệ thống phân tích đông máu").
3. N02 → N01: 1.844 (bông y tế thấm nước: Phụ lục xếp "Bông" ở N01, HS 3005 → N02).
4. HS Hóa chất → từ khóa Dung dịch rửa: 1.414 ("dung dịch rửa máy").
5. HS Phim → từ khóa N07: 1.413 ("phim x-quang": mục N07.01.500 "Phim X-quang").
6. HS Hóa chất → từ khóa Linh kiện: 1.049 ("hóa chất điện giải cho điện cực tham chiếu").
7. HS Dung dịch rửa → từ khóa N01: 944 ("dung dịch sát khuẩn tay nhanh" — xem mục 6).
Phần lớn cặp nhầm đến từ nhóm khung giao nhau (N06/N07, N01/N02, hóa chất vs dung dịch rửa), không phải lỗi gõ ngẫu nhiên; chưa xác định bên nào đúng.

## 3. Top 50 tên "Chưa phân loại" — `3_top50_ten_chua_phan_loai.csv`
Chưa phân loại: 280.100 dòng, 135.563 tên khác nhau; top 50 chỉ phủ 5,40% (đuôi dài). 68.704 dòng trong đó có maHs hợp lệ nhưng mơ hồ/ngoài khung: 9018 (39.496), 3006 (11.634), 3926 (7.805), 9033 (1.283), 3004 (824)… (`6b`). Top tên: gel siêu âm 1.460, dây truyền máu 791, túi đựng nước tiểu 772, cồn 70 độ 686, gel bôi trơn 553, cồn tuyệt đối 490, dây garo 482, cồn 90 độ 457, vôi soda 453, nhiệt kế thủy ngân 438; 409 dòng không có tên.

## 4. Mẫu 10 tên mỗi nhóm cấp 2 — `4_mau_10_ten_moi_nhom_cap2.csv` (seed 20261031, kèm nguồn gán và cụm/HS khớp)

## 5. Phụ lục 01 ↔ dữ liệu (chỉ đếm; `5a`)
- 351 mục có 326 mục có từ khóa (25 mục bị bỏ vì cụm đầu quá chung: ống, túi, kim, dụng cụ…). Cụm đầu trích tự động có vài chỗ cắt dở ("meroches và", "nam châm đặt").
- Số mục có ≥ 1 dòng dữ liệu có tên chứa cụm đầu: **279/351** (trên toàn bộ dòng); **277** trong các dòng đã vào nhóm Vật tư y tế. Nhiều mục dùng chung một cụm (vd bơm tiêm ×4) nên số dòng khớp của các mục này trùng nhau.
- Mục có mức thanh toán: 20 mục; **19/20** khớp ≥ 1 dòng (N07.01.403 máy tạo nhịp 3 buồng 0 dòng); số dòng khác nhau khớp ít nhất một mục có mức thanh toán: **14.544** toàn bộ, **14.450** trong nhóm Vật tư y tế. Ví dụ: khớp háng toàn phần 2.869; khung giá đỡ 2.133; thủy tinh thể nhân tạo 2.387; máy tạo nhịp (cụm chung) 2.080; stent động mạch vành 645.

## 6. Gợi ý từ khóa (không tự áp)
Thêm/đổi (từ `6a`, tên chưa phân loại, kèm HS phổ biến):
- Chỉ phẫu thuật: "chỉ không tiêu", "chỉ phẫu thuật", "chỉ tan", "chỉ nylon", "chỉ khâu", "chỉ tiêu" (≈ 15.500 dòng cộng các cụm 2 từ đầu trong `6a`, HS 3006 chủ yếu) → N05; từ khóa N05 hiện chỉ có "chỉ khâu <loại>", "chỉ thép".
- Ống/dây: "kim luồn" (3.114), "dây truyền máu/dây truyền" (~1.900), "dây thở", "ống hút", "catheter", "dây hút", "túi đựng nước tiểu", "tay dao", "nẹp khóa" (1.875; hầu hết không có maHs) → N03/N04/N05/N07 tùy chủ dự án (các cụm đầu mục bị bỏ vì quá chung).
- Nhóm ngoài khung hiện tại, có lượng lớn ở Chưa phân loại: gel siêu âm/gel bôi trơn/gel điện tim (HS 3006), cồn, nhiệt kế, ống nghe, bao cao su, dây garo, vôi soda — cần quyết định đặt vào nhóm nào hoặc thêm nhóm.
- "dung dịch" (10.808 dòng chưa phân loại, HS 3004/3006/3814): quá rộng để gán; cần cụm 3 từ.
Cân nhắc bỏ/hạ ưu tiên (từ `2c`, khớp thấp với HS): "bông" (1.869 dòng, 0% trùng vì HS 3005→N02), "phim x-quang" ở N07 (1.415 dòng, 0%; trùng nhóm Phim), "đinh" (3.012, 0%; HS 9021→N06), "máy tạo nhịp" (909, 0%), "dung dịch sát khuẩn" (719, 0%; HS 3808→Dung dịch rửa), "điện cực" (3.171 hit, 38% trùng), "mũ" (25%; khớp "mũ vít"), "áo" (58%; "áo cột sống").
Xung đột khung cần chủ dự án quyết: (a) HS 9021→N06 nhưng Phụ lục xếp đinh/nẹp/vít ở N07; (b) HS 3808/3402→Dung dịch rửa nhưng 960 dòng là "dung dịch sát khuẩn tay/rửa tay sát khuẩn" (N01 theo khung); (c) HS 3005→N02 nhưng "bông" thuộc N01; (d) "hóa chất" có trong tên dung dịch rửa máy xét nghiệm (hai nhóm giao nhau).
Đã tự quyết khi mô phỏng (cần xác nhận): bỏ cụm "dung dịch tẩy rửa dụng cụ" khỏi N01 để nhường nhóm Dung dịch rửa; 26 cụm đầu mục quá chung bị bỏ (danh sách trong `product_group_rules_draft.json`, `n_vt_keywords_dropped`); chuẩn hóa vị trí dấu thanh khi so khớp.
