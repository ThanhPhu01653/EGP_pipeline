# Tóm tắt cho giảng viên: vì sao sản phẩm ít lượt trúng thầu

Dữ liệu: Silver run `20261031_222552_210629`, đọc lại ngày 12/11/2026. Chi tiết: `reports/key_fragmentation/REPORT.md`, `reports/manufacturer_merge_sim/REPORT.md`.

## 1. Phạm vi dữ liệu
Crawler chỉ lấy mục hàng hóa thuộc tab "Thiết bị và vật tư y tế" của Mua sắm công (1.001.706 dòng, đăng kết quả 31/01/2023 đến 17/10/2026). **Không có thuốc theo nghĩa dược phẩm**: 811 dòng (0,08%) khớp từ khóa dạng bào chế, mẫu đã xem chủ yếu là viên khử khuẩn, hóa chất, vật tư; mã HS thuốc (3003/3004) chỉ 1.372 dòng (0,14%). Giới hạn: kiểm bằng từ khóa và mẫu, chưa soát toàn bộ.
"Sản phẩm" ở đây là một khóa `hãng | model | đơn vị`, chỉ cho dòng định danh được (642.858 dòng, 64,18%) và chỉ từ 17/01/2024 (năm 2023 nguồn không có hãng/model).

## 2. Phân bố số lượt trúng thầu theo sản phẩm
- 222.665 sản phẩm; trung bình **2,89 lượt/sản phẩm** (khớp nhận xét "2 đến 3 lần").
- Nhưng phân bố lệch: **64,98% sản phẩm chỉ có 1 lượt**; trung vị = 1; P90 = 5.
- 10.784 sản phẩm (4,84%) có từ 10 lượt, chiếm 42,07% số dòng; **216 sản phẩm có từ 100 lượt** (5,47% dòng); 3 sản phẩm có từ 500 lượt.

## 3. Top 10 sản phẩm nhiều lượt nhất (2024 đến 2026)

| # | Tên thiết bị (phổ biến nhất) | Hãng | Số lượt | Số đơn vị mua |
|---|---|---|---|---|
| 1 | bơm tiêm 10ml | dược phẩm cửu long | 754 | 203 |
| 2 | phim x-quang các loại, các cỡ | fujifilm material manufacturing | 565 | 254 |
| 3 | ống thông dạ dày | nhựa y tế việt nam | 560 | 349 |
| 4 | túi đựng nước tiểu | nhựa y tế việt nam | 395 | 304 |
| 5 | bơm tiêm 5ml | nhựa y tế việt nam | 382 | 303 |
| 6 | găng tay phẫu thuật tiệt trùng | merufa | 373 | 274 |
| 7 | dây hút nhớt các số | nhựa y tế việt nam | 358 | 227 |
| 8 | bơm cho ăn 50ml | nhựa y tế việt nam | 353 | 274 |
| 9 | kẹp rốn | nhựa y tế việt nam | 350 | 263 |
| 10 | bơm tiêm 5ml (model khác) | nhựa y tế việt nam | 340 | 238 |

Đây là vật tư tiêu hao bán rộng (bơm tiêm, ống thông, găng, phim). Nguồn: `reports/key_fragmentation/B0_top50_K0.csv`.

## 4. Lý do đuôi dài (số đo, chưa phải kết luận cuối)
- Đa số mặt hàng chỉ mua ít lần (thiết bị đắt tiền, mã riêng), nên 1 lượt là bình thường.
- Đơn vị tính không phải nguyên nhân chính: bỏ hẳn đơn vị khỏi khóa chỉ giảm số sản phẩm 17,2% (222.665 xuống 184.449).
- Một phần do ghi khác nhau trong hồ sơ: 15,14% dòng có model dạng danh sách hoặc khoảng (ước lượng cận trên); 23,32% model có model gần giống cùng hãng (nhiều cặp là sản phẩm khác thật, vd BTK1 và BTK10); 9.671 cặp tên hãng giống từ 90 điểm trở lên chưa gộp (phần lớn là lỗi gõ).
- 35,82% dòng chưa định danh nên không có khóa; riêng năm 2023 (17,56% tổng số dòng) nguồn không có hãng và model. Đây là giới hạn của nguồn, chưa kiểm lý do.

## 5. Hướng xử lý đang làm: gộp hãng có bằng chứng model chung
Chỉ gộp hai tên hãng giống nhau (từ 90 điểm) khi có ít nhất một model trùng nhau, bỏ model dùng chung cho từ 3 hãng trở lên và model dưới 4 ký tự. Mô phỏng trong bộ nhớ (chưa sửa cấu hình): 725 cặp, 609 cụm, đổi hãng của 3.013 dòng; số sản phẩm giảm từ 222.665 xuống 221.148 (0,68%); số sản phẩm từ 100 lượt không đổi (216). **Gộp hãng đơn lẻ không đủ để đổi bức tranh**; cụm đang chờ chủ dự án soát (`reports/manufacturer_merge_sim/merge_review.csv`, 60 cụm). Hướng tiếp theo cần bàn: cách xử lý model dạng danh sách/khoảng và đơn vị.
