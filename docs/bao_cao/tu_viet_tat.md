# Danh mục từ viết tắt và thuật ngữ (khung)

Chỉ gồm từ sẽ xuất hiện trong báo cáo. Cột "Nguồn" là nơi thuật ngữ được định nghĩa trong repo; "—" nghĩa là từ chuẩn chung, không cần nguồn riêng.

| Viết tắt / thuật ngữ | Nghĩa đầy đủ | Nguồn |
|---|---|---|
| TBYT | Thiết bị y tế (trong đồ án gồm cả vật tư, hóa chất xét nghiệm thuộc tab "Thiết bị, vật tư y tế") | `docs/nhu_cau_nguoi_dung.md` mục 1 |
| TBMT | Thông báo mời thầu; `ma_tbmt` là mã dùng để mở lại kết quả trên Hệ thống | `docs/gold_design.md` (mục fact, cột `ma_tbmt`) |
| HSMT | Hồ sơ mời thầu | `docs/nhu_cau_nguoi_dung.md` mục 3 |
| NĐ, TT, QĐ, QH | Nghị định, Thông tư, Quyết định, Quốc hội | — |
| BYT | Bộ Y tế | — |
| BHYT, BHXH | Bảo hiểm y tế, Bảo hiểm xã hội | `docs/nhu_cau_nguoi_dung.md` mục 2 |
| VBHN | Văn bản hợp nhất (14/VBHN-BYT) | `docs/references/` (TL05) |
| EGP | Hệ thống mạng đấu thầu quốc gia (cổng Mua sắm công, `muasamcong.mof.gov.vn`) | `docs/learning.md` mục Bronze |
| HHI | Chỉ số Herfindahl–Hirschman (mức tập trung thị trường) | `reports/tong_quan/REPORT.md` — chỉ dùng nếu báo cáo nêu |
| P25, P75 | Phân vị thứ 25 và 75 (đơn giá) | `docs/powerbi_guide.md` |
| IQR | Khoảng giữa hai phân vị (P75 − P25) | — |
| KTC | Khoảng tin cậy (Wilson 95%) | `reports/accuracy_sample_v1/evaluate_accuracy.py` |
| Bronze, Silver, Gold | Ba tầng dữ liệu: thô, đã làm sạch/định danh, mô hình phân tích | `docs/project_context.md` mục Mục đích |
| ETL | Trích xuất – biến đổi – nạp | — |
| DWH | Kho dữ liệu | — |
| Fact, Dim | Bảng sự kiện, bảng chiều | `docs/gold_design.md` |
| Grain (độ hạt) | Một dòng fact là gì; ở đây: một mặt hàng trúng thầu trong một kết quả lựa chọn nhà thầu | `docs/gold_design.md` mục Grain |
| Khóa thay thế (surrogate key) | Khóa số nguyên tự tăng của bảng chiều; dòng -1 = "Không xác định" | `docs/gold_design.md` |
| DAX | Ngôn ngữ biểu thức của Power BI (98 measure ở bản 29/11) | `docs/powerbi_guide.md`; `docs/progress.md` mục Power BI |
| `comparison_key` | Khóa so sánh sản phẩm = khóa hãng \| `model_loose` \| đơn vị so sánh | `docs/data_rules.md` |
| `model_loose` | Model chỉ giữ chữ và số | `docs/project_context.md` (quyết định 31/10) |
| `price_flag` | Cờ giá: none, price_outlier, suspected_total, no_group, not_evaluated | `docs/gold_design.md` mục fact |
| Dòng sạch | Dòng có `price_flag = 'none'`, có đơn vị gốc và giá theo đơn vị gốc > 0 | `sql/gold/03_loai_hang.sql` dòng 4 |
| Đơn vị gốc (`base_unit`) | Đơn vị đã quy đổi (cái, ml, g, test…) dùng để so giá | `docs/project_context.md` (quyết định 31/10 "Giá quy đổi đơn vị gốc") |
| Loại hàng | Tên chung + đơn vị gốc, không có hãng (vd "Cholesterol theo ml"); định nghĩa bằng luật | `docs/project_context.md` (quyết định 23/11) |
| Họ, trục | Họ hàng và trục thuộc tính dùng để định nghĩa loại hàng | `docs/project_context.md` (quyết định 23/11); `reports/loai_hang_v1/` |
| Nhóm nước sản xuất | Việt Nam / Trung Quốc / G7 / EU ngoài G7 / Khác (không phải phân nhóm TT 57/2025) | `docs/project_context.md` (23/11) |
| Soát sơ bộ | Nhãn mẫu chưa được chủ dự án duyệt chính thức | `docs/bao_cao/HANDOVER_bao_cao.md` mục 3 |
| Mốc dữ liệu | Ngày đăng kết quả mới nhất trong Gold (28/11/2026 ở lượt 29/11) `[CẬP NHẬT 13/12]` | `docs/progress.md` dòng "Silver hiện hành" |
| Import / DirectQuery | Hai chế độ nạp dữ liệu của Power BI; dự án dùng Import | `docs/powerbi_guide.md` dòng 31 |
| Union-Find | Cấu trúc dữ liệu gộp cụm theo quan hệ bắc cầu | `docs/learning.md` mục Gộp alias |
| SequenceMatcher | Hàm đo độ giống chuỗi của thư viện chuẩn Python (`difflib`) | `src/equipment_normalization/origins.py` |
| Wilson | Khoảng tin cậy Wilson cho tỷ lệ | `reports/accuracy_sample_v1/evaluate_accuracy.py` |
| HS | Mã hàng hóa (Harmonized System) trường `maHs` | `docs/references/` (TL10); `reports/hs_survey/` |
| NMPA, FDA, ISO 13485 | Cơ quan quản lý TBYT Trung Quốc; cơ quan Hoa Kỳ; tiêu chuẩn quản lý chất lượng TBYT | `docs/nhu_cau_nguoi_dung.md` mục 3, 4 |
| G7, EU | Nhóm bảy nước; Liên minh châu Âu | — |
| PCR | Phản ứng chuỗi polymerase (ví dụ trong yêu cầu báo giá) | `docs/nhu_cau_nguoi_dung.md` mục 4 |
| CDA | Chữ viết tắt nội bộ trong cột nguồn của `docs/project_context.md` ("CDA xác nhận"); nghĩa CHƯA CÓ NGUỒN; KHÔNG đưa vào báo cáo | CHƯA CÓ NGUỒN |
| GVHD | Giảng viên hướng dẫn (TS. Lê Kim Thư) | `docs/bao_cao/HANDOVER_bao_cao.md` mục 1 |
| PostgreSQL, DuckDB, Parquet, Power BI | Công nghệ ở mục 2.6 | `docs/project_context.md` mục Công nghệ đã chốt |

Ghi chú: Các từ Q1–Q8, D1–D10 là mã nội bộ của đồ án — báo cáo giữ Q1–Q8 (có bảng ở 1.5) và D1–D10 chỉ khi có bảng giải thích ở 2.6/3.5.
