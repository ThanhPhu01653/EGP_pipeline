<!-- Bản xuất từ Claude Doc "Nhu cầu người dùng" (rev 23, xuất 01/12/2026) để công cụ AI đọc được trong repo. Cập nhật sau 23/11: trang "Rà danh mục cần mua" và công cụ rà báo giá ĐÃ BỎ (29/11); rà nhiều mặt hàng một lượt làm bằng bảng chọn nhiều loại hàng ở trang 1 Power BI. Bản gốc: https://claude.ai/artifact/G9KHHyBJRuvWcqPZxUAVXn -->


# Nhu cầu người dùng: tra cứu giá trúng thầu TBYT cho bệnh viện

2026-11-23 · @Phú Thanh

## 1. Mục đích và phạm vi

Hệ thống phục vụ **cán bộ mua sắm ở bệnh viện công khi lập giá gói thầu** hóa chất, vật tư và thiết bị y tế. Nó trả lời câu hỏi: "hàng tương tự đã trúng thầu giá bao nhiêu trong 12 tháng qua, ở đâu, của hãng nào", và xuất được danh sách có nguồn để đính kèm hồ sơ.

- **Lý do viết:** buổi gặp giảng viên ngày 17/11/2026 yêu cầu tìm hiểu kỹ nghiệp vụ, tra được theo danh mục chứ không chỉ theo tên, và chỉ làm biểu đồ có ý nghĩa với bệnh viện.
- **Dữ liệu:** kết quả lựa chọn nhà thầu tab thiết bị y tế trên Hệ thống mạng đấu thầu quốc gia, từ 01/2023 đến 22/11/2026, 1.030.452 dòng (lần kéo ngày 23/11/2026). Không có thuốc.
- **Phương pháp:** chưa phỏng vấn trực tiếp người dùng. Nhu cầu được suy ra từ văn bản pháp luật, 50 dòng yêu cầu báo giá thật và bài viết của người làm nghề; mục 8 kiểm chứng lại bằng thử nghiệm.

## 2. Người dùng và công việc

Người dùng chính là **cán bộ phòng Vật tư – Thiết bị y tế hoặc tổ đấu thầu** của bệnh viện công. Hệ thống hỗ trợ hai công đoạn tốn công nhất: khảo sát giá và lập giá gói thầu.

| Người dùng | Họ cần gì từ hệ thống |
|---|---|
| Cán bộ mua sắm (chính) | Giá tham khảo cho từng mặt hàng trong danh mục cần mua, kèm danh sách kết quả trúng thầu có nguồn để đính kèm hồ sơ |
| Tổ thẩm định, lãnh đạo duyệt | Kiểm tra mức giá đề xuất có hợp lý so với các lần mua tương tự không |
| Khoa chuyên môn đề xuất nhu cầu | Biết mặt hàng cùng loại đang được nơi khác mua theo hãng, xuất xứ nào |

| Bước | Việc của bệnh viện | Căn cứ | Hệ thống hỗ trợ |
|---|---|---|---|
| 1 | Khoa đề xuất nhu cầu; lập danh mục cần mua, thường theo nhóm hoặc theo hệ thống máy | 14/VBHN-BYT (Phụ lục 01) | Tra theo loại hàng và danh mục |
| 2 | Khảo sát giá: đăng yêu cầu báo giá tối thiểu 10 ngày; tra kết quả trúng thầu hàng tương tự | NĐ 214/2025, Điều 18 khoản 2 | **Chính**: giá trúng thầu 12 tháng, đối chiếu báo giá |
| 3 | Lập giá gói thầu và kế hoạch lựa chọn nhà thầu, đính kèm danh sách kết quả trích xuất từ Hệ thống | NĐ 214/2025, Điều 18; TT 43/2026 (dự án đầu tư công) | **Chính**: xuất danh sách có mã thông báo mời thầu |
| 4 | Chia gói theo nhóm tiêu chuẩn kỹ thuật, chất lượng | TT 57/2025/TT-BYT (áp dụng từ 2027) | Phụ: giá theo vùng xuất xứ (xấp xỉ) |
| 5 | Mời thầu, chấm thầu, công khai kết quả | Luật Đấu thầu 2023 | Không (kết quả công khai chính là dữ liệu đầu vào) |
| 6 | Nghiệm thu: đối chiếu hàng giao với hàng trúng thầu theo ký mã hiệu, cấu hình | Hợp đồng | Ngoài phạm vi |
| 7 | Gửi BHXH bảng kê theo mã danh mục để thanh toán | 14/VBHN-BYT | Ngoài phạm vi |

