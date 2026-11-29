# Hướng dẫn dựng Power BI cho EGP (viết 29/11/2026, dùng thứ Hai 30/11)

Trạng thái: **đã viết, chưa dựng thử trong Power BI** (sandbox không có Power BI). SQL và số mong đợi đã chạy thật trên `gold` (xem `reports/powerbi_check/`). Mọi đoạn DAX dưới đây là bản viết sẵn theo tài liệu DAX, **chưa chạy**; thứ Hai kiểm bằng `reports/powerbi_check/dap_an.md`. Chỗ nào DAX báo lỗi hoặc khác đáp án thì sửa measure, không sửa đáp án.

Ba trang: Trang 1 Tra giá theo loại hàng; Trang 2 Chi tiết sản phẩm; Trang phụ Chất lượng dữ liệu. Không có trang rà danh mục (đã bỏ).

Các câu hỏi người dùng (trích tài liệu nhu cầu, bản gốc không nằm trong repo; chép theo `docs/prompts/task_2911_powerbi_guide_bosung.md`):
- Q1: loại hàng này (ví dụ Cholesterol theo ml) trúng thầu khoảng bao nhiêu trong 12 tháng qua, bất kể hãng?
- Q2: đúng sản phẩm này (hãng + model + quy cách) đã được mua ở đâu, khi nào, số lượng và giá bao nhiêu? Xuất danh sách để đính kèm hồ sơ (NĐ 214/2025 Điều 18 khoản 2c).
- Q5: giá khác nhau thế nào theo hãng và vùng xuất xứ? Q6: giá đang tăng hay giảm, mua số lượng lớn có rẻ hơn không? Q7: nhà thầu nào từng cung cấp mặt hàng này?
- Q3, Q4 (trang rà danh mục) đã bỏ; Q8 chưa làm.

Bỏ khỏi trang chính: số dòng theo tỉnh và trung vị giá khi chưa chọn loại hàng hay sản phẩm (trung vị trộn mọi sản phẩm gây hiểu lầm). Các measure giá dưới đây tự trả rỗng trong trường hợp đó (`Pham vi hop le`).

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
| dim_san_pham | dim_san_pham | product_key, loai_hang_key (số nguyên), ten_hien_thi, ten_hang, model_goc, unit_compare, base_unit, ma_loai_hang (văn bản), is_generic_model (đúng/sai), ti_le_model_nhieu_ma (Decimal number) |
| dim_loai_hang | dim_loai_hang | loai_hang_key (số nguyên), ma_loai_hang, ten_loai_hang, nhom_hang (văn bản), it_du_lieu (đúng/sai) |
| dim_nha_thau | dim_nha_thau | contractor_key (số nguyên), ma_nha_thau, ten_nha_thau (văn bản) |
| dim_hang | dim_hang | manufacturer_id (số nguyên), ten_hien_thi (văn bản) |
| dim_don_vi_mua | dim_don_vi_mua | buyer_key (số nguyên), ten_don_vi (văn bản) |
| dim_tinh | dim_tinh | province_key (số nguyên), ten_tinh, loai (văn bản) |
| dim_xuat_xu | dim_xuat_xu | origin_key (số nguyên), ten_nuoc, nhom_nuoc_sx (văn bản) |
| etl_run_log | etl.etl_run_log (schema `etl`, không phải `gold`) | run_id, status, failed_step (văn bản), started_at, finished_at (Date/Time), crawl_rows, silver_rows, gold_fact_rows (số nguyên), latest_data_date (Date) |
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

`dim_loai_hang` nối qua `dim_san_pham` (fact không có khóa loại hàng): bộ lọc chạy dim_loai_hang → dim_san_pham → fact. `etl_run_log` và `tra_cuu_loai_hang` không có quan hệ (tra bằng `LOOKUPVALUE`). Không bật lọc hai chiều.

## 4. Measure DAX (bảng đo lường rỗng `_do_luong`; bản viết sẵn, chưa chạy)

