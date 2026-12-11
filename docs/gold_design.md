# Thiết kế tầng Gold — Kho dữ liệu giá trúng thầu thiết bị, vật tư y tế

Oct 31, 2026 · @Phú Thanh

## Mục tiêu và phạm vi

Gold là kho dữ liệu dạng lược đồ sao (star schema) trên PostgreSQL, nạp từ Silver run `20261115_184419_043679` (1.001.706 dòng; sau sửa định danh 15/11; run `20261031_222552_210629` là bản trước đó), phục vụ 3 câu hỏi phân tích, trang hỗ trợ lập giá gói thầu và dashboard Power BI.

- **Đầu vào:** Parquet Silver đã đóng. Gold không đọc lại Bronze và không sửa giá trị nào của Silver; nó chỉ tổ chức lại dữ liệu, thêm khóa và thêm cờ kiểm tra nhóm (Tầng 3).
- **Công nghệ:** PostgreSQL lưu kho và phục vụ Power BI; DuckDB chỉ dùng để đọc Parquet khi nạp và để khảo sát.
- **Ngoài phạm vi:** dữ liệu hợp đồng, so với mức thanh toán BHYT trên dashboard (chỉ làm ví dụ trong báo cáo nếu còn thời gian), quy cách nằm trong `cauHinh` (v2), Airflow (chỉ thêm nếu còn thời gian).
- **Nguồn số liệu:** mọi con số trong tài liệu này lấy từ `docs/report_facts.md`.

## Câu hỏi phân tích và yêu cầu dữ liệu

Câu 1 chỉ dùng 642.858 dòng identified (thực tế giai đoạn 2024–2026); câu 2 và 3 dùng toàn bộ 1.001.706 dòng.

| Câu hỏi | Phạm vi dữ liệu | Chỉ số chính | Bảng dùng |
| --- | --- | --- | --- |
| 1. Giá trúng thầu của cùng một sản phẩm chênh nhau bao nhiêu giữa các đơn vị mua và theo thời gian? | `identity_tier = identified`, bỏ dòng gắn cờ giá | Trung vị, P25–P75, min–max, hệ số max/min, % chênh so với trung vị (VND) | fact, dim\_san\_pham, dim\_don\_vi\_mua, dim\_thoi\_gian |
| 2. Nhóm hàng nào chiếm nhiều hoạt động mua sắm nhất? | Toàn bộ | Số dòng, số gói thầu (`maTbmt`), giá trị ước tính (VND), theo năm và nhóm cấp 1, cấp 2 | fact, dim\_nhom\_hang, dim\_thoi\_gian |
| 3. Mỗi nhóm hàng phụ thuộc vào ít hay nhiều nhà cung cấp? | Toàn bộ | Tỷ trọng top 1/top 5, HHI theo giá trị ước tính; theo nhà thầu trúng, theo hãng, theo xuất xứ | fact, cầu nối nhà thầu, dim\_nha\_thau, dim\_nhom\_hang |

- **Giá trị ước tính** = khối lượng × đơn giá, chỉ tính khi đơn vị đã chuẩn hóa và giá > 0. Đây không phải giá trị hợp đồng.
- **Không bao giờ cộng khối lượng** giữa các đơn vị khác nhau; muốn cộng thì dùng khối lượng quy về đơn vị gốc.
- **Phần mở rộng (D5, đã duyệt 8/11):** trang hỗ trợ lập giá gói thầu cho bệnh viện, xem mục "Trang hỗ trợ lập giá gói thầu".

## Grain và bảng sự kiện `fact_trung_thau`

Một dòng fact = một mặt hàng trúng thầu trong một kết quả lựa chọn nhà thầu, tức đúng một dòng Silver (`source_id`). Dự kiến 1.001.706 dòng, giữ cả dòng chưa định danh.

&#91;embedded content: lược đồ sao · 1 bảng sự kiện, 8 bảng chiều, không cầu nối\]

Fact nối thẳng tám bảng chiều, không cần bảng cầu nối: mỗi dòng chỉ có 1 mã nhà thầu và chỉ 844 dòng có từ 2 tỉnh (D3).

| Cột | Loại | Ý nghĩa |
| --- | --- | --- |
| `fact_id` | Khóa thay thế | Số nguyên tự tăng |
| `source_id` | Truy vết | Duy nhất, nối ngược về Silver và Bronze |
| `date_key`, `buyer_key`, `product_key`, `manufacturer_id`, `group_key`, `origin_key` | Khóa ngoại | Trỏ tới các bảng chiều; thiếu thì trỏ tới dòng "Không xác định" (khóa -1), không để trống |
| `contractor_key, province_key` | Khóa ngoại | Nhà thầu trúng (nguồn chỉ có 1 mã mỗi dòng) và tỉnh đầu tiên trong diaDiem, đã quy về 34 tỉnh mới |
| `nhieu_tinh` | Cờ | true khi diaDiem có từ 2 tỉnh (844 dòng) |
| `ma_tbmt`, `decision_date` | Chiều suy biến | Mã thông báo mời thầu và ngày ban hành quyết định; không cần bảng riêng. Số quyết định và hình thức lựa chọn không có trong Silver nên không đưa vào (YAGNI) |
| `so_luong` | Measure, không cộng qua đơn vị | Khối lượng theo đơn vị tính gốc |
| `don_gia` | Measure, không cộng | Đơn giá trúng thầu (VND), từ `donGia` |
| `gia_tri_uoc_tinh` | Measure, cộng được | `so_luong × don_gia` (VND), null khi đơn vị chưa chuẩn hóa hoặc thiếu giá |
| `base_unit`, `base_factor`, `gia_don_vi_goc`, `so_luong_goc` | Measure quy đổi | Giá và khối lượng quy về đơn vị gốc (test, ml, g...) |
| `identity_tier` | Cờ | identified, pending, unidentified |
| `price_flag` | Cờ Tầng 3 | none, price\_outlier, suspected\_total, no\_group, not\_evaluated (không để NULL sau Tầng 3) |