## 3. Căn cứ pháp lý định hình nhu cầu

Pháp luật **cho phép và đòi hỏi** bệnh viện dùng kết quả trúng thầu hàng tương tự trong 12 tháng để lập giá gói thầu, kèm danh sách trích xuất từ Hệ thống. Đó là việc hệ thống làm nhanh và đúng hơn tra tay.

| Văn bản | Quy định liên quan | Hệ quả cho thiết kế |
|---|---|---|
| NĐ 214/2025/NĐ-CP, Điều 18 khoản 2 điểm c | Giá gói thầu có thể lập từ kết quả lựa chọn nhà thầu hàng hóa tương tự trong tối đa 12 tháng trước ngày trình; được điều chỉnh theo khối lượng hoặc giá thị trường; không có thì dùng các năm trước; hồ sơ đính kèm danh sách trích xuất từ Hệ thống | Cửa sổ mặc định 12 tháng, tự mở rộng 24/36 tháng và ghi rõ; hiện số lượng từng lần mua; xuất danh sách có mã thông báo mời thầu, ngày, đơn vị mua |
| NĐ 214/2025/NĐ-CP, Điều 18 khoản 2 điểm d | Với hóa chất, vật tư xét nghiệm, thiết bị y tế: chủ đầu tư phải đăng yêu cầu báo giá trên Hệ thống, nhà thầu có tối thiểu 10 ngày; có từ 2 báo giá trở lên thì được chọn báo giá cao nhất phù hợp | Bệnh viện có sẵn báo giá trong tay: hệ thống cần cho đối chiếu báo giá với giá trúng thầu |
| TT 43/2026/TT-BYT, Điều 5 khoản 2 điểm b (dự án đầu tư công mua thiết bị y tế) | Cũng cửa sổ 12 tháng. Đơn vị tự chịu trách nhiệm đánh giá mức độ tương tự theo: mục đích sử dụng, công nghệ, cấu hình, tính năng, thông số chủ yếu, số lượng, phạm vi cung cấp, dịch vụ kèm theo, điều kiện giao hàng; điều chỉnh về cùng mặt bằng giá (thời điểm, tỷ giá, thuế, vận chuyển...) | Hệ thống chỉ **đề xuất ứng viên tương tự**, người dùng xác nhận. Phải hiện đủ thuộc tính để họ tự đánh giá: tên, hãng, model, quy cách, số lượng, ngày, địa điểm |
| TT 57/2025/TT-BYT | Phân thiết bị y tế thành 6 nhóm theo tiêu chuẩn kỹ thuật và chất lượng; chất lượng xét theo nơi đã cho phép lưu hành (danh sách tham chiếu: Mỹ FDA, Úc, Canada, Nhật, EU, Anh, Thụy Sĩ, Trung Quốc NMPA, Hàn Quốc) | Gói thầu sẽ chia theo nhóm. Dữ liệu không có trường nhóm; xuất xứ chỉ là xấp xỉ, phải ghi rõ giới hạn này |
| 14/VBHN-BYT (TT 04/2017/TT-BYT hợp nhất) | Bệnh viện xây danh mục thiết bị y tế căn cứ Phụ lục 01 (351 mục, nhóm N01–N09); bảng kê gửi BHXH gồm mã danh mục, tên thương mại, mã hiệu, quy cách, hãng, nước, đơn vị, giá mua vào | Danh mục BHYT là một trục tra cứu cho vật tư, nhưng không phủ hóa chất xét nghiệm |
| Quy định công khai kết quả (Mẫu 4.1 hồ sơ mời thầu thiết bị y tế, Mục 31) | Với mỗi chủng loại hàng phải công khai: tên, thông số, ký mã hiệu, nhãn mác, xuất xứ, đơn giá trúng thầu | Dữ liệu dùng đúng là thông tin bắt buộc công khai; so theo hãng + model là có căn cứ |

