# Khung Chương 2. Cơ sở lý thuyết và công nghệ (8–10 trang)

Nguyên tắc (theo outline): chỉ nêu khái niệm thật sự dùng; mỗi mục kết bằng "dùng ở đâu trong đồ án". Mốc số liệu: Gold lượt 29/11/2026 trừ khi ghi khác; số đánh dấu `[CẬP NHẬT 13/12]` sẽ đổi sau lượt chốt. Mã `[TLxx]` xem `tai_lieu_tham_khao.md`; đã có nháp `Chuong2_nhap.docx` (chưa đọc trong phiên này).

---

## 2.1 Kho dữ liệu và mô hình hình sao

**Ý chính**
- Kho dữ liệu tổ chức theo mô hình hình sao: một bảng sự kiện (fact) và các bảng chiều (dimension) nối bằng khóa thay thế.
- Quyết định đầu tiên là độ hạt (grain): một dòng fact là gì.
- Bảng cầu nối chỉ cần khi một dòng fact gắn với nhiều giá trị của một chiều; phải đo trước khi quyết định.

**Dữ kiện**
- Độ hạt của đồ án: một dòng fact = một mặt hàng trúng thầu trong một kết quả lựa chọn nhà thầu = đúng một dòng Silver (`source_id`) — `docs/gold_design.md` mục "Grain và bảng sự kiện".
- Lược đồ Gold: 1 fact (`fact_trung_thau`) và 9 bảng chiều (`dim_thoi_gian`, `dim_don_vi_mua`, `dim_hang`, `dim_nhom_hang`, `dim_xuat_xu`, `dim_nha_thau`, `dim_tinh`, `dim_loai_hang`, `dim_san_pham`) — `sql/gold/01_schema.sql` (10 câu `CREATE TABLE`, đếm 05/12); `docs/gold_design.md` mục "Các bảng chiều" ("Chín bảng chiều"). Lưu ý: `docs/gold_design.md` dòng 32 và 34 còn ghi "8 bảng chiều" (bản trước khi thêm `dim_loai_hang` 23/11) — dùng 9.
- Mỗi bảng chiều có dòng "Không xác định" khóa -1 để khóa ngoại không bao giờ trống — `docs/gold_design.md` mục "Các bảng chiều".
- Fact gồm khóa ngoại, chiều suy biến (`ma_tbmt`, `decision_date`), measure (`so_luong`, `don_gia`, `gia_tri_uoc_tinh`, `gia_don_vi_goc`) và cờ (`identity_tier`, `price_flag`) — `docs/gold_design.md` bảng cột fact.
- Measure không cộng được: `so_luong` không cộng qua đơn vị khác nhau; `gia_tri_uoc_tinh` = số lượng × đơn giá chỉ là ước tính, không phải giá trị hợp đồng — `docs/gold_design.md` dòng measure và mục "Rủi ro và giới hạn".
- Dòng chưa định danh vẫn nằm trong fact với `product_key = -1` (D2): 1.031.433 − 669.932 = 361.501 dòng (tự tính từ `docs/progress.md` dòng 7) `[CẬP NHẬT 13/12]`; số cũ ở Silver 15/11: 358.848 dòng (35,82%) — `docs/learning.md` dòng 340.
- Số đo quyết định bỏ bảng cầu nối (D3), Silver 08/11: 1.001.705/1.001.706 dòng có đúng 1 mã nhà thầu, 0 dòng có từ 2 mã; 844 dòng (0,0843%, 0,0182% giá trị ước tính) có từ 2 tỉnh; 61.058 dòng là liên danh nhưng nguồn chỉ ghi 1 mã — `docs/learning.md` dòng 356–360; `reports/gold_prep/measure_bridges.py`.
- Fan-out (nhân bản dòng khi join qua quan hệ nhiều–nhiều) làm sai tổng — `docs/learning.md` dòng 354 (định nghĩa), dòng 362 (ví dụ đời thường "sổ điểm danh").
- Chiều thời gian: `dim_thoi_gian`, khóa là ngày đăng kết quả — `docs/gold_design.md` mục "Các bảng chiều".
- Hai hệ mã tỉnh, ánh xạ về 34 tỉnh sau sáp nhập: `docs/gold_design.md` dòng 78; `config/reference/tinh_cu_moi.csv`; NQ 202/2025/QH15.
- Lý thuyết mô hình chiều (độ hạt, khóa thay thế, dòng "không xác định", bảng cầu nối): Kimball & Ross — số chương/trang: CHƯA CÓ NGUỒN (cần mở `docs/references/Wiley_The_Data_Warehouse_Toolkit_The_Definitive_Guide_to_Dimensional.pdf`; repo không ghi chủ dự án đã đọc chương nào).

