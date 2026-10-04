# Phân tích EGP v2.1
991,276 dòng; 25,245 mã thông báo; ngày quyết định 2023-01-17 → 2026-10-02.

## Độ phủ giá và ảnh hưởng của lựa chọn trường
- Bằng chứng: 387,703/991,276 dòng có giá bid; 989,718 dòng có giá được chọn; 602,015 dòng dùng donGia bổ sung; 0 dòng hai giá mâu thuẫn bị loại khỏi phân tích giá.
- Ý nghĩa: Độ phủ thấp hoặc lệch theo năm có thể làm sai so sánh giá trị và xếp hạng nhà cung cấp.
- Việc tiếp theo: Đọc 07, 08, 15 và 25; xác minh cùng nghĩa/VAT/tiền tệ trước khi dùng tổng fallback làm KPI.
- Mức kết luận: Đếm dữ liệu thực; ý nghĩa tiền tệ chưa xác minh

## Khả năng so sánh sản phẩm
- Bằng chứng: A nghiêm ngặt: 21 nhóm; B cùng cấu hình: 132; C ứng viên: 7,913.
- Ý nghĩa: Nhóm C mở rộng phạm vi khám phá nhưng chưa xác nhận tương đương kỹ thuật. Các tầng chồng lấp, không cộng số nhóm.
- Việc tiếp theo: Đọc 30, 37, 39 và 39b; duyệt danh mục sản phẩm chuẩn trước khi công bố chênh lệch giá.
- Mức kết luận: Phân tầng bằng chứng

## Ưu tiên rà soát giá trong nhóm A
- Bằng chứng: cồn 70 độ — model đồng sen: max/min 1.10 lần; 5 thông báo, 5 bên mua.
- Ý nghĩa: Đây là khoảng giá quan sát của nhóm khớp nghiêm ngặt; chưa chứng minh bên nào mua đắt.
- Việc tiếp theo: Đối chiếu VAT, gói giao hàng, đóng gói và lịch mua; không suy ra tiết kiệm từ max/min.
- Mức kết luận: Nhóm A, cần kiểm chứng hồ sơ

## Sàng lọc phụ thuộc nhà cung cấp theo bên mua–năm
- Bằng chứng: 39/1,317 nhóm bên mua–năm–tiền tệ đủ ≥5 thông báo và coverage giá ≥80% có top1 ≥80%.
- Ý nghĩa: Gợi ý nơi cần kiểm tra khả năng thay thế nguồn cung; có thể phản ánh chuyên môn hóa chứ không phải độc quyền.
- Việc tiếp theo: Bảng 26 và 27: so độ ổn định theo năm/nguồn giá, sau đó ghép tiến độ hợp đồng.
- Mức kết luận: Thăm dò; ngưỡng sàng lọc không phải chuẩn pháp lý

## Xuất xứ cần chuẩn hóa có kiểm soát
- Bằng chứng: {"composite_candidate": 101442, "exact_alias": 594491, "missing": 341, "multiple_countries": 3913, "unresolved": 291089}
- Ý nghĩa: Trường xuất xứ trộn tên hãng/nước có thể làm sai tỷ trọng theo quốc gia.
- Việc tiếp theo: Duyệt bảng 17, giữ nhóm unresolved; không xem mọi nhãn ngoài Việt Nam là nhập khẩu.
- Mức kết luận: Exact alias khác với composite candidate

## Chưa đủ cơ sở đếm nhà thầu thực tế
- Bằng chứng: 627,378/991,276 dòng có giá trị số nhà thầu không nguyên.
- Ý nghĩa: Có thể là chỉ số tổng hợp; không tự làm tròn thành số người dự thầu.
- Việc tiếp theo: Xác minh định nghĩa trường trước khi dùng mô-đun cạnh tranh.
- Mức kết luận: Giới hạn dữ liệu

## Chưa có kết quả thực hiện hợp đồng
- Bằng chứng: Chưa truyền --contracts.
- Ý nghĩa: Không thể suy ra giao hàng đúng hạn từ dữ liệu dòng hàng hiện tại.
- Việc tiếp theo: Bổ sung JSONL hợp đồng để đo coverage nối trước, rồi đánh giá tiến độ.
- Mức kết luận: Chưa có dữ liệu