Quy ước: "dòng sạch" = `price_flag = "none"`, `gia_don_vi_goc > 0`, `base_unit` không rỗng (cùng luật `sql/gold/03_loai_hang.sql`). Giá so sánh là `gia_don_vi_goc` (giá theo đơn vị gốc). **Mọi measure giá chỉ trả số khi slicer `fact[base_unit]` (đặt tên "Đơn vị gốc") chọn đúng một giá trị**, vì không được trộn ml với hộp trong một phân vị.

Bộ lọc dòng sạch lặp lại ở mỗi measure (DAX không cho đặt bộ lọc vào biến dùng chung cho `CALCULATE`):
`fact[price_flag] = "none", fact[gia_don_vi_goc] > 0, fact[base_unit] <> BLANK()`.

```dax
-- Ngày mốc dữ liệu = ngày lớn nhất trong fact (giống view v_tra_cuu_loai_hang), không phải ngày hôm nay
Ngay moc =
VAR k = CALCULATE ( MAX ( fact[date_key] ), REMOVEFILTERS () )
RETURN DATE ( INT ( k / 10000 ), MOD ( INT ( k / 100 ), 100 ), MOD ( k, 100 ) )

-- Số dòng sạch trong 12 và 24 tháng (để chọn cửa sổ)
N sach 12m =
CALCULATE ( COUNTROWS ( fact ),
    fact[price_flag] = "none", fact[gia_don_vi_goc] > 0, fact[base_unit] <> BLANK (),
    dim_thoi_gian[ngay] >= EDATE ( [Ngay moc], -12 ) )

N sach 24m =
CALCULATE ( COUNTROWS ( fact ),
    fact[price_flag] = "none", fact[gia_don_vi_goc] > 0, fact[base_unit] <> BLANK (),
    dim_thoi_gian[ngay] >= EDATE ( [Ngay moc], -24 ) )

-- Cửa sổ đã dùng: 12 tháng; dưới 3 kết quả thì 24; vẫn dưới 3 thì 36
Cua so thang = IF ( [N sach 12m] >= 3, 12, IF ( [N sach 24m] >= 3, 24, 36 ) )

-- Phạm vi hợp lệ để hiện số liệu giá: (a) bối cảnh có đúng một loại hàng thật (dòng của bảng chính, hoặc chọn một loại hàng), hoặc (b) đang tìm/chọn sản phẩm theo tên,
-- hoặc (c) mỗi dòng của visual là một sản phẩm (trang 2). Không thuộc (a)(b)(c) thì các measure giá trả rỗng: không trộn mọi sản phẩm vào một trung vị.
-- Dòng loại hàng -1 ("Chưa gán loại hàng", ma_loai_hang rỗng) chỉ có số khi đang tìm theo tên.
Pham vi hop le =
NOT ISBLANK ( SELECTEDVALUE ( dim_loai_hang[ma_loai_hang] ) )
    || ISFILTERED ( dim_san_pham[ten_hien_thi] )
    || ISFILTERED ( dim_san_pham[product_key] )

-- Số lần trúng (dòng sạch trong cửa sổ đã chọn)
So lan trung =
IF ( [Pham vi hop le],
    VAR w = [Cua so thang]
    RETURN CALCULATE ( COUNTROWS ( fact ),
        fact[price_flag] = "none", fact[gia_don_vi_goc] > 0, fact[base_unit] <> BLANK (),
        dim_thoi_gian[ngay] >= EDATE ( [Ngay moc], -w ) ) )

-- Số đơn vị mua (số bên mời thầu khác nhau, bỏ khóa -1)
So don vi mua =
IF ( [Pham vi hop le],
    VAR w = [Cua so thang]
    RETURN CALCULATE ( DISTINCTCOUNT ( fact[buyer_key] ),
        fact[price_flag] = "none", fact[gia_don_vi_goc] > 0, fact[base_unit] <> BLANK (),
        fact[buyer_key] <> -1,
        dim_thoi_gian[ngay] >= EDATE ( [Ngay moc], -w ) ) )

-- Tổng số lượng mua theo đơn vị gốc (tùy chọn)
So luong mua =
VAR w = [Cua so thang]
RETURN CALCULATE ( SUM ( fact[so_luong_goc] ),
    fact[price_flag] = "none", fact[gia_don_vi_goc] > 0, fact[base_unit] <> BLANK (),
    dim_thoi_gian[ngay] >= EDATE ( [Ngay moc], -w ) )

-- P25 / trung vị / P75: PERCENTILEX.INC nội suy tuyến tính, cùng cách percentile_cont trong SQL
P25 =
IF ( [Pham vi hop le] && HASONEVALUE ( fact[base_unit] ),
    VAR w = [Cua so thang]
    RETURN PERCENTILEX.INC (
        CALCULATETABLE ( fact,
            fact[price_flag] = "none", fact[gia_don_vi_goc] > 0, fact[base_unit] <> BLANK (),
            dim_thoi_gian[ngay] >= EDATE ( [Ngay moc], -w ) ),
        fact[gia_don_vi_goc], 0.25 ) )

Trung vi =
IF ( [Pham vi hop le] && HASONEVALUE ( fact[base_unit] ),
    VAR w = [Cua so thang]
    RETURN PERCENTILEX.INC (
        CALCULATETABLE ( fact,
            fact[price_flag] = "none", fact[gia_don_vi_goc] > 0, fact[base_unit] <> BLANK (),
            dim_thoi_gian[ngay] >= EDATE ( [Ngay moc], -w ) ),
        fact[gia_don_vi_goc], 0.5 ) )

P75 =
IF ( [Pham vi hop le] && HASONEVALUE ( fact[base_unit] ),
    VAR w = [Cua so thang]
    RETURN PERCENTILEX.INC (
        CALCULATETABLE ( fact,
            fact[price_flag] = "none", fact[gia_don_vi_goc] > 0, fact[base_unit] <> BLANK (),
            dim_thoi_gian[ngay] >= EDATE ( [Ngay moc], -w ) ),
        fact[gia_don_vi_goc], 0.75 ) )

-- Hiện rõ cửa sổ đã dùng
Cua so hien thi =
IF ( HASONEVALUE ( fact[base_unit] ),
    "Cửa sổ " & [Cua so thang] & " tháng, tính đến " & FORMAT ( [Ngay moc], "dd/mm/yyyy" ) )

-- Cờ từ view v_tra_cuu_loai_hang (toàn quốc, mọi thời gian; không đổi theo slicer tỉnh)
Co don vi dong goi =
LOOKUPVALUE ( tra_cuu_loai_hang[don_vi_dong_goi],
    tra_cuu_loai_hang[ma_loai_hang], SELECTEDVALUE ( dim_loai_hang[ma_loai_hang] ),
    tra_cuu_loai_hang[don_vi_goc], SELECTEDVALUE ( fact[base_unit] ) )

Co khoang gia chua dong nhat =
LOOKUPVALUE ( tra_cuu_loai_hang[khoang_gia_chua_dong_nhat],
    tra_cuu_loai_hang[ma_loai_hang], SELECTEDVALUE ( dim_loai_hang[ma_loai_hang] ),
    tra_cuu_loai_hang[don_vi_goc], SELECTEDVALUE ( fact[base_unit] ) )

-- Nhãn trạng thái so giá (trang 1; ghép theo thứ tự ưu tiên)
Nhan so gia =
IF ( NOT HASONEVALUE ( fact[base_unit] ), "Chọn một đơn vị gốc",
  IF ( [So lan trung] < 3, "Chưa đủ điều kiện so giá (dưới 3 kết quả trong 36 tháng)",
    IF ( [Co don vi dong goi] = TRUE (), "Đơn vị gốc là bao bì không rõ quy cách: chỉ tham khảo",
      IF ( [Co khoang gia chua dong nhat] = TRUE (), "Khoảng giá chưa đồng nhất (hệ máy đóng/mở): đọc cùng chi tiết sản phẩm",
        "Đủ điều kiện so giá" ) ) ) )

-- Nhãn trang 2 (sản phẩm): thêm điều kiện model gộp nhiều mã, giống du_dieu_kien_so_gia của v_tra_cuu_gia
Nhan so gia san pham =
IF ( [So lan trung] < 3, "Chưa đủ điều kiện so giá (dưới 3 kết quả sạch)",
  IF ( MAX ( dim_san_pham[ti_le_model_nhieu_ma] ) >= 0.5,
       "Chưa đủ điều kiện so giá (model gộp nhiều mã)", "Đủ điều kiện so giá" ) )

-- Trang 1, bảng chính (mỗi loại hàng + đơn vị gốc một dòng) và ô tìm theo tên
Hien dong = IF ( [So lan trung] > 0, 1, 0 )

Co dong goi hien thi =
IF ( ISBLANK ( SELECTEDVALUE ( dim_loai_hang[ma_loai_hang] ) ), "–",
    IF ( [Co don vi dong goi] = TRUE (), "Có", "Không" ) )

Co khoang gia hien thi =
IF ( ISBLANK ( SELECTEDVALUE ( dim_loai_hang[ma_loai_hang] ) ), "–",
    IF ( [Co khoang gia chua dong nhat] = TRUE (), "Có", "Không" ) )

-- Q6: chỉ vẽ khi có đúng một đơn vị gốc và (đúng một loại hàng hoặc đang tìm theo tên)
Cho phep bieu do Q6 =
IF ( HASONEVALUE ( fact[base_unit] )
        && ( NOT ISBLANK ( SELECTEDVALUE ( dim_loai_hang[ma_loai_hang] ) ) || ISFILTERED ( dim_san_pham[ten_hien_thi] ) ),
    1, 0 )

Thong bao Q6 =
IF ( [Cho phep bieu do Q6] = 1, BLANK (), "Chọn đúng một loại hàng (hoặc tìm một mặt hàng) và đúng một đơn vị gốc để xem biểu đồ này" )

-- Trung vị theo năm-quý, 36 tháng gần nhất tính từ ngày mốc (do trợ lý chọn); quý dưới 3 dòng sạch để trống
Trung vi theo quy =
IF ( [Cho phep bieu do Q6] = 1,
    VAR t = CALCULATETABLE ( fact,
        fact[price_flag] = "none", fact[gia_don_vi_goc] > 0, fact[base_unit] <> BLANK (),
        dim_thoi_gian[ngay] >= EDATE ( [Ngay moc], -36 ) )
    RETURN IF ( COUNTROWS ( t ) >= 3, PERCENTILEX.INC ( t, fact[gia_don_vi_goc], 0.5 ) ) )

So lan trung theo quy =
IF ( [Cho phep bieu do Q6] = 1,
    CALCULATE ( COUNTROWS ( fact ),
        fact[price_flag] = "none", fact[gia_don_vi_goc] > 0, fact[base_unit] <> BLANK (),
        dim_thoi_gian[ngay] >= EDATE ( [Ngay moc], -36 ) ) )

-- Q7 (trang 2): mọi lần trúng của sản phẩm, kể cả dòng bị cờ giá
So lan trung tat ca = COUNTROWS ( fact )
```

