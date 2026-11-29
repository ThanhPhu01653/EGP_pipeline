# Đáp án đối chiếu Power BI — 5 loại hàng của bộ đề 20 (29/11/2026)

Mục đích: thứ Hai so số trên Power BI (trang 1, trang 2) với các số dưới đây. Không điền cột `HT_` của `reports/kich_ban_kiem_thu/bo_de_20.xlsx`; không dùng công cụ rà báo giá.

## Nguồn và cách tính
- Dữ liệu: `gold` hiện hành (pipeline nạp 29/11 21:37, run Silver `20261129_213201_453812`, 1.031.433 dòng fact, **ngày mốc dữ liệu 28/11/2026**). Nạp lại Gold từ cùng Silver (`--only gold`) không đổi các số này; chạy crawl/Silver mới thì đổi.
- SQL chỉ đọc: `reports/powerbi_check/dap_an.sql` (kết quả thô: `dap_an_ketqua.txt`). Tính **độc lập** từ `fact_trung_thau` + dim, rồi so với `gold.v_tra_cuu_loai_hang`: **khớp 15/15 dòng** (số dòng sạch, số sản phẩm, số đơn vị mua, P25, trung vị, P75, cửa sổ).
- Dòng sạch: `price_flag = 'none'`, `base_unit` không rỗng, `gia_don_vi_goc > 0`. Giá = `gia_don_vi_goc` (giá theo đơn vị gốc, không trộn đơn vị trong một phân vị).
- Phân vị nội suy tuyến tính (`percentile_cont` = `PERCENTILEX.INC` của DAX).
- Cửa sổ: tính từ ngày mốc 28/11/2026, `ngày >= mốc − N tháng`; 12 tháng, nếu dưới 3 dòng sạch thì 24, rồi 36. Cột `n12`, `n24` là số dòng sạch trong 12, 24 tháng. (Khác khung tra tay 23/11/2025–22/11/2026 của bộ đề: mốc Power BI là 28/11.)
- "Số lần trúng" = số dòng sạch trong cửa sổ; "số đơn vị mua" = số `buyer_key` khác nhau (bỏ −1) trong các dòng đó.
- **Ánh xạ mặt hàng bộ đề → loại hàng là do tôi chọn** (chủ dự án kiểm lại): Cholesterol → `SH.CHOL.THUOC_THU` (mặc định thuốc thử, đã chốt 29/11); Glucose-GOD PAP → `SH.GLU.THUOC_THU`; Găng tay không tiệt trùng → `GT.KHAM`; Giường bệnh nhân → `GIUONG-BN`; Máy điện châm → `DIEN-CHAM`.
- Mỗi loại hàng có nhiều đơn vị gốc; trên Power BI phải chọn đúng một đơn vị gốc mới ra đúng số dưới đây.

## Kết quả (đơn vị tiền: đồng)

| Loại hàng | Đơn vị gốc | Cửa sổ (tháng) | n12 | n24 | Số lần trúng | Số sản phẩm | Số đơn vị mua | P25 | Trung vị | P75 | Ngày gần nhất |
|---|---|---|---|---|---|---|---|---|---|---|---|
| SH.CHOL.THUOC_THU | ml | 12 | 161 | 387 | 161 | 43 | 144 | 3.500 | 5.240 | 8.829 | 27/11/2026 |
| SH.CHOL.THUOC_THU | hộp | 12 | 306 | 711 | 306 | 65 | 251 | 2.022.947,5 | 2.835.000 | 4.200.000 | 27/11/2026 |
| SH.CHOL.THUOC_THU | test | 12 | 73 | 134 | 73 | 13 | 55 | 1.748 | 1.749 | 2.243 | 21/11/2026 |
| SH.CHOL.THUOC_THU | lọ | 12 | 5 | 13 | 5 | 2 | 4 | 122.500 | 124.845 | 686.700 | 17/11/2026 |
| SH.GLU.THUOC_THU | ml | 12 | 170 | 409 | 170 | 47 | 148 | 2.100 | 3.500 | 5.880 | 27/11/2026 |
| SH.GLU.THUOC_THU | hộp | 12 | 341 | 781 | 341 | 74 | 274 | 1.345.000 | 2.145.000 | 3.869.250 | 27/11/2026 |
| SH.GLU.THUOC_THU | test | 12 | 83 | 159 | 83 | 15 | 61 | 1.748 | 1.800 | 2.771 | 21/11/2026 |
| SH.GLU.THUOC_THU | lọ | **24** | 2 | 11 | 11 | 3 | 7 | 72.000 | 74.000 | 153.295 | 26/08/2026 |
| SH.GLU.THUOC_THU | cái | 12 | 7 | 10 | 7 | 1 | 6 | 1.055 | 1.083 | 1.186,5 | 12/11/2026 |
| GT.KHAM | đôi | 12 | 563 | 1.233 | 563 | 56 | 410 | 1.029 | 1.150 | 1.400 | 27/11/2026 |
| GT.KHAM | hộp | 12 | 4 | 5 | 4 | 2 | 2 | 81.250 | 81.250 | 81.437,5 | 17/08/2026 |
| GT.KHAM | cái | **24** | 2 | 6 | 6 | 2 | 5 | 1.112,5 | 3.725 | 10.867,5 | 10/08/2026 |
| GIUONG-BN | cái | 12 | 45 | 112 | 45 | 18 | 30 | 4.000.000 | 6.499.500 | 8.775.000 | 24/11/2026 |
| DIEN-CHAM | cái | 12 | 55 | 152 | 55 | 7 | 55 | 1.603.250 | 1.800.000 | 2.275.000 | 25/11/2026 |
| DIEN-CHAM | máy | 12 | 5 | 14 | 5 | 2 | 5 | 1.600.000 | 1.850.000 | 1.942.500 | 11/11/2026 |