Cờ `price_flag` được tính sau khi nạp fact và trước khi đối chiếu/đổi tên schema (mục Tầng 3), vì nó cần trung vị của cả nhóm sản phẩm. `not_evaluated` (bổ sung 15/11): dòng chưa định danh hoặc không có `don_gia` > 0, tức không thuộc nhóm nào để so.

## Các bảng chiều

Chín bảng chiều (từ 23/11 thêm `dim_loai_hang`), mỗi bảng có một dòng "Không xác định" (khóa -1) để fact không bao giờ có khóa ngoại trống. Tên hiển thị lấy giá trị gốc phổ biến nhất của mỗi khóa, vì khóa chuẩn hóa chỉ dùng nội bộ.

| Bảng | Khóa tự nhiên | Thuộc tính chính | Số dòng (run cuối) |
| --- | --- | --- | --- |
| `dim_thoi_gian` | Ngày đăng kết quả | Ngày, tháng, quý, năm, năm-tháng | 2023-01-31 → 2026-10-17 |
| `dim_don_vi_mua` | `maCdt` | Tên đơn vị mua | 1.890 |
| `dim_san_pham` | `comparison_key` | Hãng, `model_loose`, `unit_compare`, tên thiết bị phổ biến nhất, model gốc phổ biến nhất, cờ `is_generic_model` | 222.665 |
| `dim_hang` | `manufacturer_key` | Tên hiển thị (ghi đè tay > luật tự động, từ 23/11; làm sạch nhãn, ô nhiều hãng và cắt theo ranh giới từ từ 07/12), `ten_goc_pho_bien`, số cách ghi gốc, có alias hay không, `la_nhieu_hang` (đúng khi từ 50% số dòng của key là ô nhiều hãng), `hang_tim_kiem` (cột cho ô tìm: chữ thường, tên hiển thị + biến thể gốc + bản bỏ dấu) | 21.431 |
| `dim_nhom_hang` | (`product_group_l1`, `product_group_l2`) | Nhóm cấp 1, cấp 2, mã nhóm Phụ lục 01 (N01–N09) nếu có | Khoảng 20 |
| `dim_xuat_xu` | `origin_standard` | Tên nước chuẩn, trạng thái, `nhom_nuoc_sx` (Việt Nam / Trung Quốc / G7 / EU ngoài G7 / Khác; "Chưa xác định" chỉ cho dòng -1; chỉ để tham khảo) | 77 + dòng -1 |
| `dim_loai_hang` | `ma_loai_hang` (họ hàng + giá trị trục) | Tên loại hàng, nhóm hàng, `it_du_lieu` (dưới 10 dòng sạch trong 24 tháng); dòng -1 = chưa gán | 154 trên Silver 23/11 |
| `dim_nha_thau` | `winningCode` | Tên nhà thầu phổ biến nhất | 2.711 |
| `dim_tinh` | `provCode` | Tên tỉnh theo 34 tỉnh sau sáp nhập 2025; loại (tỉnh, Toàn quốc, Ngoài lãnh thổ Việt Nam). Mã cũ 3 chữ số ánh xạ sang tỉnh mới qua bảng tỉnh cũ → mới | 34 + 2 dòng đặc biệt |

`dim_san_pham` chỉ chứa dòng identified; mọi dòng khác trỏ tới khóa -1. Từ 23/11 thêm `ten_hien_thi` (tên làm sạch), `loai_hang_key` (-1 = không gán) cùng `ma_loai_hang` (mã chữ), `ti_le_model_nhieu_ma`. Từ 07/12 (task tên hiển thị v2) thêm `model_hien_thi` (bỏ nhãn; nhiều mã: mã đầu + "(+n mã)"; cắt ranh giới từ), `model_tim_kiem`, `ten_tim_kiem_gold` (cột tìm kiếm: chữ thường, tên hiển thị + biến thể gốc + bản bỏ dấu, nối " | "); `ten_hien_thi` nay bỏ nhãn đầu tên và nháy bao ngoài, chuẩn NFC, cắt ở 100 ký tự. **Tên dùng để PHÂN LOẠI loại hàng vẫn là đầu ra của luật cũ** (`display_names.product_display_names`), không phải `ten_hien_thi`: đổi tên hiển thị không làm đổi loại hàng; reconcile kiểm số ca lệch bằng 0. View thêm: `v_tra_cuu_loai_hang`, `v_gia_theo_nhom_nuoc` (`sql/gold/03_loai_hang.sql`; cửa sổ 12/24/36 tháng tính theo ngày mốc dữ liệu), `v_tra_cuu_gia` thêm `ma_loai_hang`, `ten_loai_hang`, `ten_hien_thi`, `du_dieu_kien_so_gia`. Cờ `is_generic_model` = model\_loose xuất hiện với từ 3 hãng trở lên.

