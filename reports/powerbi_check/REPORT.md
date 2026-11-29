# A1 — Lỗi import fact vào Power BI: kiểm giả thuyết độ chính xác số (29/11/2026)

## Kết luận
- Giả thuyết đúng ở mức **cơ chế (đọc mã nguồn) và số liệu**: có đúng **3 dòng** `gia_tri_uoc_tinh` trong `gold.fact_trung_thau` (1.031.433 dòng) mà |x| × 10^15 ≥ 2^96. Không cột numeric nào khác vi phạm.
- **Chưa tái hiện lỗi trong Power BI Desktop** (sandbox không có Power BI). Nên "3 dòng này là nguyên nhân ba lỗi import trước đây" là suy luận khớp cơ chế và số lượng, chưa phải quan sát trực tiếp. Chủ dự án kiểm lại thứ Hai: import `gold.fact_trung_thau` (phải lỗi) và `gold.v_fact_trung_thau_pbi` (phải qua).
- Cách sửa đã làm: view `gold.v_fact_trung_thau_pbi` ép 5 cột numeric(38,15) sang `double precision`; `v_tra_cuu_gia.gia_min_sach/gia_max_sach` đổi sang `double precision`. Không mất dòng nào.

## 1. Nguồn xác nhận cách đổi numeric → System.Decimal (không suy đoán)
- Power BI Desktop kèm Npgsql 4.0.17 từ bản tháng 10/2024: https://learn.microsoft.com/en-us/power-query/connectors/postgresql (mục Prerequisites).
- Mã nguồn `NumericHandler.cs` của Npgsql tag v4.0.17 (https://raw.githubusercontent.com/npgsql/npgsql/v4.0.17/src/Npgsql/TypeHandlers/NumericHandlers/NumericHandler.cs):
  - `Read` đặt `result.Scale = scale` với `scale` là số chữ số thập phân PostgreSQL gửi kèm (dscale); `scale > 28` ném `OverflowException("Numeric value does not fit in a System.Decimal")`;
  - mỗi nhóm 4 chữ số được nhân vào `DecimalRaw` (số nguyên 96 bit) rồi nhân tiếp 10^k; `DecimalRaw.Multiply` ném `OverflowException` khi tràn 96 bit.
- Issue Npgsql #3627 (https://github.com/npgsql/npgsql/issues/3627): `numeric` 99999999999.0000000000000000000 (scale 19) lỗi với đúng thông báo trên từ Npgsql 4.0; cùng cơ chế "giá trị × 10^scale vượt 96 bit".
- Điều **chưa đọc trực tiếp**: dscale của giá trị lưu trong cột `numeric(38,15)` luôn là 15 (PostgreSQL đệm số 0 theo typmod khi lưu). Đây là hành vi PostgreSQL tôi biết nhưng chưa trích nguồn; số liệu dưới đây dựa vào giả định đó.

Ngưỡng dùng: |x| × 10^15 ≥ 2^96 = 79.228.162.514.264.337.593.543.950.336, tức |x| ≥ 7,92e13.

## 2. Đo trên `gold` (chỉ đọc; `numeric_scale_check_gold.txt`, 29/11, run Silver `20261129_213201_453812`)
Lệnh: `PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/powerbi_check/numeric_scale_check.py gold`

| Cột (numeric(38,15)) | Dòng không NULL | Dòng vượt ngưỡng | max \|x\| |
|---|---|---|---|
| so_luong | 1.031.191 | 0 | 1,46e9 |
| don_gia | 1.029.835 | 0 | 1,998e11 |
| **gia_tri_uoc_tinh** | 1.009.767 | **3** | 1,70775e15 |
| gia_don_vi_goc | 1.009.716 | 0 | 1,998e11 |
| so_luong_goc | 1.010.913 | 0 | 1,46e12 |

`v_tra_cuu_gia.gia_min_sach/gia_max_sach` (numeric không khai báo p,s): 0 dòng vượt, max 1,998e11 (trước khi đổi kiểu). Các bảng chiều và view loại hàng không có cột numeric.

Ba dòng vi phạm (`logs/a1_rows.py`): cùng ngày 16/09/2024, `identity_tier = unidentified`, `price_flag = not_evaluated` (không vào thống kê giá):

| source_id | so_luong | don_gia | gia_tri_uoc_tinh |
|---|---|---|---|
| 1e6a29b9-6aa6-4080-acc8-d5197341831b | 500.000 | 184.000.000 | 9,2e13 |
| d32301e5-2a00-42ee-a253-2e6600168d82 | 700.000 | 210.700.000 | 1,4749e14 |
| d20d0e28-cffc-4348-8540-8cef3b6bb401 | 1.500.000 | 1.138.500.000 | 1,70775e15 |

Giá trị lớn nhất trong các dòng còn lại (|x| < 1e15) của cột này là 1,4749e14 (dòng thứ hai ở trên); `logs/a1_rows.py` không in giá trị lớn nhất của nhóm dưới ngưỡng 7,92e13.
Nhận xét nghiệp vụ: số lượng 500.000–1.500.000 đơn vị với đơn giá hàng trăm triệu là dữ liệu bất thường ở nguồn (chưa kiểm với Bronze); dòng không định danh nên không ảnh hưởng giá tham chiếu.

## 3. Cái giá của việc ép kiểu (đo trên `gold`)
`double precision` có ~15–17 chữ số có nghĩa, không phải mất dòng. Số dòng đổi giá trị khi đi qua double (so với numeric(38,15) gốc):

| Cột | Dòng đổi khi qua double | Tổng không NULL |
|---|---|---|
| so_luong | 2 | 1.031.191 |
| don_gia | 4 | 1.029.835 |
| gia_tri_uoc_tinh | 3 | 1.009.767 |
| gia_don_vi_goc | 266 | 1.009.716 |
| so_luong_goc | 2 | 1.010.913 |

Sai lệch tuyệt đối lớn nhất khi làm tròn về 4 chữ số thập phân: ≤ 5e-5 đơn vị tiền/số lượng. Kiểu "Decimal number" của Power BI là số thực 64 bit (theo hiểu biết của tôi, chưa trích nguồn tại đây), nên mất độ chính xác ở mức này vốn có sau khi nạp.
Phương án `numeric(20,4)` cũng vừa System.Decimal (1,7e15 × 10^4 < 2^96) nhưng làm tròn đổi giá trị ở 291 dòng `gia_don_vi_goc` (đo trên gold) và cắt bỏ phần lẻ thật; chọn double vì giữ đúng giá trị tới ~15 chữ số có nghĩa. Đây là lựa chọn của tôi, chủ dự án có thể đổi.

## 4. Kiểm sau sửa
- `gold_load.py --sample 24` (29/11, `logs/gold_sample24_2911_c.log`): view `gold_staging.v_fact_trung_thau_pbi` tạo được, 136.449 dòng = số dòng fact mẫu, đối chiếu 34/34, mã thoát 0. Chạy `numeric_scale_check.py gold_staging`: view Power BI không còn cột numeric.
- Test: `PowerBiViewTests` (kiểu DOUBLE, cùng tên và thứ tự cột, NULL giữ NULL, 2 dòng vào 2 dòng ra) và toàn bộ 404 test OK (xem progress.md).
- **Chưa chạy trên `gold` thật**: view và kiểu mới của `v_tra_cuu_gia` chỉ có trong `gold_staging` của lượt mẫu; vào `gold` sau lượt `--only gold` thật (lệnh ở cuối báo cáo phiên).
