# Khung Chương 1. Bài toán và nghiệp vụ (10–12 trang)

Mốc số liệu: Gold lượt 29/11/2026, dữ liệu đến 28/11/2026 (`docs/progress.md` dòng "Silver hiện hành"). Số đánh dấu `[CẬP NHẬT 13/12]` sẽ đổi sau lượt chốt; mã `[TLxx]` xem `tai_lieu_tham_khao.md`.

Mỗi mục có 4 phần: Ý chính, Dữ kiện (kèm nguồn), Hình/bảng đề xuất, Trích dẫn. Đã có nháp Word cho các mục 1.1–1.8 (`Chuong1_nhap_muc_*.docx`, `Chuong1_sua_muc_1.3_1.5.docx` trong `docs/bao_cao/`); file này chỉ là hồ sơ dữ kiện, không thay nháp.

---

## 1.1 Bối cảnh mua sắm thiết bị y tế ở bệnh viện công

**Ý chính**
- Bệnh viện công mua hóa chất, vật tư và thiết bị y tế qua đấu thầu; kết quả lựa chọn nhà thầu được công khai trên Hệ thống mạng đấu thầu quốc gia.
- Hai công đoạn tốn công nhất của cán bộ mua sắm là khảo sát giá và lập giá gói thầu.
- Mặt hàng rất đa dạng (hóa chất xét nghiệm, vật tư tiêu hao, thiết bị lớn) nên cách tra giá cũng khác nhau.

**Dữ kiện**
- Người dùng chính: cán bộ phòng Vật tư – Thiết bị y tế hoặc tổ đấu thầu của bệnh viện công; hệ thống hỗ trợ khảo sát giá và lập giá gói thầu — `docs/nhu_cau_nguoi_dung.md` mục 2.
- Dữ liệu công khai: 1.031.433 dòng kết quả trúng thầu TBYT, 01/2023 → 28/11/2026, 1.905 đơn vị mua, 2.741 nhà thầu `[CẬP NHẬT 13/12]` — `reports/tong_quan/REPORT.md` mục T0/T1 (Gold, mốc 28/11/2026).
- Ba nhóm mặt hàng trong bộ đề thử: hóa chất sinh hóa, vật tư tiêu hao, thiết bị — `docs/nhu_cau_nguoi_dung.md` mục 8, bước 1.
- Cơ cấu nhóm hàng (cấp 1, Silver 23/11/2026): hóa chất, sinh phẩm xét nghiệm 35,79%; vật tư y tế 33,17%; vật tư, vật phẩm khác 27,37%; máy, thiết bị y tế 3,68% `[CẬP NHẬT 13/12]` — `docs/report_facts.md` mục "Nhóm hàng".
- Giá tham khảo đáng tin hơn ở nhóm mua lặp lại nhiều (vật tư phòng xét nghiệm 45,8% dòng thuộc sản phẩm ≥ 10 dòng sạch; N06 26,0%; máy 14,5%) — `docs/nhu_cau_nguoi_dung.md` mục 6 (đoạn "Giá tham khảo đáng tin ở đâu"); gốc `reports/hospital_orientation/REPORT.md` mục 3.
- Quy mô mua sắm TBYT cả nước, số bệnh viện công, chi thường xuyên cho vật tư: CHƯA CÓ NGUỒN.
- Nội dung quản lý TBYT theo NĐ 98/2021/NĐ-CP (phân loại, lưu hành): CHƯA CÓ NGUỒN trong docs (văn bản có trong `docs/references/98_2021_ND-CP_493940.doc` nhưng chưa đọc nội dung); cần đọc nếu muốn nêu.

**Hình/bảng đề xuất**
- Hình 1.1. "Cơ cấu nhóm hàng theo số dòng trúng thầu" (cột ngang, 4 nhóm cấp 1) — số từ `docs/report_facts.md` mục "Nhóm hàng" hoặc `reports/tong_quan/REPORT.md` mục T2.
- Bảng 1.1. "Ba nhóm mặt hàng và đặc điểm tra giá" (hóa chất / vật tư / thiết bị: cách ghi đơn vị, độ lặp, độ tin cậy giá).

**Trích dẫn:** TL01, TL06.

---

## 1.2 Quy trình mua sắm 7 bước và vị trí của bài toán

**Ý chính**
- Quy trình gồm 7 bước từ đề xuất nhu cầu đến thanh toán BHXH; hệ thống hỗ trợ chính ở bước 2 và 3.
- Bước 4 hỗ trợ phụ (giá theo vùng xuất xứ, xấp xỉ); bước 5–7 ngoài phạm vi.
- Mỗi bước gắn một căn cứ pháp lý.

**Dữ kiện (bảng 7 bước)**

