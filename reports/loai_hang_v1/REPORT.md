# Loại hàng v1: luật nháp, mô phỏng, mẫu soát, đối chiếu vidu (23/11/2026)

Trạng thái: **soạn và đo, chưa duyệt, chưa sửa Gold**. Nguồn dữ liệu đo: Silver run `20261123_125221_299319` (mốc báo cáo 23/11, dữ liệu đến 22/11). Gold hiện vẫn là run 15/11 nên bảng `prod` (212.088 `comparison_key` identified) trong `data/work_loai_hang.duckdb` thay cho `dim_san_pham` sau khi nạp lại; số sẽ khớp khi Gold nạp từ Silver này. Dòng sạch = `price_flag = none` (tính như `gold_load.py`). Mọi con số và nhãn do trợ lý AI tạo, chưa có chủ dự án duyệt.

Chạy lại: `PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/<script>.py` theo thứ tự `build_work.py` → `read_vidu.py` → `rules_def.py` → `evaluate.py` → `sample_to_review.py` → `vidu_match.py` (các script phụ: `origin_regions.py`, `manufacturer_display.py`, `product_display.py`, `probe.py`, `rule_samples.py`).

## 1. Luật: `config/loai_hang_rules_draft.csv` (126 luật)

- Nguồn soạn là `reports/loai_hang_v1/rules_def.py` (CSV là bản sinh ra; `duyet` để trống). Cột như yêu cầu; `uu_tien` số nhỏ thắng; `tu_bat_buoc` cách nhau `;`, mỗi mục có thể có lựa chọn `|`; `tu_loai_tru` cách nhau `;` hoặc `|`; khớp không phân biệt hoa thường và dấu, theo ranh giới chữ-số (5ml không khớp 15ml hay 0,5ml); mục bắt đầu bằng `re:` là biểu thức chính quy thô.
- 48 luật nguồn `vidu` (mọi mặt hàng khác nhau trong `vidu.xlsx`), 78 luật nguồn `tan_suat` (tên chung phổ biến trong dữ liệu identified: sinh hóa, huyết học, test nhanh, vật tư tiêu hao).
- **126 chứ không phải ~100**: mỗi cỡ (bơm tiêm 1/3/5/10/20/50 ml, kim luồn 18/20/22/24G, đầu típ 4 cỡ) và mỗi đơn vị (ml, test) là một loại hàng riêng theo ý bạn. Đã bỏ 16 luật ít giá trị (ALP, LDH, 6 biến thể test, COVID PCR, huyết áp kế, ống nghe, nhiệt kế thủy ngân, cốc đựng mẫu, lamen, kim cánh bướm, túi nước tiểu); bạn cắt thêm theo nhu cầu bằng cách xóa dòng.
- Từ loại trừ: HDL/LDL khỏi Cholesterol toàn phần (và ngược lại); chất chuẩn/control/nội kiểm/"chất chứng"/pha loãng/tiền xử lý/kèm theo khỏi thuốc thử; tên liệt kê nhiều cỡ ("1ml, 3ml, 5ml") không được gán; găng "không tiệt trùng" khác "tiệt trùng".
- Chất phân tích sinh hóa có hai loại hàng (theo ml và theo test) vì đơn vị gốc khác nhau không gộp được. Phần lớn sản phẩm hóa chất có đơn vị `hộp` (không quy đổi được): khớp tên, chỉ liệt kê.

## 2. Mô phỏng (không ghi Gold)

Chi tiết từng loại hàng: `loai_hang_sim.md`, `loai_hang_stats.csv` (số sản phẩm, dòng, dòng sạch, số sản phẩm/dòng khác đơn vị, P25, trung vị, P75 theo đơn vị gốc).

- Gán loại hàng: **16.622 sản phẩm (7,84%)**; **95.424 dòng identified (14,25%)**; 81.226 dòng sạch (17,19% dòng sạch). Danh sách chủ đích ngắn (vài chục loại phổ biến), nên độ phủ thấp là kỳ vọng; phần còn lại tìm tự do theo từ khóa.
- **Khác đơn vị gốc, không gán (chỉ liệt kê): 14.429 sản phẩm, 63.213 dòng identified (51.044 dòng sạch)**, tương đương 66% so với phần đã gán: đơn vị gốc là điểm nghẽn chính (hóa chất bán theo hộp/chai/can).
- **Sản phẩm khớp ≥ 2 luật: 42** (thắng theo ưu tiên): chủ yếu chất hiệu chuẩn thắng control/HbA1c/CRP (11+7+4), COVID thắng cúm (11), HBV DNA thắng HCV RNA (6).
- Không luật nào hoàn toàn rỗng, nhưng 4 luật có < 3 dòng sạch: `PCR-ONG-02`, `KHI-ACETYLEN`, `LK-BONGDEN-HAL`, `VS-ATCC-SAUREUS` (và tổng cộng 16 luật, tất cả nguồn `vidu`, dưới 30 dòng sạch): dữ liệu thực sự ít, không phải lỗi luật.
- 20 loại hàng nhiều dòng sạch nhất (đơn vị gốc, P25 / trung vị / P75, VND):

