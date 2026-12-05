# Khung: Phần đầu và Mở đầu

Mốc số liệu: Gold lượt 29/11/2026, dữ liệu đến 28/11/2026, Silver `20261129_213201_453812` (`docs/progress.md` dòng "Silver hiện hành"). Mọi số đánh dấu `[CẬP NHẬT 13/12]` sẽ đổi sau lượt chốt. Mã `[TLxx]` xem `tai_lieu_tham_khao.md`.

---

## P0. Bìa và thông tin chung

**Ý chính**
- Bìa theo đúng mẫu của Khoa (`HANDOVER_bao_cao.md` mục 2: "không có quy định trình bày ngoài bìa đúng mẫu").
- Đề tài, người thực hiện, người hướng dẫn, năm.

**Dữ kiện**
- Đề tài: "Xây dựng kho dữ liệu phục vụ phân tích giá trúng thầu thiết bị, vật tư y tế tại Việt Nam" — `docs/bao_cao/HANDOVER_bao_cao.md` mục 1.
- Sinh viên: Trần Thanh Phú, MSSV 20237473, lớp MI2_01, Khoa Toán - Tin, ĐHBK Hà Nội; GVHD: TS. Lê Kim Thư — cùng mục.
- Nộp báo cáo cuối tháng 12/2026; code freeze và chốt số liệu 13/12/2026 — cùng mục.
- Mẫu bìa của Khoa: CHƯA CÓ NGUỒN trong repo (chủ dự án cung cấp).

**Hình/bảng đề xuất:** không.

**Trích dẫn:** không.

---

## P1. Nhận xét của giảng viên hướng dẫn và Lời cảm ơn

**Ý chính**
- Trang nhận xét để trống theo mẫu Khoa; GVHD tự điền.
- Lời cảm ơn: GVHD, Khoa, người đã góp ý (buổi gặp 11/11 và 17/11/2026).

**Dữ kiện**
- Buổi báo cáo 11/11/2026: giảng viên nhận xét sản phẩm so sánh được có quá ít lần trùng (thường 2–3) — `docs/project_context.md` (dòng 2026-11-11).
- Buổi gặp 17/11/2026: tìm hiểu kỹ nghiệp vụ, tra theo danh mục, biểu đồ có ý nghĩa với bệnh viện — `docs/nhu_cau_nguoi_dung.md` mục 1; `docs/project_context.md` mục "Định hướng từ buổi gặp giảng viên 17/11/2026".
- Tên những người khác cần cảm ơn: CHƯA CÓ NGUỒN (chủ dự án tự điền).

**Hình/bảng đề xuất:** không.

**Trích dẫn:** không.

---

## P2. Tóm tắt (1 trang, 4–5 kết quả bằng số)

**Ý chính**
- Một câu bài toán: giúp cán bộ mua sắm bệnh viện công tra giá trúng thầu hàng tương tự trong 12 tháng, có danh sách mã TBMT để đính kèm hồ sơ.
- Một câu cách làm: thu thập → làm sạch/định danh → kho dữ liệu hình sao PostgreSQL → báo cáo Power BI.
- Bốn đến năm kết quả bằng số (bên dưới), một câu hạn chế.

