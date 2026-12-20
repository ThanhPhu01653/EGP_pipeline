# Phụ lục tái lập — đánh giá mở rộng 19/12/2026

Mọi mẫu dùng trong `../REPORT.md` (kể cả mẫu cũ) có seed và danh sách khóa ở đây. `seed_va_mau.csv` là bảng chỉ mục (một dòng một mẫu: tệp mẫu gốc, cột khóa, số khóa, seed, mã nguồn tạo seed, tệp khóa, tệp nhãn, người chấm, bảng trong báo cáo). Dựng lại bằng `tao_phu_luc.py` (chỉ đọc các tệp có sẵn).

| Tệp / thư mục | Ứng với |
|---|---|
| `seed_va_mau.csv` | chỉ mục 14 mẫu M01–M14 (seed lấy từ mã nguồn tạo mẫu) |
| `khoa/Mxx_*_khoa.csv` | danh sách khóa của từng mẫu (`fact_id`, `source_id`, `comparison_key`, `product_key`, `id` hoặc giá trị gốc, theo cột ghi ở chỉ mục) |
| `nhan_da_cham/` | các tệp nhãn đã chấm (Claude chấm sơ bộ rồi sinh viên duyệt lại; riêng M03 sinh viên chấm trực tiếp; ghi ở cột `nguoi_cham`); M01: `da_cham_mau_cham_doc_lap_nguoi_1.xlsx`, `_nguoi_2.xlsx` (nhãn độc lập của hai người chấm) và `thong_nhat.csv` (nhãn sau khi hai người thống nhất 7 dòng lệch) |
| `mau_cham_doc_lap_nguoi_1.xlsx`, `_nguoi_2.xlsx` | M01, hai bản giống hệt gửi hai người chấm (REPORT mục 2) |
| `khoa_mau.csv` | khóa M01: mã dòng → mặt hàng, `fact_id`, `source_id` (không gửi người chấm; đã có nhãn nên đưa vào phụ lục) |
| `huong_dan_cham_de_hieu.pdf`, `bang_thuat_ngu.pdf` | hướng dẫn chấm đã gửi người chấm; `bang_thuat_ngu.pdf` là bổ sung ngày 19/12, gửi cả hai người chấm; `huong_dan_cham.md` là bản cùng tiêu chí viết trước |
| `bo_de_50.xlsx` | bộ \"trong mẫu\" (50 dòng `vidu.xlsx`), dùng ở Việc 2–5 (REPORT mục 3–5) |
| `bo_de_50_ngoai_mau.xlsx` | bộ \"ngoài mẫu\" (`docs/references/50Bo_moi.xlsx`) dựng bằng `../dung_bo_de.py` |
| `viec2_seed_va_thong_ke.json` | seed, tầng và số dòng của mẫu M01 |

Seed khác không nằm trong mẫu: bootstrap kappa và độ chính xác (`../tinh_dong_thuan.py`) = 20261219; bootstrap theo cặp ở backtest = 20261219; kiểm độc lập backtest (`../kiem_doc_lap.py`) = 7.

Ghi chú: M03–M14 là mẫu cũ, giữ nguyên tệp gốc ở `reports/`; phụ lục chỉ ghi lại seed và khóa, không rút lại. Người chấm (cột `nguoi_cham`): M01 hai người chấm độc lập; M03 sinh viên chấm trực tiếp (nhãn ghi trong tệp mẫu); M02 và M04–M14 Claude chấm sơ bộ, sinh viên duyệt lại (đã duyệt cả các bản v2–v6 của loại hàng).