`dim_san_pham` có thêm cột `base_key` = hãng | `model_loose` | `base_unit` (D7). Cột này gom các quy cách khác nhau của cùng model (ví dụ "hộp 96 test" và "hộp 48 test") để so `gia_don_vi_goc` trên trang tra cứu giá. Dòng không quy đổi được (ví dụ "hộp" không ghi số lượng bên trong) có `base_key` rỗng.

## Bảng cầu nối: không dùng (D3)

Đo trên Silver ngày 8/11 (`reports/gold_prep/`): 100% dòng có đúng 1 mã nhà thầu; chỉ 844 dòng (0,08% dòng, 0,02% giá trị ước tính) có từ 2 tỉnh. Vì vậy fact nối thẳng `dim_nha_thau` và `dim_tinh`; dòng nhiều tỉnh lưu tỉnh đầu tiên kèm cờ `nhieu_tinh` (YAGNI).

- 61.058 dòng là liên danh nhưng nguồn chỉ có 1 mã, nên liên danh được tính như một nhà thầu khi đo mức tập trung.
- Nguồn có hai hệ mã tỉnh: 65 mã 3 chữ số (719.123 dòng) và 34 mã 2 chữ số (282.166 dòng, khớp số tỉnh sau sáp nhập 2025). Mọi phân tích theo khu vực dùng 34 tỉnh mới qua bảng ánh xạ tỉnh cũ → mới.
- "Toàn quốc" (239 dòng) và "Ngoài lãnh thổ Việt Nam" (232 dòng) là hai dòng đặc biệt trong `dim_tinh`; 417 dòng thiếu địa điểm trỏ tới khóa -1.

## Tầng 3: kiểm tra nhóm bằng SQL

**Trạng thái (15/11/2026): đã viết và đã nạp đầy đủ trên Windows** (`reports/gold_load/reconcile_20261115_221959.json`, 22/22). Mã: `sql/gold/02_tang3.sql` do `gold_load.py` (`apply_tang3`) chạy trong `gold_staging` sau khi nạp fact và TRƯỚC đối chiếu/đổi tên, nên `gold` mang theo cờ và view (sandbox kiểm lại chỉ đọc: `gold.v_tra_cuu_gia` 206.205 dòng, 0 `price_flag` NULL).

Tầng 3 chỉ gắn cờ, không sửa giá và không xóa dòng. Dòng gắn cờ bị loại khỏi thống kê giá mặc định và hiện trên trang chất lượng dữ liệu.

| Cờ | Điều kiện (đã duyệt 31/10) | Mục đích |
| --- | --- | --- |
| `price_outlier` | Nhóm `product_key` có ≥ 3 dòng; giá / trung vị nhóm ≥ 10 hoặc ≤ 0,1 | Giá lệch bất thường |
| `suspected_total` | Như trên, thêm `so_luong` ≥ 3 và \|giá / trung vị ÷ so\_luong − 1\| ≤ 0,1 | Nghi nhập thành tiền vào ô đơn giá |
| `no_group` | Nhóm dưới 3 dòng | Không đủ hàng xóm để so |
| `none` | Còn lại | Dòng sạch: dùng cho thống kê giá |
| `not_evaluated` (bổ sung 15/11) | Dòng không identified, hoặc `don_gia` NULL/≤ 0 | Chưa đánh giá được; thay cho NULL |
| `is_generic_model` (trên dim\_san\_pham) | `model_loose` có ≥ 3 hãng | Mã dùng chung giữa nhiều hãng (đã có từ lượt nạp 15/11) |
| `nhom_phan_tan` (trên dim\_san\_pham) | P75 / P25 giá trong nhóm vượt ngưỡng; ngưỡng chọn sau khi đo phân bố | **CHƯA làm** (ngưỡng chưa chốt). Bắt "model là dòng sản phẩm" trong cùng hãng (ECO, Hwato), lỗi thứ 4 của mẫu soát tay |

Thứ tự ưu tiên trong CASE: `no_group` > `suspected_total` > `price_outlier` > `none`; `not_evaluated` gán trước cho dòng không đủ điều kiện. Trung vị tính trên `double precision` (PostgreSQL không có `percentile_cont` cho numeric); nên biên "≤ 0,1" là so sánh số thực.

