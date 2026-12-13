# Đo thời gian phản hồi báo cáo Power BI (13/12/2026)

Công cụ: Performance Analyzer của Power BI Desktop, một phiên ghi duy nhất, trên một máy cá nhân, mô hình đã Refresh trên Gold lượt `20261213_021701`. Tách thao tác và tính thời gian bằng [`do_hieu_nang_1312.py`](do_hieu_nang_1312.py) (đầu vào là tệp JSON xuất từ Performance Analyzer; tệp thô không đưa vào kho).

**Thời gian cả thao tác** = từ lúc người dùng thao tác đến lúc biểu đồ cuối cùng của thao tác đó vẽ xong. Các biểu đồ cùng thao tác được gom thành một cụm (bắt đầu trong vòng 0,3 s trước đến 0,8 s sau thao tác, nối tiếp nhau khi cách nhau dưới 0,4 s); ô tìm vẽ lại lẻ sau đó (mất tiêu điểm) nằm ngoài cụm và bị loại.

## Thứ tự thao tác trong phiên

1. Mở tệp, trang "Tra giá theo loại hàng" tải lần đầu của phiên.
2. Sang trang "Tra theo sản phẩm".
3. Ô Hãng gõ `roche` → bấm nút xóa lựa chọn; lặp 3 lần.
4. Ô Tên gõ `hiệu chuẩn` → bấm nút xóa lựa chọn; lặp 3 lần.
5. Quay lại trang "Tra giá theo loại hàng".
6. Bấm chọn dòng "Ống nghiệm lấy máu EDTA · ống" → bỏ chọn; lặp 3 lần.

Xác nhận từ nội dung truy vấn DAX trong tệp: thao tác lẻ của mỗi cặp là áp bộ lọc (có `SEARCH("roche", …)`, `SEARCH("hiệu chuẩn", …)`, `TREATAS({("Ống nghiệm lấy máu EDTA", "ống")}, …)`), thao tác chẵn là bỏ lọc.

## Bảng 4.4: thời gian cả thao tác (ms)

| Thao tác | Lần đầu | Các lần sau (trung vị) | Các lần sau (từng lần) |
|---|---:|---:|---|
| Tìm hãng `roche` (bảng "Sản phẩm") | 2.236 | 672 | 627; 716 |
| Tìm tên `hiệu chuẩn` (bảng "Từng lần trúng") | 3.053 | 1.108 | 1.075; 1.140 |
| Chọn loại hàng "Ống nghiệm lấy máu EDTA" (các thẻ số) | 2.090 | 1.934 | 1.839; 2.029 |
| Mở trang "Tra giá theo loại hàng" (bảng "Danh mục đang rà") | 8.492 | 1.881 | 1 mẫu (quay lại trang) |

Ghi chú: đo trong một phiên Desktop, theo thứ tự trên, trên máy cá nhân. "Lần đầu" của hàng 4 là lần mở trang đầu tiên trong phiên (bản ghi bắt đầu lúc mở tệp), không phải mở nguội theo nghĩa khởi động lại máy. Mỗi dòng chỉ có 3 lần đo (hàng 4: 2 lần), nên trung vị chỉ có tính tham khảo.

## Toàn bộ thao tác (ms)

| STT | Thao tác | Cả thao tác |
|---:|---|---:|
| 1 | Mở trang "Tra giá theo loại hàng" lần đầu | 8.492 |
| 2 | Sang trang "Tra theo sản phẩm" | 1.675 |
| 3 / 4 | `roche` lần 1: áp / xóa | 2.236 / 724 |
| 5 / 6 | `roche` lần 2: áp / xóa | 627 / 778 |
| 7 / 8 | `roche` lần 3: áp / xóa | 716 / 932 |
| 9 / 10 | `hiệu chuẩn` lần 1: áp / xóa | 3.053 / 1.174 |
| 11 / 12 | `hiệu chuẩn` lần 2: áp / xóa | 1.075 / 1.205 |
| 13 / 14 | `hiệu chuẩn` lần 3: áp / xóa | 1.140 / 1.468 |
| 15 | Quay lại trang "Tra giá theo loại hàng" | 1.881 |
| 16 / 17 | Ống nghiệm EDTA lần 1: chọn / bỏ | 2.090 / 1.727 |
| 18 / 19 | lần 2: chọn / bỏ | 1.839 / 1.930 |
| 20 / 21 | lần 3: chọn / bỏ | 2.029 / 2.135 |

## Điểm chậm

Mục tiêu đặt ra là dưới 3 s mỗi thao tác. Trong phiên này có hai thao tác vượt:

- **Mở trang "Tra giá theo loại hàng" lần đầu: 8,5 s.** Bảng "Danh mục đang rà" (433 dòng) mất 8,5 s, trong đó truy vấn DAX 7,0 s; hai biểu đồ "Giá theo số lượng mua" và "Xu hướng giá theo quý" mất khoảng 2,8 s. Đây là ngoại lệ đã chấp nhận (bảng nhóm theo loại hàng × đơn vị gốc, xem `docs/powerbi_guide.md`). Quay lại trang lần sau mất 1,9 s.
- **Tìm tên `hiệu chuẩn` lần đầu: 3,05 s**, vượt ngưỡng 3 s khoảng 50 ms. Bảng "Sản phẩm" mất 2,7 s (truy vấn DAX 2,4 s, 150 dòng). Hai lần sau còn 1,1 s.

Hướng xử lý (chưa làm vì mã nguồn đã đóng băng): giảm số phép tính theo dòng trong measure `Đơn vị tính giá`; giữ giới hạn Top 150 ở bảng "Sản phẩm".

## Hạn chế của phép đo

- Một máy, một phiên, 3 lần lặp: chưa đo phân tán giữa các lần chạy hay giữa các máy.
- Lần đầu khác lần sau một phần vì bộ nhớ đệm của công cụ truy vấn, một phần vì từ khóa khác nhau; không tách được hai nguyên nhân này từ tệp ghi.
- Performance Analyzer đo từ lúc Desktop nhận thao tác, không gồm độ trễ của người bấm.