## Giới hạn
- Chạy tiếp từ v2 không có checkpoint nhập liệu: không khôi phục được giới hạn dòng ban đầu, profile trường gốc và thống kê parse/trùng đầu vào. Các bảng phân tích được tính trên toàn bộ dòng hiện có trong SQLite, không khẳng định là toàn bộ JSONL.
- Đây là khám phá dữ liệu crawl, không chứng minh full coverage hoặc kết luận nhân quả/gian lận.
- V2: fallback donGia là kịch bản thăm dò. Mặc định nhóm so sánh giá tách price_family; --confirm-price-equivalence chỉ dùng sau xác minh.
- Mọi value_proxy là giá chọn × lượng dương, không mặc định VND/thanh toán/giá hợp đồng. Tổng và tỷ trọng kết hợp hai nguồn giá cần đọc bảng độ nhạy.
- Tầng A/B/C chồng lấp. C khác cấu hình chỉ để rà soát, không định lượng tiết kiệm hay kết luận mua đắt.
- chungLoai chỉ được lưu nguyên trạng, không tự coi là danh mục. Bảng category trống là thiếu nguồn phân loại, không phải lỗi chạy.
- Các bảng xuất từ SQLite đầy đủ trên máy. Gói gửi lại ghi rõ số dòng đầy đủ và số dòng trích; top không phải mẫu ngẫu nhiên.
- Danh mục tổ chức hiện tại không tự đại diện cho địa chỉ/trạng thái lịch sử. effRoleDate không phải ngày thành lập.
- Hợp đồng chọn ứng viên mới nhất theo contractVersion/version/publicDate/updatedDate; chưa giải mã trạng thái nên KPI tiến độ là provisional.
- Một hợp đồng đếm một lần; thiết bị và hợp đồng tổng hợp riêng. Không nhân giá trị dòng hàng khi một thông báo có nhiều hợp đồng.
- Tháng biên hoặc năm chưa đủ không so trực tiếp với toàn kỳ; coverage và cơ cấu mua ảnh hưởng biến động.