Lưu ý: Mẫu 4.1 đã đọc căn cứ Luật Đấu thầu 2013, chỉ dùng để hiểu cấu trúc. TT 57/2025/TT-BYT (bản gốc, đã đọc): có hiệu lực từ 15/02/2026, việc phân nhóm thực hiện từ **01/01/2027** (Điều 6); nhóm xét theo **nơi đã cho phép lưu hành** và loại chứng nhận tiêu chuẩn, không theo nơi sản xuất; thiết bị sản xuất tại Việt Nam được tham gia mọi nhóm nếu đáp ứng tiêu chuẩn (Điều 3). TT 14/2023/TT-BYT về lập giá gói thầu thiết bị y tế chưa được kiểm tra hiệu lực, nên không dùng làm căn cứ.

## 4. Bằng chứng từ hồ sơ và người làm nghề

Khi xin báo giá, bệnh viện mô tả hàng **theo tên chung và yêu cầu kỹ thuật, chưa theo hãng hay model**, và nhóm hàng theo hệ thống máy. Công cụ chỉ tra được theo hãng + model sẽ trượt đúng bước này.

**50 dòng yêu cầu báo giá thật** (xuất từ mục "Giá từ Yêu cầu báo giá" trên muasamcong, hiệu lực từ 22/11/2026, 7 bệnh viện và trung tâm y tế):

- **Tên chung, đơn vị gốc:** "CHOLESTEROL" tính theo ml, "Creatinine Jaffe" theo ml, "Đầu típ 10µL có lọc tiệt trùng" theo hộp, "Giường bệnh nhân" theo cái.
- **Nhóm theo hệ thống máy:** "Hóa chất sinh phẩm sử dụng cho hệ thống tách chiết PCR (gồm 11 danh mục)", "Dây bơm nhu động phù hợp với máy MEK 6510K". Mỗi lần xin giá là một danh sách nhiều mặt hàng.
- **Yêu cầu xuất xứ theo nhóm nước:** "xuất xứ thuộc nhóm nước G7", "đạt ISO 13485 hoặc tương đương".
- **Cẩn thận khi đọc file xuất****:** các giá trông như 3 đồng/cái (khẩu trang N95) thực ra là 3.000 đồng. Excel đọc dấu chấm phân cách hàng nghìn "3.000" thành số thập phân 3; thành tiền chia khối lượng thì khớp đúng. Khi nhập danh mục từ file xuất phải tính lại đơn giá từ thành tiền.

**Hai bài viết của người làm đào tạo đấu thầu y tế (DS Vũ Nam):**

- *Phân nhóm từ 2027:* chủ đầu tư phải xác định nhóm và tài liệu chứng minh; hàng nhập khẩu và hàng trong nước có yêu cầu khác nhau. Giá tham khảo vì vậy nên tách theo nhóm nguồn gốc.
- *Nghiệm thu:* người làm nghề đối chiếu theo ký mã hiệu, model và cấu hình. Với hệ thống lớn như X-quang, nội soi, cấu hình mỗi lần mua một khác, nên một con số "giá trung vị" không có nghĩa; chỉ nên liệt kê các lần mua.

**Công cụ hiện có:**

- DauThau.info phục vụ **nhà thầu đi tìm gói thầu** (từ khóa, tỉnh, lĩnh vực, hình thức); tra kết quả và xuất Excel là gói trả phí.
- Muasamcong có tra cứu theo từ khóa, không gộp các cách viết khác nhau của cùng sản phẩm, không loại giá bất thường, không tính khoảng giá.
- **Khoảng trống của đồ án:** giá tham khảo phía bệnh viện, đã chuẩn hóa, có khoảng P25–P75, loại giá bất thường, tra được cả một danh sách cần mua.

## 5. Câu hỏi của người dùng