Cột tính toán (Modeling → New column; không phải measure):

```dax
-- dim_loai_hang: tên loại hàng có thể trùng giữa hai mã (ví dụ "Thuốc thử Glucose" ở SH.GLU.THUOC_THU và SH.GLU.THUOC_THU.NIEU), nên slicer dùng nhãn có mã
Loai hang hien thi = IF ( ISBLANK ( dim_loai_hang[ma_loai_hang] ), dim_loai_hang[ten_loai_hang], dim_loai_hang[ten_loai_hang] & " [" & dim_loai_hang[ma_loai_hang] & "]" )

-- dim_thoi_gian: nhãn năm-quý và khóa sắp xếp (đặt Sort by column = Nam quy sap xep)
Nam quy = dim_thoi_gian[nam] & "-Q" & dim_thoi_gian[quy]
Nam quy sap xep = dim_thoi_gian[nam] * 10 + dim_thoi_gian[quy]
```

Trang phụ (chất lượng và thời điểm dữ liệu):

```dax
Du lieu den ngay =
VAR t = CALCULATE ( MAX ( etl_run_log[finished_at] ), etl_run_log[status] = "success" )
RETURN CALCULATE ( MAX ( etl_run_log[latest_data_date] ), etl_run_log[finished_at] = t )

Cap nhat lan cuoi = CALCULATE ( MAX ( etl_run_log[finished_at] ), etl_run_log[status] = "success" )

Tieu de du lieu =
"Dữ liệu đến ngày " & FORMAT ( [Du lieu den ngay], "dd/mm/yyyy" ) & ", cập nhật lần cuối " & FORMAT ( [Cap nhat lan cuoi], "dd/mm/yyyy hh:mm" )

Tong so dong = COUNTROWS ( fact )
Ty le identified = DIVIDE ( CALCULATE ( COUNTROWS ( fact ), fact[identity_tier] = "identified" ), [Tong so dong] )
Ty le dong sach = DIVIDE ( CALCULATE ( COUNTROWS ( fact ), fact[price_flag] = "none" ), [Tong so dong] )
```