| Bước | Việc của bệnh viện | Căn cứ | Hệ thống hỗ trợ |
|---|---|---|---|
| 1 | Khoa đề xuất nhu cầu; lập danh mục cần mua | 14/VBHN-BYT (Phụ lục 01) | Tra theo loại hàng và danh mục |
| 2 | Khảo sát giá: đăng yêu cầu báo giá tối thiểu 10 ngày; tra kết quả trúng thầu hàng tương tự | NĐ 214/2025, Điều 18 khoản 2 | Chính |
| 3 | Lập giá gói thầu và kế hoạch lựa chọn nhà thầu, đính kèm danh sách kết quả | NĐ 214/2025, Điều 18; TT 43/2026 | Chính |
| 4 | Chia gói theo nhóm tiêu chuẩn kỹ thuật, chất lượng | TT 57/2025/TT-BYT (từ 2027) | Phụ |
| 5 | Mời thầu, chấm thầu, công khai kết quả | Luật Đấu thầu 2023 | Không (kết quả công khai là dữ liệu đầu vào) |
| 6 | Nghiệm thu | Hợp đồng | Ngoài phạm vi |
| 7 | Gửi BHXH bảng kê theo mã danh mục | 14/VBHN-BYT | Ngoài phạm vi |

- Nguồn bảng: `docs/nhu_cau_nguoi_dung.md` mục 2 (bảng "Bước | Việc của bệnh viện | Căn cứ | Hệ thống hỗ trợ").
- Sổ tay quy trình đấu thầu nội bộ mua sắm thuốc, hóa chất, vật tư xét nghiệm, thiết bị y tế do Bộ Y tế ban hành 03/06/2026 — `docs/references/1589_QD-BYT_708285.doc` (tiêu đề và ngày đã đọc; nội dung các bước chưa đối chiếu với bảng 7 bước ở trên). Cần đọc nếu muốn dẫn.
- Quy trình 7 bước là tổng hợp của chủ dự án từ các văn bản; không có văn bản nào liệt kê đúng 7 bước. Ghi rõ điều này trong báo cáo.

**Hình/bảng đề xuất**
- Hình 1.2. "Quy trình mua sắm TBYT tại bệnh viện công và vị trí của hệ thống" (7 hộp theo chiều ngang; tô đậm bước 2–3; nhãn "Chính/Phụ/Ngoài phạm vi").
- Bảng 1.2. Bảng 7 bước ở trên.

**Trích dẫn:** TL02, TL03, TL04, TL05, TL09.

---

## 1.3 Căn cứ pháp lý

**Ý chính**
- Pháp luật cho phép và yêu cầu dùng kết quả trúng thầu hàng tương tự trong 12 tháng để lập giá gói thầu, kèm danh sách trích từ Hệ thống.
- Cửa sổ 12 tháng và danh sách có mã TBMT của hệ thống bám đúng quy định này.
- Phân nhóm theo TT 57/2025 áp dụng từ 2027 và dữ liệu nguồn không có trường nhóm; hệ thống chỉ nêu nhóm nước sản xuất tham khảo.

**Dữ kiện (đã đối chiếu nguyên văn 05/12/2026 với file `.doc` trong `docs/references/`)**

1. **NĐ 214/2025/NĐ-CP, Điều 18 khoản 2 điểm c** — `docs/references/214_2025_ND-CP_668157.doc`, Điều 18 "Giá gói thầu và thời gian tổ chức lựa chọn nhà thầu":
   - Giá gói thầu được lập căn cứ "Kết quả lựa chọn nhà thầu đối với hàng hóa, dịch vụ tương tự trong thời gian tối đa 12 tháng trước ngày trình kế hoạch lựa chọn nhà thầu, trong đó có thể điều chỉnh kết quả này theo các thay đổi về khối lượng mua sắm hoặc giá thị trường".
   - Không có kết quả trong 12 tháng thì "có thể xác định trên cơ sở kết quả lựa chọn nhà thầu … của các năm trước đó".
   - "Hồ sơ lập kế hoạch lựa chọn nhà thầu đính kèm danh sách kết quả lựa chọn các hàng hóa, dịch vụ tương tự trích xuất từ Hệ thống mạng đấu thầu quốc gia (nếu có)".
   - Hệ quả thiết kế: cửa sổ 12 tháng, mở rộng 24/36 tháng, xuất danh sách có mã TBMT — `docs/nhu_cau_nguoi_dung.md` mục 3 (cột "Hệ quả cho thiết kế").