**Lưu ý v6 (loại hàng, chưa duyệt)**: bảng trên đúng với Gold hiện hành (loại hàng v5). Nếu mã v6 (`reports/loai_hang_v1/REPORT_v6.md`) vào Gold qua lượt chạy kế tiếp, dòng `SH.GLU.THUOC_THU` / `cái` biến mất (toàn bộ 12 dòng sạch trong 36 tháng là "Ống nghiệm Glucose (Glucose tubes)"); 14 dòng còn lại không đổi theo đo trên các cặp này. Chạy lại `dap_an.sql` sau mỗi lượt nạp Gold mới.

## Cách đọc khi so với Power BI
- Hai ca **tự mở rộng cửa sổ lên 24 tháng** (n12 < 3): `SH.GLU.THUOC_THU` / lọ và `GT.KHAM` / cái. Nếu Power BI vẫn báo 12 tháng ở hai ca này thì measure cửa sổ sai.
- Cờ trong `v_tra_cuu_loai_hang` (không phải số cần so, để biết nhãn trang 1 phải khác nhau): `don_vi_dong_goi = TRUE` cho hộp, lọ ở Cholesterol; hộp, lọ ở Glucose; hộp ở găng tay (đơn vị gốc là bao bì không rõ quy cách, giá không so được với giá theo ml/test). `khoang_gia_chua_dong_nhat = FALSE` cho cả 15 cặp. `du_lieu_du = TRUE` cho cả 15 cặp (≥ 3 dòng sạch); `it_du_lieu = FALSE` cho cả 5 loại hàng (≥ 10 dòng sạch trong 24 tháng).
- Cặp nhiều dòng nhất trùng đơn vị của bộ đề: Cholesterol, Glucose (`Ml`) → dòng `ml`; Găng tay (`Hộp`) → dòng `hộp` chỉ 4 dòng, trong khi 563 dòng nằm ở `đôi`; Giường (`Cái`) → `cái`; Máy điện châm (`Máy`) → `máy` 5 dòng, còn 55 dòng ở `cái`.
- Dòng sạch ở đây là mức loại hàng. Trang 2 (sản phẩm) lọc thêm theo sản phẩm nên số nhỏ hơn; đối chiếu trang 2 bằng cách lọc cùng loại hàng + đơn vị gốc rồi cộng các sản phẩm (tổng số lần trúng = cột "Số lần trúng").
- Dung sai đề xuất (chưa kiểm trên Power BI): số nguyên (số lần trúng, số sản phẩm, số đơn vị mua) phải khớp tuyệt đối; giá chênh vài phần nghìn đồng là do làm tròn số thực, chênh lớn hơn là lỗi measure hoặc lọc.

## Kiểm trang 2 (chi tiết sản phẩm): Cholesterol / ml / cửa sổ 12 tháng

Bộ lọc: loại hàng `SH.CHOL.THUOC_THU`, đơn vị gốc `ml`, dòng sạch, 12 tháng tính từ mốc 28/11/2026 (cửa sổ 12 vì n12 = 161 ≥ 3). SQL chỉ đọc: `dap_an_trang2_top.sql`, `dap_an_trang2_mau.sql` (kết quả thô: `dap_an_trang2_top_ketqua.txt`, `dap_an_trang2_mau_ketqua.txt`). Tổng khớp bảng trên: 161 dòng, 144 đơn vị mua. Có 63 nhà thầu khác nhau.

**Top 5 nhà thầu theo số lần trúng**