Lưu ý khi dựng:
- Lượt `--only gold` 29/11 22:41 (`20261129_224103`) ghi `silver_rows` rỗng nhưng `latest_data_date` = 28/11 (không rỗng), nên `Du lieu den ngay` vẫn đúng; nếu một lượt sau ghi `latest_data_date` rỗng thì measure rỗng, báo lại. Quy tắc ghi: `sql/gold/04_etl_run_log.sql`.
- `finished_at` là `timestamptz`; Power BI có thể hiện theo giờ UTC hoặc giờ máy. Đối chiếu với `etl.etl_run_log` (21:42:06+07 cho lượt 29/11) để biết có lệch múi giờ không; **chưa kiểm**.
- Slicer thời gian dùng `dim_thoi_gian[nam]`, `[nam_thang]`; **không dùng slicer trên cột `ngay`** vì measure đã đặt bộ lọc riêng lên cột đó và sẽ ghi đè lựa chọn của người dùng.

## 5. Trang, biểu đồ và measure

Thứ tự dựng gợi ý: mục 4 (measure) → trang 1 → trang 2 → trang phụ.

### Trang 1. Tra giá theo loại hàng (Q1, Q5, Q6)

| Biểu đồ | Cách dựng | Measure / cột | Câu Q |
|---|---|---|---|
| **Ô tìm theo tên** (mặt hàng không có loại hàng) | Slicer trên `dim_san_pham[ten_hien_thi]`, kiểu List hoặc Dropdown, bật tìm kiếm (Slicer settings → Search; hoặc "…" trên slicer → Search) | `Pham vi hop le` bật khi slicer này có chọn | Q1, Q2 |
| Slicer **nhóm hàng** (danh mục) | `dim_loai_hang[nhom_hang]`, chọn nhiều | — | Q1 |
| Slicer **loại hàng, chọn nhiều** | `dim_loai_hang[Loai hang hien thi]` (cột tính toán ở mục 4), List, **không** bật Single select; thêm Select all | — | Q1 |
| Slicer đơn vị gốc, tỉnh, năm/quý | `fact[base_unit]`, `dim_tinh[ten_tinh]`, `dim_thoi_gian[nam]`, `[Nam quy]` | — | Q1 |
| **Bảng chính**: mỗi loại hàng + đơn vị gốc một dòng | Visual Table. Cột: `dim_loai_hang[nhom_hang]`, `[ma_loai_hang]`, `[ten_loai_hang]`, `fact[base_unit]`, rồi các measure ở cột bên. Visual filter: `Hien dong` = 1. Sắp xếp giảm dần theo `So lan trung` | `So lan trung`, `P25`, `Trung vi`, `P75`, `Cua so thang`, `Co dong goi hien thi`, `Co khoang gia hien thi`, `Nhan so gia` | Q1 |
| Thẻ số (khi chọn đúng một loại hàng và một đơn vị gốc) | Card | `So lan trung`, `So don vi mua`, `P25`, `Trung vi`, `P75`, `Cua so hien thi`, `Nhan so gia` | Q1 |
| Giá theo hãng | Clustered bar. Trục `dim_hang[ten_hien_thi]`, giá trị `Trung vi`, tooltip `So lan trung`, `Cua so hien thi`. Visual filter `So lan trung` ≥ 3 và Top N 15 theo `So lan trung`. **Error bars**: Analytics pane → Error bars → chọn measure `Trung vi` → By field, Upper bound `P75`, Lower bound `P25`, quan hệ **Absolute** | `Trung vi`, `P25`, `P75` | Q5 |
| Giá theo vùng xuất xứ | Như trên, trục `dim_xuat_xu[nhom_nuoc_sx]` | như trên | Q5 |
| Trung vị theo năm-quý | Line chart. Trục `dim_thoi_gian[Nam quy]` (sort theo `Nam quy sap xep`), giá trị `Trung vi theo quy`, tooltip `So lan trung theo quy`. Visual filter `Cho phep bieu do Q6` = 1. Một dòng chữ (Card) dùng `Thong bao Q6` | `Trung vi theo quy`, `So lan trung theo quy`, `Cho phep bieu do Q6`, `Thong bao Q6` | Q6 |
| Đơn giá theo số lượng mua | Scatter. Details `fact[fact_id]`, X `fact[so_luong_goc]` (Don't summarize), Y `fact[gia_don_vi_goc]` (Don't summarize). Format → X axis → Scale type = **Log**. Visual filter: `Cho phep bieu do Q6` = 1, `fact[price_flag]` = none, `fact[gia_don_vi_goc]` > 0 | — | Q6 |

