# Hướng dẫn Power BI cho EGP (cập nhật 11/12/2026)

Báo cáo tra cứu giá trúng thầu thiết bị y tế cho cán bộ mua sắm bệnh viện: `powerbi/EGP_TraCuuGia.pbip` (định dạng PBIP: mô hình ngữ nghĩa TMDL + báo cáo PBIR), nạp từ Gold PostgreSQL (`localhost:5432`, `egp_gold`). Trả lời Q1 (giá theo loại hàng), Q2 (theo sản phẩm, xuất danh sách), Q5 (theo hãng, nhóm nước), Q6 (xu hướng, mua số lượng lớn), Q7 (nhà thầu). Q3, Q4 (trang rà danh mục) đã bỏ; Q8 chưa làm. Tài liệu này mô tả đúng bản dựng hiện tại; chữ **[đo]** nghĩa là có số đo thật, **[chưa kiểm]** nghĩa là chưa xem trên màn hình hay chưa đo.

## 0. Trạng thái (11/12/2026)

**Chỉnh hiển thị 20/12/2026 (chỉ tên hiển thị, định dạng, chú thích; không đổi measure tính số):** (1) bảng "Từng lần trúng" (trang Tra theo sản phẩm và Chi tiết loại hàng): tổng độ rộng cột 1.815 (trước 1.971–2.030, vượt khung 1.888) nên cột "Mã TBMT" không còn bị cắt bởi thanh cuộn ngang; (2) chân trang Tra giá theo loại hàng đổi thành "…trong cửa sổ 12 tháng gần nhất; dưới 3 dòng sạch thì mở rộng lên 24, rồi 36 tháng (xem thẻ "Cửa sổ đã dùng")" (chữ tĩnh, theo measure `Cửa sổ (tháng)`: nếu đổi ngưỡng ở thư mục `0 Tham số` thì phải sửa chữ này); (3) ô tìm loại hàng: trước khi sửa đo bằng DAX thấy `SEARCH("ống nghiệm")` ra 4 loại hàng, `SEARCH("ong nghiem")` ra 0 (lỗi chức năng); **đã sửa trong cùng ngày** bằng cột `dim_loai_hang[ten_tim_loai_hang]` (xem mục 17, "Ô tìm loại hàng không dấu"), gợi ý thành "Gõ tên loại hàng, có hoặc không dấu, ví dụ ong nghiem…"; (4) header: "cập nhật 02:36 13/12/2026" (thêm năm, measure `Dòng tiêu đề dữ liệu`); (5) biểu đồ phân tán: tiêu đề trục Y "Giá theo đơn vị gốc (đ)"; câu "Giá ở đơn số lượng lớn so với đơn nhỏ: −16,4% (cả loại hàng, chưa tách hãng)" và câu xu hướng 12 tháng dùng dấu trừ "−" (U+2212, định dạng `"+0.0%;""−""0.0%;0.0%"`); (6) trang Chất lượng dữ liệu: "Dòng sau thu thập", "Thu thập đến ngày"; (7) "Số lần trúng" thành "Lần trúng hợp lệ" ở thẻ và cột bảng của ba trang giá (Tra giá theo loại hàng, Tra theo sản phẩm, Chi tiết loại hàng); không đổi ở Tổng quan ("Lần trúng" là mọi dòng); (8) biểu đồ HHI: nhãn hai đường tham chiếu "1.000 · tập trung vừa" và "1.800 · tập trung cao" (ảnh chụp cho thấy nhãn ở vị trí mặc định, đầu đường phía trên, đè lên cột dài nhất; Power BI không có thiết lập dịch nhãn, chỉ chọn trên/dưới nên chuyển cả hai nhãn xuống cuối đường (`dataLabelVerticalPosition = under`), nơi biểu đồ xếp giảm dần luôn có cột ngắn nhất, hai nhãn đều nằm bên trái đường nên không chồng nhau; ảnh chụp lại 20/12 xác nhận nhãn nằm ở cuối đường, không bị cột chèn; theo nguồn đã ghi ở `reports/tong_quan/REPORT.md`: 1.000–1.800 vừa, trên 1.800 cao; **không** ghi "dưới 1.000 ít tập trung" vì nguồn trong repo không nêu nhãn đó). Kiểm: `kiem_bo_cuc.py` 0 LỖI, 151 tệp đúng lược đồ, `kiem_dap_an.py` 28/28 KHỚP (`reports/powerbi_check/ket_qua_kiem_20261220_1837.md`, chạy sau khi thêm cột tìm loại hàng). Ảnh chụp lại 20/12 đã soát: đủ cột Mã TBMT, chân Hình 3.5b không bị cắt, tiêu đề có năm, trục Y có "(đ)"; hai việc phát hiện khi soát đã sửa (nhãn HHI đè cột; tiêu đề cột "Lần trúng hợp lệ" ở trang Tra giá theo loại hàng xuống dòng cụt, nới cột từ 120 lên 150; ảnh chụp lần sau cho thấy nới làm bảng vượt khung và hiện thanh cuộn ngang nên thu cột "Loại hàng" từ 430 xuống 390, tổng 1.840). Ảnh 3.5a và 3.7b chụp lại sau các sửa này đã soát và đạt.

**Cập nhật 19/12/2026 (đóng băng dữ liệu, một ngày mốc duy nhất):** `Ngày mốc dữ liệu` nay là ngày đăng lớn nhất trong fact = **11/12/2026**; header trang Tổng quan đọc "Dữ liệu đến 11/12/2026 · cập nhật 02:36 13/12" (đã xác nhận qua truy vấn mô hình đang mở); `kiem_dap_an.py` 28/28 khối KHỚP, báo cáo `reports/powerbi_check/ket_qua_kiem_20261219_0132.md`. Các số "dữ liệu đến 12/12" trong đoạn kiểm 13/12 dưới đây là của định nghĩa cũ. Xem `docs/dong_bang_1912.md`.

**Kiểm mốc 13/12 (sau lượt chốt, mã đã đóng băng, chỉ kiểm không sửa):** Gold lượt `20261213_021701` (1.041.138 dòng, dữ liệu đến 12/12/2026, ngày giao dịch cuối 11/12). Desktop mở `.pbip`, Refresh xong. `kiem_dap_an.py` **28/28 khối KHỚP**, gồm lần chạy thật đầu tiên của khối 12g, 12h (2 khối 7b, 10 chưa có SQL độc lập, chạy được); `do_o_tim.py` 61 truy vấn × 3 ô **hụt 0** (ô Tên thừa 1, cùng sản phẩm chứa ký tự U+00AD như mục 17); DMV 145 measure, 139 cột **0 lỗi**; bảng `etl_run_log` nạp được 3 lượt chạy; `kiem_bo_cuc.py` 0 LỖI; 151 file đúng lược đồ. `dim_nhom_hang.nhom_cap_2` trong mô hình hiện `Nhóm 1: …` đến `Nhóm 9: …` (tên dài cắt ở 60 ký tự). Báo cáo: `reports/powerbi_check/ket_qua_kiem_20261213_1710.md`, `o_tim_hut.csv`. **[chưa xem trên màn hình]**: chữ "Nhóm n:" ở các biểu đồ trang Tổng quan (chờ ảnh chụp của chủ dự án).

**Cập nhật 11/12 (cột tên mới, sửa ô tìm, sửa trang Tổng quan):** Gold lượt `20261211_144547` (1.037.255 dòng, 44 điều kiện đạt). Mô hình 145 measure, 139 cột, culture `en-US`, DMV **0 lỗi**; `kiem_dap_an.py` **28/28 khối KHỚP** (2 khối chưa có đáp án SQL độc lập); đo ô tìm **hụt 0** (mục 17); `kiem_bo_cuc.py` 0 LỖI; 151 file đúng lược đồ. **[chưa xem trên màn hình]**: thẻ khi trống, tooltip model, tiêu đề động, biểu đồ theo tháng, định dạng số kiểu Việt.

**Cập nhật 07/12 (không ghi cứng số liệu; đo ô tìm):** mô hình 130 measure (thêm 12 measure ở thư mục `0 Tham số`), 134 cột, 17 partition, DMV **0 lỗi**. Lệnh kiểm tự sinh đáp án (mục 11) trên Gold mốc 05/12/2026: **26/27 khối KHỚP, khối 11c LỆCH** (ô tìm chuỗi `roche`, mục 17; chưa sửa, chờ chủ dự án quyết); 2 khối (7b, 10) chưa có đáp án SQL độc lập. Việc gom hằng số không đổi kết quả: giá trị DAX của 29 khối (3.072 ô) trước và sau giống hệt (đo khi khối 11c còn dùng chuỗi `roche diagnostics`). `kiem_bo_cuc.py` 0 LỖI. Câu "khoảng 17%" ở trang 3 đã bỏ; **[chưa xem trên màn hình]**.

**Cập nhật 05/12 (thêm trang Tổng quan, đổi màu):** mô hình 118 measure, 134 cột, DMV **0 lỗi**; chạy lại toàn bộ file kiểm: 119 phép so **KHỚP**, không phép nào lệch, gồm 8 khối của trang Tổng quan (12a–12h, mục 15). Thời gian truy vấn tương đương từng visual của trang Tổng quan dưới 0,2 s, kể cả khi lọc Năm và Nhóm hàng cấp 1 (đo bằng truy vấn tự dựng, không phải truy vấn lấy từ log Desktop). Chủ dự án đã mở xem trang và chấp nhận bảng màu mới và thẻ giá trị. Phần còn lại của mục 0 mô tả lần kiểm 02/12.

**Đã kiểm bằng chạy thật** (ADOMD trên Analysis Services cục bộ của Power BI Desktop đang mở, DMV `TMSCHEMA_MEASURES`/`TMSCHEMA_COLUMNS`, các khối trong `DAXQueries/kiem_tra_dap_an.dax`):
- Lần kiểm cuối trên bản có 98 measure, 106 cột: **0 lỗi** DMV; 60 phép so ở các khối có cột KẾT QUẢ đều **KHỚP**, gồm khối 1 (15 dòng loại hàng × đơn vị), 5 (tìm tên), 6 và 6b–6c (Q5), 8 (Q6), 10 (tên nhà thầu), 11a–11c (tìm theo model, hãng) và 11g (loại hàng nhiều đơn vị: găng tay khám, ra số của "đôi"). Đáp án tính độc lập bằng SQL trên Gold (`reports/powerbi_check/*.sql`, kết quả `*_ketqua.txt`). Mốc dữ liệu 28/11/2026, Gold 1.031.433 dòng.
- Các khối kiểm câu chữ (11d, 11e, 11f) chạy cùng lần và ra đúng câu kỳ vọng ghi trong tên cột.
- Bố cục: `powerbi/tools/kiem_bo_cuc.py` **0 LỖI** trên 118 visual; kiểm lược đồ chính thức của Microsoft (visualContainer 2.13.0, page 2.1.0, report 3.3.0) 124 file 0 lỗi.
- Thời gian **[đo]** (chạy lại truy vấn thật của Desktop): bảng "Sản phẩm" tìm hãng `roche` (Top 150) 2,09 s; "Từng lần trúng" 0,63 s; Top 10 nhà thầu 0,32 s; mọi thẻ số 0,03–0,23 s; tìm tên `túi đựng`: bảng "Sản phẩm" 1,26 s, "Từng lần trúng" 0,65 s. **Bảng "Danh mục đang rà" ở trang 1 mất khoảng 7 s** khi mở lạnh (đo lại 13/12 bằng Performance Analyzer: truy vấn DAX 7,0 s, cả trang 8,5 s), vượt mục tiêu 3 s; chủ dự án chấp nhận (ngoại lệ).

**Chưa kiểm:** bản dựng cuối ngày 02/12 (hàng lọc cao 88, trục tháng liên tục, tắt dòng Total, theme cập nhật, dòng ghi chú dưới thẻ rút ngắn) chưa được xem trên màn hình; trang 3 chưa xem sau khi đổi bố cục; phần dưới (cuộn tiếp) của các trang chưa có ảnh; thời gian lọc "contains" của ô Model trên Desktop chưa đo bằng truy vấn thật của slicer (chỉ đo truy vấn do trợ lý dựng: 0,31–0,55 s); xuất Excel chưa thử; chạy trên Power BI Service chưa thử; vạch lỗi P25–P75 chưa làm.

**Cách mở:** mở `powerbi/EGP_TraCuuGia.pbip` trong Power BI Desktop, Home → Refresh, nhập tài khoản PostgreSQL `egp` khi được hỏi (mật khẩu không nằm trong file). Khi đóng Desktop chọn **Không lưu** nếu không chủ ý sửa: Desktop ghi đè file TMDL/JSON bằng bản trong bộ nhớ.

## Năm trang

| Trang | Hiện trên thanh nút | Vai trò |
|---|---|---|
| 1. Tra giá theo loại hàng | Có | Lối vào theo loại hàng (Q1, Q5, Q6) |
| 2. Tra theo sản phẩm | Có | Lối vào theo tên, hãng, model (Q2, Q7); không có trường drill-through |
| Chi tiết loại hàng | **Ẩn** (đích drill-through) | Từ trang 1, theo loại hàng + đơn vị gốc; cùng visual và measure với trang 2 |
| Tổng quan | Có (sau "Tra theo sản phẩm") | Quy mô thị trường, cơ cấu nhóm hàng, tập trung nguồn cung, độ phân tán giá (mục 15) |
| 3. Chất lượng dữ liệu | Có | Mốc dữ liệu, lịch sử chạy, cờ giá |

Ngoài năm trang trên có một trang tooltip ẩn "Tooltip sản phẩm" (480 × 160): hiện `model_goc` nguyên văn khi rê chuột lên một dòng của bảng "Sản phẩm".

Tách trang đích drill-through khỏi trang 2 (quyết định 02/12): trang đích drill-through giữ bộ lọc drill-through ("Keep all filters") và nút "Xóa lựa chọn" (Clear all slicers) không xóa được bộ lọc đó; một trang vừa là đích drill-through vừa là trang tìm độc lập làm người dùng bị kẹt bộ lọc loại hàng + đơn vị. Không dùng bookmark, không đồng bộ slicer giữa các trang.

## 1. Kết nối và chế độ nạp