```sql
-- Trung vị giá mỗi sản phẩm (chỉ dòng identified có giá)
CREATE MATERIALIZED VIEW mv_gia_san_pham AS
SELECT product_key,
       COUNT(*) AS so_dong,
       percentile_cont(0.25) WITHIN GROUP (ORDER BY don_gia::double precision) AS p25,
       percentile_cont(0.5)  WITHIN GROUP (ORDER BY don_gia::double precision) AS trung_vi,
       percentile_cont(0.75) WITHIN GROUP (ORDER BY don_gia::double precision) AS p75
FROM fact_trung_thau
WHERE identity_tier = 'identified' AND don_gia > 0 AND product_key <> -1
GROUP BY product_key;

-- Dòng không đánh giá được
UPDATE fact_trung_thau SET price_flag = 'not_evaluated'
WHERE identity_tier <> 'identified' OR don_gia IS NULL OR don_gia <= 0 OR product_key = -1;

-- Gắn cờ giá
UPDATE fact_trung_thau f
SET price_flag = CASE
  WHEN m.so_dong < 3 THEN 'no_group'
  WHEN f.so_luong >= 3
   AND abs(f.don_gia::double precision / m.trung_vi / f.so_luong::double precision - 1) <= 0.1 THEN 'suspected_total'
  WHEN f.don_gia::double precision / m.trung_vi >= 10 OR f.don_gia::double precision / m.trung_vi <= 0.1 THEN 'price_outlier'
  ELSE 'none' END
FROM mv_gia_san_pham m
WHERE f.product_key = m.product_key AND f.identity_tier = 'identified' AND f.don_gia > 0;
```

**View tra cứu giá `v_tra_cuu_gia`** (cùng file SQL, dựng trong `gold_staging` rồi đổi tên cùng schema thành `gold.v_tra_cuu_gia`): mỗi `product_key` một dòng gồm hãng (`ten_hang`, `manufacturer_key`), model (`model_loose`, `model_goc`), `unit_compare`, nhóm hàng (nhóm xuất hiện nhiều nhất trong các dòng fact của sản phẩm), `is_generic_model`, `so_dong_tat_ca`, `so_dong_sach` (`price_flag = 'none'`), `trung_vi_sach`, `p25_sach`, `p75_sach`, `gia_min_sach`, `gia_max_sach` (chỉ dòng sạch; NULL nếu không có dòng sạch), `ngay_gan_nhat` (ngày đăng kết quả mới nhất, mọi dòng), `so_tinh`, `so_don_vi_mua` (mọi dòng, không tính khóa -1); từ 17/11 thêm `ten_hang_hoa_dai_dien` (`lower(ten_thiet_bi)`: tên hàng hóa gốc phổ biến nhất của sản phẩm, hòa thì theo thứ tự chữ) và `model_hien_thi` (`model_goc`: model gốc phổ biến nhất) — đã chạy `--sample 24` và đã nạp đầy đủ trong lượt 17/11 10:35 (`reports/gold_load/reconcile_20261117_103542.json`, 22/22); mode trên chữ gốc khác mode trên chữ thường ở 1,1% sản phẩm (2.325/206.205). Demo: `reports/tang3/demo_tra_gia.py`.

**Số đo (15/11, Silver run `20261115_184419_043679`)**: Gold đã nạp đầy đủ: none 450.805, price_outlier 765, suspected_total 70, no_group 190.424, not_evaluated 359.642 (tổng 1.001.706; đúng bằng chạy thử chỉ đọc và tính độc lập trong DuckDB từ Silver). Mẫu `--sample 24` (117.100 dòng): none 33.461, price_outlier 55, suspected_total 7, no_group 46.632, not_evaluated 36.945 (nhóm nhỏ nên `no_group` cao). Khảo sát 31/10 trên key cũ cho 166 `suspected_total` và 260 `price_outlier` (khác key, nên không so trực tiếp). Lưu ý: nhóm gắn cờ nhiều nhất trong demo là một "hãng" rác (cụm từ "Theo biểu đáp ứng yêu cầu kỹ thuật của E-HSDT") gồm nhiều mặt hàng khác nhau, cờ bắt được lệch giá nhưng nguyên nhân là key hãng rác, chưa xử lý.

## Nạp dữ liệu Silver sang PostgreSQL

Mỗi lần nạp xóa và dựng lại toàn bộ Gold (full reload): với khoảng 1 triệu dòng, cách này đơn giản và luôn khớp Silver (KISS).

1. **Đọc Silver** bằng DuckDB, chọn cột cần cho Gold.
2. **Nạp vào bảng tạm** (schema `staging`) trong PostgreSQL.
3. **Dựng bảng chiều**: lấy giá trị phân biệt, cấp khóa thay thế, thêm dòng khóa -1.
4. **Dựng fact**: tra khóa ngoại từ bảng chiều, tính `gia_tri_uoc_tinh`.
5. **Lấy nhà thầu và tỉnh**: mã nhà thầu từ `winningCode`, tỉnh đầu tiên từ `diaDiem` ánh xạ sang 34 tỉnh mới, gắn cờ `nhieu_tinh`.
6. **Tầng 3** (`sql/gold/02_tang3.sql`, trước đối chiếu): dựng `mv_gia_san_pham`, gắn `price_flag` (kể cả `not_evaluated`), dựng `v_tra_cuu_gia`.
7. **Đối chiếu** (dừng lại nếu sai một điều):
   - Số dòng fact = số dòng Silver (1.001.706); mỗi `source_id` đúng một lần.
   - Tổng `don_gia` và tổng `so_luong` khớp Silver.
   - Không có khóa ngoại trống.
   - Mọi mã tỉnh trong Silver ánh xạ được sang `dim_tinh`; chỉ dòng thiếu địa điểm (417 dòng) trỏ tới khóa -1.
   - Số dòng `dim_san_pham` = số `comparison_key` (206.205 ở run `20261115_184419_043679`; 222.665 ở run `20261031_222552_210629`).
   - Tầng 3: không còn `price_flag` NULL; tổng các loại cờ = số dòng fact; số dòng từng cờ khớp tính độc lập trong DuckDB từ Silver; `v_tra_cuu_gia` có một dòng mỗi sản phẩm; `is_generic_model` khớp tính lại từ `dim_san_pham`.