Ghi chú dựng:
- **Giới hạn số điểm scatter**: Power BI vẽ tối đa 10.000 điểm (Microsoft Learn, trang Scatter chart: "up to a maximum of 10,000"). Đo trên `gold` 29/11: một cặp loại hàng + đơn vị gốc có tối đa 2.240 dòng sạch mọi thời gian, nên không chạm trần; ô tìm theo tên có thể vượt, khi đó hẹp bằng slicer năm. Scatter **không** áp cửa sổ 12/24/36 tháng; dùng slicer năm. Dòng có `so_luong_goc` ≤ 0 hoặc rỗng (1 dòng sạch ở lượt 29/11) không vẽ được trên trục log.
- **Error bars**: Microsoft Learn (trang Analytics pane) liệt kê hỗ trợ cho clustered bar, clustered column, line, line and clustered column; **không** có scatter. Nếu không thấy thẻ Error bars: File → Options → Preview features (bản cũ yêu cầu bật), và dùng New format pane. Cách dự phòng: thêm `P25`, `P75` vào tooltip.
- Trung vị theo hãng/vùng dùng cửa sổ riêng cho từng nhóm (cùng quy tắc `v_gia_theo_nhom_nuoc`); tooltip `Cua so hien thi` cho thấy nhóm nào đã mở rộng.
- Cờ `Co dong goi hien thi`, `Co khoang gia hien thi` lấy từ view `v_tra_cuu_loai_hang` (toàn quốc, mọi thời gian): không đổi khi lọc tỉnh; dòng "Chưa gán loại hàng" hiện "–" vì view không có dòng này.
- Bảng chính ẩn dòng không có kết quả sạch trong 36 tháng (`So lan trung` rỗng); đây là chủ ý. Mặt hàng loại −1 chỉ hiện khi đã tìm theo tên.