2. **NĐ 214/2025/NĐ-CP, Điều 18 khoản 2 điểm d** — cùng file:
   - "Tối thiểu 01 báo giá của hàng hóa, dịch vụ; … trường hợp có nhiều hơn 01 báo giá thì được lấy giá trung bình của các báo giá".
   - Đoạn kèm theo, riêng cho "thuốc; hóa chất, vật tư xét nghiệm, thiết bị y tế; linh kiện, phụ kiện, vật tư thay thế": chủ đầu tư đăng yêu cầu báo giá trên Hệ thống; nhà thầu gửi báo giá "trong thời hạn tối thiểu 10 ngày"; "Trường hợp có từ 02 báo giá trở lên, chủ đầu tư được lựa chọn báo giá cao nhất phù hợp với khả năng tài chính và yêu cầu chuyên môn".
   - Lưu ý khi viết: file `.doc` được đọc dưới dạng văn bản thô; đoạn "10 ngày … báo giá cao nhất" nằm ngay sau điểm d và trước điểm đ. Xác nhận vị trí điều khoản trên bản chính thức trước khi trích số điểm.
   - Hệ quả: Q3 (báo giá có chênh bất thường so với giá trúng thầu không) — `docs/nhu_cau_nguoi_dung.md` mục 5.
3. **TT 43/2026/TT-BYT, Điều 5 khoản 2 điểm b** — `docs/references/43_2026_TT-BYT_731779.doc`, Điều 5 "Nguyên tắc và phương pháp xác định chi phí":
   - Dùng "kết quả lựa chọn nhà thầu đối với thiết bị y tế, hàng hóa, dịch vụ tương tự … trong thời gian tối đa 12 tháng trước ngày trình phê duyệt dự án"; không có thì tham khảo các năm trước; có thể điều chỉnh theo khối lượng hoặc giá thị trường.
   - Đơn vị chịu trách nhiệm đánh giá mức tương tự theo "mục đích sử dụng, công nghệ, cấu hình, tính năng, thông số kỹ thuật chủ yếu, số lượng, phạm vi cung cấp, dịch vụ kèm theo, điều kiện giao hàng và lắp đặt".
   - Phạm vi: dự án đầu tư công mua sắm thiết bị y tế không có cấu phần xây dựng (nhan đề của thông tư); ban hành 31/10/2026 (phụ lục của file). Không áp dụng nguyên cho mọi gói thầu: nêu rõ.
   - Hệ quả: hệ thống chỉ đề xuất ứng viên tương tự, người dùng xác nhận — `docs/nhu_cau_nguoi_dung.md` mục 3.
4. **TT 57/2025/TT-BYT** — `docs/references/57_2025_TT-BYT_687442.doc`:
   - Điều 4: 6 nhóm; mỗi nhóm đặt tiêu chuẩn kỹ thuật do đơn vị sử dụng lựa chọn và chất lượng theo nơi cho phép lưu hành (trong hay ngoài danh mục ở Phụ lục).
   - Điều 3 khoản 2: thiết bị sản xuất tại Việt Nam được tham gia mọi nhóm nếu đáp ứng tiêu chuẩn kỹ thuật và "được lưu hành hợp pháp tại Việt Nam".
   - Điều 5: hiệu lực 15/02/2026; Điều 6 khoản 2: phân nhóm "được thực hiện từ ngày 01 tháng 01 năm 2027".
   - Hệ quả: nhóm xét theo nơi cho phép lưu hành, không theo nơi sản xuất; dữ liệu không có trường nhóm (Bronze không có trường nhóm 1–6, `reports/hospital_orientation/REPORT.md` mục 2). Vì vậy dùng "nhóm nước sản xuất (tham khảo)" kèm ghi chú cố định — `docs/project_context.md` (dòng 2026-11-23).
5. **14/VBHN-BYT (hợp nhất TT 04/2017/TT-BYT)**:
   - Phụ lục 01 danh mục vật tư y tế thanh toán BHYT: 351 mục (351 mã khác nhau, đếm lại 05/12), 9 nhóm N01–N09, 35 nhóm con — `config/reference/bhyt_phu_luc_01.csv`; `reports/hospital_orientation/REPORT.md` mục 1.
   - Chưa gắn mã mục vào dòng dữ liệu; chỉ gắn nhóm N01–N09 qua từ khóa; không phủ hóa chất xét nghiệm — `docs/nhu_cau_nguoi_dung.md` mục 6 (hàng Q8).
   - Nội dung điều khoản của bản PDF 14/VBHN-BYT: CHƯA CÓ NGUỒN (chưa đọc lại trong phiên này); số điều/khoản phải mở PDF.
6. **Mẫu số 4.1 hồ sơ mời thầu mua sắm TBYT** (Mục 31): mỗi chủng loại hàng phải công khai tên, thông số, ký mã hiệu, nhãn mác, xuất xứ, đơn giá trúng thầu — `docs/nhu_cau_nguoi_dung.md` mục 3 (dòng "Quy định công khai kết quả"). Đã đọc căn cứ Luật Đấu thầu 2013, chỉ dùng hiểu cấu trúc; bản gốc không có trong repo (TL14) — ghi như vậy.
7. **TT 14/2023/TT-BYT** về lập giá gói thầu TBYT: chưa kiểm tra hiệu lực, KHÔNG dùng làm căn cứ — `docs/nhu_cau_nguoi_dung.md` mục 3 (ghi chú cuối).