**Dữ kiện (kết quả chính, mỗi dòng một số)**
1. Quy mô: Gold 1.031.433 dòng, dữ liệu 01/2023 → 28/11/2026, 188 tệp Parquet Silver `[CẬP NHẬT 13/12]` — `docs/progress.md` dòng 7; `HANDOVER_bao_cao.md` mục 8.
2. Định danh: 64,95% dòng định danh được (hãng + model + đơn vị), 212.599 sản phẩm so sánh `[CẬP NHẬT 13/12]` — `docs/progress.md` dòng 7; `reports/tong_quan/REPORT.md` mục T0 (212.599 sản phẩm).
3. Độ chính xác định danh: 98,8% trên mẫu 100 dòng, Wilson 95% 94,2–100% — `reports/accuracy_sample_identity_v2/accuracy_result.md` dòng "B gộp"; `docs/data_rules.md` dòng 389. Lưu ý: đây là ước lượng gộp hai tầng theo quần thể, không phải 98/100 đơn giản.
4. Số trên báo cáo đúng: 60/60 phép so Power BI với SQL độc lập KHỚP, 98 measure — `docs/progress.md` mục Power BI (dòng 43); `reports/powerbi_check/REPORT.md`. Chưa chạy lại sau 13/12 `[CẬP NHẬT 13/12]`.
5. Thử nghiệm 20 mặt hàng thật: hệ thống trả lời được 19/20; tìm từ khóa ngây thơ cho 9.657 dòng, 63,4% khác đơn vị so với bộ đề — `reports/kich_ban_kiem_thu/REPORT_kiem_thu_20.md` `[CẬP NHẬT 13/12]` (chạy lại ba lệnh ở mục 8 của file đó sau lượt 06/12).
6. Vận hành: lượt 29/11 chạy 21:23:45 → 21:42:06 = 18 phút 21 giây (crawl 494 s, Silver 307 s, Gold 298 s; phần còn lại là khởi động và ghi log) — `reports/run_pipeline/REPORT.md`, bảng "Hai lượt chạy thật 29/11"; `HANDOVER_bao_cao.md` mục 8 `[CẬP NHẬT 13/12]` (nếu dùng lượt chốt).
- Hạn chế một câu: chưa phỏng vấn người dùng; loại hàng mới phủ ~18% dòng định danh; nhóm nước sản xuất không phải phân nhóm TT 57/2025 — `HANDOVER_bao_cao.md` mục 3.

**Hình/bảng đề xuất:** không (tóm tắt thuần chữ).

**Trích dẫn:** không.

---

## P3. Mục lục, danh mục hình, bảng, từ viết tắt

**Ý chính**
- Mục lục sinh tự động từ style Heading 1–3.
- Danh mục hình và bảng sinh từ Insert Caption.
- Từ viết tắt: lấy từ `tu_viet_tat.md`.

**Dữ kiện**
- Định dạng: A4, Times New Roman 13, giãn dòng ~1,3, lề trái 3 cm, phải 2 cm, trên/dưới 2,5 cm — `HANDOVER_bao_cao.md` mục 2.
- Độ dài: 55–65 trang nội dung — cùng mục.
- Chú thích "Bảng 1.1. …"; thay bằng Insert Caption khi hoàn thiện — cùng mục.

**Hình/bảng đề xuất:** không.

**Trích dẫn:** không.

---

## M1. Lý do chọn đề tài

**Ý chính**
- Bệnh viện công phải lập giá gói thầu từ kết quả lựa chọn nhà thầu của hàng tương tự trong 12 tháng, kèm danh sách trích từ Hệ thống mạng đấu thầu quốc gia.
- Công cụ tra cứu hiện có không gộp cách viết khác nhau của cùng sản phẩm, không loại giá bất thường, không tính khoảng giá.
- Dữ liệu công khai đủ lớn (hơn một triệu dòng) nhưng chưa được chuẩn hóa để so giá; từ 12/2026 mục tra cứu đơn giá trúng thầu phải đăng nhập, nên bản sao dữ liệu có giá trị.