**Dùng ở đâu trong đồ án:** thiết kế Gold (mục 3.5); quyết định D2, D3, D7 (xem bảng ở 2.6).

**Hình/bảng đề xuất**
- Hình 2.1. "Lược đồ hình sao của Gold: 1 fact, 9 chiều" (vẽ từ `sql/gold/01_schema.sql`; ghi khóa -1 ở mỗi chiều).
- Bảng 2.1. "Các thuật ngữ mô hình chiều và ví dụ trong đồ án" (fact/chiều/grain/khóa thay thế/chiều suy biến/cầu nối: nghĩa – ví dụ).
- Hộp 2.1. "Vì sao không dùng bảng cầu nối" với 3 số đo ở trên.

**Trích dẫn:** TL20, TL11.

---

## 2.2 Kiến trúc nhiều tầng, ETL, nạp toàn phần + đối chiếu + hoán đổi

**Ý chính**
- Dữ liệu đi qua ba tầng: Bronze (thô, trung thực), Silver (làm sạch, định danh), Gold (mô hình phân tích).
- Mỗi lượt Gold dựng lại toàn bộ trong schema tạm, đối chiếu với Silver, đạt hết mới hoán đổi tên trong một giao dịch.
- Nếu lượt mới hỏng, Gold cũ vẫn phục vụ Power BI.

**Dữ kiện**
- Bronze là "kho thô trung thực": mỗi dòng JSON đúng như API trả về, không sửa trường — `docs/learning.md` dòng 88. Cơ chế an toàn: ghi qua file `.tmp`, kiểm số dòng rồi `replace`; checkpoint; lookback 2 chunk cuối — `docs/learning.md` dòng 116–124.
- Silver: Parquet theo chunk `data/silver/equipments/year_*/month_*/`, giữ trường raw, Decimal(38,15) không làm tròn lặng lẽ, có cột truy xuất nguồn — `docs/project_context.md` mục "Silver thiết bị — đã triển khai".
- Quy mô (Gold 29/11, dữ liệu đến 28/11): 1.031.433 dòng, 188 tệp Silver `[CẬP NHẬT 13/12]` — `docs/progress.md` dòng 7.
- Luồng nạp Gold (`src/gold_load.py`): kiểm Silver một run duy nhất → dựng chiều trong DuckDB → ghi `gold_staging` → nạp fact theo lô 20 file → tạo chỉ mục sau khi nạp → đối chiếu → đổi tên schema trong một giao dịch (`DROP SCHEMA gold CASCADE` + `ALTER SCHEMA gold_staging RENAME TO gold`); không đạt thì `gold` cũ giữ nguyên — `docs/learning.md` dòng 372–378.
- Đối chiếu: 34 điều kiện ở lượt 29/11 (số dòng fact = Silver, mỗi `source_id` một lần, tổng `so_luong`/`don_gia` khớp bằng `Decimal`, không khóa ngoại NULL, mã tỉnh ánh xạ được…) — `reports/run_pipeline/REPORT.md` (bảng "Hai lượt chạy thật 29/11": `passed_swapped`, 34/34); `reports/gold_load/reconcile_20261129_213709.json`.
- "Đối chiếu đạt" nghĩa là Gold khớp Silver, không phải Silver đúng nghiệp vụ — `docs/learning.md` dòng 386 (hạn chế 4).
- Lỗi thật gặp khi dựng và đã sửa: `fact_id` NULL khi đẩy sang PostgreSQL; tổng `numeric` đọc về DuckDB thành DOUBLE làm lệch số lẻ; nhân hai DECIMAL(38,15) trong DuckDB bị tràn — `docs/learning.md` dòng 384.
- Nạp toàn phần mỗi lượt (D6): Silver vốn dựng lại toàn bộ; cờ giá dựa trên trung vị cả nhóm; lookback ghi lại 2 chunk cuối; tiết kiệm của nạp tăng dần chỉ vài phút (khoảng 300.000 dòng/năm) — `docs/gold_design.md` mục "Vận hành định kỳ", đoạn "Vì sao chạy định kỳ vẫn dựng lại toàn bộ".
- Chuỗi vận hành: crawl → Silver → Gold → kiểm tra → ghi `etl.etl_run_log`; file khóa chặn hai lượt chồng nhau; mỗi bước một lệnh riêng — `docs/gold_design.md` mục "Vận hành định kỳ" (bảng 5 bước).
- Hai lượt chạy thật 29/11/2026: 21:05:12 → 21:14:52 (`--skip-crawl`) và 21:23:45 → 21:42:06 (crawl 494 s, Silver 307 s, Gold 298 s; Gold RAM đỉnh 1.360,8 MB) — `reports/run_pipeline/REPORT.md`.
- Phân biệt ETL và ELT, lý thuyết kho dữ liệu nhiều tầng: nguồn bên ngoài CHƯA CÓ NGUỒN (chủ dự án chọn tài liệu; TL22 chỉ để tham khảo khung).