Bốn câu ưu tiên 1 đều phục vụ bước khảo sát và lập giá gói thầu. Mọi trang và biểu đồ ở mục 7 phải trả lời ít nhất một câu trong bảng này.

| Mã | Câu hỏi | Lúc nào hỏi | Căn cứ | Ưu tiên |
|---|---|---|---|---|
| Q1 | Loại hàng này (vd Cholesterol tính theo ml) trúng thầu khoảng bao nhiêu trong 12 tháng qua, bất kể hãng? | Khảo sát giá, trước khi chọn hãng | NĐ 214/2025 Đ.18 k2 điểm c; yêu cầu báo giá thật | 1 |
| Q2 | Đúng sản phẩm này (hãng + model + quy cách) đã được mua ở đâu, khi nào, số lượng và giá bao nhiêu? Xuất danh sách để đính kèm | Lập giá gói thầu | NĐ 214/2025 Đ.18 k2 điểm c (đính kèm danh sách) | 1 |
| Q3 | Báo giá tôi nhận được có chênh bất thường so với giá trúng thầu không? | Sau khi nhận báo giá (tối thiểu 10 ngày) | NĐ 214/2025 Đ.18 k2 điểm d | 1 |
| Q4 | Cả danh mục cần mua (vd 11 mặt hàng cho hệ thống PCR): mặt hàng nào có đủ dữ liệu tham khảo, mặt hàng nào cần rà thêm? | Lập danh mục, khảo sát giá | Yêu cầu báo giá thật; góp ý giảng viên "tra theo danh mục" | 1 |
| Q5 | Giá khác nhau thế nào theo hãng và vùng xuất xứ (để chia nhóm gói thầu)? | Chia gói, chọn yêu cầu kỹ thuật | TT 57/2025; yêu cầu "xuất xứ G7" | 2 |
| Q6 | Giá đang tăng hay giảm? Mua số lượng lớn có rẻ hơn không? | Điều chỉnh giá tham khảo | NĐ 214/2025 và TT 43/2026: điều chỉnh theo khối lượng, thời điểm | 2 |
| Q7 | Nhà thầu nào từng cung cấp mặt hàng này? | Tìm thêm nguồn báo giá | Việc cần nhiều báo giá | 2 |
| Q8 | Theo mã danh mục BHYT (Phụ lục 01), nhóm này đang được mua giá nào? | Xây danh mục, đối chiếu bảng kê BHYT | 14/VBHN-BYT | 3 |

Q1 và Q2 là hai tầng của cùng một việc: người dùng hỏi giá "gạo tẻ một ký" trước, rồi mới hỏi "gạo ST25 của hãng nào". Hệ thống hiện chỉ có tầng thứ hai.

## 6. Dữ liệu trả lời được đến đâu

Dữ liệu hiện trả lời tốt Q2 và Q7. Thiếu nhất là **tầng loại hàng** cho Q1, Q3 và Q4. Số liệu đo trên Silver 1.001.706 dòng (khảo sát ngày 23/11/2026), chưa gồm dữ liệu mới kéo.

| Câu | Dữ liệu đã có | Thiếu hoặc giới hạn | Mức đáp ứng |
|---|---|---|---|
| Q1 | Tên hàng, đơn vị gốc, nhóm hàng 20 nhóm | Chưa có tầng loại hàng (tên chung + đơn vị gốc, không có hãng); tên còn bẩn; 14,36% dòng "Chưa phân loại" sau khi áp 186 từ khóa bổ sung (Silver 23/11/2026, 1.030.452 dòng) | Một phần |
| Q2 | 642.858 dòng identified (64,2%) có hãng + model + đơn vị; cờ giá bất thường; mã thông báo mời thầu, ngày, đơn vị mua, tỉnh | 10,19% dòng identified có ô model chứa nhiều mã; dữ liệu trước khoảng 10/2024 thiếu hãng và model | Đủ |
| Q3 | Trung vị, P25–P75 theo sản phẩm | Phụ thuộc Q1: báo giá ghi tên chung nên phải khớp ở tầng loại hàng | Một phần |
| Q4 | Như Q1 và Q3 | Chưa có cách nhập cả một danh sách | Chưa |
| Q5 | 97,2% dòng identified có nước xuất xứ | Không có trường nhóm TT 57; xuất xứ là nơi sản xuất, không phải nơi cấp phép lưu hành; trong một sản phẩm gần như chỉ có một xuất xứ nên chỉ so được ở tầng loại hàng | Một phần |
| Q6 | Ngày đăng kết quả, số lượng từng lần mua | Nhiều sản phẩm có ít lần mua, xu hướng chỉ đọc được ở sản phẩm mua lặp lại | Một phần |
| Q7 | 2.712 nhà thầu trong dim_nha_thau | Không biết nhà thầu hiện còn cung cấp hay không | Đủ |
| Q8 | 351 mục Phụ lục 01 trong bhyt_phu_luc_01.csv | Chỉ gắn được nhóm N01–N09 qua từ khóa, chưa gắn mã mục; không phủ hóa chất xét nghiệm (34,8% số dòng) | Chưa |