Ràng buộc và chỉ mục: khóa chính mọi bảng, khóa ngoại fact → chiều, `UNIQUE (source_id)`, chỉ mục trên các cột khóa ngoại của fact.

Cách chuyển dữ liệu từ DuckDB sang PostgreSQL cần chọn (xem mục Quyết định cần duyệt).

## Vận hành định kỳ (đã duyệt D8–D10 ngày 8/11)

Pipeline chạy tự động theo chu kỳ. Mỗi lượt đi hết chuỗi crawl → Silver → Gold → kiểm tra → làm mới Power BI. Bước nào không qua cổng kiểm tra thì dừng ở đó, Gold của lượt trước vẫn phục vụ dashboard.

| Bước | Làm gì | Cổng kiểm tra |
| --- | --- | --- |
| 1. Crawl | Các chunk mới và 2 chunk cuối (lookback, vì kết quả có thể đăng muộn) | Số dòng mỗi chunk = docCount của API |
| 2. Silver | Dựng lại toàn bộ (lượt 31/10: 183 file trong khoảng 7 phút) | Số dòng = checkpoint; tổng identity\_tier = tổng dòng |
| 3. Gold | Nạp vào schema `gold_staging`, qua hết đối chiếu ở mục trên mới đổi tên thành `gold` trong một giao dịch | Các điều kiện ở bước Đối chiếu |
| 4. Nhật ký | Ghi bảng `etl_run_log` (đã viết 29/11: schema `etl` riêng, `sql/gold/04_etl_run_log.sql`): run\_id, giờ chạy, số dòng từng bước, trạng thái, ngày dữ liệu mới nhất | — |
| 5. Power BI | Làm mới dữ liệu (D10) | Trang tổng quan hiện "dữ liệu đến ngày …, cập nhật lần cuối …" |

**Vì sao chạy định kỳ vẫn dựng lại toàn bộ (D6 = A):**

- Silver vốn dựng lại toàn bộ mỗi lượt (bước gán nhóm theo đa số và alias hãng đều tính trên toàn tập), nên dữ liệu cũ cũng có thể đổi.
- Cờ giá dựa trên trung vị của cả nhóm; thêm dòng mới là trung vị đổi, đằng nào cũng phải tính lại toàn bộ.
- Lookback ghi lại 2 chunk cuối; nạp tăng dần sẽ phải xóa và chèn lại theo chunk, thêm phức tạp mà chỉ tiết kiệm vài phút (khoảng 300.000 dòng mỗi năm).

**Ví dụ đời thường:** tòa soạn in nguyên một số báo mới mỗi sáng thay vì dán bản đính chính lên số hôm qua. Người đọc luôn cầm một số báo hoàn chỉnh; nếu sáng nay máy in hỏng thì số hôm qua vẫn nằm trên sạp.

**Chống lỗi khi không có người trông:** file khóa chặn hai lượt chạy chồng nhau; mỗi bước là một lệnh riêng trả mã lỗi; Gold mới chỉ thay Gold cũ khi qua hết cổng.

**Điều kiện còn phải kiểm tra:**

- Máy phải bật mới chạy được. Task Scheduler bật tùy chọn "chạy ngay khi lỡ lịch" để lượt bị lỡ được chạy bù khi máy mở lại. Khi bảo vệ, nêu rõ môi trường thật sẽ chạy trên máy chủ.
- Silver đã chạy toàn bộ trên Windows 29/11 (hai lượt, 283 s và 307 s; Silver 21:05 trùng 100% với run mốc theo `compare_silver.py`, chủ dự án báo). Crawler vốn chạy trên Windows nên không cần sửa về nền tảng. Nhưng mỗi lượt crawler vẫn dò `docCount` của MỌI chunk (khoảng 200 request, tối thiểu 6,7 phút), không chỉ chunk mới và 2 chunk cuối như bảng trên; đề xuất sửa nhỏ và đánh đổi ở `reports/run_pipeline/REPORT.md` mục 0.1, chờ chủ dự án duyệt. `src/run_pipeline.py` và hướng dẫn Task Scheduler đã viết và chạy thật trên Windows 29/11 (`docs/gold_setup.md` mục 3c; lịch dùng `Register-ScheduledTask`; chưa có lượt do lịch tự kích hoạt). Đo thật: crawl 494 s (≈ 8 phút), silver 307 s, gold 298 s.
- Power BI làm mới bằng tay trong Desktop (D10), nên không cần Power BI Service hay gateway.