**Dùng ở đâu trong đồ án:** mục 3.2 (kiến trúc), 3.3 (thu thập), 3.16 (nạp Gold), 3.17 (vận hành).

**Hình/bảng đề xuất**
- Hình 2.2. "Kiến trúc Bronze → Silver → Gold → Power BI" (kèm tên thư mục/schema và công cụ ở mỗi tầng).
- Hình 2.3. "Luồng nạp Gold: staging → đối chiếu → hoán đổi" (6 bước; nhánh "không đạt: giữ Gold cũ").
- Bảng 2.2. "Ba tầng: vai trò, định dạng, ví dụ trường" (3 dòng).

**Trích dẫn:** TL22 (khung ETL), TL34.

---

## 2.3 Chất lượng dữ liệu và định danh thực thể

**Ý chính**
- Định danh thực thể là nhận ra các cách ghi khác nhau của cùng một hãng hoặc sản phẩm; trong đồ án khóa so sánh = hãng chuẩn hóa | model | đơn vị.
- Ba công cụ dùng: chuẩn hóa chuỗi, độ giống chuỗi để gợi ý, Union-Find để gộp cụm sau khi người duyệt.
- Mọi gợi ý tự động đo bằng lấy mẫu; không gộp tự động hoàn toàn.

**Dữ kiện**
- Chuẩn hóa chuỗi: `clean_text()` (NFC + gộp khoảng trắng + chữ thường); bỏ BOM và ký tự độ rộng 0; sửa chữ İ; cắt token pháp nhân (27 token Latin: inc, ltd, gmbh, co, corp…) — `docs/learning.md` dòng 198 và `docs/data_rules.md` dòng 115; `docs/project_context.md` (dòng 2026-10-31 "Sửa lỗi từ soát tay 1a–1e").
- Ví dụ trước/sau: hãng 44.368 giá trị khác nhau → 20.186 khóa hãng (Silver 23/11) `[CẬP NHẬT 13/12]` — `docs/report_facts.md` mục "Định danh".
- Ví dụ KR (kẹp rốn): 76 cách ghi hãng → 3 khóa hãng → 4 khóa so sánh; ba khóa hãng là ba công ty khác nhau, không tự gộp — `docs/report_facts.md` mục "case study KR".
- Độ giống chuỗi, hai chỗ dùng khác nhau: (a) `SequenceMatcher` (thư viện chuẩn Python `difflib`) để sửa lỗi gõ — `src/equipment_normalization/origins.py` (chỉ sửa xuất xứ khi vượt ngưỡng và cách biệt nước đứng thứ hai), `units.py` (chỉ token đơn toàn chữ cái, không chọn khi hòa), `src/equipments_profile.py` (gợi ý đơn vị gần giống, `autojunk=False`); (b) thư viện `rapidfuzz`, hàm `fuzz.ratio` ≥ 90 điểm để gợi ý cặp khóa hãng — `reports/identity_profile/run_identity_profile.py` (dòng 23, 207–221, hằng `ALIAS_MIN_SCORE = 90`). `rapidfuzz` không có trong `requirements.txt` (kiểm 05/12; có trong venv theo ghi chú phiên trước) — nên thêm hoặc ghi rõ khi mô tả công nghệ.
- Độ giống chuỗi chỉ để gợi ý: 228 cặp được chủ dự án duyệt từng cặp; kết quả 161 cạnh gộp, 46 đã gộp bởi quy tắc, 21 không gộp; ba gợi ý sai điển hình: vital~ideal healthcare, asanus~signus, venusa~npa — `docs/report_facts.md` mục "Kiểm tra thủ công"; `reports/identity_profile/alias_candidates_reviewed_v1.csv`. Trạng thái duyệt đúng của cột `accepted` (183 bắt đầu bằng `t`, 20 `f`, 24 `check…`, 1 `chưa biết`): `docs/data_rules.md` mục "Trạng thái duyệt các mẫu soát".
- Union-Find: người duyệt chấm từng cặp (A~B, B~C) nhưng cần cụm (A, B, C); `find` lên tổ tiên, `union` nối tổ tiên; chọn khóa nhiều dòng nhất làm đích — `docs/learning.md` dòng 271–275. Ví dụ thật: 6 tên "gold tier …" thành một cụm (148, 141, 113, 106, 42, 23 dòng) — cùng nguồn dòng 274.
- Rủi ro Union-Find bắc cầu: một cặp duyệt nhầm nối hai cụm đúng thành một; ghi đè rank 73/78/128 và gắn cờ cụm > 5 member — `docs/learning.md` dòng 275.
- Quy mô gộp hãng theo chủ sở hữu (đợt 15/11): 1.675 alias mới (tổng 1.819), 1.079 cụm, 90.167 dòng đổi `manufacturer_key`; verdict tay ưu tiên hơn luật tự động; 363 cụm `merge_review_v3` — `docs/project_context.md` (dòng 2026-11-12 (B), 2026-11-15); trạng thái duyệt 363 cụm (325 theo nhóm, 19 theo gợi ý rồi chủ dự án xác nhận, 19 do chủ dự án ghi chú): `docs/data_rules.md` mục "Trạng thái duyệt các mẫu soát". Số 1.818 alias ở `docs/report_facts.md` (23/11) và 1.819 ở project_context (15/11) khác 1 đơn vị: chọn một số và ghi mốc.
- Độ chính xác định danh: mẫu v2 100 dòng, A 40/40; B_nhóm 40/40; B_tay 15 đúng / 3 sai / 2 chưa chắc; ước lượng gộp 98,8% (Wilson 94,2–100%, gần đúng) — `reports/accuracy_sample_identity_v2/accuracy_result.md`; `docs/data_rules.md` dòng 389.
- Độ phủ không phải độ chính xác: định danh 64,95% dòng là độ phủ — `docs/report_facts.md` dòng 5 ("Coverage ≠ accuracy").
- Lý thuyết (entity resolution): tổng quan phương pháp, blocking, so khớp, gộp cụm — CHƯA CÓ NGUỒN cụ thể (tác giả, năm, chương của `An Overview of End-to-End Entity Resolution for Big Data.pdf` cần mở file).