**Giá tham khảo đáng tin ở đâu:** vật tư phòng xét nghiệm có 45,8% dòng thuộc sản phẩm có từ 10 dòng sạch trở lên. Nhóm N06 chỉ có 26,0%, máy 14,5%. Ô model nhiều mã chiếm tới 48,6% ở N06 và 46,5% ở N07 (cận trên). Vì vậy thiết bị lớn chủ yếu chỉ nên liệt kê các lần mua.

**Nguồn thay đổi ngược:** so với lần kéo trước, 2.371 mã dòng đã biến mất và 10 chunk cũ đổi số dòng. Số liệu báo cáo phải chốt theo một lần kéo cụ thể (đề xuất: lần kéo 23/11/2026).

## 7. Thiết kế trang và biểu đồ

Dashboard gồm **3 trang chính, đi theo đúng thứ tự công việc**: tra loại hàng → xem từng sản phẩm và xuất danh sách → rà cả danh mục cần mua. Mỗi thành phần ghi rõ nó trả lời câu nào.

| Trang | Thành phần | Trả lời | Dữ liệu cần thêm |
|---|---|---|---|
| 1. Tra giá theo loại hàng | Ô tìm theo tên chung + chọn đơn vị gốc; lọc nhóm hàng, tỉnh, khoảng thời gian | Q1 | Tầng loại hàng; tên sạch |
|  | Thẻ số: số lần trúng, số đơn vị mua, P25 / trung vị / P75 trong 12 tháng; tự mở rộng 24 rồi 36 tháng khi dưới 3 kết quả, ghi rõ cửa sổ đã dùng | Q1 | Có sẵn |
|  | Biểu đồ giá theo hãng và theo vùng xuất xứ: mỗi nhóm một điểm trung vị kèm vạch P25–P75 | Q5 | Vùng xuất xứ |
|  | Biểu đồ trung vị theo quý | Q6 | Có sẵn |
|  | Biểu đồ điểm: đơn giá theo số lượng mua (trục log) | Q6 | Có sẵn |
| 2. Chi tiết sản phẩm | Bảng từng lần trúng: ngày, đơn vị mua, tỉnh, nhà thầu, số lượng, đơn giá, cờ giá, mã thông báo mời thầu; xuất Excel để đính kèm hồ sơ | Q2, Q7 | Có sẵn |
|  | Thẻ số và biểu đồ giá theo thời gian của riêng sản phẩm; nhãn "chưa đủ điều kiện so giá" khi dưới 3 dòng sạch hoặc model nhiều mã | Q2 | Cờ model nhiều mã |
| Phụ. Chất lượng dữ liệu | Phân bố cờ giá, độ phủ nhóm hàng và xuất xứ, mốc dữ liệu | Minh bạch phương pháp | Có sẵn |

**Bỏ khỏi trang chính:** số dòng theo tỉnh và trung vị giá khi chưa chọn sản phẩm. Các biểu đồ này không giúp ra quyết định nào; trung vị trộn mọi sản phẩm còn gây hiểu lầm.

**Quyết định thiết kế****đã****chốt****(23/11/2026)****:**