**Dữ kiện**
- Điều 18 khoản 2 điểm c NĐ 214/2025/NĐ-CP: giá gói thầu có thể lập từ kết quả lựa chọn nhà thầu hàng hóa tương tự "trong thời gian tối đa 12 tháng trước ngày trình kế hoạch lựa chọn nhà thầu", hồ sơ đính kèm danh sách trích xuất từ Hệ thống — `docs/references/214_2025_ND-CP_668157.doc`, Điều 18 khoản 2 điểm c (đã đối chiếu nguyên văn 05/12) `[TL02]`.
- Muasamcong chỉ tra từ khóa, không gộp cách viết, không loại giá bất thường, không tính khoảng giá; DauThau.info phục vụ nhà thầu, tra kết quả và xuất Excel là gói trả phí — `docs/nhu_cau_nguoi_dung.md` mục 4 ("Công cụ hiện có").
- 1.031.433 dòng kết quả trúng thầu TBYT, 1.905 đơn vị mua, 2.741 nhà thầu (mốc 28/11/2026) `[CẬP NHẬT 13/12]` — `reports/tong_quan/REPORT.md` mục T0/T1.
- Từ 12/2026 tra cứu đơn giá trúng thầu phải đăng nhập: do chủ dự án nêu; `docs/project_context.md` (dòng 2026-11-11) ghi "trang nguồn đã yêu cầu đăng nhập; chưa kiểm". Ghi vào báo cáo là "theo quan sát của chủ dự án, chưa kiểm độc lập" — `HANDOVER_bao_cao.md` mục 3.
- Thử nghiệm 20 mặt hàng: ví dụ Cholesterol giá báo 7.000 đ/ml; tìm từ khóa cho trung vị 992.500 đ, hệ thống cho 5.240 đ/ml (161 dòng) — `reports/kich_ban_kiem_thu/REPORT_kiem_thu_20.md` `[CẬP NHẬT 13/12]`.
- Số bệnh viện công, chi tiêu mua sắm TBYT của cả nước: CHƯA CÓ NGUỒN (không có trong repo; không tự điền).

**Hình/bảng đề xuất:** Hình M.1 "Cùng một mặt hàng: kết quả tìm từ khóa so với tra theo loại hàng + đơn vị gốc" (cột đôi: số dòng, trung vị) — dữ liệu từ `REPORT_kiem_thu_20.md`.

**Trích dẫn:** TL01, TL02, TL03; đồ án mẫu TL22, TL23 chỉ để so khung.

---

## M2. Mục tiêu

**Ý chính**
- Mục tiêu chung: xây kho dữ liệu và công cụ tra cứu giá trúng thầu hàng tương tự phục vụ lập giá gói thầu.
- Mục tiêu cụ thể: (a) thu thập và giữ bản sao dữ liệu; (b) làm sạch, định danh sản phẩm, chuẩn hóa đơn vị; (c) mô hình hóa Gold; (d) báo cáo Power BI trả lời Q1–Q8 ở mức đã xác định; (e) đo độ chính xác và so sánh với tìm từ khóa.

**Dữ kiện**
- Mục tiêu dự án: "hỗ trợ bệnh viện tra cứu, đối chiếu giá, thông tin sản phẩm và nguồn cung từ kết quả trúng thầu để chuẩn bị mua sắm" — `docs/project_context.md` mục "Mục đích".
- Bốn câu ưu tiên 1 (Q1–Q4) phục vụ khảo sát giá và lập giá gói thầu — `docs/nhu_cau_nguoi_dung.md` mục 5.
- Mức đáp ứng Q1–Q8: Q2, Q7 đủ; Q1, Q3–Q6 một phần; Q8 chưa — `HANDOVER_bao_cao.md` mục 4 (bảng 4.10) `[CẬP NHẬT 13/12]`.

**Hình/bảng đề xuất:** Bảng M.1 "Mục tiêu cụ thể → mục/chương trả lời" (5 dòng).

**Trích dẫn:** không.

---

## M3. Đối tượng và phạm vi

**Ý chính**
- Đối tượng: kết quả lựa chọn nhà thầu mục thiết bị, vật tư y tế trên Hệ thống mạng đấu thầu quốc gia.
- Thời gian: 01/2023 đến mốc chốt.
- Ngoài phạm vi: thuốc, hợp đồng, cơ sở dữ liệu chủ đầu tư, phân nhóm chính xác theo TT 57/2025, mã mục BHYT.

