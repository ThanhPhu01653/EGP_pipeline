# Tóm tắt: số lượt trúng thầu theo sản phẩm, trước và sau khi chuẩn hóa lại hãng và đơn vị

Dữ liệu: Mua sắm công, tab "Thiết bị và vật tư y tế" (1.001.706 dòng, kết quả đăng 31/01/2023 đến 17/10/2026). **Không có thuốc**: chỉ 811 dòng (0,08%) khớp từ khóa dạng bào chế, chủ yếu là hóa chất, viên khử khuẩn, vật tư. "Sản phẩm" là một khóa *hãng | model | đơn vị*, chỉ có cho 642.858 dòng định danh được (64,18%, từ 2024 trở đi vì năm 2023 nguồn không ghi hãng và model).

## 1. Số liệu trước và sau (cùng cách đo, 15/11/2026)

| Chỉ số | Trước | Sau |
|---|---|---|
| Số sản phẩm | 222.665 | **206.205** |
| Số lượt trung bình mỗi sản phẩm | 2,89 | 3,12 |
| % dòng nằm trong sản phẩm có từ 10 lượt | 42,07% | **46,08%** |
| Số sản phẩm có từ 100 lượt | 216 | **289** |
| Sản phẩm nhiều lượt nhất | 754 lượt | 863 lượt |

Vẫn còn 64,21% sản phẩm chỉ có 1 lượt (trước: 64,98%). Một phần là thiết bị đắt, mua ít lần; phần do ghi khác nhau trong hồ sơ chưa tách riêng được.

## 2. Ba ví dụ

1. **Một hãng, nhiều cách ghi (gộp):** mã 04880293214 của Roche có 2 sản phẩm (98 lượt ghi "Roche Diagnostics (Suzhou)" và 2 lượt ghi "Roche Diagnostics"). Nhà máy và công ty con cùng chủ nên nay gộp thành 1 sản phẩm, 100 lượt. Toàn hãng: 12 cách ghi tên hãng thành 1; 3.223 sản phẩm còn 2.932.
2. **Cùng hàng, khác cách ghi đơn vị (gộp nhờ giá):** bộ dây truyền dịch mã DTD01 của Nhựa y tế Việt Nam có 3 sản phẩm: "bộ" 127 lượt, "cái" 20 lượt, "sợi" 2 lượt, giá trung vị 4.950, 4.958 và 4.929 đồng. Giá gần nhau nên coi là một đơn vị đếm: 1 sản phẩm, 149 lượt.
3. **Tên giống nhưng khác công ty (vẫn tách):** mã KR của Công ty CP Nhựa y tế Việt Nam (MPV) có 352 lượt, giá trung vị 1.300 đồng; cùng mã KR của Công ty TNHH Nhựa Y Tế Sài Gòn có 27 lượt, giá trung vị 861 đồng. Hai công ty khác nhau nên giữ hai sản phẩm.

## 3. Top 5 sản phẩm nhiều lượt nhất

| Tên thiết bị (phổ biến nhất) | Hãng | Số lượt | Số đơn vị mua |
|---|---|---|---|
| bơm tiêm 10ml | dược phẩm cửu long | 863 | 227 |
| phim x-quang các loại, các cỡ | fujifilm | 633 | 289 |
| ống thông dạ dày | nhựa y tế việt nam | 624 | 388 |
| dây hút nhớt các số | nhựa y tế việt nam | 435 | 282 |
| túi đựng nước tiểu | nhựa y tế việt nam | 417 | 322 |

Đều là vật tư tiêu hao bán rộng. Danh sách 10 đầu và cách tính: `reports/key_fragmentation/for_supervisor_numbers_output.txt`.

## 4. Đã làm và còn lại
- **Đã làm:** gộp tên hãng khi cùng chủ sở hữu thương hiệu (363 cụm đã soát; 325 trong số đó duyệt theo nhóm); gộp đơn vị đếm (cái, bộ, ống, sợi, cây) khi tỷ lệ giá trung vị nằm trong khoảng 0,77 đến 1,3; gắn cờ model dạng mô tả (30.624 dòng, chưa loại khỏi dữ liệu).
- **Gold đã nạp đầy đủ:** 1.001.706 dòng fact và 8 bảng chiều (thời gian, đơn vị mua, sản phẩm, hãng, nhóm hàng, xuất xứ, nhà thầu, tỉnh), đối chiếu 18/18 điều kiện khớp với dữ liệu nguồn.
- **Độ chính xác (soát mẫu 100 dòng):** gộp đơn vị đúng 40/40; gộp hãng đúng 55/58 dòng đã xác định (3 dòng sai cùng một cụm: hai công ty cùng tên "An Phú" nhưng khác pháp nhân; 2 dòng chưa chắc). Ước lượng chung cho gộp hãng khoảng 98,8%. Mẫu nhỏ nên khoảng tin cậy còn rộng (gộp đơn vị: 91% đến 100%). Cách chấm: chủ dự án chấm từng dòng; trợ lý AI chấm bổ sung 7 dòng có ghi chú, chủ dự án duyệt lại; chi tiết `reports/accuracy_sample_identity_v2/accuracy_result.md`.
- **Cờ giá đã gắn** cho mọi dòng: 450.805 dòng sạch, 765 giá lệch từ 10 lần so với trung vị, 70 dòng nghi nhập thành tiền vào ô đơn giá.
- **Chưa làm:** báo cáo Power BI, trang tra cứu giá.

Chi tiết: `reports/key_fragmentation/REPORT.md`, `reports/identity_fix_sim/`.