| Quyết định | Chốt | Lý do |
|---|---|---|
| Tầng loại hàng | Khoảng 100 loại hàng phổ biến định nghĩa bằng luật (từ bắt buộc, từ loại trừ, đơn vị gốc, mức ưu tiên), duyệt tay; ngoài danh sách thì tìm tự do theo từ khóa. Mỗi sản phẩm thuộc tối đa một loại hàng; chỉ gộp giá khi đơn vị gốc khớp | Có danh mục để duyệt đúng góp ý giảng viên; luật đọc và kiểm tra được; kịp hạn 13/12 |
| Nhãn báo giá | 4 mức theo phân bố: trong P25–P75 (không tô); ngoài P25–P75 (vàng); từ 10 lần trở lên hoặc từ 0,1 lần trở xuống so với trung vị (đỏ, nghi sai số hoặc sai đơn vị); dưới 3 kết quả (xám). Luôn hiện % chênh so với trung vị | Không tìm thấy căn cứ pháp lý cho một ngưỡng % cố định; nhất quán với luật Tầng 3 |
| Vùng xuất xứ | "Nhóm nước sản xuất (tham khảo)": Việt Nam / Trung Quốc / G7 / EU ngoài G7 / Khác (Đài Loan, Hồng Kông vào Khác). Ghi chú cố định: không phải phân nhóm TT 57/2025 | Khớp cách bệnh viện viết yêu cầu; TT 57 xét theo nơi cấp phép lưu hành nên không suy ra được từ nước sản xuất |

## 8. Kịch bản thử nghiệm

Dùng **20 mặt hàng lấy từ yêu cầu báo giá thật** làm bộ đề, so tra thủ công trên muasamcong với tra bằng hệ thống. Đây là bằng chứng hệ thống có ích thay cho phỏng vấn người dùng.

1. **Chọn bộ đề:** từ 50 dòng đã xuất và bổ sung nếu cần, lấy 20 mặt hàng phủ 3 nhóm: hóa chất sinh hóa (Cholesterol, Glucose, Urea...), vật tư tiêu hao (đầu típ, ống nghiệm, găng tay), thiết bị (giường bệnh nhân, xe đẩy). Giữ nguyên tên, đơn vị, số lượng và giá báo.
2. **Tra thủ công:** với mỗi mặt hàng, tìm kết quả trúng thầu tương tự trong 12 tháng trên Hệ thống mạng đấu thầu quốc gia. Ghi thời gian, số kết quả tìm được, mức giá tham khảo rút ra.
3. **Tra bằng hệ thống:** cùng mặt hàng, qua trang 1 và trang 2 (Power BI). Ghi các chỉ số tương ứng.
4. **Đánh giá mức tương tự:** với mỗi kết quả trả về, chấm "tương tự / không" theo tiêu chí của TT 43/2026 (mục đích sử dụng, thông số chủ yếu, quy cách, phạm vi cung cấp).
5. **Tổng hợp:** một bảng 20 dòng, mỗi dòng một mặt hàng.

| Chỉ số | Cách đo |
|---|---|
| Thời gian tìm | Phút cho mỗi mặt hàng, tra tay so với hệ thống |
| Số kết quả tương tự hợp lệ | Sau bước 4 |
| Độ chính xác | Tỷ lệ kết quả hệ thống trả về được chấm "tương tự" |
| Truy lại nguồn | % kết quả có mã thông báo mời thầu mở được trên Hệ thống |
| Chênh báo giá | % chênh giữa giá báo và trung vị trúng thầu; các giá báo lệch bất thường có bị phát hiện không |

Người chấm là sinh viên đóng vai cán bộ mua sắm; báo cáo ghi rõ điều này. Câu chuyện demo mẫu: "Bệnh viện đa khoa khu vực Thuận Châu nhận báo giá Cholesterol 7.000 đồng/ml; dữ liệu trúng thầu 12 tháng cho thấy trung vị 5.270 đồng/ml; giá báo cao hơn 32,8% nhưng vẫn nằm trong khoảng P25–P75" (số từ bản nháp luật loại hàng ngày 23/11, chưa duyệt).

## 9. Ngoài phạm vi, rủi ro và hướng phát triển