| Mã nhà thầu | Nhà thầu | Số lần trúng |
|---|---|---|
| vn0305973476 | CÔNG TY TNHH THƯƠNG MẠI - DỊCH VỤ VẬN CHUYỂN GIAO NHẬN XUẤT NHẬP KHẨU THỜI ĐẠI MỚI | 13 |
| vn2800588271 | CÔNG TY CỔ PHẦN THIẾT BỊ VẬT TƯ Y TẾ THANH HÓA | 12 |
| vn0312862086 | CÔNG TY TNHH THIẾT BỊ KHOA HỌC KỸ THUẬT QUANG PHÁT | 11 |
| vn0309503658 | CÔNG TY TNHH THƯƠNG MẠI THIẾT BỊ Y TẾ VẠN KHANG | 9 |
| vn0107622998 | CÔNG TY TNHH THIẾT BỊ VẠN AN | 7 |

**3 dòng mẫu** (3 dòng mới nhất; cùng ngày thì `fact_id` lớn hơn trước). Số lượng và giá theo đơn vị gốc (`so_luong_goc`, `gia_don_vi_goc`); cột Số lượng và Đơn giá của bảng trang 2 trên Power BI là `so_luong`, `don_gia` theo đơn vị trong thông báo nên có thể khác hai cột này.

| Ngày | Đơn vị mua | Nhà thầu | Mã TBMT | Số lượng (ml) | Giá (đồng/ml) |
|---|---|---|---|---|---|
| 27/11/2026 | Trung Tâm Y tế Huyện Đức Linh | CÔNG TY TNHH THƯƠNG MẠI - DỊCH VỤ VẬN CHUYỂN GIAO NHẬN XUẤT NHẬP KHẨU THỜI ĐẠI MỚI | IB2600583266 | 6.480 | 4.741 |
| 27/11/2026 | TRUNG TÂM Y TẾ HUYỆN BÌNH ĐẠI | CÔNG TY TNHH THIẾT BỊ HOÀNG QUÂN | IB2600547408 | 8.000 | 8.500 |
| 23/11/2026 | Bệnh viện Phong và Da Liễu tỉnh Sơn La | CÔNG TY TNHH CÔNG NGHỆ Y TẾ ANH KIÊN | IB2600580719 | 3.600 | 7.000 |

Cách so: ở trang 2 lọc loại hàng + đơn vị gốc `ml`, chưa chọn sản phẩm: thẻ `So lan trung` phải là 161 và `So don vi mua` 144. Bảng từng lần trúng hiện cả dòng bị cờ và mọi thời gian nên dài hơn 161 dòng; muốn đếm đúng 161 thì lọc thêm `price_flag` = none và `dim_thoi_gian[ngay]` từ 28/11/2025 (tạm thời, chỉ để kiểm). Nhà thầu: biểu đồ Q7 dùng `So lan trung tat ca` (mọi dòng kể cả bị cờ, mọi thời gian) nên **không** trùng cột "Số lần trúng" ở trên (chỉ dòng sạch 12 tháng); muốn so với bảng này thì lọc thêm `price_flag` = none và 12 tháng.

## Kiểm ô tìm theo tên và bảng chính nhiều loại hàng (trang 1)

- Tìm `túi đựng nước tiểu` (không phân biệt hoa thường), chọn tất cả kết quả, mốc 28/11/2026 (`dap_an_tim_kiem.sql`, kết quả `dap_an_tim_kiem_ketqua.txt`; mọi sản phẩm khớp đều chưa có loại hàng):

| Đơn vị gốc | Cửa sổ (tháng) | n12 | n24 | Số lần trúng | Số sản phẩm | Số đơn vị mua | P25 | Trung vị | P75 |
|---|---|---|---|---|---|---|---|---|---|
| cái | 12 | 330 | 766 | 330 | 23 | 319 | 4.551,75 | 5.162,5 | 5.880 |
| túi | 12 | 17 | 25 | 17 | 3 | 16 | 4.850 | 5.250 | 5.600 |

- Bảng chính khi chọn 5 loại hàng của bộ đề: 15 dòng, đúng 15 dòng của bảng đáp án đầu file.
- Q5, nhóm nước sản xuất cho Cholesterol / ml (từ `gold.v_gia_theo_nhom_nuoc`, để so biểu đồ theo vùng; DAX cũng áp cửa sổ riêng cho từng nhóm): EU ngoài G7 (12 tháng; 70 dòng; 3.447,5 / 4.800 / 6.402,75), G7 (12; 61; 3.929 / 6.800 / 9.104), Khác (12; 20; 3.045 / 5.177 / 7.800), Trung Quốc (12; 9; 7.200 / 7.800 / 8.000), **Chưa xác định (24 tháng**; 7; 2.750 / 3.542 / 5.794).