**Hình/bảng đề xuất**
- Bảng 1.3. "Văn bản pháp luật, điều khoản và hệ quả thiết kế" (4 cột: văn bản/điều; nội dung chính; hệ quả; mục báo cáo nơi dùng).
- Hộp trích 1.1: nguyên văn Điều 18 khoản 2 điểm c (3 dòng).

**Trích dẫn:** TL02, TL03, TL04, TL05, TL14.

---

## 1.4 Người dùng và nhu cầu

**Ý chính**
- Người dùng chính là cán bộ mua sắm; người phụ là tổ thẩm định và khoa chuyên môn.
- Khi xin báo giá, bệnh viện mô tả hàng theo tên chung và yêu cầu kỹ thuật, chưa theo hãng hay model; nhóm hàng theo hệ thống máy.
- Nhu cầu suy ra từ văn bản và hồ sơ thật, chưa phỏng vấn người dùng.

**Dữ kiện**
- Ba nhóm người dùng và nhu cầu — `docs/nhu_cau_nguoi_dung.md` mục 2 (bảng "Người dùng").
- 50 dòng yêu cầu báo giá thật, xuất từ mục "Giá từ Yêu cầu báo giá" trên muasamcong, hiệu lực từ 22/11/2026, 7 bệnh viện và trung tâm y tế; bảy mã RQ2600097275, RQ2600098617, RQ2600098680, RQ2600098931, RQ2600099360, RQ2600101217, RQ2600102014 — `docs/nhu_cau_nguoi_dung.md` mục 4 và 10 (thư mục `attach/`, file `vidu.xlsx` — không nằm trong `docs/`).
- Ví dụ tên chung và đơn vị gốc: "CHOLESTEROL" theo ml; "Creatinine Jaffe" theo ml; "Đầu típ 10µL có lọc tiệt trùng" theo hộp; "Giường bệnh nhân" theo cái — cùng mục.
- Ví dụ nhóm theo hệ thống máy: "Hóa chất sinh phẩm sử dụng cho hệ thống tách chiết PCR (gồm 11 danh mục)"; yêu cầu xuất xứ "thuộc nhóm nước G7", "ISO 13485 hoặc tương đương" — cùng mục.
- Lỗi đọc file xuất: giá "3.000" bị Excel đọc thành 3 (dấu chấm ngàn), nên đơn giá phải tính lại từ thành tiền — cùng mục.
- Hai bài viết người làm đào tạo đấu thầu y tế (DS Vũ Nam): phân nhóm từ 2027; nghiệm thu theo ký mã hiệu, với hệ thống lớn (X-quang, nội soi) chỉ nên liệt kê các lần mua, không đưa trung vị — cùng mục. URL và ngày truy cập: CHƯA CÓ NGUỒN.
- Giới hạn phương pháp: chưa phỏng vấn người dùng thật; người chấm thử nghiệm là sinh viên đóng vai cán bộ mua sắm — `docs/nhu_cau_nguoi_dung.md` mục 1, mục 8, mục 9 (hàng cuối).

**Hình/bảng đề xuất**
- Bảng 1.4. "Người dùng và nhu cầu" (3 dòng).
- Bảng 1.5. "Ví dụ từ yêu cầu báo giá thật: tên chung, đơn vị gốc, nhóm theo hệ thống máy, yêu cầu xuất xứ" (6–8 dòng trích, bỏ tên bệnh viện nếu chủ dự án muốn).

**Trích dẫn:** TL35, TL36.

---

## 1.5 Câu hỏi nghiệp vụ Q1–Q8

**Ý chính**
- Tám câu hỏi, xếp ưu tiên 1–3; bốn câu ưu tiên 1 phục vụ khảo sát và lập giá gói thầu.
- Q1 và Q2 là hai tầng của cùng một việc: giá theo loại hàng trước, rồi theo đúng sản phẩm.
- Mỗi trang, biểu đồ Power BI phải trả lời ít nhất một câu.

**Dữ kiện (bảng Q1–Q8)** — `docs/nhu_cau_nguoi_dung.md` mục 5; mức đáp ứng lấy từ mục 6 và `HANDOVER_bao_cao.md` mục 4 (bảng 4.10).