**Rà nhiều mặt hàng của một danh mục trong một lượt**: chọn `nhom_hang`, rồi chọn nhiều loại hàng trong slicer (hoặc Select all), đọc bảng chính (mỗi loại hàng + đơn vị gốc một dòng). Nhấp một dòng để lọc các biểu đồ Q5, Q6 bên dưới theo dòng đó (Edit interactions: bảng → các biểu đồ = Filter). Muốn lưu: bảng chính → "…" → Export data (csv, tối đa 30.000 dòng; bảng này khoảng vài trăm dòng).

### Trang 2. Chi tiết sản phẩm (Q2, Q7)

| Biểu đồ | Cách dựng | Measure / cột | Câu Q |
|---|---|---|---|
| Slicer loại hàng và ô tìm tên (đồng bộ từ trang 1: View → Sync slicers) | như trang 1 | — | Q2 |
| Bảng chọn sản phẩm | Table: `dim_san_pham[product_key]` (có thể thu hẹp cột), `ten_hien_thi`, `dim_hang[ten_hien_thi]`, `model_goc`, `unit_compare`; giá trị `So lan trung`, `Trung vi`, `Nhan so gia san pham`. Nhấp một dòng để chọn sản phẩm | `So lan trung`, `Trung vi`, `Nhan so gia san pham` | Q2 |
| Thẻ số của riêng sản phẩm | Card, theo sản phẩm đang chọn | `So lan trung`, `So don vi mua`, `P25`, `Trung vi`, `P75`, `Cua so hien thi`, `Nhan so gia san pham` | Q2 |
| Giá theo thời gian của sản phẩm | Line, trục `dim_thoi_gian[Nam quy]`, `Trung vi theo quy` (cần đúng một đơn vị gốc: sản phẩm có đúng một) | `Trung vi theo quy` | Q2 |
| **Bảng từng lần trúng** | Table. Cột theo thứ tự: `dim_thoi_gian[ngay]`, `dim_don_vi_mua[ten_don_vi]`, `dim_tinh[ten_tinh]`, `dim_nha_thau[ten_nha_thau]`, `fact[so_luong]`, `fact[don_gia]`, `fact[price_flag]` (cờ giá), `fact[ma_tbmt]`, và `fact[fact_id]` (bắt buộc: thiếu khóa này Power BI gộp các dòng giống hệt nhau). Số lượng và đơn giá: Don't summarize. **Không đặt visual filter nào theo `price_flag`**: dòng bị cờ (`price_outlier`, `suspected_total`...) vẫn hiện để người dùng thấy; tô màu cột `price_flag` bằng Conditional formatting → Rules (`none` xanh, còn lại cam) | — | Q2, Q7 |
| Nhà thầu đã cung cấp | Bar, trục `dim_nha_thau[ten_nha_thau]`, giá trị `So lan trung tat ca`, Top N 10 | `So lan trung tat ca` | Q7 |