| Loại hàng | ĐV | Sp | Dòng sạch | P25 | Trung vị | P75 |
|---|---|---:|---:|---:|---:|---:|
| SH-CAL-ML Chất hiệu chuẩn | ml | 1.686 | 11.082 | 153.510 | 306.600 | 575.475 |
| SH-CTL-ML Chất kiểm chuẩn/nội kiểm | ml | 1.799 | 8.027 | 101.632 | 246.400 | 530.303 |
| BT-10 Bơm tiêm 10ml | cái | 115 | 2.266 | 655 | 885 | 1.100 |
| ONG-EDTA | ống | 147 | 1.624 | 572 | 700 | 899 |
| ONG-NOIKHIQUAN | cái | 658 | 1.572 | 9.700 | 11.980 | 15.000 |
| DAY-TRUYENDICH | bộ | 245 | 1.565 | 2.700 | 3.750 | 4.900 |
| GT-PT-TT Găng phẫu thuật | đôi | 278 | 1.546 | 2.750 | 3.192 | 4.200 |
| GT-KHAM-DOI Găng khám | đôi | 298 | 1.462 | 987 | 1.150 | 1.370 |
| BT-5 Bơm tiêm 5ml | cái | 104 | 1.457 | 530 | 653 | 750 |
| TN-HIV test nhanh | test | 122 | 1.378 | 15.925 | 26.460 | 32.775 |
| TN-SXH test nhanh sốt xuất huyết | test | 163 | 1.355 | 24.885 | 39.000 | 56.000 |
| KIM-CHAMCUU | cái | 307 | 1.297 | 215 | 265 | 350 |
| ONG-HEPARIN | ống | 62 | 1.275 | 594 | 735 | 870 |
| BONG-THAM | g | 213 | 1.261 | 112 | 126 | 150 |
| DAY-THO-OXY | cái | 196 | 1.217 | 3.890 | 4.750 | 5.775 |
| DAY-HUTNHOT | cái | 51 | 1.172 | 1.995 | 2.595 | 3.000 |
| BANG-CUON | cuộn | 235 | 1.170 | 1.123 | 1.575 | 2.500 |
| KIM-LAYTHUOC | cái | 103 | 1.147 | 197 | 290 | 350 |
| BT-1 | cái | 107 | 1.137 | 520 | 650 | 740 |
| BT-20 | cái | 83 | 1.115 | 1.293 | 1.699 | 2.000 |

- **Cần bạn quyết**: `SH-CAL-ML` và `SH-CTL-ML` là hai loại hàng lớn nhất nhưng lẫn mọi chất phân tích (P75/P25 ≈ 3,7 và 5,2 lần); giá phụ thuộc chất phân tích, chỉ tham chiếu thô. Muốn dùng được cho báo giá cần tách theo chất phân tích (hoặc theo hãng/dòng máy) ở bước sau; tôi chưa làm vì cần quyết định phạm vi.
- **Phụ thuộc định nghĩa**: `GEL-SIEUAM` đã giới hạn đơn vị `ml` (can/chai/tuýp có thể tích khác nhau); `LAB-ONGLYTAM` chỉ `cái` (túi 500 ống làm giá lệch tới 800.000 lần ở phép thử đầu, đã loại).

## 3. Mẫu soát: `sample_to_review.csv` (60 cặp, UTF-8 có BOM)

30 cặp từ 20 loại hàng lớn nhất (1–2 cặp mỗi loại) + 30 cặp từ các loại nhỏ (≤ 1 cặp mỗi loại); seed 20261123; 50 loại hàng khác nhau; cột `dung_sai` để trống (Đ/S/?), `ghi_chu` trống. Chưa soát. Tôi đã xem mẫu tên của khoảng 35 loại hàng (`rule_samples.py`) chỉ để sửa luật; đó không phải kết quả soát.

## 4. Vùng xuất xứ: `config/origin_regions.csv` (77 giá trị; `origin_regions_report.md`)

Từ `origin_regions_proposal.csv`, Đài Loan và Hồng Kông là Khác. Dòng identified: G7 38,81%, Việt Nam 18,60%, Trung Quốc 16,86%, Khác 14,42%, EU ngoài G7 8,54%, chưa xác định 2,78% (độ phủ 97,22%; Silver toàn bộ 81,75%). Không có giá trị mới ngoài đề xuất, không giá trị nào trông không phải một nước. "Khác" lớn nhất: Ấn Độ 28.261, Hàn Quốc 18.280, Pakistan 13.986, Thổ Nhĩ Kỳ 12.607, Đài Loan 6.090. Ghi chú cố định khi hiển thị (đặt ở Gold): nhóm nước chỉ để tham khảo, KHÔNG phải phân nhóm theo TT 57/2025 (TT 57 xét theo nơi cấp phép lưu hành và chứng nhận tiêu chuẩn). Ô xuất xứ có thể là nước lắp ráp/đóng gói, không phải nước của hãng.