Hạn đóng băng code là 13/12/2026, nên phạm vi dừng ở ba trang của mục 7 và bộ thử nghiệm ở mục 8.

| Mục | Xử lý |
|---|---|
| Thuốc | Ngoài phạm vi (nguồn là tab thiết bị y tế); hướng phát triển |
| Nạp dữ liệu "Giá từ Yêu cầu báo giá" (183.720 kết quả hóa chất, thiết bị y tế) | Hướng phát triển; hiện chỉ dùng làm bằng chứng và bộ đề thử nghiệm |
| Phân nhóm chính xác theo TT 57/2025 | Cần hồ sơ chứng nhận của từng sản phẩm, nguồn không có; chỉ hiện vùng xuất xứ xấp xỉ, ghi rõ giới hạn |
| Gắn mã mục BHYT (351 mục) | Làm nếu còn thời gian, sau tầng loại hàng; chỉ nhận khi độ chính xác trên mẫu đạt ngưỡng đã chốt trước |
| Thiết bị lớn, cấu hình phức tạp | Chỉ liệt kê các lần mua, không đưa ra một con số giá |
| Nguồn thay đổi ngược, dòng cũ biến mất | Chốt số liệu báo cáo theo lần kéo 23/11/2026; các lần chạy định kỳ sau chỉ để chứng minh vận hành |
| API có thể bị khóa sau trang đăng nhập | Giữ bản sao Bronze; giữ nhịp gọi 2 giây mỗi request |
| Chưa phỏng vấn người dùng thật | Ghi trung thực trong báo cáo; bù bằng phân tích hồ sơ thật và thử nghiệm mục 8; nhờ giảng viên giới thiệu nếu có |

## 10. Nguồn

**Văn bản pháp luật** (bản trong docs/references/ của repo, đã đọc):

- NĐ 214/2025/NĐ-CP ngày 04/08/2025, Điều 18 (giá gói thầu).
- TT 43/2026/TT-BYT ngày 31/10/2026, Điều 5 (phương pháp xác định chi phí dự án mua sắm thiết bị y tế).
- Văn bản hợp nhất 14/VBHN-BYT năm 2025 (danh mục và điều kiện thanh toán vật tư y tế BHYT).
- TT 57/2025/TT-BYT: [bản dịch LuatVietnam](https://english.luatvietnam.vn/circularno57-2025-tt-bytdateddecember312025oftheministryofhealthguidingtheclassificationofmedicalequipmentbytechnicalstandardsa-422888-doc1.html) (đã đọc phần tóm tắt công khai); [văn bản gốc trên chinhphu.vn](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/01/57-byt.pdf) (đã đọc bản gốc 57_2025_TT-BYT_687442.doc). File 57_2025_TT-BTC trong docs/references/ là thông tư của Bộ Tài chính, tải nhầm, có thể xóa.
- Mẫu số 4.1 hồ sơ mời thầu mua sắm trang thiết bị y tế (bản PDF từ DauThau.info, căn cứ Luật Đấu thầu 2013).

**Hồ sơ và tài liệu thực tế** (thư mục attach/):

- vidu.xlsx: 50 dòng "Giá từ Yêu cầu báo giá" trên muasamcong, các mã RQ2600097275, RQ2600098617, RQ2600098680, RQ2600098931, RQ2600099360, RQ2600101217, RQ2600102014.
- Hai bài viết Facebook của DS Vũ Nam: phân nhóm thiết bị y tế từ 2027; nghiệm thu thiết bị nhập khẩu.
- Hướng dẫn tra cứu thông tin đấu thầu của DauThau.info (bản PDF).

**Khảo sát trong repo:**

- reports/hospital_orientation/REPORT.md: danh mục, độ tin cậy giá theo nhóm, xuất xứ, crawler.
- reports/silver_rerun_prep/REPORT.md: tên, hãng, model nhiều mã, nhóm hàng, vùng xuất xứ; chênh lệch Bronze mới.
- RealLifeProblem_solver.docx (tài liệu dự án): 4 câu hỏi của cán bộ mua sắm và ý tưởng thử nghiệm 10–20 mặt hàng.