**Xuất Excel để đính kèm hồ sơ (Q2)**: chọn bảng từng lần trúng → "…" → Export data. Giới hạn theo Microsoft Learn (trang Export data): Power BI Desktop và service xuất `.csv` tối đa **30.000 dòng**; `.xlsx` (xuất từ service) tối đa **150.000 dòng**, có thể ít hơn; file `.csv` không có dòng tổng. Một sản phẩm thường vài chục đến vài trăm dòng nên đủ; nếu chọn cả loại hàng lớn thì lọc theo sản phẩm hoặc năm trước khi xuất. Desktop xuất `.csv`: mở trong Excel rồi kiểm chữ có dấu (nếu lỗi font, mở bằng Data → From Text/CSV, chọn UTF-8); **chưa kiểm** file xuất này.

Trang 2 mở bằng nút chuyển trang hoặc drill-through từ bảng chính trang 1 theo `dim_loai_hang[ma_loai_hang]`. Ở trang 2 mỗi sản phẩm có đúng một đơn vị gốc nên `HASONEVALUE(fact[base_unit])` đúng ở từng dòng; ở dòng tổng thì rỗng, bình thường. Nếu thẻ số trang 2 trống khi đã chọn một dòng sản phẩm, thay điều kiện thứ ba của `Pham vi hop le` bằng `ISCROSSFILTERED ( dim_san_pham[product_key] )` (nhưng khi đó nó cũng đúng sau khi chỉ lọc loại hàng).

### Trang phụ. Chất lượng dữ liệu

| Biểu đồ | Measure / cột | Câu Q |
|---|---|---|
| Tiêu đề "dữ liệu đến ngày …, cập nhật lần cuối …" | `Tieu de du lieu` | Minh bạch phương pháp |
| Thẻ số: tổng số dòng, tỷ lệ identified, tỷ lệ dòng sạch | `Tong so dong`, `Ty le identified`, `Ty le dong sach` | Minh bạch phương pháp |
| Cột số dòng theo `price_flag` (phân bố cờ giá) và theo `identity_tier` | `Tong so dong` theo cột đó | Minh bạch phương pháp |
| Độ phủ nhóm hàng và xuất xứ: cột số dòng theo `dim_loai_hang[ten_loai_hang]` (gồm "Chưa gán loại hàng") và theo `dim_xuat_xu[nhom_nuoc_sx]` | `Tong so dong` | Minh bạch phương pháp |
| Bảng lịch sử chạy | các cột của `etl_run_log` | Minh bạch phương pháp |