- Nguồn: PostgreSQL, server `localhost`, cổng 5432, cơ sở dữ liệu `egp_gold` (Power BI Desktop chạy trên Windows cùng máy với PostgreSQL). Dùng tài khoản `egp` theo `docs/gold_setup.md` (tôi chưa kiểm tài khoản này có bị giới hạn quyền ghi không); không ghi mật khẩu vào file `.pbix` chia sẻ.
- **Import, không DirectQuery.** Fact khoảng 1,03 triệu dòng, 17 cột dùng, vừa bộ nhớ Power BI. Lý do chọn: (1) `PERCENTILEX.INC` không dịch được sang SQL nên DirectQuery sẽ kéo cả dòng về mỗi lần bấm lọc; (2) dữ liệu chỉ đổi mỗi lượt pipeline (hằng tuần), không cần thời gian thực; (3) trang tra giá cần lọc nhanh theo tỉnh và thời gian. Làm mới bằng tay sau mỗi lượt pipeline (quyết định D10): Home → Refresh.
- **Phải nạp `gold.v_fact_trung_thau_pbi`, không nạp `gold.fact_trung_thau`.** Bảng gốc có 3 dòng `gia_tri_uoc_tinh` (9,2e13; 1,47e14; 1,7e15) làm Npgsql 4.0.17 của Power BI không đọc được `numeric(38,15)` thành System.Decimal. View ép các cột số sang `double precision`. Chi tiết và nguồn: `reports/powerbi_check/REPORT.md`. Lỗi này suy ra từ mã nguồn Npgsql và số liệu, **chưa tái hiện trong Power BI**: thứ Hai thử nạp cả hai để xác nhận.
- View được tạo lại mỗi lượt nạp trong `gold_staging` rồi theo schema đổi tên thành `gold`; đã có trong `gold` từ lượt `--only gold` 29/11 22:41 (đọc lại 29/11: `gold.v_fact_trung_thau_pbi` 1.031.433 dòng; `numeric_scale_check.py gold` không còn cột numeric nào của view/`v_tra_cuu_gia` trong danh sách, 3 dòng vi phạm chỉ còn ở bảng `fact_trung_thau`).

## 2. Bảng cần nạp (chỉ cột cần dùng)

Trong Power Query, chọn bảng/view rồi dùng Choose Columns; bỏ cột còn lại. Đặt tên bảng như cột "Tên trong mô hình".

| Tên trong mô hình | Nguồn (schema gold) | Cột nạp (kiểu Power BI) |
|---|---|---|
| fact | v_fact_trung_thau_pbi | fact_id (số nguyên), date_key, buyer_key, product_key, manufacturer_id, origin_key, province_key (số nguyên), nhieu_tinh (đúng/sai), so_luong_goc, gia_don_vi_goc (Decimal number), base_unit (văn bản), identity_tier, price_flag (văn bản), **contractor_key** (số nguyên), **ma_tbmt** (văn bản), **so_luong**, **don_gia** (Decimal number; số lượng và đơn giá theo đơn vị ghi trong thông báo, cho bảng từng lần trúng) |
| dim_thoi_gian | dim_thoi_gian | date_key (số nguyên), ngay (Date), thang, quy, nam (số nguyên), nam_thang (văn bản) |
| dim_san_pham | dim_san_pham | product_key, loai_hang_key (số nguyên), ten_hien_thi, ten_hang, model_goc, model_hien_thi, unit_compare, base_unit, ma_loai_hang, ten_tim_kiem_gold (văn bản), is_generic_model (đúng/sai), ti_le_model_nhieu_ma (Decimal number); `model_tim_kiem` của Gold đổi tên thành `model_tim_kiem_gold` khi nạp |
| dim_loai_hang | dim_loai_hang | loai_hang_key (số nguyên), ma_loai_hang, ten_loai_hang, nhom_hang (văn bản), it_du_lieu (đúng/sai) |
| dim_nha_thau | dim_nha_thau | contractor_key (số nguyên), ma_nha_thau, ten_nha_thau (văn bản) |
| dim_hang | dim_hang | manufacturer_id (số nguyên), ten_hien_thi, hang_tim_kiem (văn bản), la_nhieu_hang (đúng/sai) |
| dim_don_vi_mua | dim_don_vi_mua | buyer_key (số nguyên), ten_don_vi (văn bản) |
| dim_tinh | dim_tinh | province_key (số nguyên), ten_tinh, loai (văn bản) |
| dim_xuat_xu | dim_xuat_xu | origin_key (số nguyên), ten_nuoc, nhom_nuoc_sx (văn bản) |
| etl_run_log | etl.etl_run_log (schema `etl`, không phải `gold`) | run_id, status, failed_step (văn bản), started_at, finished_at (Date/Time), crawl_rows, silver_rows, gold_fact_rows (số nguyên), latest_data_date (Date) |
| dim_nhom_hang | dim_nhom_hang | group_key (số nguyên), nhom_cap_1, nhom_cap_2 (văn bản); thêm `fact[group_key]` (05/12) |
| tra_cuu_loai_hang | v_tra_cuu_loai_hang | tất cả cột (dùng cho cờ `don_vi_dong_goi`, `khoang_gia_chua_dong_nhat`, và để so số) |

Ghi chú:
- **Không nạp** `comparison_key`, `model_loose`, `ten_thiet_bi` của `dim_san_pham` (chuỗi rất dài, có dòng hàng nghìn ký tự, làm nặng mô hình mà không dùng). Không cần `group_key`, `gia_tri_uoc_tinh` cho các trang này. `contractor_key`, `ma_tbmt`, `so_luong`, `don_gia` cần cho bảng từng lần trúng ở trang 2 (Q2, Q7); `dim_nha_thau` có dòng −1 `Không xác định` (1 dòng fact ở lượt 29/11); `ma_tbmt` không rỗng ở dòng nào.
- `dim_*` đều có dòng khóa −1 (không rõ), nên fact luôn nối được; dòng −1 hiện là một giá trị "không rõ" trong slicer. `dim_thoi_gian` dòng −1 không có ngày; fact không có dòng nào `date_key = -1` ở lượt 29/11.
- 361.501 dòng fact có `product_key = -1` (chưa gán sản phẩm), 20.280 dòng `base_unit` rỗng: chúng không vào so giá (xem measure) nhưng vào trang chất lượng.
- Giá trị mã: `price_flag` có 5 giá trị `none`, `price_outlier`, `suspected_total`, `no_group`, `not_evaluated`; `identity_tier` có `identified`, `pending`, `unidentified`.

## 3. Quan hệ (Model view)

Tất cả nhiều-một, bộ lọc một chiều (từ chiều sang fact); mọi khóa fact đều có dòng tương ứng ở chiều nhờ khóa −1:

| Từ (nhiều) | Đến (một) |
|---|---|
| fact[date_key] | dim_thoi_gian[date_key] |
| fact[buyer_key] | dim_don_vi_mua[buyer_key] |
| fact[product_key] | dim_san_pham[product_key] |
| fact[manufacturer_id] | dim_hang[manufacturer_id] |
| fact[origin_key] | dim_xuat_xu[origin_key] |
| fact[province_key] | dim_tinh[province_key] |
| fact[contractor_key] | dim_nha_thau[contractor_key] |
| dim_san_pham[loai_hang_key] | dim_loai_hang[loai_hang_key] |
| fact[group_key] | dim_nhom_hang[group_key] |

`dim_loai_hang` nối qua `dim_san_pham` (fact không có khóa loại hàng): bộ lọc chạy dim_loai_hang → dim_san_pham → fact. `etl_run_log` và `tra_cuu_loai_hang` không có quan hệ (tra bằng `LOOKUPVALUE`). Không bật lọc hai chiều.

## 4. Bố cục thật (lưới 16 px, trang 1920 px rộng, Fit to width)

Trang 1 cao 1866, trang 2 và trang ẩn cao 1792, trang 3 cao 1080. Khung chung: header y0 cao 80; thanh tìm (hoặc thanh ngữ cảnh) y96 cao 96; hàng lọc y208 cao 88; thân trang từ y312; chân trang cách visual cuối 16 và cao 36. Lề 16; sáu thẻ số chia đều chiều rộng 1888 (thẻ cuối bù phần lẻ); hai biểu đồ cạnh nhau rộng 936 ở x16 và x968. Hiển thị `FitToWidth`: người dùng cuộn dọc.

Khác yêu cầu bố cục ban đầu của chủ dự án (ghi lý do): hàng lọc cao 88 (yêu cầu 72: ảnh chụp thật cho thấy chữ "All" của dropdown bị cắt ở 72); trang 1 cao 1866 và trang 2 cao 1792 (yêu cầu 1760: chân trang y1710 cao 36 chạm mép dưới; trang 1 thêm 2 dòng chữ Q6 cao 72 vì không còn chỗ cho hai thẻ lớn). Nội dung: trang 1 gồm ô "Tìm loại hàng" (input slicer, Contains any, nhiều giá trị), hàng lọc Nhóm hàng, Đơn vị gốc, Tỉnh, Năm, bảng "Danh mục đang rà" với nút drill-through "Xem sản phẩm", sáu thẻ, "Giá theo hãng", "Giá theo nhóm nước sản xuất", "Xu hướng giá theo quý", "Giá theo số lượng mua" (trục log), hai dòng chữ Q6. Trang 2 có ba input slicer Tên, Hãng, Model, hàng lọc Đơn vị gốc, Tỉnh, Năm, sáu thẻ, bảng "Sản phẩm" (Top 150), "Giá theo tháng", "Top 10 nhà thầu", "Từng lần trúng". Trang ẩn thay thanh tìm bằng thanh ngữ cảnh "<loại hàng> · <đơn vị gốc>" và nút Quay lại, hàng lọc chỉ có Tỉnh, Năm.

Tọa độ thật do `powerbi/tools/kiem_bo_cuc.py --md` in ra (bỏ các lớp chữ phủ trong visual cha, tên bắt đầu `e_` hoặc kết thúc `_u`):

**Tra giá theo loại hàng** (1920 × 1866)

| Visual | Loại | x | y | rộng | cao | cao tối thiểu |
|---|---|---|---|---|---|---|
| band | textbox | 0 | 0 | 1920 | 80 | 80 |
| dataline | card | 1263 | 4 | 641 | 30 | 27 |
| nav_tra_gia_loai_hang | actionButton | 1263 | 36 | 230 | 40 | 40 |
| nav_tra_theo_san_pham | actionButton | 1509 | 36 | 185 | 40 | 40 |
| nav_chat_luong_du_lieu | actionButton | 1710 | 36 | 194 | 40 | 40 |
| s_loai | textSlicer | 16 | 96 | 1608 | 96 | 96 |
| btn_xoa | actionButton | 1640 | 96 | 264 | 96 | 40 |
| f_nhom | slicer | 16 | 208 | 300 | 88 | 88 |
| f_dv | slicer | 332 | 208 | 300 | 88 | 88 |
| f_tinh | slicer | 648 | 208 | 300 | 88 | 88 |
| f_nam | slicer | 964 | 208 | 220 | 88 | 88 |
| tbl | tableEx | 16 | 312 | 1888 | 400 | 396 |
| btn_drill | actionButton | 1712 | 316 | 180 | 32 | 32 |
| k_lan | card | 16 | 728 | 301 | 150 | 150 |
| k_dvm | card | 333 | 728 | 301 | 150 | 150 |
| k_p25 | card | 650 | 728 | 301 | 150 | 150 |
| k_tv | card | 967 | 728 | 301 | 150 | 150 |
| k_p75 | card | 1284 | 728 | 301 | 150 | 150 |
| k_cs | card | 1601 | 728 | 303 | 150 | 150 |
| q5_hang | clusteredBarChart | 16 | 894 | 936 | 400 | 360 |
| q5_nuoc | clusteredBarChart | 968 | 894 | 936 | 400 | 304 |
| q6_line | lineChart | 16 | 1310 | 936 | 400 | 320 |
| q6_sc | scatterChart | 968 | 1310 | 936 | 400 | 320 |
| q6_c1 | card | 16 | 1726 | 936 | 72 | 69 |
| q6_c2 | card | 968 | 1726 | 936 | 72 | 69 |
| foot | textbox | 16 | 1814 | 1888 | 36 | 35 |

**Tra theo sản phẩm** (1920 × 1792)

| Visual | Loại | x | y | rộng | cao | cao tối thiểu |
|---|---|---|---|---|---|---|
| band | textbox | 0 | 0 | 1920 | 80 | 80 |
| dataline | card | 1263 | 4 | 641 | 30 | 27 |
| nav_tra_gia_loai_hang | actionButton | 1263 | 36 | 230 | 40 | 40 |
| nav_tra_theo_san_pham | actionButton | 1509 | 36 | 185 | 40 | 40 |
| nav_chat_luong_du_lieu | actionButton | 1710 | 36 | 194 | 40 | 40 |
| s_ten | textSlicer | 16 | 96 | 720 | 96 | 96 |
| s_hang | textSlicer | 752 | 96 | 436 | 96 | 96 |
| s_model | textSlicer | 1204 | 96 | 420 | 96 | 96 |
| btn_xoa | actionButton | 1640 | 96 | 264 | 96 | 40 |
| f_dv | slicer | 16 | 208 | 300 | 88 | 88 |
| f_tinh | slicer | 332 | 208 | 300 | 88 | 88 |
| f_nam | slicer | 648 | 208 | 220 | 88 | 88 |
| k_lan | card | 16 | 312 | 301 | 150 | 150 |
| k_dvm | card | 333 | 312 | 301 | 150 | 150 |
| k_p25 | card | 650 | 312 | 301 | 150 | 150 |
| k_tv | card | 967 | 312 | 301 | 150 | 150 |
| k_p75 | card | 1284 | 312 | 301 | 150 | 150 |
| k_cs | card | 1601 | 312 | 303 | 150 | 150 |
| tbl_sp | tableEx | 16 | 478 | 1888 | 400 | 332 |
| q_thang | lineChart | 16 | 894 | 936 | 360 | 320 |
| q_nt | clusteredBarChart | 968 | 894 | 936 | 360 | 360 |
| tbl_tx | tableEx | 16 | 1270 | 1888 | 440 | 332 |
| foot | textbox | 16 | 1726 | 1888 | 36 | 35 |

**Chi tiết loại hàng** (1920 × 1792, trang ẩn)