**Dữ kiện**
- Phạm vi theo outline đã duyệt: "kết quả lựa chọn nhà thầu mục thiết bị y tế, 01/2023 đến mốc chốt; không gồm thuốc, hợp đồng, CSDL chủ đầu tư" — `HANDOVER_bao_cao.md` mục 4 (Mở đầu).
- Bộ lọc nguồn: `type = ["HANG_HOA"]`, `tab = ["THIET_BI_VAT_TU_Y_TE"]` — `docs/learning.md` mục Bronze ("Nguồn và payload", dòng 94–96); `config/payload_template.json`.
- Ngoài phạm vi: thuốc (nguồn là tab thiết bị y tế); nạp "Giá từ Yêu cầu báo giá" (183.720 kết quả hóa chất, thiết bị y tế); phân nhóm TT 57; mã mục BHYT; thiết bị lớn chỉ liệt kê các lần mua — `docs/nhu_cau_nguoi_dung.md` mục 9.
- Công cụ rà báo giá và trang "Rà danh mục cần mua" đã bỏ ngày 29/11/2026 — `docs/nhu_cau_nguoi_dung.md` dòng 1 (chú thích đầu file); `docs/project_context.md` (dòng 2026-11-29).
- Đóng phạm vi: không thêm tính năng mới đến 13/12/2026 — `docs/project_context.md` (dòng 2026-11-29 "Đóng phạm vi").
- Hợp đồng đã thu thập nhưng ngoài phạm vi: 77.226 dòng, 113 file — `docs/learning.md` mục Bronze ("Quy mô đã xác minh", dòng 135).

**Hình/bảng đề xuất:** Hình M.2 "Phạm vi: trong / ngoài" (hai cột).

**Trích dẫn:** TL02, TL04, TL07 (thuốc thuộc văn bản riêng).

---

## M4. Phương pháp

**Ý chính**
- Nghiên cứu nghiệp vụ từ văn bản pháp luật, 50 dòng yêu cầu báo giá thật và bài viết người làm nghề (chưa phỏng vấn).
- Xây pipeline Bronze–Silver–Gold, mọi luật làm sạch ghi thành config có thể đọc và kiểm.
- Đánh giá bằng lấy mẫu có khoảng tin cậy Wilson, đối chiếu độc lập bằng SQL, và so sánh tự động trên 20 mặt hàng.

**Dữ kiện**
- Nhu cầu suy ra từ văn bản pháp luật, 50 dòng yêu cầu báo giá thật (7 bệnh viện/trung tâm y tế) và bài viết của người làm nghề; chưa phỏng vấn người dùng — `docs/nhu_cau_nguoi_dung.md` mục 1 và 4.
- Đối chiếu Gold với Silver: 34 điều kiện (`gold_load.py --sample 24` 34/34, `reports/gold_load/reconcile_20261129_231823_sample.json`) — `docs/progress.md` dòng 75.
- Power BI so với SQL độc lập: 60 phép KHỚP — `docs/progress.md` dòng 43; `reports/powerbi_check/dap_an.md`.
- Mẫu soát tay: định danh v2 100 dòng; loại hàng v1 60 dòng; nhóm hàng 60 dòng (58 dòng có nhãn Đ/S) — `docs/data_rules.md` dòng 379–389; `docs/report_facts.md` mục Độ chính xác.
- Bộ đề 20 mặt hàng lấy từ yêu cầu báo giá thật; chủ dự án bỏ phương án "tra tay bấm giờ" ngày 05/12 — `HANDOVER_bao_cao.md` mục 3; `reports/kich_ban_kiem_thu/bo_de_20.xlsx` (sheet `Bo_de`).
- Nhãn mẫu chưa duyệt chính thức ghi là "soát sơ bộ" — `HANDOVER_bao_cao.md` mục 3; trạng thái duyệt từng mẫu: `docs/data_rules.md` mục "Trạng thái duyệt các mẫu soát".

**Hình/bảng đề xuất:** Hình M.3 "Sơ đồ phương pháp: nghiệp vụ → khó khăn → thiết kế → kết quả" (4 ô nối nhau).

**Trích dẫn:** TL31 (Wilson, chờ chủ dự án chọn nguồn).

---

## M5. Đóng góp chính