**Dùng ở đâu trong đồ án:** mục 3.9–3.11 (đơn vị, xuất xứ, định danh sản phẩm), 3.15 (quản trị luật).

**Hình/bảng đề xuất**
- Hình 2.4. "Từ nhiều cách ghi đến một khóa hãng: ví dụ KR" (76 cách ghi → 3 khóa; chọn 5–6 cách ghi ở `docs/report_facts.md`).
- Hình 2.5. "Union-Find: từ các cặp được duyệt đến cụm" (minh họa 6 tên "gold tier").
- Bảng 2.3. "Ba kỹ thuật và chỗ dùng: chuẩn hóa chuỗi / độ giống chuỗi / Union-Find".

**Trích dẫn:** TL21, TL32, TL33.

---

## 2.4 Thống kê bền vững

**Ý chính**
- Giá trúng thầu có ngoại lệ (nhầm đơn vị, nhầm thành tiền với đơn giá), nên dùng trung vị và phân vị thay cho trung bình.
- Khoảng giá P25–P75 mô tả vùng giá thường gặp; tỷ số P75/P25 đo độ phân tán.
- Ngưỡng tỷ số 10 lần (hoặc 0,1 lần) so với trung vị dùng để gắn cờ giá bất thường, không tự sửa giá.

**Dữ kiện**
- Quyết định 31/10/2026: không tự sửa giá; trong mỗi khóa so sánh đủ dòng, `price_outlier` khi giá/trung vị ≥ 10 hoặc ≤ 0,1; `suspected_total` khi thêm quantity ≥ 3 và giá/trung vị xấp xỉ quantity (sai lệch ≤ 10%); dòng gắn cờ bị loại khỏi thống kê giá mặc định — `docs/project_context.md` (dòng 2026-10-31 "Giá: không tự sửa giá"); `docs/data_rules.md`.
- Lý do dùng trung vị: một khóa có trung vị 552 nhưng trung bình 56.568 — `docs/project_context.md` (cùng dòng).
- Khảo sát trước khi đặt ngưỡng (Silver 26/10): `suspected_total` 166 dòng (0,0422%), `price_outlier` 260 dòng (0,0661%) trên 393.192 dòng được đánh giá, tập trung ở quantity = 2 — `reports/survey_price_reg/summary.json`; `docs/report_facts.md` mục "Khảo sát giá" (đo trước các đợt sửa quy tắc; Gold tính lại bằng quy tắc mới).
- Cờ ở Gold (29/11): none 472.164; price_outlier 756; suspected_total 70; no_group 196.126; not_evaluated 362.317 `[CẬP NHẬT 13/12]` — `reports/run_pipeline/REPORT.md` (bảng lượt 2); `reports/gold_load/reconcile_20261129_213709.json`. Dòng sạch = `price_flag = 'none'`: 472.164 / 1.031.433 = 45,8% (`HANDOVER_bao_cao.md` mục 8).
- Cờ chỉ tính khi khóa có ≥ 3 dòng (`no_group` khi < 3): `docs/gold_design.md` mục Tầng 3.
- Phân vị ở Power BI: `PERCENTILEX.INC` không dịch được sang SQL nên chọn chế độ Import — `docs/powerbi_guide.md` dòng 31. Cách tính ở SQL: `percentile_cont` — `sql/gold/03_loai_hang.sql` dòng 48–50.
- Nhãn báo giá 4 mức: trong P25–P75 (không tô); ngoài P25–P75 (vàng); ≥ 10 lần hoặc ≤ 0,1 lần trung vị (đỏ: nghi sai số hoặc sai đơn vị); dưới 3 kết quả (xám); luôn hiện % chênh so với trung vị — `docs/nhu_cau_nguoi_dung.md` mục 7; "Không tìm thấy căn cứ pháp lý cho ngưỡng % cố định" — cùng bảng.
- Lý do chọn đúng ngưỡng 10 (thay vì 5 hoặc 20): CHƯA CÓ NGUỒN ngoài "quyết định của chủ dự án 31/10" và khảo sát ở trên; không tự điền.
- Quan hệ đơn vị gây lệch cỡ 1.000 lần: ml~lít tỷ lệ giá trung vị 0,0010 (845 nhóm); g~kg 0,0010 (95 nhóm) — `docs/report_facts.md` mục "Kiểm chứng quy đổi" (dẫn lại từ `reports/rules_tuning_v1/sim/REPORT_AB.md`).
- Độ phân tán trong từng cấp gộp (36 tháng, dòng sạch): trung vị P75/P25 là 1,65 theo cặp (loại hàng, đơn vị gốc), 1,07 theo sản phẩm — `reports/tong_quan/REPORT.md` mục 5 (T4) `[CẬP NHẬT 13/12]`.
- Kiểm tra đồng nhất loại hàng: cặp (loại hàng, đơn vị gốc) có ≥ 10 dòng sạch và P75/P25 ≥ ngưỡng (hàng rào Tukey trên của log tỷ số mọi cặp, tối thiểu 5,0) bị gắn `khoang_gia_chua_dong_nhat` — `docs/data_rules.md` dòng 221 và 348; `sql/gold/03_loai_hang.sql` dòng 32, 63–64. Giá trị 5,62 ghi ở data_rules dòng 221 là của một phiên bản; số hiện hành lấy từ Gold.
- Phép chia chính xác: giá quy đổi `price_per_base_unit` làm tròn ROUND_HALF_EVEN về 15 chữ số, 265 dòng bị làm tròn (23/11) — `docs/report_facts.md` mục "Giá quy đổi".
- Định nghĩa trung vị, phân vị, tứ phân vị, hàng rào Tukey: kiến thức thống kê chuẩn — CHƯA CÓ NGUỒN trong repo (chủ dự án chọn giáo trình).

