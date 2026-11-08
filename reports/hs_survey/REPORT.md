# Khảo sát mã HS (maHs = `hs_code_raw`) — Silver run 20261031_112520_812384

Chỉ đọc. Script: `hs_survey.py` (số liệu đo thật trên 1.001.706 dòng; chi tiết trong CSV cùng thư mục và `summary.json`).
Định nghĩa "hợp lệ" = đúng **cấu trúc** (sau khi bỏ khoảng trắng, dấu chấm, gạch ngang, xuống dòng): 4/6/8/10 chữ số, cho phép đuôi `xx` (vd `9018.xxxx`), chương 01–97. Không xác minh mã có trong biểu thuế. hs4 = 4 số đầu. Không đề xuất khung nhóm hàng.

## 1. Tỷ lệ hợp lệ
- Hợp lệ **451.500 / 1.001.706 = 45,07%**. Rỗng/NULL 525.929 (52,50%: NULL 70.830, chuỗi rỗng/khoảng trắng 455.099); còn lại ~2,4% là giá trị rác (`1a`).
- Theo năm (`1b`): 2023 47,22%; 2024 51,29%; 2025 44,50%; 2026 35,83%. Giai đoạn 2023-08..2024-01: 47,52% (ngoài giai đoạn 44,60%) — **maHs còn ở giai đoạn thiếu hãng/model**.
- Theo identity_tier (`1d`): identified 42,00%; unidentified 49,59%; pending 60,72%. Tức maHs không thiên về dòng đã định danh.
- Độ dài mã chuẩn hóa (`1e`): 4 chữ số 346.356; 8 chữ số 104.879; còn lại lẻ (1–3 số, 5, 7, 9, 12–16 số: mã ghép nhiều mã hoặc số khác như mã gói thầu).
- Rác điển hình (`1g`): văn bản chung "Vật tư y tế" 1.947, "Hóa chất, vật tư xét nghiệm" 674, "Thiết bị y tế" 420, "VTYT" 343, "Theo KQLCNT" 369, "xem tại quyết định kèm theo" 244, "0" 627, "-" 1.611 và "." 998 (đã gộp vào rỗng/ký hiệu khi chuẩn hóa), nhiều mã trong một ô (`90213100;90211090`, `9018;3006`), chuỗi dạng `IB2300…` (mã gói thầu), `x1234`.

## 2. Chương và nhóm
- Chương (`2a`): 38 (190.333 dòng, 42,16% dòng hợp lệ), 90 (172.290; 38,16%), 30 (37.688; 8,35%), 39 (16.644), 34 (11.032). Ba chương đầu chiếm 88,7%.
- 548 hs4 khác nhau; **top 30 hs4 phủ 97,53% dòng hợp lệ** (`2b`, kèm 5 tên mẫu/nhóm, seed 20261031; `2c` là toàn bộ).
- Top 5 hs4: 3822 (179.188), 9018 (97.337), 9021 (67.745), 3006 (20.762), 3926 (15.427).
- Quan sát: tên mẫu trong cùng hs4 rất lẫn (vd 3822 chứa "điện cực clo", "marijuana", "hóa chất đo tải lượng virus"; 3005 chứa "nẹp cổ cứng" cùng "gạc"; 9027 chứa "cóng đựng mẫu" cùng "máy nhuộm tiêu bản"). hs4 cho phân nhóm thô, không đủ mịn để làm nhóm hàng.

## 3. Độ nhất quán theo comparison_key
- Cơ sở chính: key có **≥ 3 dòng có maHs hợp lệ**: 21.353 key; **19.341 (90,58%)** mọi dòng cùng hs4. Phân bố số hs4/key (`3b`): 1 → 19.341; 2 → 1.771; 3 → 191; 4 → 39; 5 → 10; 6 → 1.
- Cách đo khác (key ≥ 3 dòng tổng, ≤ 1 hs4 khác nhau): 45.128 key, 42.681 (94,58%) — con số này gồm cả key không dòng nào có mã nên cao giả; không dùng làm kết luận. 27.550 key ≥ 3 dòng có dòng có mã lẫn dòng thiếu mã.
- Top 20 key bất nhất: `3c` (xếp theo số hs4 khác nhau) và `3d` (theo số dòng có mã). Mẫu: `danameco|mpt02zv01c|cái` → 9018:26, 6307:11, 6211:4, 6505:3, 3005:1; `fujifilm material manufacturing|di-hl|tờ` → 3701:288, 3704:3, 9018:3, 3710:2.
- Quan sát (chỉ dựa trên đọc 20 key đầu, chưa kiểm chứng nguyên nhân): nhiều key bất nhất có model "quá chung" hoặc mã model ngắn (mpt, gob, mpt1…) — khả năng comparison_key đó gộp nhiều sản phẩm khác nhau; hoặc nhà thầu tự khai maHs không đồng nhất. Cần soát tay mẫu `3c` để phân biệt hai nguyên nhân. Có thể dùng độ bất nhất hs4 làm tín hiệu phụ cho cờ model quá chung (gợi ý, chưa thử).

## 4. Dòng thiếu maHs hợp lệ: 550.206 (54,93%)
- Tỷ lệ thiếu tăng theo năm: 2023 52,78%; 2024 48,71%; 2025 55,50%; **2026 64,17%** (`4_thieu_maHs_theo_nam`). 373.060 dòng thiếu là identified.
- Top 30 từ đầu (`4_top30_1_tu_dau`) phủ 64,13% dòng thiếu; top 30 cụm 2 từ phủ 37,85%, 3 từ 21,11%. Từ đầu hàng đầu: "hóa" (51.130; hầu hết "hóa chất"), "dung" ("dung dịch"), "thuốc" ("thuốc thử"), "chất", "ống", "bộ", "chỉ", "dây", "kim", "máy", "test"; cụm 2 từ: hóa chất 51.059, dung dịch 29.337, thuốc thử 21.744, bơm tiêm 8.810, ống nghiệm 7.350, test nhanh 5.094, điện cực 4.586, găng tay 3.715.
- Gợi ý (chưa thử): từ khóa đầu tên phủ được nhóm chiếm đa số dòng (hóa chất, dung dịch, thuốc thử, chỉ phẫu thuật, bơm/kim, ống, dây...), nhưng các từ như "bộ", "chất", "dụng cụ", "định lượng" mơ hồ (từ đầu bị cắt, vd "chất hiệu chuẩn") nên cần luật theo cụm 2–3 từ và soát mẫu; hóa chất xét nghiệm (hs4 3822) là nhóm lớn nhất và là nơi từ khóa dễ nhất.