**Hạ tầng (đã duyệt 8/11, sửa cùng ngày).** Pipeline chạy trên Windows bằng `.venv` trong repo (Task Scheduler gọi thẳng .venv\\Scripts\\python.exe, Python 3.13.5); Docker chỉ dùng để cô lập công cụ AI hỗ trợ lập trình (Hermes), không phải môi trường chạy dự án. Gold dùng PostgreSQL 18.6 cài sẵn trên Windows (cổng 5432; database `egp_gold`, user `egp`, mật khẩu trong `.env`). Lập lịch bằng Windows Task Scheduler gọi `run_pipeline.py`. Hermes thử code với database qua `host.docker.internal:5432`. Phiên bản PostgreSQL và các bước tạo database ghi trong `docs/gold_setup.md`; schema là file SQL trong repo. Extension `postgres` của DuckDB 2.0.0 đã thử ghi và đọc lại đúng kiểu DECIMAL(38,15) trên một PostgreSQL thử; chưa thử với bản trên Windows.

## Truy vấn mẫu

Ba truy vấn dưới đây là khung; tên cột sẽ chỉnh theo bảng thật khi dựng.

**Câu 1: chênh lệch giá cùng sản phẩm, năm 2025**

```sql
SELECT p.ten_hien_thi, h.ten_hien_thi AS hang, p.unit_compare,
       COUNT(*) AS so_dong,
       COUNT(DISTINCT f.buyer_key) AS so_don_vi_mua,
       percentile_cont(0.5) WITHIN GROUP (ORDER BY f.don_gia) AS trung_vi,
       MIN(f.don_gia) AS thap_nhat, MAX(f.don_gia) AS cao_nhat,
       MAX(f.don_gia) / MIN(f.don_gia) AS he_so_chenh
FROM fact_trung_thau f
JOIN dim_san_pham p ON p.product_key = f.product_key
JOIN dim_hang h ON h.manufacturer_id = f.manufacturer_id
JOIN dim_thoi_gian t ON t.date_key = f.date_key
WHERE f.identity_tier = 'identified' AND f.price_flag = 'none' AND t.nam = 2025
GROUP BY p.product_key, p.ten_hien_thi, h.ten_hien_thi, p.unit_compare
HAVING COUNT(DISTINCT f.buyer_key) >= 3
ORDER BY he_so_chenh DESC;
```

**Câu 2: cơ cấu nhóm hàng theo năm**

```sql
SELECT t.nam, g.product_group_l1, g.product_group_l2,
       COUNT(*) AS so_dong,
       COUNT(DISTINCT f.ma_tbmt) AS so_goi_thau,
       SUM(f.gia_tri_uoc_tinh) AS gia_tri_uoc_tinh
FROM fact_trung_thau f
JOIN dim_nhom_hang g ON g.group_key = f.group_key
JOIN dim_thoi_gian t ON t.date_key = f.date_key
GROUP BY t.nam, g.product_group_l1, g.product_group_l2
ORDER BY t.nam, gia_tri_uoc_tinh DESC;
```

**Câu 3: mức tập trung nhà cung cấp (HHI) theo nhóm hàng cấp 2**

```sql
WITH theo_nha_thau AS (
  SELECT g.product_group_l2, f.contractor_key,
         SUM(f.gia_tri_uoc_tinh) AS gia_tri
  FROM fact_trung_thau f
  JOIN dim_nhom_hang g ON g.group_key = f.group_key
  WHERE f.gia_tri_uoc_tinh IS NOT NULL
  GROUP BY g.product_group_l2, f.contractor_key
), ty_trong AS (
  SELECT product_group_l2,
         gia_tri / SUM(gia_tri) OVER (PARTITION BY product_group_l2) AS share
  FROM theo_nha_thau
)
SELECT product_group_l2,
       ROUND(SUM(share * share) * 10000) AS hhi,
       MAX(share) AS ty_trong_top1
FROM ty_trong
GROUP BY product_group_l2
ORDER BY hhi DESC;
```

HHI từ 0 đến 10.000: càng cao thì càng phụ thuộc vào ít nhà thầu. Cùng cách tính áp cho hãng (`manufacturer_id`), xuất xứ (`origin_key`) và theo tỉnh (`province_key`).

## Phác thảo dashboard Power BI

Năm trang: mỗi câu hỏi một trang, một trang hỗ trợ lập giá gói thầu, cộng một trang chất lượng dữ liệu để người xem biết số liệu tin được đến đâu.

| Trang | Câu hỏi | Nội dung chính | Bộ lọc |
| --- | --- | --- | --- |
| Tổng quan và chất lượng dữ liệu | Phạm vi | Số dòng, đơn vị mua, % identified theo năm, độ phủ đơn vị và xuất xứ, độ chính xác từ mẫu soát tay, số dòng gắn cờ giá | Năm |
| Tra cứu giá sản phẩm | 1 | Tìm theo tên, hãng, model; bảng giá theo từng đơn vị mua; trung vị và khoảng P25–P75; giá theo thời gian | Năm, nhóm hàng, tỉnh, xuất xứ |
| Cơ cấu nhóm hàng | 2 | Giá trị ước tính và số gói thầu theo nhóm cấp 1, cấp 2; thay đổi theo năm | Năm, tỉnh, đơn vị mua |
| Phụ thuộc nhà cung cấp | 3 | HHI theo nhóm hàng; top 5 nhà thầu, top 5 hãng mỗi nhóm; tỷ trọng xuất xứ | Năm, nhóm hàng |
| Hỗ trợ lập giá gói thầu | Mở rộng (D5) | Chọn mặt hàng và ngày lập kế hoạch: giá tham khảo 12 tháng, danh sách kết quả xuất được, nhà cung cấp toàn quốc và theo tỉnh, so giữa quy cách, hậu kiểm giá đã mua | Mặt hàng, ngày lập kế hoạch, tỉnh, đơn vị mua |