**Dùng ở đâu trong đồ án:** mục 3.6 (cây quyết định cờ giá, cửa sổ), 3.9 (giá quy đổi), 3.18 (measure Power BI); mục 1.8 (công thức).

**Hình/bảng đề xuất**
- Hình 2.6. "Trung vị và trung bình ở một khóa có ngoại lệ" (ví dụ 552 so với 56.568; vẽ hộp P25–trung vị–P75 và điểm ngoại lệ). Chỉ dùng nếu chủ dự án xác nhận khóa nào là nguồn của hai số này — nguồn hiện chỉ ghi số, không ghi khóa.
- Hình 2.7. "Cây quyết định cờ giá" (not_evaluated → no_group → price_outlier → suspected_total → none).
- Bảng 2.4. "Nhãn báo giá 4 mức, điều kiện và màu".

**Trích dẫn:** không có (CHƯA CÓ NGUỒN cho định nghĩa thống kê chuẩn).

---

## 2.5 Khoảng tin cậy Wilson 95%

**Ý chính**
- Độ chính xác của một bước làm sạch được ước lượng bằng mẫu soát tay: tỷ lệ đúng = Đ / (Đ + S).
- Tỷ lệ mẫu có sai số lấy mẫu, nên báo cáo kèm khoảng tin cậy Wilson 95%.
- Mẫu chọn có chủ đích chỉ mô tả mẫu, không suy rộng.