| Mã | Câu hỏi (rút gọn) | Ưu tiên | Căn cứ | Mức đáp ứng (mốc 23/11 → cập nhật ở chương 4) |
|---|---|---|---|---|
| Q1 | Loại hàng này trúng thầu bao nhiêu trong 12 tháng, bất kể hãng? | 1 | NĐ 214/2025 Đ.18 k2 c | Một phần |
| Q2 | Đúng sản phẩm này (hãng + model + quy cách) mua ở đâu, khi nào, giá nào? | 1 | cùng | Đủ |
| Q3 | Báo giá nhận được có chênh bất thường không? | 1 | NĐ 214/2025 Đ.18 k2 d | Một phần |
| Q4 | Cả danh mục cần mua: mặt hàng nào đủ dữ liệu tham khảo? | 1 | yêu cầu báo giá thật | Một phần (bảng chọn nhiều loại hàng ở trang 1) |
| Q5 | Giá khác nhau thế nào theo hãng và vùng xuất xứ? | 2 | TT 57/2025 | Một phần |
| Q6 | Giá tăng hay giảm; mua nhiều có rẻ hơn? | 2 | NĐ 214, TT 43 | Một phần |
| Q7 | Nhà thầu nào từng cung cấp mặt hàng này? | 2 | cần nhiều báo giá | Đủ |
| Q8 | Theo mã danh mục BHYT, nhóm này giá nào? | 3 | 14/VBHN-BYT | Chưa |

- Mức đáp ứng Q4 trong `docs/nhu_cau_nguoi_dung.md` mục 6 là "Chưa"; nguồn đó (rev 23, xuất 01/12) có ghi: "rà nhiều mặt hàng một lượt làm bằng bảng chọn nhiều loại hàng ở trang 1 Power BI" nhưng chưa cập nhật bảng mục 6. HANDOVER mục 4 (4.10) ghi Q1, Q3–Q6 "một phần" — dùng HANDOVER, đánh dấu `[CẬP NHẬT 13/12]` và kiểm lại ở chương 4.
- Lý do từng mức (ví dụ Q5: không có trường nhóm TT 57; trong một sản phẩm gần như chỉ có một xuất xứ) — `docs/nhu_cau_nguoi_dung.md` mục 6.
- Số nhà thầu ở mục 6 là 2.712 (Silver 23/11); Gold 29/11: `dim_nha_thau` 2.711 (`docs/gold_design.md`, số cũ) và 2.741 (`reports/tong_quan/REPORT.md`, 28/11). Chọn một số và ghi mốc.

**Hình/bảng đề xuất:** Bảng 1.6. Bảng Q1–Q8 ở trên; Hình 1.3. "Q1–Q8 theo công đoạn khảo sát giá / lập giá gói thầu / chia gói" (ma trận).

**Trích dẫn:** TL02, TL03, TL04, TL05.

---

## 1.6 Công cụ hiện có và khoảng trống

**Ý chính**
- Muasamcong có tra từ khóa nhưng không gộp cách viết, không loại giá bất thường, không tính khoảng giá.
- DauThau.info phục vụ nhà thầu đi tìm gói thầu; xuất Excel kết quả là gói trả phí.
- Khoảng trống: giá tham khảo phía bệnh viện, đã chuẩn hóa, có khoảng P25–P75, loại giá bất thường, tra được cả một danh sách.

**Dữ kiện**
- Mô tả hai công cụ và khoảng trống — `docs/nhu_cau_nguoi_dung.md` mục 4 (đoạn "Công cụ hiện có").
- Hướng dẫn tra cứu của DauThau.info (PDF): CHƯA CÓ NGUỒN trong repo; chỉ được nêu ở `docs/nhu_cau_nguoi_dung.md` mục 10 (thư mục `attach/`).
- Bằng chứng thực nghiệm cho "tìm từ khóa không đủ": trên 20 từ khóa của bộ đề, tìm từ khóa ngây thơ trả về 9.657 dòng, 63,4% (6.118 dòng) khác đơn vị so với bộ đề; tỷ số trung vị tìm từ khóa/hệ thống có trung vị 1,6, trải từ 0,32 đến 8.500 (15 mặt hàng đủ hai phía) `[CẬP NHẬT 13/12]` — `reports/kich_ban_kiem_thu/REPORT_kiem_thu_20.md` mục 3. Cholesterol: giá báo 7.000 đ/ml; tìm từ khóa cho trung vị 992.500 đ trên 2.300 dòng; hệ thống cho 161 dòng, trung vị 5.240 đ/ml, giá báo nằm trong P25–P75 — cùng file, mục 4.
- Phương pháp thử nghiệm của chủ dự án đổi từ "tra tay bấm giờ" sang so sánh tự động ngày 05/12 — `HANDOVER_bao_cao.md` mục 3.
- "Tìm từ khóa ngây thơ" là mô phỏng bằng truy vấn trên dữ liệu của đồ án, không phải thao tác thật trên giao diện muasamcong — `reports/kich_ban_kiem_thu/REPORT_kiem_thu_20.md` mục 1 và mục 6. Báo cáo phải ghi rõ giới hạn này; không viết "muasamcong cho kết quả …".
- Từ 12/2026 tra cứu đơn giá trúng thầu phải đăng nhập (chủ dự án quan sát, chưa kiểm) — `docs/project_context.md` (dòng 2026-11-11); `HANDOVER_bao_cao.md` mục 3.