## Các bảng đầy đủ trên máy
- 01_field_coverage.csv: Độ phủ trường chuẩn hóa (26 dòng). Đếm trên dòng sau loại ID trùng và loại toàn bộ ID có nội dung mâu thuẫn.
- 02_conflicting_ids.csv: ID có nhiều nội dung: loại khỏi phân tích (0 dòng). 
- 03_numeric_quality.csv: Giá, lượng, số nhà thầu và ngày bất thường (9 dòng). 
- 04_bidders_raw.csv: Phân bố nguyên trạng trường số nhà thầu (2,771 dòng). Chưa coi trường này là số nhà thầu thực tế. Một thông báo có thể xuất hiện ở nhiều giá trị.
- 05_price_field_comparison.csv: Đối chiếu donGiaDuThau với donGia (2 dòng). Không dùng chênh lệch hai đơn giá này để tính tiết kiệm so với giá gói.
- 06_possible_duplicate_business_rows.csv: Dòng giống nội dung nghiệp vụ nhưng khác ID (5,000 dòng). Chỉ gợi ý rà soát; không tự xóa vì có thể là các lô khác nhau. Kết quả tối đa 5.000 nhóm.
- 07_price_sources.csv: Giá chọn, nguồn giá và mâu thuẫn theo năm (11 dòng). Fallback là kịch bản thăm dò. Hai giá mâu thuẫn loại khỏi tính giá trị; vẫn giữ dòng và giá gốc trong SQLite.
- 08_year_coverage.csv: Độ phủ giá theo năm: trước và sau bổ sung (4 dòng). 
- 09_price_conflicts.csv: Hai giá không bằng nhau: cần xác minh (0 dòng). 
- 10_buyer.csv: 10_buyer (1,888 dòng). Bảng đã hoàn tất trước khi chạy tiếp.
- 10_category.csv: 10_category (1 dòng). Bảng đã hoàn tất trước khi chạy tiếp.
- 10_currency.csv: 10_currency (1 dòng). Bảng đã hoàn tất trước khi chạy tiếp.
- 10_method.csv: 10_method (4 dòng). Bảng đã hoàn tất trước khi chạy tiếp.
- 10_month.csv: 10_month (46 dòng). Bảng đã hoàn tất trước khi chạy tiếp.
- 10_origin.csv: 10_origin (174,978 dòng). Bảng đã hoàn tất trước khi chạy tiếp.
- 10_province.csv: 10_province (78 dòng). Bảng đã hoàn tất trước khi chạy tiếp.
- 10_supplier.csv: 10_supplier (2,700 dòng). Bảng đã hoàn tất trước khi chạy tiếp.
- 11_identity_dictionary.csv: Tra mã bên mua và nhà cung cấp (7,164 dòng). Liên danh được giữ nguyên một nhóm, không nhân giá trị cho từng thành viên. Mã được ưu tiên hơn tên.
- 12_origin_class.csv: Xuất xứ Việt Nam và các nhãn còn lại (3 dòng). Không gộp mọi nhãn còn lại thành nhập khẩu: có nhãn nhiều nước và văn bản không chuẩn.
- 13_month_yoy.csv: Biến động theo cùng tháng năm trước (46 dòng). Tháng biên có thể chưa đủ; thay đổi còn do phạm vi crawl/cơ cấu sản phẩm. Không gọi là tăng trưởng thị trường.
- 14_publish_lag.csv: Độ trễ từ ngày quyết định đến ngày đăng (108 dòng). Đơn vị đếm là dòng hàng, không phải quyết định độc lập; không diễn giải thành vi phạm pháp lý.
- 15_month_source_coverage.csv: Theo tháng và nguồn giá: phát hiện đứt gãy dữ liệu (111 dòng). Đọc cùng bảng 13. Không coi thay đổi coverage/cơ cấu nguồn là tăng trưởng thị trường.
- 16_country_cleaning.csv: Chuẩn hóa xuất xứ bảo thủ và độ tin cậy (286 dòng). Chỉ exact_alias khớp nguyên nhãn quốc gia. composite_candidate chưa được xác minh. unresolved không đồng nghĩa nước ngoài.
- 17_origin_dictionary.csv: Từ điển nhãn xuất xứ cần rà soát (174,978 dòng). 
- 18_raw_type_audit.csv: chungLoai nguyên trạng: không phải danh mục chuẩn (18,155 dòng). 
- 20_buyer_supplier.csv: Giá trị quan sát giữa bên mua và nhóm nhà cung cấp (49,476 dòng). Mẫu số chỉ gồm dòng có đủ bên mua, nhà cung cấp và giá trị; xem coverage để đánh giá thiếu hụt.
- 21_buyer_concentration.csv: Phụ thuộc nhà cung cấp theo bên mua (1,661 dòng). HHI mô tả cơ cấu quan sát, chưa phải kết luận độc quyền; phân biệt chuyên môn hóa mua sắm và phụ thuộc.
- 22_category_concentration.csv: Tập trung theo danh mục, năm và tiền tệ (0 dòng). Chỉ chạy với danh mục có trong nguồn; không tự phân loại tên thiết bị bằng từ khóa thiếu kiểm chứng.
- 23_repeat_relationships.csv: Quan hệ bên mua–nhà cung cấp qua nhiều kỳ (10,765 dòng). Nhà cung cấp lặp lại có thể do năng lực/chuyên môn; không phải bằng chứng thông thầu.
- 24_entity_value_coverage.csv: Độ phủ giá trị và danh tính theo bên mua (1,888 dòng). 
- 25_supplier_price_sensitivity.csv: Độ nhạy thứ hạng nhà cung cấp khi bổ sung donGia (2,699 dòng). So sánh hai kịch bản trên cùng tập dữ liệu; combined không khẳng định hai trường đồng nghĩa. Nhà cung cấp không có giá bid không có bid_rank.
- 26_dependence_year.csv: Phụ thuộc theo năm, kèm số thông báo và độ phủ (4,866 dòng). Năm quyết định, không phải năm thanh toán. Tỷ trọng trong phần có đủ danh tính và giá trị. >=5 thông báo và coverage >=80% chỉ là ngưỡng sàng lọc.
- 27_source_specific_concentration.csv: Mức tập trung tách riêng nguồn giá (5,723 dòng). 
- 30_price_dispersion.csv: Phân tán giá trong nhóm hàng tương đồng cùng quý (21 dòng). Mỗi thông báo chỉ góp một mức giá. Trung vị thông báo, không phải trung vị dòng. Phân vị dùng floor((n-1)*p)+1. Nhóm ít quan sát cần thận trọng.
- 31_price_outliers.csv: Giá cao hơn nhóm so sánh: danh sách rà soát (0 dòng). Cờ kiểm tra, không phải phát hiện sai phạm. Ngưỡng IQR và >20% chỉ là tham số sàng lọc.
- 32_benchmark_scenarios.csv: Kịch bản giá tham chiếu ngoài bên mua đang xét (117 dòng). Kịch bản mô tả dùng giá bình quân thông báo của CÁC BÊN MUA KHÁC, không phải tiết kiệm khả thi. Chưa kiểm soát thuế, tiền tệ thiếu, điều kiện giao hàng và quy mô. Không cộng toàn bảng thành cam kết tiết kiệm.
- 33_price_volume.csv: Giá và quy mô đặt mua trong cùng nhóm (117 dòng). Dùng để kiểm tra giả thuyết chiết khấu theo lượng; không hồi quy gộp các sản phẩm khác nhau.
- 34_strict_product_time.csv: Biến động giá cùng sản phẩm giữa các quý (21 dòng). Kỳ trước là quý quan sát gần nhất, có thể không liền kề. Không coi là chỉ số lạm phát giá thị trường.
- 35_normalization_candidates.csv: Cùng mã/hãng/đơn vị nhưng khác tên hoặc cấu hình (82,993 dòng). Ứng viên chuẩn hóa để mở rộng độ phủ so sánh. Cùng mã chưa bảo đảm cùng quy cách; không tự gộp giá.
- 36_price_volume_correlation.csv: Tương quan log(giá) và log(lượng) trong nhóm (0 dòng). Ít nhất 10 thông báo trong cùng sản phẩm–quý. Tương quan âm gợi ý kiểm tra chiết khấu theo lượng, không chứng minh tác động nhân quả; không có hiệu chỉnh đa kiểm định.
- 37_peer_tiers.csv: So sánh theo tầng bằng chứng (8,045 dòng). B: khác tên nhưng cùng cấu hình chuẩn hóa nhẹ. C: chưa bảo đảm tương đương cấu hình/đóng gói, tuyệt đối không gọi khoảng giá là mua đắt hay tiền tiết kiệm. Mỗi thông báo một giá, cùng quý và cùng price_family.
- 40_package_measure_audit.csv: Kiểm tra cấp thông báo: không cộng giá gói lặp theo dòng (25,245 dòng). Một maTbmt không bảo đảm là một hợp đồng/lô. Nhiều quyết định hoặc nhiều bên mua bị loại khỏi mô-đun chỉ tiêu cấp gói.
- 37b_candidate_groups.csv: Nhóm C cần duyệt quy cách: danh sách riêng (7,913 dòng). Chỉ là ứng viên. Xem các biến thể cấu hình trong 39b; không suy ra tiết kiệm từ khoảng giá nhóm C.
- 38_peer_exclusions.csv: Độ phủ và loại trừ trong từng tầng (2 dòng). Cả A/B/C vẫn có thể bỏ sót nhóm quan trọng. Không có outlier không chứng minh thị trường đồng nhất giá.
- 39_review_rows.csv: Chi tiết quan sát trong nhóm B/C đủ ngưỡng (59,353 dòng). Tên/cấu hình là một dòng ví dụ. Bảng 39b chứa mọi biến thể để rà soát, không tự chấp nhận nhóm C.
- 39b_review_variants.csv: Các biến thể sản phẩm trong nhóm C (58,953 dòng). 
- 39c_model_risks.csv: Mã model dạng dải/wildcard không được tự gộp (11,724 dòng). 