| Visual | Loại | x | y | rộng | cao | cao tối thiểu |
|---|---|---|---|---|---|---|
| band | textbox | 0 | 0 | 1920 | 80 | 80 |
| dataline | card | 1263 | 4 | 641 | 30 | 27 |
| nav_tra_gia_loai_hang | actionButton | 1263 | 36 | 230 | 40 | 40 |
| nav_tra_theo_san_pham | actionButton | 1509 | 36 | 185 | 40 | 40 |
| nav_chat_luong_du_lieu | actionButton | 1710 | 36 | 194 | 40 | 40 |
| t_ngu_canh | card | 16 | 96 | 1608 | 96 | 91 |
| back | actionButton | 1640 | 96 | 264 | 96 | 40 |
| f_tinh | slicer | 16 | 208 | 300 | 88 | 88 |
| f_nam | slicer | 332 | 208 | 220 | 88 | 88 |
| k_lan | card | 16 | 312 | 301 | 150 | 150 |
| k_dvm | card | 333 | 312 | 301 | 150 | 150 |
| k_p25 | card | 650 | 312 | 301 | 150 | 150 |
| k_tv | card | 967 | 312 | 301 | 150 | 150 |
| k_p75 | card | 1284 | 312 | 301 | 150 | 150 |
| k_cs | card | 1601 | 312 | 303 | 150 | 150 |
| tbl_sp | tableEx | 16 | 478 | 1888 | 400 | 332 |
| q_thang | lineChart | 16 | 894 | 936 | 360 | 320 |
| q_nt | clusteredBarChart | 968 | 894 | 936 | 360 | 360 |
| tbl_tx | tableEx | 16 | 1270 | 1888 | 440 | 332 |
| foot | textbox | 16 | 1726 | 1888 | 36 | 35 |

**Chất lượng dữ liệu và phương pháp** (1920 × 1080)

| Visual | Loại | x | y | rộng | cao | cao tối thiểu |
|---|---|---|---|---|---|---|
| band | textbox | 0 | 0 | 1920 | 80 | 80 |
| dataline | card | 1263 | 4 | 641 | 30 | 27 |
| nav_tra_gia_loai_hang | actionButton | 1263 | 36 | 230 | 40 | 40 |
| nav_tra_theo_san_pham | actionButton | 1509 | 36 | 185 | 40 | 40 |
| nav_chat_luong_du_lieu | actionButton | 1710 | 36 | 194 | 40 | 40 |
| c_den | card | 16 | 96 | 256 | 150 | 150 |
| c_run | card | 288 | 96 | 256 | 150 | 150 |
| c_cap | card | 560 | 96 | 256 | 150 | 150 |
| c_ngay | card | 832 | 96 | 256 | 150 | 150 |
| c_tong | card | 1104 | 96 | 256 | 150 | 150 |
| c_sach | card | 1376 | 96 | 256 | 150 | 150 |
| c_xd | card | 1648 | 96 | 256 | 150 | 150 |
| tbl_run | tableEx | 16 | 262 | 1888 | 340 | 332 |
| q_co | clusteredBarChart | 16 | 618 | 1888 | 245 | 220 |
| explain | textbox | 16 | 879 | 1888 | 185 | 181 |

## 5. Quy tắc kích thước (kiểm bằng script)

1 pt = 1,333 px; một dòng chữ cao = cỡ chữ (px) × 1,4; đệm trong visual 12 px mỗi cạnh. `kiem_bo_cuc.py` đọc `visual.json`/`page.json` (mỗi visual do bộ dựng ghi chú loại, cha, số dòng, số thanh), in bảng và kiểm: nằm trong trang cách mép ≥ 16 px; không chồng nhau (trừ mục trong header và lớp chữ phủ nằm trong visual cha); hai visual kề nhau cách đúng 16 px (nếu giữa hai visual có một hàng khác thì không đòi); chiều cao ≥ mức tối thiểu.

| Loại visual | Cỡ chữ | Cao tối thiểu |
|---|---|---|
| Header trang | tên trang 20 pt, phụ 11 pt | 80 |
| Nút chuyển trang | 12 pt | 40; rộng ≥ số ký tự × 9 + 32 |
| Input slicer | tiêu đề 11 pt, ô 14 pt | 96 |
| Slicer dropdown | tiêu đề 11 pt, ô 12 pt | 88 (đo thật; yêu cầu ghi 72) |
| Thẻ số | nhãn 11 pt, số 28 pt, đơn vị 11 pt, ghi chú 10 pt | 150 |
| Ô chữ động | 12–18 pt | 2 dòng chữ + đệm 12 mỗi cạnh; bật word wrap |
| Bảng | chữ 11 pt, dòng ≈ 32 px | 36 (tiêu đề) + 40 (hàng tiêu đề cột) + 32 × số dòng; bảng chính ≥ 10 dòng |
| Biểu đồ thanh ngang | nhãn 10 pt | 80 + 28 × số thanh (Top 10: 360) |
| Biểu đồ đường, điểm | nhãn 10 pt | 320 |
| Chân trang | 10 pt | cỡ chữ × 1,4 + 16 = 36 |

Ba chỗ do trợ lý đặt (không có trong yêu cầu, ghi rõ ở đầu script): lớp chữ ghi chú nhỏ ≤ 11 pt đệm 4 thay vì 12; dòng dữ liệu ở header đệm 6; chân trang 10 pt thay vì 11 pt. Lý do: với đệm 12, các ô cao 36–42 px theo bảng tọa độ không đủ chỗ.

Quy tắc chữ: danh mục tên dài (hãng, nhóm nước, nhà thầu) dùng **thanh ngang**, vùng nhãn trục tối đa 40% (`categoryAxis.maxMarginFactor`), nhãn 10 pt; bảng bật word wrap cho tiêu đề cột và ô (`columnHeaders.wordWrap`, `values.wordWrap`), độ rộng cột cố định; thẻ chữ động bật `wordWrap`; không còn dòng Total ở mọi bảng (`total.totals = false`). Trục thời gian: quý dùng nhãn ngắn `Q2/25`; tháng dùng cột ngày đầu tháng (kiểu ngày, hiển thị `MM/yy`) trên trục liên tục để Power BI tự giãn cách nhãn. **[chưa kiểm]** nhãn tháng hết xoay chéo (bản trước dùng nhãn chữ `T07/24`, ảnh chụp cho thấy 47 nhãn xoay chéo).

Kiểu dáng đặt trong `powerbi/EGP_TraCuuGia.Report/StaticResources/RegisteredResources/egp_theme.json` (sinh bằng script, tên thuộc tính đã kiểm theo lược đồ theme của Desktop): chữ Segoe UI; tiêu đề visual 14 pt Semibold `#1F2A37`; nhãn 11 pt `#4B5563`; số trên thẻ 28 pt; nền trang `#F4F6F9`, nền visual trắng; mọi visual viền 1 px `#0F5E73`, bo góc 8 px; dải header `#0F5E73` chữ trắng; màu chuỗi dữ liệu (đổi 05/12 theo yêu cầu chủ dự án) lấy từ `dataColors` của theme: chuỗi chính ngọc lam `#0E8A8A`, chuỗi thứ hai cam đất `#D96C47` (đều tương phản trên 3:1 với nền trắng), đường mốc xám đứt `#6B7280`; tiêu đề cột bảng nền `#F0F4F8` chữ đậm, dòng xen màu rất nhạt; ô input slicer 14 pt.

## 6. Quy tắc đơn vị: không bắt người dùng chọn đơn vị

Nguyên tắc **không trộn đơn vị trong một trung vị** giữ nguyên; chỉ đổi cách chọn đơn vị. Measure dùng chung **`Đơn vị tính giá`**: trong ngữ cảnh lọc hiện tại, nếu chỉ có một đơn vị gốc có dòng sạch (36 tháng đến ngày mốc) thì lấy đơn vị đó; nếu nhiều thì lấy đơn vị có **nhiều dòng sạch nhất**, hòa thì theo thứ tự chữ. Mọi measure giá (P25, trung vị, P75, số lần trúng, số đơn vị mua, số nhà thầu, cửa sổ, nhãn, xu hướng, Q6) tính trong đơn vị đó bằng một dòng `fact[base_unit] = du` (du lấy từ measure này), không lặp điều kiện. Biến thể: `Đơn vị tính giá của loại hàng` (bỏ lọc hãng, nhóm nước, nhà thầu: mọi nhóm trong biểu đồ Q5 so cùng đơn vị) và đơn vị khi bỏ lọc nhà thầu (Top 10 nhà thầu). Đơn vị không phụ thuộc bộ lọc năm, quý, tháng nên mọi điểm trên trục thời gian cùng đơn vị. Thẻ "Số lần trúng" có dòng nhỏ: một đơn vị thì "kết quả hợp lệ"; nhiều đơn vị thì "theo ml, phổ biến nhất · còn N đơn vị khác"; ba thẻ giá ghi "đ/ml". Các đơn vị khác xem ở bảng "Danh mục đang rà" và "Sản phẩm" (mỗi đơn vị một dòng).

Kiểm: khối 11g (găng tay khám `GT.KHAM`, loại hàng có nhiều đơn vị gốc) so đơn vị được chọn và các số của nó với SQL độc lập (`reports/powerbi_check/dap_an_don_vi_tu_chon.sql`); số kỳ vọng sinh lúc kiểm (mục 11).

Hạn chế: chọn "nhiều dòng sạch nhất" có thể chọn bao bì (hộp) thay cho đơn vị đo (ml) khi bao bì phổ biến hơn; khi đó cờ "Đóng gói không rõ quy cách" ở bảng báo bao bì. Bảng "Danh mục đang rà" không phụ thuộc quy tắc này (mỗi dòng một cặp loại hàng × đơn vị).

## 7. Danh sách measure (bảng `_Measures`, 145 measure)

Bảng sinh từ TMDL ngày 11/12. Một số mô tả còn viết số của luật bằng lời.

**1 Giá tham khảo** (18 measure)

| Measure | Ý nghĩa |
|---|---|
| Ngày mốc dữ liệu | Ngày đăng kết quả lớn nhất trong bảng giao dịch (bằng measure `Ngày dữ liệu cuối trong giao dịch`); không đọc `etl_run_log`. Từ 19/12/2026 đây là định nghĩa duy nhất của ngày mốc, cùng định nghĩa với các view Gold và các phép kiểm SQL. |
| Số dòng sạch 12 tháng | Số dòng sạch (giá bình thường, có đơn vị gốc, giá lớn hơn 0) trong 12 tháng tính đến ngày mốc, theo bộ lọc hiện tại; không bị bộ lọc năm ghi đè. |
| Số dòng sạch 24 tháng | Số dòng sạch (giá bình thường, có đơn vị gốc, giá lớn hơn 0) trong 24 tháng tính đến ngày mốc, theo bộ lọc hiện tại; không bị bộ lọc năm ghi đè. |
| Số dòng sạch 36 tháng | Số dòng sạch (giá bình thường, có đơn vị gốc, giá lớn hơn 0) trong 36 tháng tính đến ngày mốc, theo bộ lọc hiện tại; không bị bộ lọc năm ghi đè. |
| Cửa sổ (tháng) | Cửa sổ thời gian đã dùng: 12 tháng; nếu dưới 3 dòng sạch thì mở rộng 24 tháng, vẫn dưới 3 thì 36 tháng (NĐ 214/2025 cho phép dùng các năm trước khi không có dữ liệu 12 tháng). |
| Số lần trúng | Số kết quả trúng thầu sạch trong cửa sổ đã dùng (NĐ 214/2025: hàng tương tự trong 12 tháng). |
| Số đơn vị mua | Số đơn vị mua (bên mời thầu) khác nhau trong cửa sổ đã dùng; bỏ dòng không xác định. |
| Số nhà thầu | Số nhà thầu khác nhau từng trúng trong cửa sổ đã dùng; bỏ dòng không xác định. |
| Số sản phẩm | Số sản phẩm (hãng + model + quy cách) khác nhau trong cửa sổ đã dùng; bỏ dòng chưa xác định sản phẩm. |
| Số tỉnh | Số tỉnh khác nhau có đơn vị mua trong cửa sổ đã dùng; bỏ dòng không xác định. |
| P25 | Mức 25% (P25) của giá theo đơn vị gốc trên các dòng sạch trong cửa sổ đã dùng; nội suy tuyến tính như percentile_cont của SQL. |
| Trung vị | Trung vị của giá theo đơn vị gốc trên các dòng sạch trong cửa sổ đã dùng; nội suy tuyến tính như percentile_cont của SQL. |
| P75 | Mức 75% (P75) của giá theo đơn vị gốc trên các dòng sạch trong cửa sổ đã dùng; nội suy tuyến tính như percentile_cont của SQL. |
| Hệ số phân tán (P75/P25) | P75 chia P25: càng lớn thì khoảng giá càng rộng, nên đọc kèm chi tiết từng sản phẩm. |
| Ngày trúng gần nhất | Ngày đăng kết quả sạch gần nhất trong cửa sổ đã dùng. |
| Số ngày từ lần trúng gần nhất | Khoảng cách (ngày) từ lần trúng gần nhất đến ngày mốc dữ liệu. |
| Nhãn so giá | Dưới 3 kết quả trong 36 tháng thì ghi Chưa đủ dữ liệu để so giá; từ 3 kết quả trở lên thì Đủ dữ liệu để so giá (mức loại hàng). |
| Cửa sổ đã dùng | Cửa sổ (12, 24 hoặc 36 tháng) đã dùng cho dòng hoặc sản phẩm đang xem; rỗng khi không có kết quả sạch, để bảng tự ẩn dòng không có số liệu. |

**1 Giá tham khảo / Nhãn hiển thị** (6 measure)