**Hình/bảng đề xuất**
- Bảng 1.7. "So sánh công cụ" (muasamcong / DauThau.info / hệ thống đồ án) theo 5 tiêu chí: gộp cách viết; chuẩn hóa đơn vị; loại giá bất thường; khoảng P25–P75; tra danh sách.
- Hình 1.4. "Cholesterol 7.000 đ/ml: tìm từ khóa so với tra theo loại hàng + đơn vị gốc" (hai cột: số dòng và trung vị).

**Trích dẫn:** TL36.

---

## 1.7 Khám phá dữ liệu nguồn và khó khăn

**Ý chính**
- Dữ liệu lấy từ API công khai; mỗi dòng là một mặt hàng của một kết quả trúng thầu, giữ nguyên payload thô ở Bronze.
- Khó khăn chính: hãng và model vắng ở nhiều giai đoạn, đơn vị và xuất xứ ghi tự do, tên hãng nhiều cách viết, vài dòng giá lạ.
- Nguồn có thể thay đổi ngược (dòng cũ biến mất, số dòng chunk đổi).

**Dữ kiện (mỗi dòng có mốc)**
- Nguồn: `POST https://muasamcong.mof.gov.vn/o/egp-portal-winning-bid-data/services/smart/search_prc`, index `es-smart-pricing`, bộ lọc `type = ["HANG_HOA"]`, `tab = ["THIET_BI_VAT_TU_Y_TE"]` — `docs/learning.md` mục Bronze (dòng 92–97); `config/payload_template.json`.
- API trả tối đa 10.000 kết quả/truy vấn; chia khoảng ngày 8 ngày/chunk, chia đôi đệ quy khi vượt 10.000 — `docs/learning.md` dòng 100–106, 113.
- Bản ghi có 28 trường; `winningCode`/`winningName` là danh sách; `diaDiem` là danh sách dict — `docs/learning.md` dòng 143–147 (quan sát từ một dòng mẫu, chưa đo toàn bộ).
- Giá: `donGia` và `donGiaDuThau`: 603.207 dòng chỉ có `donGia`; 396.934 dòng có cả hai và bằng nhau 100%; 1.565 dòng thiếu cả hai; 0 dòng chỉ có `donGiaDuThau` (Bronze 1.001.706 dòng, 26/10) — `reports/bronze_price_fields/check_price_fields_output.json`; `docs/report_facts.md` mục "Giới hạn nguồn".
- Hãng và model vắng: 29,26% dòng (301.497) thiếu cả hai; 99,76% dòng trong 08/2023–01/2024 (Silver 23/11) `[CẬP NHẬT 13/12]` — `docs/report_facts.md` mục "Giới hạn nguồn"; `reports/identity_missing/REPORT.md`. Chủ dự án kiểm trên web: nguyên nhân ở nguồn, không ở crawler.
- Tỷ lệ định danh theo năm đăng: 2023 0,0%; 2024 52,16%; 2025 91,83%; 2026 92,71% (23/11) `[CẬP NHẬT 13/12]` — `docs/report_facts.md` mục "Theo năm".
- Tháng 02/2023 không có dòng nào (Gold 28/11) — `reports/tong_quan/REPORT.md` mục T1.
- Số lưu hành chỉ 5,93% dòng (0% trước 09/2023), dùng chung theo nhà nhập khẩu nên không dùng để ghép sản phẩm — `docs/report_facts.md` mục "Giới hạn nguồn"; `docs/project_context.md` (dòng 2026-10-31).
- Hãng nhiều cách viết: 44.368 giá trị hãng → 20.186 khóa hãng; model "KR" (kẹp rốn) có 76 cách ghi hãng → 3 khóa hãng (23/11) `[CẬP NHẬT 13/12]` — `docs/report_facts.md` mục "Định danh" và "case study KR".
- Khóa so sánh thưa: 63,89% khóa chỉ có 1 dòng (khóa chiếm 20,24% dòng); khóa ≥ 10 dòng chiếm 5,53% khóa nhưng 46,5% dòng (23/11) — `docs/report_facts.md` mục "Độ gắt của comparison_key".
- Đơn vị ghi tự do và quy cách đóng gói: độ phủ chuẩn hóa đơn vị 98,05%; 3.899 dòng quy cách được tách; "hộp" không ghi quy cách không quy đổi được — `docs/report_facts.md` mục "Chất lượng chuẩn hóa" (23/11).
- Xuất xứ ghi tự do (quốc gia, thương hiệu + quốc gia, mô tả dài); độ phủ 81,75% (23/11); `extracted_single` (151.449 dòng) là suy luận cấu trúc chưa kiểm — `docs/report_facts.md` mục "Chất lượng chuẩn hóa".
- Hai hệ mã tỉnh: 65 mã 3 chữ số (719.123 dòng) và 34 mã 2 chữ số (282.166 dòng) — `docs/gold_design.md` dòng 78 (Silver 08/11); ánh xạ sang 34 tỉnh mới theo NQ 202/2025/QH15 — `docs/learning.md` dòng 394.
- Giá lạ: 10 dòng giá trị lớn nhất chiếm 88,64% tổng `gia_tri_uoc_tinh`, cả 10 dòng thuộc TBMT `IB2300386139` (09/2024); dòng đầu 1.500.000 × 1.138.500.000 đ chiếm 75,64% — `reports/tong_quan/REPORT.md` mục T0 (chủ dự án chưa quyết định loại hay giữ).
- 3 dòng `gia_tri_uoc_tinh` vượt ngưỡng System.Decimal (~7,92e13 ở scale 15) khi nạp Power BI — `reports/powerbi_check/REPORT.md` mục A1; `docs/progress.md` dòng 80.
- Nguồn thay đổi ngược: so với lần kéo trước, 2.371 id biến mất, 10 chunk cũ đổi số dòng, 31.117 id mới (Bronze 187 file / 1.030.452 dòng) — `reports/silver_rerun_prep/REPORT.md`; đăng muộn 09–16/11: 6.389 → 6.784 dòng — `reports/run_pipeline/REPORT.md` dòng 11.
- Nhiều mã trong một ô model: 21,19% dòng identified có model dạng danh sách/khoảng (heuristic rộng) (`docs/report_facts.md` mục "Độ gắt"); 10,19% theo định nghĩa "ô model chứa nhiều mã" (`docs/nhu_cau_nguoi_dung.md` mục 6). Hai định nghĩa khác nhau — chọn một và ghi định nghĩa.
- Chưa có trường nhóm TBYT 1–6 hay phân loại A/B/C/D ở Bronze; `chungLoai` (3,05% khác rỗng) phần lớn là rác — `reports/hospital_orientation/REPORT.md` mục 2.