## 6. View có sẵn hay DAX?

| Tình huống | Dùng |
|---|---|
| Tra nhanh toàn quốc, không lọc tỉnh/thời gian; lấy cờ `don_vi_dong_goi`, `khoang_gia_chua_dong_nhat`; so số | `v_tra_cuu_loai_hang` (theo loại hàng và đơn vị gốc), `v_gia_theo_nhom_nuoc`, `v_tra_cuu_gia` (theo sản phẩm, mọi thời gian) |
| Người dùng lọc theo tỉnh, đơn vị mua, hãng hoặc năm/tháng | **DAX** (mục 4). View đã tính sẵn trên toàn quốc, mốc thời gian cố định, nên không đổi khi lọc |
| Cửa sổ 12/24/36 tháng khi đã lọc tỉnh | DAX: cửa sổ tự tính lại theo số dòng sạch còn lại sau lọc |

Hệ quả: khi không lọc gì, DAX và `v_tra_cuu_loai_hang` phải ra cùng số (đáp án ở `dap_an.md`: khớp 15/15 cặp giữa SQL độc lập và view). Khi lọc tỉnh, hai nơi lệch là đúng.
Hai cờ lấy từ view là toàn quốc: nhãn không đổi khi lọc tỉnh.

## 7. Kiểm thứ Hai (theo thứ tự)

1. Đã kiểm 29/11: `gold.v_fact_trung_thau_pbi` có trong PostgreSQL (1.031.433 dòng) sau lượt `--only gold` 22:41.
2. Nạp fact từ `fact_trung_thau`: kỳ vọng lỗi `Numeric value does not fit in a System.Decimal`; nạp từ `v_fact_trung_thau_pbi`: kỳ vọng thành công, 1.031.433 dòng. Ghi kết quả thật vào báo cáo.
3. Chọn từng loại hàng + đơn vị gốc ở trang 1, so với bảng ở `reports/powerbi_check/dap_an.md`. Chú ý hai ca mở rộng cửa sổ lên 24 tháng (Glucose/lọ; Găng tay khám/cái).
4. Trang phụ: tổng số dòng 1.031.433; `Dữ liệu đến ngày` 28/11/2026 (nếu chưa có lượt crawl mới).
5. **Kiểm bảng chính nhiều loại hàng**: trong slicer loại hàng chọn 5 loại của `dap_an.md` (Thuốc thử Cholesterol toàn phần, Thuốc thử Glucose [SH.GLU.THUOC_THU], Găng tay khám không tiệt trùng, Giường bệnh nhân, Máy điện châm). Bảng chính phải có **đúng 15 dòng** (với Gold loại hàng v5 hiện hành; nếu đã nạp loại hàng v6 thì 14 dòng, thiếu `SH.GLU.THUOC_THU` / `cái`, xem `dap_an.md`), khớp 15 dòng của bảng kết quả ở `dap_an.md` (số lần trúng, P25, trung vị, P75, cửa sổ, cờ `Co dong goi hien thi` = Có ở 5 cặp hộp/lọ). Không chọn gì: bảng liệt kê mọi cặp loại hàng + đơn vị gốc có dòng sạch; các thẻ số phải rỗng (kiểm `Pham vi hop le`).
6. **Kiểm ô tìm theo tên**: tìm `túi đựng nước tiểu`, chọn tất cả kết quả. Bảng chính phải có 2 dòng "Chưa gán loại hàng": `cái` (330 lần trúng, 23 sản phẩm, cửa sổ 12, P25/trung vị/P75 = 4.551,75 / 5.162,5 / 5.880) và `túi` (17; 3 sản phẩm; 12; 4.850 / 5.250 / 5.600). Nguồn: `reports/powerbi_check/dap_an_tim_kiem.sql`.
7. **Kiểm trang 2** theo phần "Kiểm trang 2" của `dap_an.md` (Cholesterol / ml / 12 tháng: top 5 nhà thầu và 3 dòng mẫu).
8. Điền cột `HT_` của bộ đề (việc của chủ dự án, không làm tự động).