| Measure | Ý nghĩa |
|---|---|
| Ghi chú đơn vị thẻ | Dòng nhỏ dưới thẻ Số lần trúng: ghi đơn vị đang tính; khi loại hàng hoặc sản phẩm có nhiều đơn vị gốc thì nói rõ đơn vị phổ biến nhất được chọn (ngắn để vừa một dòng thẻ) và còn bao nhiêu đơn vị khác (các đơn vị khác xem ở bảng... |
| Lý do trống (tra theo loại hàng) | Lý do chung khiến thẻ số ở trang Tra giá theo loại hàng trống (một measure dùng cho mọi lớp chữ): chưa chọn một dòng trong Danh mục đang rà; các ô lọc không còn lần trúng nào; không có lần trúng hợp lệ trong 36 tháng. |
| Thông báo biểu đồ (tra theo loại hàng) | Lớp chữ giữa vùng biểu đồ ở trang Tra giá theo loại hàng: dùng lý do chung của trang; nếu đã tính được giá mà dưới 3 kết quả thì ghi Dưới 3 kết quả; rỗng khi vẽ được. |
| Ngữ cảnh loại hàng | Ngữ cảnh của trang ẩn Chi tiết loại hàng (đích drill-through từ trang 1): tên loại hàng và đơn vị gốc đang xem, hiện ở thanh trên cùng để người dùng thấy mình đang xem gì (khung Filters bị ẩn). |
| Lý do trống (tra theo sản phẩm) | Lý do chung khiến bảng và biểu đồ ở trang Tra theo sản phẩm trống, dùng cho mọi lớp chữ trên trang: chưa tìm gì thì nhắc nhập; đã chọn nhưng các ô không có sản phẩm nào khớp đồng thời thì nói rõ để bỏ bớt một ô; còn lại rỗng. |
| Thông báo biểu đồ (tra theo sản phẩm) | Lớp chữ giữa vùng biểu đồ ở trang Tra theo sản phẩm và trang Chi tiết loại hàng: dùng lý do chung của trang; nếu đã tính được giá mà dưới 3 kết quả thì ghi Dưới 3 kết quả; rỗng khi vẽ được. |

**1 Giá tham khảo / Điều kiện nền** (12 measure)

| Measure | Ý nghĩa |
|---|---|
| Ngày dữ liệu cuối trong giao dịch | Ngày đăng kết quả lớn nhất trong bảng giao dịch; là nguồn duy nhất của measure `Ngày mốc dữ liệu`. |
| Ngày bắt đầu cửa sổ | Ngày đầu của cửa sổ đã dùng (ngày mốc lùi 12, 24 hoặc 36 tháng). |
| Phạm vi hợp lệ | Đúng khi đang xem đúng một loại hàng thật, hoặc đã tìm theo tên sản phẩm, hãng hoặc model (các ô tìm dùng cột bản sao ten_tim_kiem, ten_tim_hang, model_tim_kiem), hoặc mỗi dòng của bảng là một sản phẩm thuộc các loại hàng đã chọn. |
| Số đơn vị gốc trong phạm vi | Số đơn vị gốc khác nhau trong các dòng sạch 36 tháng của bối cảnh hiện tại (chỉ tính dòng sạch nên dòng không có đơn vị gốc không làm sai kết quả). |
| Đủ bối cảnh giá | Điều kiện chung để hiện số về giá: đúng phạm vi và có ít nhất một đơn vị gốc có dòng sạch (đơn vị tính giá được tự chọn, không bắt người dùng chọn). |
| Đơn vị giá | Nhãn đơn vị của giá, dạng đ/ml, đ/cái; dùng dưới các thẻ giá để giá luôn ghi kèm đơn vị. |
| Cờ đơn vị đóng gói | Cờ có sẵn trong v_tra_cuu_loai_hang: đơn vị gốc là bao bì không rõ quy cách (hộp, lọ...), giá không so được với giá theo ml hay test. |
| Cờ khoảng giá chưa đồng nhất | Cờ có sẵn trong v_tra_cuu_loai_hang: khoảng giá phân tán bất thường (thường do hệ máy đóng và mở lẫn nhau). |
| Cờ đóng gói (hiển thị) | Cột Đóng gói không rõ quy cách của bảng: chỉ hiện Có khi đơn vị gốc là bao bì không rõ quy cách (cờ có sẵn trong v_tra_cuu_loai_hang); còn lại để trống. |
| Cờ khoảng giá (hiển thị) | Cột Giá phân tán của bảng: chỉ hiện Có khi khoảng giá chưa đồng nhất (cờ có sẵn trong v_tra_cuu_loai_hang); còn lại để trống. |
| Hiện dòng | Bằng 1 khi dòng có ít nhất một kết quả sạch; dùng làm bộ lọc của bảng chính để ẩn dòng không có số liệu. |
| Đơn vị tính giá | Đơn vị gốc dùng để tính giá trong ngữ cảnh hiện tại: nếu chỉ có một đơn vị gốc có dòng sạch (36 tháng đến ngày mốc) thì lấy đơn vị đó; nếu có nhiều thì lấy đơn vị có NHIỀU DÒNG SẠCH NHẤT, hòa thì theo thứ tự chữ. |

**2 So sánh hãng và xuất xứ** (10 measure)

| Measure | Ý nghĩa |
|---|---|
| Trung vị nhóm | Trung vị giá của một nhóm (một hãng hoặc một nhóm nước sản xuất) trong cửa sổ của cả loại hàng và đơn vị gốc. |
| Trung vị chung của loại hàng | Trung vị của cả cặp loại hàng và đơn vị gốc (bỏ lọc hãng và nhóm nước), cùng cửa sổ với các nhóm. |
| Số lần trúng của nhóm | Số kết quả sạch của một nhóm (một hãng hoặc một nhóm nước sản xuất) trong cửa sổ của cả loại hàng. |
| Điểm xếp hạng hãng (ẩn) | Số lần trúng của nhóm cộng một phần rất nhỏ theo khóa hãng, chỉ để Top 10 chọn đúng 10 hãng khi nhiều hãng đồng hạng. |
| P25 nhóm | Mức 25% (P25) của một nhóm trong cửa sổ của cả loại hàng; dùng làm cận dưới của vạch lỗi trong biểu đồ so sánh. |
| P75 nhóm | Mức 75% (P75) của một nhóm trong cửa sổ của cả loại hàng; dùng làm cận trên của vạch lỗi trong biểu đồ so sánh. |
| Nhãn nhóm | Nhóm (hãng hoặc nhóm nước) có dưới 3 kết quả sạch trong cửa sổ của loại hàng thì ghi Ít dữ liệu và không có trung vị. |
| % chênh trung vị nhóm so với chung | Trung vị của nhóm cao hơn (số dương) hoặc thấp hơn (số âm) bao nhiêu phần trăm so với trung vị chung của loại hàng; cùng một cửa sổ nên so sánh được. |
| Cửa sổ của loại hàng | Cửa sổ (12, 24 hoặc 36 tháng) của cả cặp loại hàng và đơn vị gốc, tính khi bỏ lọc hãng, nhóm nước và nhà thầu; mọi nhóm trong biểu đồ so sánh dùng chung cửa sổ này để so sánh công bằng. |
| Đơn vị tính giá của loại hàng | Đơn vị tính giá của cả loại hàng (bỏ lọc hãng, nhóm nước và nhà thầu): mọi nhóm trong biểu đồ so sánh hãng và nhóm nước dùng chung đơn vị này để so sánh công bằng. |

**3 Xu hướng và số lượng** (14 measure)

| Measure | Ý nghĩa |
|---|---|
| Trung vị theo quý | Trung vị giá của dòng sạch trong từng quý (đặt trên trục năm-quý). |
| P25 theo kỳ | Mức 25% (P25) của giá theo đơn vị gốc trong từng kỳ (quý hoặc tháng) trên trục; kỳ dưới 3 dòng sạch để trống. |
| P75 theo kỳ | Mức 75% (P75) của giá theo đơn vị gốc trong từng kỳ (quý hoặc tháng) trên trục; kỳ dưới 3 dòng sạch để trống. |
| Trung vị theo tháng | Trung vị giá của dòng sạch trong từng tháng (đặt trên trục năm-tháng, dùng cho trang chi tiết sản phẩm). |
| Số lần trúng theo kỳ | Số kết quả sạch (đúng đơn vị tính giá) trong từng kỳ (quý hoặc tháng) trên trục; dùng trong tooltip của biểu đồ xu hướng. |
| % thay đổi trung vị 12 tháng gần nhất so với 12 tháng trước | Trung vị của 12 tháng gần nhất (tính lùi từ ngày mốc) so với 12 tháng liền trước, theo phần trăm. |
| % chênh giá mua số lượng lớn so với nhỏ | Trung vị giá của các đơn mua số lượng lớn (từ P75 của số lượng mua) so với đơn số lượng nhỏ (đến P25), trong cùng loại hàng, đơn vị gốc và cửa sổ đã dùng. |
| Cho phép vẽ biểu đồ xu hướng | Bằng 1 khi điểm (một lần trúng) thuộc đơn vị tính giá của cả ngữ cảnh; dùng làm bộ lọc của biểu đồ điểm để không vẽ lẫn đơn vị. |
| P25 cả loại hàng | P25 của cả loại hàng và đơn vị đang chọn (bỏ lọc từng lần trúng); dùng trong tooltip của biểu đồ điểm, vì mỗi điểm chỉ là một lần trúng. |
| Trung vị cả loại hàng | Trung vị của cả loại hàng và đơn vị đang chọn (bỏ lọc từng lần trúng); dùng trong tooltip của biểu đồ điểm, vì mỗi điểm chỉ là một lần trúng. |
| P75 cả loại hàng | P75 của cả loại hàng và đơn vị đang chọn (bỏ lọc từng lần trúng); dùng trong tooltip của biểu đồ điểm, vì mỗi điểm chỉ là một lần trúng. |
| Số lần trúng cả loại hàng | Số lần trúng của cả loại hàng và đơn vị đang chọn (bỏ lọc từng lần trúng); dùng trong tooltip của biểu đồ điểm, vì mỗi điểm chỉ là một lần trúng. |
| Dòng chữ thay đổi 12 tháng | Q6: dòng chữ thay đổi trung vị 12 tháng gần nhất so với 12 tháng trước, đủ nghĩa khi đứng một mình; rỗng khi chưa đủ dữ liệu. |
| Dòng chữ số lượng lớn so với nhỏ | Q6: dòng chữ chênh giá đơn số lượng lớn so với nhỏ, kèm lưu ý so trên cả loại hàng, chưa tách theo hãng; rỗng khi chưa đủ dữ liệu. |

**4 Chi tiết sản phẩm** (6 measure)

| Measure | Ý nghĩa |
|---|---|
| Nhãn sản phẩm | Nhãn cho từng sản phẩm: dưới 3 kết quả thì Chưa đủ dữ liệu để so giá; từ ngưỡng tỷ lệ dòng có ô model chứa nhiều mã trở lên thì Chưa đủ điều kiện so giá. |
| Đơn vị gốc của dòng | Đơn vị gốc của dòng giao dịch (dấu gạch nếu chưa có đơn vị gốc). |
| Số lần trúng của nhà thầu | Số kết quả sạch của một nhà thầu trong cửa sổ của loại hàng hoặc sản phẩm đang xem (cửa sổ tính khi chưa lọc nhà thầu, nên mọi nhà thầu cùng một cửa sổ). |
| Điểm xếp hạng nhà thầu (ẩn) | Số lần trúng cộng một phần rất nhỏ theo khóa nhà thầu, chỉ để Top 10 chọn đúng 10 nhà thầu khi nhiều nhà thầu đồng hạng (bộ lọc Top N của Power BI giữ cả các nhà thầu đồng hạng). |
| Số giao dịch đã đăng (mọi dòng) | Số dòng kết quả đã đăng của bối cảnh hiện tại, kể cả dòng bị gắn cờ giá và mọi thời gian; để đối chiếu với bảng từng lần trúng (bảng này không lọc bỏ dòng nào). |
| Điểm xếp hạng sản phẩm (ẩn) | Số dòng đã đăng của sản phẩm cộng một phần rất nhỏ theo khóa sản phẩm, chỉ để Top N của bảng Sản phẩm giữ đúng N sản phẩm (Top N của Power BI giữ cả các dòng đồng hạng) và chỉ xếp hạng khi đã có phạm vi tìm. |

**4 Chi tiết sản phẩm / Cột của bảng** (6 measure)

| Measure | Ý nghĩa |
|---|---|
| Ngày của dòng | Ngày đăng kết quả của dòng giao dịch, lấy từ date_key của fact; dùng thay cột ngày của bảng thời gian để bảng từng lần trúng chỉ nhóm theo cột của fact. |
| Đơn vị mua của dòng | Tên đơn vị mua của dòng giao dịch (lấy qua quan hệ, không nhóm theo cột của bảng chiều). |
| Tỉnh của dòng | Tên tỉnh của dòng giao dịch. |
| Nhà thầu của dòng | Tên nhà thầu trúng của dòng giao dịch (tên hiển thị, đã bỏ hình thức pháp nhân ở đầu tên). |
| Sản phẩm của dòng | Tên hiển thị của sản phẩm trong dòng giao dịch. |
| Hãng của sản phẩm | Tên hãng của sản phẩm (lấy qua các dòng giao dịch của sản phẩm), để bảng sản phẩm chỉ nhóm theo cột của dim_san_pham. |

**5 Chất lượng dữ liệu** (9 measure)

| Measure | Ý nghĩa |
|---|---|
| Tổng số dòng | Tổng số kết quả trúng thầu đang có trong Gold (theo bộ lọc hiện tại). |
| Tỷ lệ dòng dùng được để so giá | Tỷ lệ dòng sạch (giá bình thường, có đơn vị gốc, giá lớn hơn 0) trên tổng số dòng. |
| Tỷ lệ dòng xác định được sản phẩm | Tỷ lệ dòng đã xác định được sản phẩm (hãng + model + đơn vị) trên tổng số dòng. |
| Phân bố cờ giá (% tổng số dòng) | Đặt cùng cột cờ giá (diễn giải) để xem mỗi loại cờ chiếm bao nhiêu phần trăm số dòng. |
| Trạng thái lượt chạy gần nhất | Trạng thái của lượt chạy pipeline bắt đầu muộn nhất (thành công, lỗi hoặc đang chạy). |
| Thời điểm lượt chạy gần nhất | Thời điểm kết thúc của lượt chạy gần nhất (hoặc lúc bắt đầu nếu chưa kết thúc), giờ Việt Nam. |
| Thời điểm cập nhật gần nhất | Thời điểm kết thúc của lượt chạy thành công gần nhất, giờ Việt Nam. |
| Số ngày từ dữ liệu mới nhất | Số ngày từ ngày mốc dữ liệu đến hôm nay; pipeline chạy hằng tuần nên quá 8 ngày là chậm, quá 14 ngày là lỡ ít nhất một lượt. Sau khi đóng băng dữ liệu (19/12/2026, lịch đã tắt) số này tăng dần theo thời gian và trang chất lượng sẽ báo chậm cập nhật; đó là hệ quả của việc đóng băng, không phải lỗi pipeline. |
| Dòng tiêu đề dữ liệu | Dòng chữ ở dải tiêu đề mọi trang: dữ liệu đến ngày nào và cập nhật lúc nào. |

**0 Tham số** (12 measure)

| Measure | Ý nghĩa |
|---|---|
| Cửa sổ ngắn (tháng) | Cửa sổ thời gian ngắn nhất tính lùi từ ngày mốc; thử trước, đủ dòng sạch thì dùng. |
| Cửa sổ vừa (tháng) | Cửa sổ thời gian mở rộng lần một khi cửa sổ ngắn chưa đủ dòng sạch tối thiểu. |
| Cửa sổ dài (tháng) | Cửa sổ thời gian dài nhất (mở rộng lần hai); cũng là cửa sổ để chọn đơn vị tính giá, tính tập trung nhà thầu (HHI), phân tán giá và nhóm nước. |
| Số dòng sạch tối thiểu | Số dòng sạch tối thiểu để một nhóm, kỳ hoặc sản phẩm được tính trung vị và so giá; dưới ngưỡng này ghi Chưa đủ dữ liệu. |
| Ngưỡng độ tin cậy tốt (dòng sạch) | Từ ngưỡng này trở lên số lần trúng được tô màu tốt (xanh); từ ngưỡng tối thiểu đến dưới ngưỡng này thì chú ý. |
| Ngưỡng dòng sạch để tính phân tán | Số dòng sạch tối thiểu của một cặp (loại hàng, đơn vị gốc) hoặc một sản phẩm để vào tỷ số phân tán P75/P25 ở trang Tổng quan (T4). |
| Số lần trúng tối thiểu để tính HHI | Nhóm hàng cần từ ngần này lần trúng và ngần này dòng sạch (trong cửa sổ dài) mới tính chỉ số tập trung HHI (T3). |
| Số nhà thầu đứng đầu | Số nhà thầu đứng đầu dùng khi tính tỷ trọng tập trung của nhóm hàng (T3). |
| Ngưỡng chậm cập nhật (ngày) | Số ngày từ ngày mốc đến hôm nay mà vượt thì dữ liệu bị coi là chậm (chú ý). |
| Ngưỡng lỡ lượt cập nhật (ngày) | Vượt ngần này ngày là đã lỡ ít nhất một lượt chạy hằng tuần (cảnh báo). |
| Ngưỡng đổi giá xu hướng | Trung vị gần nhất tăng hoặc giảm quá ngưỡng này (tỷ lệ, 0,1 = 10%) so với giai đoạn liền trước thì tô màu ô xu hướng. |
| Ngưỡng tỷ lệ model nhiều mã | Tỷ lệ dòng có ô model chứa nhiều mã từ ngưỡng này trở lên thì sản phẩm Chưa đủ điều kiện so giá (0,5 = 50%). |

**6 Tổng quan** (19 measure)

| Measure | Ý nghĩa |
|---|---|
| Lần trúng | Số dòng kết quả trúng thầu theo bộ lọc trang (một dòng là một lần trúng). |
| Đơn vị mua (tổng quan) | Số đơn vị mua (bên mời thầu) khác nhau theo bộ lọc trang, bỏ dòng không xác định. |
| Nhà thầu (tổng quan) | Số nhà thầu trúng thầu khác nhau theo bộ lọc trang, bỏ dòng không xác định. |
| Sản phẩm định danh | Số sản phẩm (hãng + model + quy cách) khác nhau đã xác định được, theo bộ lọc trang. |
| Giá trị ước tính | Tổng số lượng x đơn giá, CHỈ trên dòng sạch (đã kiểm giá và giá bình thường). |
| Giá trị ước tính (tỷ đồng) | Giá trị ước tính đổi sang tỷ đồng (chia ngay trong measure vì thẻ số bỏ qua định dạng chia tỷ); dùng cho thẻ và tooltip. |
| Tỷ lệ lần trúng đã kiểm giá | Số lần trúng là dòng sạch chia tổng số lần trúng, theo bộ lọc trang; cho biết giá trị ước tính phủ được bao nhiêu dữ liệu. |
| Dòng chữ tỷ lệ kiểm giá | Dòng nhỏ dưới thẻ giá trị ước tính. |
| % lần trúng của nhóm hàng | Tỷ trọng số lần trúng của nhóm hàng đang xét trong các nhóm hàng đang chọn (T2). |
| % giá trị ước tính của nhóm hàng | Tỷ trọng giá trị ước tính (số lượng x đơn giá, trên dòng đã kiểm giá) của nhóm hàng trong các nhóm đang chọn. |
| HHI lần trúng | Chỉ số tập trung Herfindahl-Hirschman theo số lần trúng của nhà thầu trong nhóm, 36 tháng đến ngày mốc (không theo bộ lọc năm): tổng bình phương thị phần (%). |
| Nhà thầu 36 tháng | Số nhà thầu trong nhóm, 36 tháng đến ngày mốc. |
| Top 5 nhà thầu 36 tháng | Tỷ trọng số lần trúng của 5 nhà thầu đứng đầu trong nhóm, 36 tháng đến ngày mốc. |
| P75/P25 theo loại hàng | Trung vị của tỷ số P75/P25 các cặp (loại hàng, đơn vị gốc) có từ 10 dòng sạch trong 36 tháng, theo nhóm cấp 1 (T4a). |
| P75/P25 theo sản phẩm | Trung vị của tỷ số P75/P25 các sản phẩm có từ 10 dòng sạch trong 36 tháng, theo nhóm cấp 1 (T4b). |
| Số cặp đủ điều kiện phân tán | Số cặp (loại hàng, đơn vị gốc) có từ 10 dòng sạch, dùng cho tỷ số theo loại hàng. |
| Số sản phẩm đủ điều kiện phân tán | Số sản phẩm có từ 10 dòng sạch, dùng cho tỷ số theo sản phẩm. |
| Tỷ số trung vị nhóm nước / cặp | Trung vị, qua các cặp (loại hàng, đơn vị gốc) đủ điều kiện, của tỷ số trung vị giá nhóm nước chia trung vị giá cả cặp (T5). |
| Số cặp theo nhóm nước | Số cặp (loại hàng, đơn vị gốc) mà nhóm nước có từ 3 dòng sạch và cặp có từ 2 nhóm nước. |

**7 Chữ trên thẻ** (17 measure)

| Measure | Ý nghĩa |
|---|---|
| Thẻ số lần trúng | Chữ của thẻ ở hai trang tra và trang chi tiết: trống khi chưa chọn gì (đã có câu nhắc), 0 khi bộ lọc làm rỗng. |
| Thẻ số đơn vị mua | Chữ của thẻ ở hai trang tra và trang chi tiết: trống khi chưa chọn gì (đã có câu nhắc), 0 khi bộ lọc làm rỗng. |
| Thẻ P25 | Chữ của thẻ ở hai trang tra và trang chi tiết: trống khi chưa chọn gì (đã có câu nhắc), dấu gạch khi không có giá trị. |
| Thẻ trung vị | Chữ của thẻ ở hai trang tra và trang chi tiết: trống khi chưa chọn gì (đã có câu nhắc), dấu gạch khi không có giá trị. |
| Thẻ P75 | Chữ của thẻ ở hai trang tra và trang chi tiết: trống khi chưa chọn gì (đã có câu nhắc), dấu gạch khi không có giá trị. |
| Thẻ cửa sổ | Chữ của thẻ ở hai trang tra và trang chi tiết: trống khi chưa chọn gì (đã có câu nhắc), dấu gạch khi không có giá trị. |
| Thẻ lần trúng (tổng quan) | Chữ của thẻ đếm ở trang Tổng quan: 0 khi bộ lọc không còn dòng nào. |
| Thẻ đơn vị mua (tổng quan) | Chữ của thẻ đếm ở trang Tổng quan: 0 khi bộ lọc không còn dòng nào. |
| Thẻ nhà thầu (tổng quan) | Chữ của thẻ đếm ở trang Tổng quan: 0 khi bộ lọc không còn dòng nào. |
| Thẻ sản phẩm định danh | Chữ của thẻ đếm ở trang Tổng quan: 0 khi bộ lọc không còn dòng nào. |
| Thẻ giá trị ước tính | Chữ của thẻ giá trị ước tính: dấu gạch khi không có dòng nào qua kiểm giá. |
| Câu nhắc ở hàng thẻ (tra theo loại hàng) | Lớp chữ đè lên hàng thẻ: chỉ hiện khi chưa chọn gì (thẻ đang trống); khi đã chọn thì thẻ tự ghi 0 hoặc dấu gạch. |
| Câu nhắc ở hàng thẻ (tra theo sản phẩm) | Lớp chữ đè lên hàng thẻ: chỉ hiện khi chưa chọn gì (thẻ đang trống); khi đã chọn thì thẻ tự ghi 0 hoặc dấu gạch. |
| Tiêu đề biểu đồ HHI | Tiêu đề động của biểu đồ không theo bộ lọc Năm; số tháng lấy từ tham số. |
| Tiêu đề biểu đồ phân tán giá | Tiêu đề động của biểu đồ không theo bộ lọc Năm; số tháng lấy từ tham số. |
| Tiêu đề biểu đồ nhóm nước | Tiêu đề động của biểu đồ không theo bộ lọc Năm; số tháng lấy từ tham số. |
| Model gốc (nguyên văn) | Model đúng như nguồn ghi, hiện trong tooltip của bảng Sản phẩm để truy vết. |

**Cảnh báo màu** (16 measure)

| Measure | Ý nghĩa |
|---|---|
| Màu độ tin cậy | Số lần trúng dưới 3 thì không đủ dữ liệu; 3 đến 9 thì chú ý (ít, đọc thận trọng); từ 10 trở lên thì tốt. |
| Nền độ tin cậy | Số lần trúng dưới 3 thì không đủ dữ liệu; 3 đến 9 thì chú ý (ít, đọc thận trọng); từ 10 trở lên thì tốt. |
| Màu khoảng giá | Có cờ khoảng giá chưa đồng nhất thì cảnh báo (giá phân tán bất thường, đọc từng sản phẩm); có cờ đơn vị đóng gói thì chú ý (bao bì không rõ quy cách); còn lại tốt. |
| Nền khoảng giá | Có cờ khoảng giá chưa đồng nhất thì cảnh báo (giá phân tán bất thường, đọc từng sản phẩm); có cờ đơn vị đóng gói thì chú ý (bao bì không rõ quy cách); còn lại tốt. |
| Màu ô đóng gói | Ô cờ Đóng gói không rõ quy cách: chú ý khi có cờ (giá theo bao bì không so được với giá theo ml hay test); không có cờ thì không tô. |
| Nền ô đóng gói | Ô cờ Đóng gói không rõ quy cách: chú ý khi có cờ (giá theo bao bì không so được với giá theo ml hay test); không có cờ thì không tô. |
| Màu ô giá phân tán | Ô cờ Giá phân tán: cảnh báo khi có cờ (khoảng giá phân tán bất thường, đọc từng sản phẩm); không có cờ thì không tô. |
| Nền ô giá phân tán | Ô cờ Giá phân tán: cảnh báo khi có cờ (khoảng giá phân tán bất thường, đọc từng sản phẩm); không có cờ thì không tô. |
| Màu cửa sổ | Cửa sổ 12 tháng là tốt; phải mở rộng lên 24 hoặc 36 tháng thì chú ý vì dữ liệu cũ hơn mức NĐ 214/2025 nêu. |
| Nền cửa sổ | Cửa sổ 12 tháng là tốt; phải mở rộng lên 24 hoặc 36 tháng thì chú ý vì dữ liệu cũ hơn mức NĐ 214/2025 nêu. |
| Màu cờ giá | Tô từng dòng giao dịch: giá lệch xa trung vị thì cảnh báo; nghi là tổng tiền thì chú ý; chưa đủ dữ liệu cùng sản phẩm hoặc chưa đánh giá được thì không có dữ liệu; giá bình thường thì không tô. |
| Nền cờ giá | Tô từng dòng giao dịch: giá lệch xa trung vị thì cảnh báo; nghi là tổng tiền thì chú ý; chưa đủ dữ liệu cùng sản phẩm hoặc chưa đánh giá được thì không có dữ liệu; giá bình thường thì không tô. |
| Màu độ mới dữ liệu | Quá 8 ngày thì chú ý; quá 14 ngày thì cảnh báo. |
| Nền độ mới dữ liệu | Quá 8 ngày thì chú ý; quá 14 ngày thì cảnh báo. |
| Màu xu hướng | Giá tăng quá ngưỡng đổi giá xu hướng thì chú ý; giảm quá ngưỡng đó thì màu xanh dương; còn lại không tô; thiếu dữ liệu thì không có dữ liệu. |
| Nền xu hướng | Giá tăng quá ngưỡng đổi giá xu hướng thì chú ý; giảm quá ngưỡng đó thì màu xanh dương; còn lại không tô; thiếu dữ liệu thì không có dữ liệu. |

## 8. Tương tác giữa các visual

Mặc định của Desktop khi chọn một dòng bảng là **highlight** biểu đồ (cột giá trị chính chạy không có bộ lọc nên biểu đồ trống), nên mọi nguồn → đích cần lọc được đặt rõ `DataFilter`. Kiểu hợp lệ trong `page.json`: Default, DataFilter, HighlightFilter, NoFilter.

| Trang | Nguồn | Đích | Kiểu |
|---|---|---|---|
| 1 | Bảng "Danh mục đang rà" | thẻ số, biểu đồ hãng, nhóm nước, xu hướng, biểu đồ điểm | Lọc |
| 1 | Bảng "Danh mục đang rà" | các ô lọc | Không lọc |
| 1 | Biểu đồ hãng, nhóm nước, xu hướng | thẻ số, bảng, các ô lọc | Không lọc (chỉ highlight lẫn nhau và biểu đồ điểm) |
| 1 | Biểu đồ điểm | mọi visual khác | Không lọc |
| 2 và trang ẩn | Bảng "Sản phẩm" | thẻ số, giá theo tháng, top nhà thầu, từng lần trúng | Lọc |
| 2 và trang ẩn | Top 10 nhà thầu | từng lần trúng | Lọc; còn lại không lọc |
| 2 và trang ẩn | Giá theo tháng, Từng lần trúng | mọi visual khác | Không lọc |
| 3 | Phân bố cờ giá | mọi visual khác | Không lọc |

Không đặt bộ lọc dữ liệu ở cấp toàn báo cáo; khung Filters ẩn khi xem (`report.json`, `outspacePane.visible = false`). Bộ lọc cấp visual còn lại (Top N hãng, nhà thầu, sản phẩm; bộ lọc của biểu đồ điểm) là một phần chức năng của visual.

## 9. Tình huống visual rỗng → câu hiện ra

Mỗi trang có **một** measure lý do dùng chung cho mọi lớp chữ rỗng: `Lý do trống (tra theo loại hàng)` (trang 1) và `Lý do trống (tra theo sản phẩm)` (trang 2 và trang ẩn). Lớp chữ trên biểu đồ dùng thêm `Thông báo biểu đồ (...)` xây trên measure lý do, thêm "Dưới 3 kết quả".

**Thẻ không bao giờ hiện "(Blank)"** (11/12). Thẻ cổ điển không có thiết lập chữ khi trống, nên mỗi thẻ đọc một measure chữ ở thư mục `7 Chữ trên thẻ`: chưa chọn gì ở trang tra thì thẻ để trống và chỉ có câu nhắc (`Câu nhắc ở hàng thẻ (...)`); đã chọn mà bộ lọc làm rỗng thì thẻ đếm ghi 0, thẻ giá và cửa sổ ghi "—". Trang Tổng quan: thẻ đếm 0, thẻ giá trị "—" kèm dòng "trên 0,0% lần trúng đã kiểm giá". Dòng đơn vị dưới thẻ chỉ hiện khi có giá để ghi đơn vị. Bộ lọc cấp thẻ và hai measure `Thẻ có số liệu`, `Có giá trị ước tính` đã bỏ.

| Tình huống | Trang | Câu hiện ra | Nơi hiện |
|---|---|---|---|
| Chưa chọn dòng nào trong "Danh mục đang rà" mà danh mục có nhiều dòng | 1 | Chọn một dòng trong Danh mục đang rà | Hàng thẻ (thẻ trống), biểu đồ |
| Các ô lọc không còn lần trúng nào | 1, 2, ẩn | Không có sản phẩm khớp đồng thời các ô đã nhập. Bỏ bớt một ô. | Bảng, biểu đồ (thẻ ghi 0 và "—"); hàng thẻ nếu chưa chọn gì |
| Chưa nhập tên, hãng, model | 2 | Nhập tên, hãng hoặc model để tra | Hàng thẻ (thẻ trống), bảng, biểu đồ |
| Đã chọn nhưng không có lần trúng hợp lệ trong 36 tháng | 1, 2, ẩn | Không có lần trúng hợp lệ trong 36 tháng | Biểu đồ (thẻ ghi 0 và "—") |
| Có số nhưng dưới 3 kết quả | 1, 2, ẩn | Dưới 3 kết quả | Lớp chữ biểu đồ (bảng ghi ở cột Nhãn) |
| Nhiều đơn vị gốc | 1, 2, ẩn | Không hiện câu chặn; tự chọn đơn vị phổ biến nhất và ghi dưới thẻ "theo ml, phổ biến nhất · còn N đơn vị khác" | Dưới thẻ Số lần trúng |

Câu "Gõ loại hàng để tra" trong danh sách câu của yêu cầu không dùng: trang 1 khi chưa gõ gì vẫn liệt kê cả danh mục (176 loại hàng) để người dùng rà. Đây là quyết định của trợ lý, **chưa được chủ dự án duyệt**: đổi sang bảng trống đến khi gõ sẽ phải đổi `Phạm vi hợp lệ`, ảnh hưởng drill-through.

## 10. Hành vi đã thử (C4 và A5)

1. **Input slicer**: không phân biệt hoa/thường; phép "chứa" phân biệt dấu, nhưng cột tìm kiếm của Gold có cả bản bỏ dấu nên gõ có dấu hay không dấu đều ra (11/12, đo ở mục 17).
2. **"Xóa lựa chọn" (Clear all slicers)** xóa được cả input slicer ở trang 1 và trang 2 khi bấm Ctrl + bấm trong Desktop (chủ dự án xác nhận). Nút **không xóa được bộ lọc drill-through** giữ trên trang đích (chủ dự án thấy trong ngăn Filters: `base_unit is ml`, `Loại hàng hiển thị is …` bị khóa) — lý do tách trang ẩn.
3. **Thời gian lọc contains** trên ~212 nghìn tên và ~161 nghìn model: mọi visual của ba lần tìm đo được dưới 3 s (xem mục 0), kể cả hãng Roche (3.475 sản phẩm) nhờ giới hạn Top 150 ở bảng "Sản phẩm" (không giới hạn: 21 s). Số liệu đo từng ô Model trên Desktop chưa có.
4. **Drill-through**: trang 1 → trang ẩn đúng loại hàng + đơn vị (chủ dự án xác nhận bằng ảnh); thanh ngữ cảnh ghi "<loại hàng> · <đơn vị>"; **Quay lại về trang 1 giữ các ô tìm nhưng mất dòng đang chọn trong bảng** (lựa chọn dòng không được lưu qua việc đổi trang; mặc định của Power BI, không sửa được bằng cấu hình), nên biểu đồ về trạng thái "Chọn một dòng trong Danh mục đang rà"; mở trang 2 bằng nút header **không** còn bộ lọc loại hàng. Trường drill-through của trang ẩn là `Loại hàng hiển thị` + `base_unit`, không phải `ma_loai_hang` (đo: `ma_loai_hang` luôn là "(All)" vì bảng nguồn không chứa cột này).
5. **Fit to width + trang cao**: cuộn dọc được trên Desktop (thanh cuộn dọc có trong ảnh chụp). Power BI Service chưa thử.
6. **Culture mô hình là `en-US`** (11/12, quyết định ở `docs/project_context.md`): culture `vi-VN` làm ô tìm bỏ sót chữ ghép (mục 17). Đổi culture phải xóa `.pbi/cache.abf` và Refresh. Hệ quả đã chấp nhận: thứ tự sắp xếp chữ theo `en-US` ("Thành phố…" đứng trước "Tỉnh…", thứ tự đơn vị chai/con/cuộn và nhiều tên loại hàng đổi chỗ). Mọi `FORMAT` trong DAX ghi rõ `"vi-VN"`.
7. **Định dạng số**: xem mục 18.

## 11. Cách kiểm số

Một lệnh, chạy từ gốc dự án, sau khi mở PBIP trong Desktop, Refresh và giữ Desktop mở:

```
python powerbi/tools/kiem_dap_an.py
```

Lệnh này (1) chạy các câu SQL đáp án trên PostgreSQL `gold` ngay lúc kiểm, (2) chạy khối DAX cùng mã trên Desktop đang mở (ADOMD), (3) so từng giá trị và ghi `reports/powerbi_check/ket_qua_kiem_<thời điểm>.md` (kết quả từng khối, giá trị hai bên, ngày mốc, lượt chạy Silver/Gold). Thoát mã 1 nếu có LỆCH hoặc lỗi. **Không có số kỳ vọng chép tay**: Gold đổi thì đáp án đổi theo, không phải sửa file.

- Khối SQL đánh dấu `-- @khoi <mã>` trong `reports/powerbi_check/*.sql` và `reports/tong_quan/*.sql`; khối DAX `// @khoi <mã>` trong `DAXQueries/kiem_tra_dap_an.dax`. Chuỗi phạm vi (mã loại hàng, đơn vị, từ khóa) trong khối chỉ để chọn ca thử.
- Ngày mốc: SQL dùng một định nghĩa (`MOC_SQL` trong `kiem_dap_an.py`) cùng định nghĩa với measure `Ngày mốc dữ liệu`: ngày đăng lớn nhất của `gold.fact_trung_thau` (không đọc `etl.etl_run_log`; đổi từ 19/12/2026, trước đó cả hai bên lấy `latest_data_date` của nhật ký = 12/12). Lần kiểm sau khi đổi (19/12/2026, Desktop mở bản `.pbip` trong repo, mốc 11/12/2026 cả SQL và DAX): 28/28 khối KHỚP, HHI khí y tế 723,93 ở cả hai bên (hiển thị làm tròn 724). Dòng "etl_run_log ghi ngày dữ liệu" trong báo cáo kiểm chỉ để tham khảo.
- Dung sai: số nguyên bằng tuyệt đối; số thực sai số tương đối 1e-9.
- Khối hành vi (9, 11d, 11e, 11f) so câu chữ giao diện với `powerbi/tools/khoi_hanh_vi.json`.
- **Chưa có đáp án SQL độc lập:** khối 7b và 10, chỉ chạy xem có lỗi.
- `--gia-lap-moc YYYY-MM-DD` thay ngày mốc ở cả hai bên để thử báo cáo có theo mốc không. Khối 12g, 12h bị bỏ qua vì đọc bảng tính sẵn lúc Refresh. Đã thử ngày 06/12 và 07/12 với 30/09, 31/03, 28/02, 31/08: các khối còn lại KHỚP.
- `dap_an.md` và các `*_ketqua.txt` chỉ còn là lịch sử; lệnh kiểm không đọc chúng.

Kiểm đi kèm khi sửa mô hình hoặc hình:

1. `SELECT [Name],[ErrorMessage] FROM $SYSTEM.TMSCHEMA_MEASURES` và `TMSCHEMA_COLUMNS`: phải 0 lỗi. (Kiểm tĩnh không bắt được lỗi DAX: giai đoạn đầu kiểm tĩnh sạch nhưng DMV báo 46/61 measure lỗi.)
2. Bố cục: `python powerbi/tools/kiem_bo_cuc.py powerbi` (0 LỖI mới được giao). Cấu trúc file báo cáo: kiểm theo lược đồ chính thức của Microsoft trước khi giao.
3. Thời gian visual: `SELECT * FROM $SYSTEM.DISCOVER_COMMANDS` giữ **chỉ 16 truy vấn gần nhất** (giờ UTC); chạy lại từng truy vấn thật của Desktop có bấm giờ.
4. Ô tìm: `python powerbi/tools/do_o_tim.py` (mục 17).

## 12. Xuất danh sách

Bảng "Từng lần trúng": bấm ··· trên bảng, Xuất dữ liệu. Giới hạn số dòng theo Microsoft Learn (trang Export data): Power BI Desktop xuất `.csv` tối đa 30.000 dòng; Power BI Service xuất `.xlsx` tối đa 150.000 dòng, `.csv` tối đa 30.000 dòng. Bảng này hiện cả dòng bị gắn cờ giá. **[chưa kiểm]** Chưa thử xuất trên Desktop hay Service.

## 13. Nguyên tắc dựng (rút ra khi chạy thật)

- Mỗi bảng chỉ nhóm theo cột của **một** bảng; cột từ bảng chiều khác lấy bằng measure (`MAXX ( fact, RELATED ( ... ) )`). Nhóm theo cột nhiều bảng chiều làm Power BI ghép chéo trước khi lọc (treo trên 10 phút). Ngoại lệ có chủ ý: bảng "Danh mục đang rà" (loại hàng × đơn vị gốc), chậm khoảng 7 s khi chưa chọn gì (đo 13/12: truy vấn 7,0 s).
- Measure giữ dòng của bảng nhóm theo `fact_id` phải rỗng với dòng ngoài bộ lọc (không dùng `COALESCE` trả chữ).
- Trong CALCULATE, không đặt measure vào bộ lọc boolean; dùng `VAR`. Giá trị cột của bảng tạm cũng gán vào `VAR` trước.
- Tránh `SELECTEDVALUE` trên cột tên 212 nghìn giá trị và `COUNTROWS`/`SELECTEDVALUE` trên `dim_loai_hang` ở mức sản phẩm (rất chậm). Các ô tìm dùng cột bản sao ẩn (`ten_tim_kiem`, `ten_tim_hang`, `model_tim_kiem`) để nhóm theo tên/model trong bảng không bị tính là "đang tìm"; chúng sao chép từ cột tìm kiếm của Gold (`ten_tim_kiem_gold`, `hang_tim_kiem`, `model_tim_kiem_gold`). `ten_tim_hang` để trống với `la_nhieu_hang`: bộ lọc cấp visual đặt trên ô tìm chỉ lọc danh sách gợi ý của ô, không lọc kết quả, nên phải loại ngay trong cột.
- Khi chưa tìm gì không chạy truy vấn nặng trên 212 nghìn sản phẩm: `Phạm vi hợp lệ` rỗng thì mọi measure giá rỗng.
- Top N của Power BI giữ các dòng đồng hạng: thêm measure ẩn cộng `khóa / 1e7` (`Điểm xếp hạng ...`) để chọn đúng N.
- Bảng "Sản phẩm" giới hạn Top 150 theo số dòng đã đăng (measure ẩn rẻ), để không tính P25, trung vị cho hàng nghìn sản phẩm của một hãng lớn.
- Số lần trúng "khi chưa chọn gì" là rỗng: không trộn mọi sản phẩm vào một trung vị.
- Tên hiển thị nhà thầu: cột `dim_nha_thau[ten_hien_thi]` bỏ hình thức pháp nhân ở đầu tên theo một danh sách dùng chung (2.576/2.742 tên đổi; tên gốc giữ nguyên).

- Cột tính trong mô hình (không nạp từ Gold): `fact[dong_sach]` (ẩn; giá bình thường, có đơn vị gốc, giá > 0), `fact[Cờ giá (diễn giải)]`; `dim_thoi_gian[Năm quý]`, `[Năm quý sắp xếp]`, `[Năm tháng sắp xếp]`, `[Quý ngắn]` (Q2/25), `[Tháng (đầu tháng)]` (ngày, hiển thị MM/yy); `dim_loai_hang[Loại hàng hiển thị]` (thêm mã khi tên trùng); `dim_san_pham[ten_tim_kiem]`, `[model_tim_kiem]`; `dim_hang[ten_tim_hang]` (ba cột ô tìm); `dim_nha_thau[ten_hien_thi]`.

## 14. Việc còn lại

- Xem trên màn hình bản dựng cuối 02/12 (hàng lọc 88, trục tháng liên tục, theme, ghi chú dưới thẻ), nhất là chữ bị cắt ở nửa dưới các trang và trang 3.
- Bảng "Danh mục đang rà" khoảng 7 s khi mở lạnh (13/12: 7,0 s truy vấn, 8,5 s cả trang) (hướng thử: giảm số phép tính theo dòng trong `Đơn vị tính giá`).
- Vạch lỗi P25–P75 ở biểu đồ Q5 (hiện P25, P75 nằm trong tooltip; thêm thủ công: chọn biểu đồ, Analytics, Error bars).
- Q6 theo từng sản phẩm (hiện đơn số lượng lớn so với nhỏ so trên cả loại hàng, chưa tách hãng và hệ máy).
- Luật DE-LUOI lẫn dụng cụ kim loại: task v7 (trục vật liệu; xem cuối `reports/powerbi_check/dap_an.md`), chưa sửa.
- Nhóm hàng cấp 2: đã xong ở Gold lượt 13/12 (tên `Nhóm n: …` từ Phụ lục 01); mô hình đã nhận, còn chờ xem trên màn hình.
- Quay lại từ trang ẩn mất dòng đang chọn ở trang 1: hành vi mặc định, ghi trong hướng dẫn người dùng.
- Xuất Excel, Power BI Service, đo thời gian ô Model trên Desktop: chưa thử.

### Việc cho Power BI sau task tên hiển thị v2: XONG (11/12)

- [x] Nạp 5 cột mới (`la_nhieu_hang`, `hang_tim_kiem`, `model_hien_thi`, `model_tim_kiem`, `ten_tim_kiem_gold`) (mục 2).
- [x] Bảng "Sản phẩm" dùng `model_hien_thi`; `model_goc` ở trang tooltip.
- [x] Ba ô tìm trỏ vào cột tìm kiếm của Gold qua cột bản sao ẩn (mục 13).
- [x] Biểu đồ giá theo hãng và ô tìm Hãng bỏ `la_nhieu_hang`.
- [x] Chạy lại `do_o_tim.py` (mục 17) và `kiem_dap_an.py` (khối 5, 6b, 9, 11a–11f cập nhật theo cột và tên mới).

## 15. Trang "Tổng quan" (05/12/2026)

Trang trả lời: thị trường mua sắm thiết bị y tế lớn thế nào, nhóm hàng nào chiếm nhiều, nguồn cung tập trung ở đâu, giá phân tán ra sao. Định nghĩa T1–T5 lấy từ `reports/tong_quan/REPORT.md` và `dap_an_tong_quan.sql`, **trừ giá trị ước tính** (quyết định 05/12). T6 không đặt lên trang.

**Bộ lọc:** Năm và Nhóm hàng cấp 1 (dropdown), không đồng bộ sang trang khác. Năm áp cho thẻ số, T1, T2; T3–T5 dùng cửa sổ dài đến ngày mốc nên **không đổi theo Năm**, và tiêu đề ghi rõ "(N tháng đến ngày mốc)" với N lấy từ tham số `Cửa sổ dài (tháng)`. Hàng lọc cao 88 (yêu cầu ghi 72, bị cắt chữ khi đo thật), nên thẻ bắt đầu ở y 200.

### Tọa độ

**Tổng quan** (1920 × 1760)

| Visual | Loại | x | y | rộng | cao | cao tối thiểu |
|---|---|---|---|---|---|---|
| band | textbox | 0 | 0 | 1920 | 80 | 80 |
| dataline | card | 1117 | 4 | 787 | 30 | 27 |
| nav_tra_gia_loai_hang | actionButton | 1117 | 36 | 230 | 40 | 40 |
| nav_tra_theo_san_pham | actionButton | 1363 | 36 | 185 | 40 | 40 |
| nav_tong_quan | actionButton | 1564 | 36 | 130 | 40 | 40 |
| nav_chat_luong_du_lieu | actionButton | 1710 | 36 | 194 | 40 | 40 |
| f_nam | slicer | 16 | 96 | 300 | 88 | 88 |
| f_nhom | slicer | 332 | 96 | 300 | 88 | 88 |
| k_lan | card | 16 | 200 | 364 | 150 | 150 |
| k_dvm | card | 396 | 200 | 364 | 150 | 150 |
| k_nt | card | 776 | 200 | 364 | 150 | 150 |
| k_sp | card | 1156 | 200 | 364 | 150 | 150 |
| k_gt | card | 1536 | 200 | 368 | 150 | 150 |
| t1 | clusteredColumnChart | 16 | 366 | 1888 | 320 | 320 |
| t2 | clusteredBarChart | 16 | 702 | 936 | 640 | 640 |
| t3 | clusteredBarChart | 968 | 702 | 936 | 640 | 640 |
| t4 | clusteredBarChart | 16 | 1358 | 936 | 320 | 304 |
| t5 | clusteredBarChart | 968 | 1358 | 936 | 320 | 220 |
| foot | textbox | 16 | 1694 | 1888 | 36 | 35 |

### Visual và measure (thư mục `6 Tổng quan`)

| Visual | Nội dung | Measure |
|---|---|---|
| Thẻ | Lần trúng, Đơn vị mua, Nhà thầu, Sản phẩm định danh, Giá trị ước tính + "trên x% lần trúng đã kiểm giá" | `Thẻ lần trúng (tổng quan)`, `Thẻ đơn vị mua (tổng quan)`, `Thẻ nhà thầu (tổng quan)`, `Thẻ sản phẩm định danh`, `Thẻ giá trị ước tính`, `Dòng chữ tỷ lệ kiểm giá` |
| T1 "Lần trúng theo tháng" | một trục: cột lần trúng; đơn vị mua trong tooltip (11/12, bỏ trục phụ vì hai thang khác nhau làm đường và cột cắt nhau vô nghĩa) | `Lần trúng`; tooltip `Đơn vị mua (tổng quan)` |
| T2 "Cơ cấu lần trúng theo nhóm hàng" | thanh ngang nhóm cấp 2; tooltip tỷ trọng và giá trị ước tính | `% lần trúng của nhóm hàng`, `% giá trị ước tính của nhóm hàng` |
| T3 "Tập trung nguồn cung (HHI)" | HHI theo lần trúng, mốc 1.000 và 1.800; tooltip số nhà thầu, top 5 | `HHI lần trúng`, `Nhà thầu 36 tháng`, `Top 5 nhà thầu 36 tháng` |
| T4 "Độ phân tán giá P75/P25" | trung vị tỷ số theo cặp (loại hàng, đơn vị gốc) và theo sản phẩm | `P75/P25 theo loại hàng`, `P75/P25 theo sản phẩm`, số cặp, số sản phẩm |
| T5 "Giá theo nhóm nước so với loại hàng" | trung vị tỷ số nhóm nước / cặp, mốc 1,0 | `Tỷ số trung vị nhóm nước / cặp`, `Số cặp theo nhóm nước` |

**Giá trị ước tính** = số lượng × đơn giá, **chỉ cộng trên dòng sạch** (`fact[dong_sach]`, cùng điều kiện `price_flag = 'none'`, có đơn vị gốc, giá > 0 mà Gold dùng ở `sql/gold/03_loai_hang.sql`). Không loại thông báo mời thầu nào theo mã. Kiểm trước khi dựng: (a) 0/194 dòng của thông báo có lỗi quy mô thuộc dòng sạch; (b) 10 dòng sạch lớn nhất chiếm 1,20% tổng. Số đo (mốc 28/11/2026): 113.043 tỷ đồng trên 45,8% lần trúng.

**Bảng tính sẵn lúc Refresh** (để không tính trung vị của hơn 11 nghìn sản phẩm mỗi lần mở trang): `tq_nhom_cap_1` (trục T4), `tq_cap` (cặp loại hàng × đơn vị gốc), `tq_san_pham` (sản phẩm có từ 10 dòng sạch), `tq_cap_nuoc` (cặp × nhóm nước). Chúng được tính bằng DAX từ fact nên đối chiếu với SQL vẫn là kiểm độc lập. Đổi dữ liệu nguồn thì phải Refresh mới cập nhật.

**Tương tác:** mọi biểu đồ của trang không lọc visual khác (`NoFilter`); chỉ hai slicer lọc.

**Kiểm** (`DAXQueries/kiem_tra_dap_an.dax`): 12a thẻ và giá trị; 12b 46 tháng; 12c cơ cấu 20 nhóm cấp 2 (tính bằng `SUMMARIZECOLUMNS` như biểu đồ: `ALLSELECTED` đặt trong một `CALCULATE` đơn lẻ trả 100%); 12d, 12e giá trị theo nhóm cấp 1 và năm; 12f HHI, top 5; 12g P75/P25; 12h nhóm nước. Đáp án sinh từ SQL lúc kiểm (mục 11).

### Giới hạn diễn giải

- Giá trị chỉ tính trên dòng đã kiểm giá nên **thấp hơn tổng thật**. Lỗi quy mô ở dòng chưa định danh chưa có cờ bắt (ví dụ: một thông báo năm 2024 có dòng 1,7 triệu tỷ đồng).
- **Năm 2023 không có dòng sạch nào** (175.880 dòng đều chưa định danh sản phẩm): chọn 2023 thì thẻ giá trị ghi "—" kèm "trên 0,0%", thẻ sản phẩm định danh ghi 0. Không so giá trị 2023 với các năm sau.
- Tỷ lệ đã kiểm giá khác nhau giữa các nhóm (khoảng 19% ở "Chưa phân loại" đến 56% ở "Khác"), nên tỷ trọng giá trị giữa các nhóm không so thẳng được.
- Nhà thầu thường là nhà phân phối, không phải hãng sản xuất; không gộp nhà thầu cùng tập đoàn. HHI theo **số lần trúng**, không theo giá trị. Mốc 1.000 và 1.800 của Bộ Tư pháp Hoa Kỳ dùng cho thẩm định tập trung kinh tế, ở đây chỉ để tham chiếu.
- T4 theo sản phẩm chỉ gồm sản phẩm có từ 10 dòng sạch. T5 là quan sát, không phải nhân quả; nhóm nước không phải phân nhóm theo Thông tư 57/2025.
- Trục tháng hiện nhãn tiếng Anh theo ngôn ngữ giao diện Desktop.

## 16. Không ghi cứng số liệu; bảng hằng số nghiệp vụ (06–07/12/2026)

**Nguyên tắc:** trong Power BI và file kiểm không có **số liệu** (số dòng, tỷ lệ, trung vị, ngày mốc, tên hay tháng lấy từ dữ liệu). **Hằng số nghiệp vụ** (luật do dự án chọn) được phép, mỗi hằng số định nghĩa một chỗ trong DAX. Hằng số định nghĩa (0,25; 0,5; 0,75 của tứ phân vị) và hằng số kỹ thuật (khóa -1, nhân 100, chia 1e9, giải mã `date_key`, độ rộng, cỡ chữ) giữ tại chỗ.

Quét toàn bộ PBIP: trước khi sửa 746 chỗ (25 số liệu, gồm 23 khối số kỳ vọng trong file `.dax`, câu "khoảng 17%" và "3.000"); sau khi sửa 668 chỗ, **số liệu 0**. Chi tiết: `reports/powerbi_check/so_ghi_cung_truoc.csv`, `so_ghi_cung.csv`.

| Hằng số | Giá trị | Định nghĩa trong DAX (thư mục `0 Tham số`) | Chỗ viết lại bằng tay, **phải sửa tay khi đổi luật** |
|---|---|---|---|
| Cửa sổ ngắn | 12 tháng | `Cửa sổ ngắn (tháng)` (cửa sổ "12 tháng liền trước" = 2 lần số này) | hộp giải thích trang 3; chú thích cuối trang 1; tên measure `Số dòng sạch 12 tháng`, `% thay đổi trung vị 12 tháng gần nhất so với 12 tháng trước`, `Dòng chữ thay đổi 12 tháng` |
| Cửa sổ vừa | 24 tháng | `Cửa sổ vừa (tháng)` | hộp giải thích trang 3; tên measure `Số dòng sạch 24 tháng` |
| Cửa sổ dài | 36 tháng | `Cửa sổ dài (tháng)` (cũng dùng cho 3 bảng `tq_*`) | hộp giải thích trang 3; tên measure `Số dòng sạch 36 tháng`, `Nhà thầu 36 tháng`, `Top 5 nhà thầu 36 tháng` |
| Số dòng sạch tối thiểu | 3 | `Số dòng sạch tối thiểu` | hộp giải thích trang 3; chú thích biểu đồ quý và biểu đồ hãng ở trang 1 |
| Độ tin cậy tốt | 10 dòng | `Ngưỡng độ tin cậy tốt (dòng sạch)` | |
| Dòng sạch để tính phân tán | 10 | `Ngưỡng dòng sạch để tính phân tán` | phụ đề T4 |
| Tính HHI | 30 lần trúng và 30 dòng sạch | `Số lần trúng tối thiểu để tính HHI` | |
| Nhà thầu đứng đầu | 5 | `Số nhà thầu đứng đầu` | tên measure `Top 5 nhà thầu 36 tháng` |
| Chậm cập nhật / lỡ lượt | 8 / 14 ngày | `Ngưỡng chậm cập nhật (ngày)`, `Ngưỡng lỡ lượt cập nhật (ngày)` | mô tả hai measure màu độ mới |
| Đổi giá xu hướng | 10% | `Ngưỡng đổi giá xu hướng` | |
| Model nhiều mã | 50% số dòng | `Ngưỡng tỷ lệ model nhiều mã` | |
| Top N của bảng và biểu đồ | 10 nhà thầu, 10 hãng, 150 sản phẩm | không có: bộ lọc Top N của visual không nhận measure | bộ lọc Top N, tiêu đề "Top 10 nhà thầu", phụ đề biểu đồ hãng và bảng sản phẩm |
| Mốc HHI và trục T3 | 1.000; 1.800; trục đến 2.000 | không có: đường tham chiếu đặt trong visual | đường tham chiếu, nhãn và phụ đề T3 |
| Mốc tỷ số T5 | 1,0 | không có | đường tham chiếu và phụ đề T5 |

Hộp giải thích trang 3 giữ chữ gõ sẵn (quyết định 07/12). Câu chữ dựng trong measure ("Không có lần trúng hợp lệ trong N tháng", "Dưới N kết quả", dòng thay đổi trung vị) lấy N từ tham số.

**Hạn chế:** đổi một tham số mà không sửa cột bên phải thì chữ trên hình nói khác luật đang chạy. SQL đáp án viết luật độc lập (12/24/36, 3, 10, 30...), nên đổi tham số thì lệnh kiểm báo LỆCH cho đến khi SQL được sửa theo; đó là chủ ý. Ngoài ra Gold (`sql/gold/`) có ngưỡng riêng của nó, không đọc từ Power BI.

## 17. Ô tìm và chữ ghép tiếng Việt (sửa 11/12/2026)

**Lỗi (đo 07/12):** culture `vi-VN` coi `ch, gh, gi, kh, ng, nh, ph, qu, th, tr` là một đơn vị chữ, nên phép "chứa" (`SEARCH`, `CONTAINSSTRING`) không khớp khi chuỗi gõ bắt đầu hoặc kết thúc ở giữa một chữ ghép: gõ `roc` không ra `Roche`.

**Cách sửa (chủ dự án chọn):** culture mô hình `en-US`, ô tìm trỏ vào cột tìm kiếm của Gold đã chuẩn hóa NFC. Thử trên bản sao ngày 07/12: `reports/powerbi_culture/REPORT.md`.

**Đo sau khi sửa (11/12, Gold mốc 05/12/2026):** `python powerbi/tools/do_o_tim.py` chạy 61 truy vấn (20 từ khóa, 20 hãng nhiều dòng nhất, 7 kiểu gõ dở, 13 truy vấn không dấu, 1 ca hai thẻ) trên cả ba ô, so tập `product_key` giữa SQL `ILIKE` trên cột tìm kiếm của Gold và `SEARCH` trên cột của mô hình. Kết quả từng truy vấn: `reports/powerbi_check/o_tim_hut.csv`.

| Ô | Sản phẩm SQL (cộng 61 truy vấn) | Power BI | Hụt | Thừa |
|---|---|---|---|---|
| Tên | 128.171 | 128.172 | **0** | 1 |
| Hãng | 78.079 | 78.079 | **0** | 0 |
| Model | 9.782 | 9.782 | **0** | 0 |

Một sản phẩm "thừa" (`roc`, ô Tên): tên có gạch nối ẩn (U+00AD) giữa "micro" và "catheter"; `en-US` bỏ qua ký tự này nên khớp, `ILIKE` thì không. Giữ nguyên.

Phía Power BI vẫn là truy vấn dựng bằng `SEARCH`, **chưa phải truy vấn lấy từ log của text slicer**.

**Đo lại 13/12 (Gold lượt `20261213_021701`):** cùng 61 truy vấn: Tên SQL 128.686 / Power BI 128.687, Hãng 78.484 / 78.484, Model 9.842 / 9.842; **hụt 0** cả ba ô, thừa 1 (ô Tên, truy vấn `roc`, cùng nguyên nhân U+00AD).

**Thời gian phản hồi 13/12 (Performance Analyzer, một phiên):** cả thao tác lần đầu / các lần sau (trung vị): tìm hãng `roche` 2,24 s / 0,67 s; tìm tên `hiệu chuẩn` 3,05 s / 1,11 s; chọn loại hàng 2,09 s / 1,93 s; mở trang "Tra giá theo loại hàng" 8,49 s / 1,88 s (1 mẫu). Vượt mục tiêu 3 s: mở trang lần đầu và tìm tên lần đầu (vượt ~50 ms). Chi tiết và cách đo: `reports/powerbi_check/do_hieu_nang_1312.md`.

### Ô tìm loại hàng không dấu (20/12)

**Lỗi:** ô "Tìm loại hàng" (trang Tra giá theo loại hàng) lọc thẳng trên `dim_loai_hang[ten_loai_hang]`, không có bản bỏ dấu; gõ "ong nghiem" ra 0 loại hàng, gõ "ống nghiệm" ra 4. Bảng `dim_loai_hang` của Gold không có cột tìm kiếm (khác `dim_san_pham`, `dim_hang`), nên theo thứ tự ưu tiên chọn cách (b): dựng cột trong mô hình, không sửa Gold, `sql/`, `src/`, `config/`.

**Cách sửa:** bước Power Query của `dim_loai_hang` thêm cột ẩn `ten_tim_loai_hang` = tên chữ thường, nối " | " với bản bỏ dấu (đ thành d) khi bản bỏ dấu khác tên; cùng quy tắc `search_text` của cột tìm sản phẩm và hãng. Mô hình chưa có hàm bỏ dấu nên bảng thay chữ (67 chữ thường có dấu → chữ gốc) nằm trong phần M. NFC: dựa vào Gold đã chuẩn hóa NFC cột `ten_loai_hang` (M không có phép NFC). Đối chiếu bảng thay chữ với `fold_plain` của pipeline trên 173 loại hàng của Gold: 0 chỗ lệch. Ô tìm trỏ sang cột mới; các thước đo vẫn dùng `SELECTEDVALUE(dim_loai_hang[ma_loai_hang])` nên không đổi.

**Đo (Desktop mở bản `.pbip` trong repo, đã Refresh; SQL trên Gold: `translate()` cùng bảng chữ):** `python powerbi/tools/do_o_tim.py` (đã thêm ô "Loại hàng" và 9 truy vấn dưới đây; ghi `reports/powerbi_check/o_tim_hut.csv`). Truy vấn do tool dựng bằng `SEARCH`, chưa phải truy vấn lấy từ log của text slicer.

| Truy vấn | SQL | Power BI | Hụt | Thừa |
|---|---|---|---|---|
| ống nghiệm | 4 | 4 | 0 | 0 |
| ong nghiem | 4 | 4 | 0 | 0 |
| cholesterol | 2 | 2 | 0 | 0 |
| găng tay | 2 | 2 | 0 | 0 |
| gang tay | 2 | 2 | 0 | 0 |
| đè lưỡi | 1 | 1 | 0 | 0 |
| de luoi | 1 | 1 | 0 | 0 |
| kim luồn | 4 | 4 | 0 | 0 |
| kim luon | 4 | 4 | 0 | 0 |

Cả 70 truy vấn của tool (61 cũ + 9 mới) trên ô Loại hàng: SQL 173 / Power BI 173, hụt 0, thừa 0. Ba ô cũ trên 70 truy vấn: hụt 0; ô Tên thừa 1 (`roc`, cùng nguyên nhân U+00AD ở trên). Số tổng ba ô cũ lớn hơn bảng 13/12 vì 9 truy vấn mới cũng chạy trên chúng. Chưa kiểm bằng cách gõ tay vào text slicer trên giao diện: cần soát trên ảnh `hinh_3_5_tra_gia_theo_loai_hang_a.png`.

### Nhiều thẻ trong một ô (11/12)

Gõ một chuỗi rồi nhấn Enter tạo một thẻ; gõ tiếp tạo thẻ thứ hai. Cách nối thẻ đặt ở thiết lập của từng text slicer (`filterMode`):

| Ô | Thiết lập | Nghĩa | Lý do |
|---|---|---|---|
| Tên | Contains all (`Filter_Contains_All`) | VÀ: tên phải chứa mọi thẻ | Tên dùng để **thu hẹp**: "hiệu chuẩn" rồi "cea" ra chất hiệu chuẩn của CEA |
| Hãng | Contains any (`Filter_Contains_Any`) | HOẶC: khớp một thẻ là đủ | Hãng dùng để **liệt kê**: hai thẻ là xem cả hai hãng |
| Model | Contains any (`Filter_Contains_Any`) | HOẶC | Model dùng để **liệt kê** nhiều mã cần tra |

Giữa các ô với nhau là VÀ. Đáp án SQL của ô Tên là `ILIKE` từng thẻ nối bằng `AND`; của ô Hãng và Model nối bằng `OR`. Phép kiểm: khối 5b trong `kiem_tra_dap_an.dax` và `dap_an_tim_kiem.sql` (hai thẻ "hiệu chuẩn" + "cea"), và một ca "nhiều thẻ" trong `do_o_tim.py`. Hai phép kiểm này dựng lại điều kiện bằng `SEARCH`, không đọc thiết lập của slicer; thiết lập được đọc trong `visual.json`. Chạy 11/12 sau khi đổi: 28/28 khối KHỚP; ca hai thẻ khớp SQL ở cả ba ô (Tên 48, Hãng 76, Model 102 sản phẩm).

## 18. Định dạng số (11/12)

Mục tiêu cho ảnh trong báo cáo: một kiểu tiếng Việt (dấu chấm ngăn nghìn, dấu phẩy thập phân). Có hai nguồn định dạng:

| Chỗ hiện số | Theo đâu | Cách giữ kiểu Việt |
|---|---|---|
| Chữ dựng bằng DAX (thẻ ở thư mục `7 Chữ trên thẻ`, dòng tiêu đề dữ liệu, dòng thay đổi trung vị, dòng tỷ lệ kiểm giá) | locale ghi trong `FORMAT` | ghi `"vi-VN"` |
| Số của visual (bảng, trục, nhãn, tooltip, thẻ số của trang chất lượng) | thiết lập vùng của Windows trên máy mở Desktop | Windows Settings → Time & Language → Region → Regional format → **Vietnamese (Vietnam)**, rồi đóng và mở lại Desktop |

Microsoft Learn (trang "Supported languages and countries/regions for Power BI") ghi Desktop lấy định dạng số và ngày mặc định từ thiết lập Region của Windows. Culture của mô hình và "Locale for import" không quyết định số hiển thị. **Giới hạn:** trên Power BI Service, số của visual theo ngôn ngữ của người xem (trình duyệt hoặc thiết lập hồ sơ), còn chữ dựng bằng DAX luôn kiểu Việt, nên người xem dùng tiếng Anh sẽ thấy lẫn hai kiểu. Trang tìm trên Service chưa thử.

## 19. Hạn chế đã biết khi đóng băng (13/12/2026)

Không sửa sau khi đóng băng; ghi để báo cáo nêu đúng giới hạn.

1. **(Đã giải quyết 19/12/2026) Ngày mốc từng lệch một ngày giữa Power BI (`etl_run_log`, 12/12) và view Gold (ngày đăng mới nhất, 11/12).** Nay Power BI, view Gold và các phép kiểm SQL cùng dùng ngày đăng lớn nhất của fact (11/12/2026); chỉ số HHI nhóm khí y tế là 723,93 ở cả hai bên (hiển thị 724), không còn chênh 723/724. Nếu báo cáo cần chữ "cập nhật" thì thời điểm vẫn lấy từ `etl_run_log` (02:36 13/12).
2. **Nhãn cột bị cắt** ở các biểu đồ trên trang "Tổng quan" khi tên nhóm dài (nhóm 3, 4, 9: "Nhóm 9: Các loại thiết bị y tế thay thế sử dụng trong một…"). Tên đầy đủ ở Phụ lục 01; số nhóm vẫn đọc được.
3. **Ô lọc dạng danh sách thả hiện "All"** bằng tiếng Anh, vì mô hình dùng ngôn ngữ `en-US`.
4. **Bảng rộng hơn khung:** "Danh mục đang rà" (cột "Giá phân tán") có thanh cuộn ngang; bảng "Từng lần trúng" đã thu hẹp các cột để cột "Mã TBMT" hiện đủ (xem "Chỉnh hiển thị 20/12" dưới đây); tên sản phẩm dài trong bảng "Sản phẩm" bị cắt bằng dấu "…".
5. **Trục tung biểu đồ "Giá theo tháng" tự co** (ví dụ bắt đầu ở 122.000 đ khi lọc hãng `roche`), nên dao động nhỏ trông lớn; đọc kèm số trên trục.
6. **(Đã xử lý 19/12/2026) Cột "Dữ liệu đến" trong bảng "Lịch sử chạy pipeline" (trang Chất lượng dữ liệu) hiện 12/12/2026 cho lượt `20261213_021701`**, trong khi thẻ "Dữ liệu đến ngày" và header ghi 11/12/2026. Cột này là `latest_data_date` do `run_pipeline.py` ghi vào `etl_run_log` (ngày kết thúc cửa sổ crawl, không phải ngày đăng lớn nhất). Đã đổi **tên hiển thị** của cột trong bảng thành "Cửa sổ thu thập đến" (từ 20/12 là "Thu thập đến ngày") (`displayName` trong `visual.json` của bảng; không đổi `etl_run_log`, cột nguồn hay dữ liệu). Ngày trong cột vẫn là 12/12/2026 vì đó đúng là ngày cuối cửa sổ crawl. Power BI không dùng cột này làm mốc từ 19/12/2026.
7. **Thẻ "Số ngày từ dữ liệu mới nhất" tăng dần theo ngày xem** (ảnh chụp 19/12/2026: 8 ngày; ngưỡng chậm là quá 8 ngày). Dữ liệu đã đóng băng và lịch đã tắt nên trang này sẽ báo chậm cập nhật; không phải lỗi pipeline.
8. **Ảnh chụp lại 19/12/2026 có số khác bản 13/12 do mốc lùi một ngày** (cửa sổ 12 tháng bắt đầu sớm hơn một ngày): ví dụ "Ống nghiệm lấy máu EDTA" 639 lần trúng / 462 đơn vị mua (trước 638 / 461), "Trung vị 12 tháng gần nhất so với 12 tháng trước" +4,7% (trước +5,1%), HHI khí y tế 724 (trước 723). Báo cáo viết phải dùng số của ảnh mới.

Sửa ngày 13/12 (chỉ định dạng, không đổi số liệu): trục và nhãn đường mốc của biểu đồ HHI, trục "Lần trúng theo tháng" đặt Display units = None (`labelDisplayUnits`, `dataLabelDisplayUnits` = `1D` trong `visual.json`) để thay `1,000` / `40K` bằng số đầy đủ. **Đã xác nhận trên màn hình sau Refresh:** trục HHI `0 / 500 / 1.000 / 1.500 / 2.000`, nhãn mốc `1.000` và `1.800`, trục tháng `10.000 … 40.000`.