**Hình/bảng đề xuất**
- Hình 1.5. "Tỷ lệ dòng định danh theo năm đăng" (4 cột 2023–2026, nguồn report_facts).
- Hình 1.6. "Số dòng và tỷ lệ thiếu hãng+model theo tháng" (đường; vùng 08/2023–01/2024 tô đậm) — dữ liệu từ `reports/identity_missing/REPORT.md`.
- Bảng 1.8. "Khó khăn của dữ liệu nguồn → ví dụ thật → số đo → xử lý ở tầng nào" (mở đầu cho bảng ở chương 3).
- Bảng 1.9. "Ví dụ cách ghi: hãng KR 76 cách ghi → 3 khóa" (4–5 dòng ví dụ từ `docs/report_facts.md`).

**Trích dẫn:** TL10, TL11, TL12.

---

## 1.8 Phát biểu bài toán

**Ý chính**
- Đầu vào: kết quả trúng thầu TBYT công khai; một mặt hàng cần tra (loại hàng hoặc sản phẩm) và đơn vị gốc.
- Đầu ra: P25, trung vị, P75 của đơn giá theo đơn vị gốc trong cửa sổ 12 tháng (mở rộng 24, 36), kèm danh sách từng lần trúng có mã TBMT và cờ độ tin cậy.
- Ràng buộc: không trộn đơn vị, không tự sửa giá, chỉ đề xuất hàng tương tự để người dùng xác nhận.

**Đoạn phát biểu bằng lời (dùng nguyên văn được)**

> Cho tập các dòng kết quả trúng thầu thiết bị, vật tư y tế đã công khai (tên hàng, đơn vị tính, số lượng, đơn giá, ngày đăng, mã thông báo mời thầu, đơn vị mua, nhà thầu trúng), và một mặt hàng cần tra xác định bằng loại hàng hoặc sản phẩm cùng một đơn vị gốc. Hệ thống trả về ba phân vị P25, trung vị, P75 của đơn giá theo đơn vị gốc trên các lần mua hợp lệ trong 12 tháng tính đến ngày mốc dữ liệu, mở rộng lên 24 rồi 36 tháng khi có ít hơn ba lần mua và ghi rõ cửa sổ đã dùng, kèm danh sách từng lần trúng có mã thông báo mời thầu. Hệ thống không cộng giá khác đơn vị gốc, không tự sửa giá nguồn và chỉ đề xuất hàng tương tự để người dùng xác nhận.