Trang tra cứu giá và trang hỗ trợ lập giá gói thầu trả lời trực tiếp bài toán của bệnh viện, nên ưu tiên làm kỹ nhất. So với mức thanh toán BHYT không đưa lên dashboard, vì khớp mặt hàng với mục Phụ lục chỉ tin được ở khoảng 8 mục (khảo sát 8/11).

## Trang hỗ trợ lập giá gói thầu (phần mở rộng, D5)

**Căn cứ.** NĐ 214/2025/NĐ-CP, Điều 18 khoản 2 điểm c: giá gói thầu được lập căn cứ kết quả lựa chọn nhà thầu đối với hàng hóa tương tự trong tối đa 12 tháng trước ngày trình kế hoạch lựa chọn nhà thầu; không có thì dùng kết quả các năm trước; hồ sơ đính kèm danh sách kết quả trích xuất từ Hệ thống mạng đấu thầu quốc gia. NĐ 98/2021/NĐ-CP, Điều 44 khoản 3: giá trúng thầu thiết bị y tế của cơ sở y tế công lập được công khai. QĐ 1589/QĐ-BYT (3/6/2026, Sổ tay quy trình đấu thầu thuốc, hóa chất, vật tư xét nghiệm, thiết bị y tế): giá gói thầu được lập căn cứ một trong các thông tin, trong đó có "kết quả lựa chọn nhà thầu đối với hàng hóa tương tự trong thời gian tối đa 12 tháng trước ngày trình kế hoạch lựa chọn nhà thầu"; trước khi lập kế hoạch cần khảo sát năng lực cung cấp của nhà thầu trên toàn quốc và trong khu vực. TT 43/2026/TT-BYT (dự án mua sắm thiết bị y tế): không có kết quả trong 12 tháng thì được tham khảo các năm trước; hồ sơ đính kèm danh sách kết quả trích xuất từ Hệ thống mạng đấu thầu quốc gia; đơn vị mua chịu trách nhiệm đánh giá mức độ tương tự.

**Người dùng chọn** mặt hàng (tìm theo tên, hãng, model) và ngày lập kế hoạch; trang trả về:

| # | Thành phần | Cách tính |
| --- | --- | --- |
| ① | Giá tham khảo | Kết quả trong 12 tháng trước ngày lập kế hoạch, bỏ dòng gắn cờ giá: số kết quả, số đơn vị mua, P25, trung vị, P75, cao nhất. Dưới 3 kết quả thì mở rộng 24 rồi 36 tháng và ghi rõ cửa sổ đã dùng |
| ② | Danh sách kết quả | Mã TBMT, đơn vị mua, ngày đăng, đơn giá, nhà thầu, hãng, xuất xứ; xuất được ra Excel để đính kèm hồ sơ |
| ④ | Nhà cung cấp | Số nhà thầu, hãng, xuất xứ từng trúng mặt hàng; lọc theo tỉnh để xem nhà thầu trong khu vực |
| ⑤ | So giữa quy cách | Giá theo đơn vị gốc của cùng hãng và model ở các quy cách khác nhau (`base_key`, D7) |
| ⑥ | Hậu kiểm | Giá đơn vị mua đã trúng so với trung vị cùng kỳ (%) |

**Mức gom và ngưỡng.** Mức chính là `comparison_key` (cùng sản phẩm); ngưỡng 3 kết quả; luôn hiện số kết quả. Đo 8/11 (cửa sổ 12 tháng đến 17/10/2026): 17,85% sản phẩm có từ 3 kết quả nhưng chiếm 58,28% dòng, tức mặt hàng mua thường xuyên phần lớn có giá tham khảo, mặt hàng hiếm thì không. Độ phủ khi mở rộng 24 và 36 tháng chưa đo.

**Dựng.** Một view trên fact (lọc identified, `price_flag = 'none'`); Power BI dùng tham số ngày lập kế hoạch để tính cửa sổ. Không cần bảng mới ngoài `base_key` (D7) và `dim_tinh`.

**Giới hạn.** Quy định nói "hàng hóa tương tự" (cùng mục đích sử dụng, công nghệ, cấu hình, thông số kỹ thuật chủ yếu…), còn trang chỉ gom cùng sản phẩm hoặc cùng sản phẩm khác quy cách. Việc đánh giá tương tự và quyết định giá gói thầu vẫn thuộc đơn vị mua; trang là công cụ hỗ trợ, không thay báo giá hay thẩm định giá.

## Kế hoạch triển khai và quyết định cần duyệt

Lịch dời một tuần (cập nhật 8/11, tuần 9 dành cho khảo sát và chốt thiết kế): Gold, tự động hóa và dashboard xong trước 29/11, trang lập giá gói thầu xong trước 6/12, đóng băng code 13/12.

&#91;embedded content: lộ trình tuần 9–15 · cổng kiểm tra cuối tuần 10\]

Tuần 10 là cổng: chưa khớp Silver hoặc Power BI chưa kết nối được thì chưa làm tiếp.