**Dữ kiện**
- Công thức cài đặt (z = 1,96): với $k$ đúng trên $n$, $\hat p = k/n$, $c = \dfrac{\hat p + z^2/2n}{1 + z^2/n}$, nửa độ rộng $h = \dfrac{z\sqrt{\hat p(1-\hat p)/n + z^2/4n^2}}{1+z^2/n}$; khoảng $[c-h,\, c+h]$ — `reports/accuracy_sample_v1/evaluate_accuracy.py` hàm `wilson` (dòng 21–25).
- Quy ước: chưa chắc ("?") loại khỏi mẫu số; ô trống/không áp dụng không tính — `docs/report_facts.md` mục "Độ chính xác (soát tay)".
- Ví dụ kiểm lại bằng cùng công thức (05/12): 57/60 → 86,3–98,3%; 27/29 → 78,0–98,1%; 55/58 → 85,9–98,2%; 60/60 → 94,0–100% (khớp các số ghi trong `docs/report_facts.md`, `docs/data_rules.md`, `HANDOVER_bao_cao.md`).
- Quy tắc suy rộng: mẫu ngẫu nhiên đều theo tầng thì suy rộng cho tầng đó; tầng chọn có chủ đích (alias hãng, quy cách, xuất xứ nhãn) chỉ mô tả mẫu; gộp các tầng không suy rộng — `docs/report_facts.md` mục "Độ chính xác (soát tay)" (cột Định nghĩa).
- Ước lượng gộp theo quần thể 98,8% (B_nhóm 93.226 dòng, B_tay 7.539 dòng) có khoảng chỉ gần đúng — `reports/accuracy_sample_identity_v2/accuracy_result.md` dòng 9.
- Phân biệt các mẫu "57/60": (i) tầng 4 `hang_dung` 95,0% (`docs/report_facts.md` dòng 148); (ii) loại hàng v1 57/60 = 95,0% (`reports/loai_hang_v1/sample_to_review.csv`; `docs/data_rules.md` hạn chế #8). Không dùng lẫn.
- Trạng thái duyệt: mẫu đã có người duyệt (loại hàng v1, định danh v2, tầng 4 150 dòng, 228 cặp alias, 115 cụm alias, 363 cụm `merge_review_v3`) và mẫu soát sơ bộ chưa duyệt (loại hàng v2–v6; v6: 27 đúng, 2 sai, 1 chưa chắc → 27/29 = 93,1%) — `docs/data_rules.md` mục "Trạng thái duyệt các mẫu soát". Trong báo cáo ghi mẫu chưa duyệt là "soát sơ bộ" `[CẬP NHẬT 13/12]`.
- Lý do chọn Wilson thay cho khoảng chuẩn xấp xỉ: CHƯA CÓ NGUỒN trong repo (repo chỉ ghi cách dùng). Tài liệu gốc cho phương pháp: TL31 do chủ dự án chọn.

**Dùng ở đâu trong đồ án:** mục 3.19 (kiểm thử), chương 4 mục 4.3 (độ chính xác).

**Hình/bảng đề xuất**
- Bảng 2.5. "Công thức và ví dụ: k/n → tỷ lệ → khoảng Wilson" (4 dòng ở trên).
- Hình 2.8. "Khoảng tin cậy theo cỡ mẫu" (cùng tỷ lệ 95%, n = 20/60/100/1.000) — vẽ lại bằng hàm `wilson`; đây là minh họa tính mới, ghi "tự tính".

**Trích dẫn:** TL31.

---

## 2.6 Công nghệ và lý do chọn

**Ý chính**
- Mỗi công nghệ ghi: dùng làm gì, phương án đã cân nhắc, lý do (chỉ lấy lý do đã ghi trong các quyết định chốt).
- Bảng D1–D10 là bản tóm tắt các quyết định thiết kế Gold; bảng công nghệ là bản gom theo công cụ.
- Ô nào chưa có lý do ghi trong repo thì để "CHƯA CÓ NGUỒN", không tự thêm.

**Bảng A. Công nghệ (mỗi dòng: dùng làm gì – phương án đã cân nhắc – lý do – nguồn)**

| Công nghệ | Dùng làm gì | Phương án đã cân nhắc | Lý do đã ghi | Nguồn |
|---|---|---|---|---|
| Python 3.13 (venv trong repo) | Crawl, Silver, nạp Gold, điều phối `run_pipeline.py` | CHƯA CÓ NGUỒN | CHƯA CÓ NGUỒN (chỉ ghi: chạy trên Windows bằng `.venv`, Task Scheduler gọi thẳng `python.exe`) | `docs/gold_design.md` dòng 181 (Python 3.13.5) |
| Parquet theo chunk | Lưu Silver, 1 file Parquet = 1 file Bronze (~1 tuần) | CHƯA CÓ NGUỒN | Lý do chọn định dạng: CHƯA CÓ NGUỒN. Có ghi: mọi cột có bản raw, Parquet lưu `source_file`, dòng nguồn để quay về Bronze | `docs/project_context.md` mục Silver; `docs/learning.md` dòng 300 |
| DuckDB 2.0.0 | Đọc Parquet Silver, dựng chiều, ghi sang PostgreSQL qua extension | B: Python đọc bằng DuckDB rồi `COPY` qua psycopg (giữ dự phòng) | D1: ít code hơn; `INSTALL/LOAD postgres` chạy được trên DuckDB 2.0.0 (08/11). Mở Silver bằng view, không nạp toàn bộ vào RAM Python | `docs/project_context.md` (dòng 2026-11-08 D1); `docs/learning.md` dòng 374 |
| PostgreSQL 18.6 (Windows, cổng 5432, db `egp_gold`) | Kho Gold | PostgreSQL + cron trong container qua compose; đặt trong sandbox | Đã cài sẵn trên Windows; không dựng thêm lớp Docker | `docs/project_context.md` (dòng 2026-11-08 "Hạ tầng Gold") |
| Windows Task Scheduler + `run_pipeline.py` | Lập lịch hằng tuần (D8, D9) | Airflow; cron trong container (duyệt sáng 8/11, bị thay) | Dự án chạy trên Windows; có sẵn chạy bù khi lỡ lịch; mỗi bước một lệnh nên bọc Airflow sau này chỉ là một DAG mỏng. Chu kỳ tuần khớp chunk ~8 ngày | `docs/gold_design.md` D8, D9; `docs/project_context.md` (dòng 2026-11-08 D8, D9) |
| Power BI Desktop, chế độ Import | Báo cáo (5 trang), 98 measure | DirectQuery; Power BI Service + gateway (D10) | (1) `PERCENTILEX.INC` không dịch được sang SQL nên DirectQuery kéo cả dòng về mỗi lần lọc; (2) dữ liệu chỉ đổi mỗi lượt hằng tuần; (3) trang tra giá cần lọc nhanh. D10: Refresh bằng tay, không cần Service/gateway | `docs/powerbi_guide.md` dòng 31; `docs/gold_design.md` D10 |
| Npgsql / System.Decimal | Cầu nối PostgreSQL – Power BI | CHƯA CÓ NGUỒN | Có view `v_fact_trung_thau_pbi` ép 5 cột numeric(38,15) sang double precision vì 3 dòng vượt ngưỡng System.Decimal | `reports/powerbi_check/REPORT.md` mục A1; `sql/gold/05_powerbi.sql` |
| Airflow | Không dùng (chỉ nêu là hướng mở rộng) | — | "Chỉ thêm nếu còn thời gian" | `docs/project_context.md` mục Công nghệ đã chốt |

**Bảng B. Quyết định thiết kế D1–D10** (nguồn: `docs/gold_design.md` mục "Kế hoạch triển khai và quyết định cần duyệt"; `docs/project_context.md` dòng 2026-11-01 và 2026-11-08)

| # | Quyết định | Phương án (A / B) | Đã chốt | Lý do đã ghi |
|---|---|---|---|---|
| D1 | Chuyển dữ liệu sang PostgreSQL | A. DuckDB ghi qua extension `postgres`; B. Python + `COPY` qua psycopg | A (8/11); B dự phòng | Ít code hơn; extension đã cài và ghi thử được |
| D2 | Dòng chưa định danh | A. Giữ toàn bộ, `product_key` = -1; B. Tách fact riêng | A (8/11) | Câu phân tích 2, 3 cần mọi dòng |
| D3 | Địa điểm | A. Cầu nối có trọng số; B. Không dùng | B (8/11): fact lưu tỉnh đầu + cờ `nhieu_tinh`, 34 tỉnh mới | 100% dòng 1 nhà thầu; 0,08% dòng nhiều tỉnh |
| D4 | Nơi lưu cờ giá | A. Cột `price_flag` trong fact; B. View tính khi truy vấn | A (8/11) | Power BI lọc nhanh, dễ giải thích |
| D5 | Phần mở rộng | A. So với mức thanh toán BHYT; B. Tiến độ hợp đồng | A mở thành trang hỗ trợ lập giá gói thầu (8/11); mức BHYT chỉ làm ví dụ nếu còn thời gian | Phục vụ mục tiêu tra cứu giá để mua sắm (`docs/project_context.md`) |
| D6 | Cách nạp lại | A. Xóa và dựng lại toàn bộ; B. Nạp tăng dần | A (8/11), giữ khi chạy định kỳ | KISS; Silver dựng lại toàn bộ; cờ giá phụ thuộc trung vị cả nhóm |
| D7 | So giá giữa quy cách đóng gói | A. Chỉ trong `comparison_key`; B. Thêm khóa phụ `base_key` | B (1/11): `comparison_key` vẫn là khóa chính; `base_key` là chế độ xem phụ | Xem giá theo đơn vị gốc mà không đổi nhóm tính cờ |
| D8 | Công cụ lập lịch | A. Script điều phối + Windows Task Scheduler; B. Airflow | A (8/11, đổi từ cron cùng ngày) | Xem bảng A |
| D9 | Chu kỳ chạy | A. Hằng tuần; B. Hằng ngày | A (8/11) | Khớp chunk ~8 ngày; giá không cần cập nhật theo ngày |
| D10 | Làm mới Power BI | A. Service + gateway; B. Desktop bấm Refresh | B (8/11) | Không cần Service và gateway |

- Mọi quyết định D1–D10 do chủ dự án duyệt; một số được ghi "đổi cùng ngày" (D8, hạ tầng) — nêu rõ trong báo cáo là quá trình có điều chỉnh, kèm lý do (`docs/project_context.md`).
- Quyết định thay đổi so với kế hoạch ban đầu (Airflow → Task Scheduler; bỏ bảng cầu nối; bỏ CSDL chủ đầu tư; hợp đồng ngoài phạm vi): `HANDOVER_bao_cao.md` mục 5. Kế hoạch ban đầu: `KeHoachDA2-20237473.docx` (Project, không nằm trong repo) — CHƯA CÓ NGUỒN trong docs.
- Số đo hiệu năng (cho cột "kết quả" nếu cần ở chương 4): visual 0,03–2,09 s; bảng danh mục 6,8 s khi mở lạnh — `HANDOVER_bao_cao.md` mục 8 (gốc `reports/powerbi_check/REPORT.md`) `[CẬP NHẬT 13/12]`.
- Ghi chú trong `docs/project_context.md` (dòng 2026-11-08 D8) nói bảng D8 và mục "Vận hành định kỳ" của `docs/gold_design.md` còn ghi cron/compose; bản đọc 05/12 của `docs/gold_design.md` đã ghi Task Scheduler ở cả hai chỗ, nên ghi chú đó có thể lỗi thời. Báo cáo dùng Task Scheduler.

**Dùng ở đâu trong đồ án:** mục 3.2 (kiến trúc), 3.5 (Gold), 3.17 (vận hành), 3.18 (Power BI).

**Hình/bảng đề xuất**
- Bảng 2.6. Bảng A (công nghệ).
- Bảng 2.7. Bảng B (D1–D10).
- Hình 2.9. "Công nghệ theo tầng" (sơ đồ nhỏ: Python/Parquet/DuckDB/PostgreSQL/Power BI).

**Trích dẫn:** TL34.

---

## Việc cần chủ dự án quyết định ở chương 2

1. Mở các tài liệu TL20, TL21 để ghi chương/trang/tác giả; chọn nguồn cho TL31–TL33.
2. Lý do chọn Python và Parquet: nếu muốn nêu, cần chủ dự án cho lý do (hiện không có trong repo).
3. Ví dụ "trung vị 552 / trung bình 56.568": cần biết khóa nào mới vẽ hình được.
4. Thống nhất số alias hãng (1.818 hay 1.819) và mốc.