- Đối chiếu với cài đặt: `sql/gold/03_loai_hang.sql` — dòng sạch = `price_flag = 'none'`, có `base_unit` và `gia_don_vi_goc > 0` (dòng 4, 22); ngày mốc = `MAX(ngay)` (dòng 10); cửa sổ `CASE WHEN n12 >= 3 THEN 12 WHEN n24 >= 3 THEN 24 ELSE 36` theo từng cặp (loại hàng, đơn vị gốc) (dòng 40); `percentile_cont` 0,25/0,5/0,75 (dòng 48–50); đủ dữ liệu khi `COUNT(*) >= 3` (dòng 53).
- Quy ước đo cửa sổ trong SQL: `ngay >= ngay_moc - INTERVAL 'w months'` (dòng 15–16), tức đầu mút trái đóng; công thức bên dưới phải khớp.
- Ngưỡng nhãn báo giá: ≥ 10 lần hoặc ≤ 0,1 lần trung vị là đỏ; dưới 3 kết quả là xám — `docs/project_context.md` (dòng 2026-11-23); `docs/nhu_cau_nguoi_dung.md` mục 7 ("Nhãn báo giá"). Ngưỡng cờ giá ở Gold: `price_outlier` khi giá/trung vị ≥ 10 hoặc ≤ 0,1 — `docs/project_context.md` (dòng 2026-10-31).
- Bộ chỉ số ở Power BI dùng `PERCENTILEX.INC`/`PERCENTILE.INC` (`docs/powerbi_guide.md` dòng 31; xem mục 2.4); SQL đối chiếu độc lập dùng `percentile_cont` (`reports/powerbi_check/dap_an*.sql`) và 60 phép so KHỚP (`docs/progress.md` dòng 43). Nội suy tuyến tính của hai hàm là kiến thức chung, repo không dẫn nguồn riêng. Công thức dưới đây chỉ định nghĩa, không phụ thuộc cài đặt.

**Công thức chọn cửa sổ (LaTeX, chuyển thẳng sang báo cáo)**

Ký hiệu: $T$ là ngày mốc dữ liệu; $L$ loại hàng (hoặc sản phẩm); $u$ đơn vị gốc; $R_{L,u}$ tập các lần trúng hợp lệ (dòng sạch) của $L$ theo $u$, mỗi phần tử $r$ có ngày đăng $t_r$ và đơn giá quy đổi $p_r$.

```latex
S_w(L,u) = \{\, r \in R_{L,u} \;:\; T - w\ \text{tháng} \le t_r \le T \,\}, \qquad w \in \{12,\,24,\,36\}

w^{*}(L,u) =
\begin{cases}
12 & \text{nếu } |S_{12}(L,u)| \ge 3,\\
24 & \text{nếu } |S_{12}(L,u)| < 3 \le |S_{24}(L,u)|,\\
36 & \text{trong các trường hợp còn lại,}
\end{cases}

\text{Kết quả}(L,u) = \bigl(Q_{0{,}25},\; Q_{0{,}5},\; Q_{0{,}75}\bigr)\bigl(\{p_r : r \in S_{w^{*}}(L,u)\}\bigr)
```

- Khi $|S_{36}(L,u)| < 3$: nhãn "chưa đủ dữ liệu" (`du_lieu_du = false`), vẫn liệt kê các lần trúng.
- $Q_q$ là phân vị mức $q$ nội suy tuyến tính (cùng quy ước `percentile_cont` ở SQL và `PERCENTILE.INC` ở DAX).
- Lưu ý: cửa sổ tính theo ngày mốc dữ liệu, không theo ngày hôm nay — `docs/gold_design.md` (mục Các bảng chiều, đoạn `v_tra_cuu_loai_hang`).

**Hình/bảng đề xuất**
- Hình 1.7. "Phát biểu bài toán: đầu vào – xử lý – đầu ra" (3 hộp; ghi ràng buộc dưới hộp giữa).
- Hình 1.8. "Cửa sổ 12/24/36 tháng: ví dụ một loại hàng ít dữ liệu" — chọn 1 loại hàng từ `reports/kich_ban_kiem_thu/kiem_thu_20_ketqua.csv` có cửa sổ mở rộng (chủ dự án chọn mặt hàng; số cửa sổ là cột tương ứng trong file).

**Trích dẫn:** TL02, TL03 (cơ sở cửa sổ 12 tháng).

---

## Việc cần chủ dự án quyết định ở chương 1

1. TBMT `IB2300386139` chiếm 88,64% giá trị ước tính: loại hay giữ khi nêu số liên quan giá trị (`reports/tong_quan/REPORT.md`).
2. Quy trình 7 bước là tổng hợp của chủ dự án; chọn cách ghi cho đúng (1.2).
3. Chọn một số nhà thầu, một số nhóm hàng (51/53 hay 55/58) và ghi mốc (1.5, Mở đầu).
4. Đọc nội dung 14/VBHN-BYT và NĐ 98/2021 nếu muốn dẫn điều khoản; hiện không có nguồn trong docs.