**Quyết định cần chủ dự án duyệt trước khi dựng:**

| # | Quyết định | Phương án | Đề xuất |
| --- | --- | --- | --- |
| D1 | Cách chuyển dữ liệu sang PostgreSQL | A. DuckDB ghi thẳng sang PostgreSQL qua extension `postgres`; B. Python đọc bằng DuckDB rồi `COPY` qua psycopg | Đã duyệt 8/11: A (extension đã cài và ghi thử được); không được thì B |
| D2 | Dòng chưa định danh trong fact | A. Giữ toàn bộ, `product_key` = -1; B. Tách fact riêng | Đã duyệt 8/11: A, câu 2, 3 cần mọi dòng |
| D3 | Địa điểm | A. Cầu nối có trọng số từ `diaDiem`; B. Không dùng địa điểm | Đã duyệt 8/11: không dùng cầu nối (100% dòng 1 nhà thầu, 0,08% dòng nhiều tỉnh); fact lưu tỉnh đầu tiên + cờ nhieu\_tinh; chuẩn hóa về 34 tỉnh mới |
| D4 | Nơi lưu cờ giá | A. Cột `price_flag` trong fact; B. View tính khi truy vấn | Đã duyệt 8/11: A, Power BI lọc nhanh, dễ giải thích |
| D5 | Phần mở rộng | A. So với mức thanh toán BHYT; B. Tiến độ hợp đồng (câu 4 cũ) | Đã duyệt 8/11: A mở rộng thành trang hỗ trợ lập giá gói thầu (①②④⑤⑥); so với mức BHYT chỉ làm ví dụ trong báo cáo nếu còn thời gian |
| D6 | Cách nạp lại | A. Xóa và dựng lại toàn bộ; B. Nạp tăng dần | Đã duyệt 8/11: A (KISS), giữ nguyên khi chạy định kỳ: xem mục Vận hành định kỳ |
| D7 | So giá giữa các quy cách đóng gói | A. Chỉ so trong cùng quy cách (comparison\_key); B. Thêm khóa phụ base\_key = hãng \| model\_loose \| base\_unit, xem thêm giá theo đơn vị gốc | B (đã duyệt 1/11): comparison\_key vẫn là khóa chính và là nhóm tính cờ giá; base\_key chỉ là chế độ xem phụ |
| D8 | Công cụ lập lịch | A. Script điều phối run\_pipeline.py + bộ lập lịch của hệ điều hành (Windows Task Scheduler); B. Airflow | Đã duyệt 8/11: A, dùng Windows Task Scheduler (thay cron vì dự án chạy trên Windows; có sẵn chạy bù khi lỡ lịch). Mỗi bước là một lệnh riêng nên bọc vào Airflow sau này chỉ là một DAG mỏng, nếu còn thời gian |
| D9 | Chu kỳ chạy | A. Hằng tuần; B. Hằng ngày | Đã duyệt 8/11: A, khớp chunk khoảng 8 ngày; giá trúng thầu không cần cập nhật theo ngày |
| D10 | Làm mới Power BI | A. Power BI Service + gateway, làm mới theo lịch; B. Power BI Desktop, bấm Refresh khi mở | Đã duyệt 8/11: B, bấm Refresh khi mở Power BI Desktop; Gold vẫn tự cập nhật theo lịch |

## Rủi ro và giới hạn

| Rủi ro / giới hạn | Ảnh hưởng | Cách xử lý |
| --- | --- | --- |
| Hai hệ mã tỉnh (trước và sau sáp nhập 2025) | Cùng một địa bàn bị tách thành hai tỉnh khi phân tích theo khu vực | Bảng ánh xạ tỉnh cũ → mới; kiểm khi nạp rằng mọi mã đều ánh xạ được |
| Chỉ 17,85% sản phẩm có từ 3 kết quả trong 12 tháng (58,28% dòng) | Mặt hàng hiếm không có giá tham khảo trên trang lập giá gói thầu | Luôn hiện số kết quả; mở rộng 24, 36 tháng có gắn nhãn; ghi rõ đây là căn cứ hỗ trợ |
| Model là dòng sản phẩm trong cùng hãng (ECO, Hwato) | Nhóm so giá lẫn nhiều sản phẩm | Cờ `nhom_phan_tan`, chỉ cảnh báo |
| Năm 2023 không có hãng và model ở nguồn | Câu 1 không phân tích được 2023 | Ghi rõ phạm vi trên dashboard |
| 19,21% dòng chưa phân loại nhóm hàng | Câu 2, 3 thiếu một phần | Hiện nhóm "Chưa phân loại" riêng, không ẩn |
| 54,8% dòng identified có cùng hãng-model nhưng nhiều đơn vị | Khó so giá giữa "hộp" và "test" | So theo `gia_don_vi_goc` khi quy đổi được; quy cách trong `cauHinh` để v2 |
| Giá trị ước tính không phải giá trị hợp đồng | Dễ bị hiểu nhầm | Ghi chú tên chỉ số trên mọi biểu đồ |
| Sandbox của Hermes không tới được PostgreSQL trên Windows, hoặc Power BI không kết nối được | Có thể không kết nối được | Thử kết nối ngay tuần 10, trước khi làm tiếp |