## 5. Tên hiển thị

- **Hãng**: `config/manufacturer_display_overrides_draft.csv`, 200 hãng nhiều dòng nhất (phủ 57,9% dòng có hãng accepted), cột `manufacturer_key, ten_hien_thi_regex, ten_hien_thi_de_xuat, so_dong, duyet`. 63 tên đề xuất khác tên regex, trong đó 41 ghi đè tay trong `manufacturer_display.py` (cụm gộp có thương hiệu khác tên đại diện: B. Braun/Aesculap, Mindray, Terumo, BD; tên bị cắt: Abbott Ireland...; hậu tố nước/pháp lý còn sót). Phần còn lại do luật tự động (bỏ "Công ty cổ phần/TNHH", hậu tố nước, hậu tố pháp lý): chưa soát tay từng dòng.
- **Sản phẩm**: `product_display_30.md`. Luật đã duyệt (nối tiêu đề ngắn, hòa theo thứ tự chữ, giữ số đầu của hóa chất) đổi tên hiển thị của 1.246/212.062 sản phẩm (0,6%). **30 sản phẩm nhiều dòng nhất: không đổi**. Cần biết: trong 20 sản phẩm đổi nhiều dòng nhất có ca đổi nghĩa ("Chất hiệu chuẩn xét nghiệm HDL-Cholesterol, LDL-Cholesterol" → "…apolipoprotein A-1, apolipoprotein B"; "Test nhanh chẩn đoán viêm gan B" → "Test HbsAg") và nhiều ca chỉ khác chữ hoa/thường ("Ngoại kiểm Huyết Học"). Nguyên nhân: đếm theo chuỗi phân biệt hoa thường, hòa thì lấy thứ tự chữ. Đề xuất (chưa làm): đếm không phân biệt hoa thường và chọn kiểu viết hoa phổ biến nhất.

## 6. Đối chiếu 50 dòng `vidu.xlsx`: `vidu_compare.md`, `vidu_compare.csv`

- **Quy đổi giá báo** (giả định, cần bạn xác nhận): đơn giá = thành tiền / khối lượng; thành tiền dạng chữ có dấu chấm nghìn ("48.000.000") là VND, số thuần nhỏ (205, 750, 915) là nghìn đồng. Lý do: cột đơn giá lúc là VND, lúc là nghìn đồng (vd Cholesterol 7 = 7.000 đ/ml vì 11.700 ml × 7.000 = 81,9 triệu). Kết quả khớp phân bố thị trường (Cholesterol 7.000 so trung vị 5.270; N95 3.000 so 2.650), nên giả định có vẻ đúng.
- Cửa sổ giá: `published_date` ≥ 2025-11-22 (12 tháng trước ngày báo giá 22/11/2026); dòng sạch; theo đơn vị gốc. Dòng 1–11 trong file có tiền tố nhóm "Hóa chất sinh phẩm… PCR (gồm 11 danh mục)" bị tách khỏi tên trước khi khớp.
- **Có loại hàng khớp: 49/50** (tên và đơn vị); 1 dòng khớp tên nhưng khác đơn vị (STT 10, ống ly tâm bán theo túi: chỉ liệt kê); 0 dòng không có loại hàng.
- Nhãn: trong P25–P75: 19; ngoài P25–P75: 22; chưa đủ dữ liệu (dưới 3 kết quả 12 tháng): 8; khác đơn vị: 1; nghi sai số/đơn vị: 0. Không dòng nào ≥ 10 lần hay ≤ 0,1 lần trung vị sau khi sửa luật.
- Dòng thiếu dữ liệu: ống PCR 0,1 ml và 0,2 ml (hộp), bình khí acetylene, bóng halogen 12V20W, 4 chủng ATCC (chỉ 0–2 kết quả). Chênh cao nhất: giường bệnh nhân (+132% và +177% so trung vị 4,52 triệu), tủ đựng thuốc (+192%), creatinine Jaffe (+134%), uric acid (+134%), urea (+106%): đáng xem lại xem loại hàng có quá rộng (giường điện/cơ, kích thước).
- Dòng "Calib", "Control N/P" khớp loại hàng chung (không biết chất phân tích): nhãn chỉ tham chiếu thô.

## Câu hỏi cần bạn duyệt
1. 126 luật có giữ nguyên không, hay cắt về ~100 (xóa dòng nào)? Các luật nguồn `vidu` có ít dữ liệu có giữ không?
2. Calibrator/control: tách theo chất phân tích, hay giữ gộp và chỉ hiện ghi chú "tham chiếu thô"?
3. Giả định quy đổi giá báo (nghìn đồng khi thành tiền là số thuần nhỏ) có đúng không?
4. Cho phép loại hàng gộp nhiều đơn vị gốc (ví dụ gel siêu âm ml + can) hay luôn tách?
5. Tên hiển thị sản phẩm: đếm không phân biệt hoa thường?