**Ý chính**
- Giá tham khảo từ phía bệnh viện: tra theo tên chung và đơn vị gốc, như cách bệnh viện xin báo giá.
- Khoảng giá P25–trung vị–P75 trên dữ liệu đã loại giá bất thường, bám cửa sổ 12 tháng và có danh sách từng lần trúng kèm mã TBMT.
- Pipeline tự cập nhật, tự đối chiếu; luật làm sạch viết thành config, có số đo trước/sau.

**Dữ kiện**
- Điểm mới và bài học: `HANDOVER_bao_cao.md` mục 4 (đoạn "Kết luận và hướng phát triển").
- Hai đồ án mẫu mỏng ở phần tự làm và chỉ đánh giá bằng ảnh chạy; báo cáo này thêm chương nghiệp vụ có căn cứ pháp lý, phát biểu bài toán rõ, đánh giá định lượng — `HANDOVER_bao_cao.md` mục 5.
- Quản trị luật: 46 mục (25 từ điển, 7 luật tổng quát, 3 quyết định duyệt, 11 vá từng ca); 411 quyết định — `HANDOVER_bao_cao.md` mục 8; gốc `reports/rules_audit_v1/`, `reports/rules_phase2/REPORT.md`.
- Loại hàng: 126 luật nháp → 67 họ, 25 trục; 176 loại hàng; phủ 18,07% dòng định danh (v6) `[CẬP NHẬT 13/12]` — `HANDOVER_bao_cao.md` mục 8; gốc `reports/loai_hang_v1/REPORT_v6.md`.
- "Đóng góp" tránh lời quá lớn: số trên chỉ là phủ 18% dòng định danh; nêu cùng hạn chế.

**Hình/bảng đề xuất:** Bảng M.2 "So với công cụ hiện có" (muasamcong / DauThau.info / đồ án) 4–5 tiêu chí — từ `nhu_cau_nguoi_dung.md` mục 4.

**Trích dẫn:** TL22, TL23 (chỉ để so khung).

---

## M6. Cấu trúc báo cáo

**Ý chính**
- Bốn chương: bài toán và nghiệp vụ; cơ sở lý thuyết và công nghệ; thiết kế và xây dựng; kết quả và đánh giá.
- Mỗi chương nêu số trang dự kiến.

**Dữ kiện**
- Số trang dự kiến: Mở đầu 2–3; chương 1 10–12; chương 2 8–10; chương 3 20–25; chương 4 10–12; kết luận 2–3 — `HANDOVER_bao_cao.md` mục 4.
- Phụ lục: A từ điển dữ liệu Gold; B danh sách luật và config; C bộ đề 20 mặt hàng và kết quả; D hướng dẫn vận hành; E measure DAX và truy vấn kiểm — cùng mục.
- Chương 3 viết sau khi loại hàng v7 và tên hiển thị xong; chương 4 sau 13/12 — cùng mục.

**Hình/bảng đề xuất:** Bảng M.3 "Cấu trúc báo cáo" (chương, nội dung, trang).

**Trích dẫn:** không.

---

## Đối chiếu nguồn cần chủ dự án quyết định (ở Mở đầu)

- "98,8%" là ước lượng gộp theo quần thể; trong file mẫu 95 đúng / 3 sai / 2 chưa chắc (`docs/data_rules.md` dòng 389). Nên ghi đúng cách tính trong báo cáo.
- Hai số "57/60" khác nhau tồn tại: (i) tầng 4 `hang_dung` 95,0% (`docs/report_facts.md` dòng 148); (ii) loại hàng v1 57/60 (`reports/loai_hang_v1/sample_to_review.csv`, `docs/data_rules.md`). Không dùng lẫn.
- Nhóm hàng: HANDOVER nêu 51/53; `docs/report_facts.md` (23/11) nêu 55/58 = 94,8%; `docs/tien_do_cac_tuan.md` dòng 169 nêu 51/53 = 96,2% (số cũ hơn). Chủ dự án chọn một số và ghi mốc.
