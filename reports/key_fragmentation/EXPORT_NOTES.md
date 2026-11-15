# Ghi chú xuất dữ liệu hãng/sản phẩm

Nguồn: Silver run `20261031_222552_210629` (1.001.706 dòng; identified 642.858). Script `export_manufacturer_samples.py`, seed 20261112. Chỉ xuất dữ liệu, không đề xuất sửa quy tắc.

## 1. manufacturer_top.csv

3.000 `manufacturer_raw` nhiều dòng nhất, tính trên dòng có `manufacturer_raw` không rỗng (700.176 dòng, 59.642 giá trị khác nhau; 3.000 giá trị đầu chiếm 511.700 dòng). `manufacturer_key/status/rule` lấy giá trị phổ biến nhất (mode) của giá trị đó; 0 giá trị raw có hơn một key hoặc rule (cùng raw nhưng key phụ thuộc ngữ cảnh khác). `so_model_loose` = số `model_loose` khác nhau (bỏ NULL) trên mọi dòng của raw đó.

## 2. manufacturer_patterns.csv và manufacturer_patterns_summary.csv

Mỗi kiểu: 100 giá trị `manufacturer_raw` nhiều dòng nhất + 50 giá trị ngẫu nhiên (`random.Random(20261112)`, lấy từ phần còn lại, không trùng top 100). Đơn vị đếm: giá trị `manufacturer_raw` khác nhau; `so_dong` = số dòng Silver của giá trị đó; `manufacturer_key/status` = mode. Tổng dòng và dòng identified của từng kiểu ở `manufacturer_patterns_summary.csv`; kiểu có thể chồng lấn (một giá trị thuộc nhiều kiểu), nên không cộng các kiểu.

Định nghĩa dùng (regex trên chữ thường, heuristic, chưa soát tay):
- a: có `1.`/`1)` rồi `2.`/`2)` sau đó, mỗi số đứng sau đầu chuỗi/khoảng trắng/dấu `:;,` và theo sau là chữ.
- b: khớp ≥2 trong 14 nhãn: `hãng sản xuất`, `nhà sản xuất`, `hãng sở hữu`, `chủ sở hữu`, `nước sản xuất`, `nước chủ sở hữu`, `hãng chủ sở hữu`, `xuất xứ`, `manufacturer`, `owner`, `country of origin`, `made in`, `nước`, `hãng` (nhãn `nước`/`hãng` chỉ tính khi có dấu `:` ngay sau).
- c: tiếng Anh: số nhà rồi (≤4 từ) rồi ave/avenue/street/st/road/rd/building/bldg/blvd/boulevard/floor/lane/drive/district; tiếng Việt: từ đường/phố (không tính 'thành phố')/quận/phường/huyện/tầng có chữ số trong khoảng 25 ký tự trước hoặc 15 ký tự sau. Không tính 'số <chữ số>' (trùng 'Mẫu số 21') và từ đơn lẻ như tên công ty 'Tuệ Hải Đường'. Heuristic còn nhiễu (vd 'Van chặn đường ống D28' là đường ống, không phải địa chỉ).
- d: `manufacturer_key` toàn chữ số hoặc dài <3 ký tự (key không NULL).
- e: từ đầu của `manufacturer_key` có ≥5 `manufacturer_key` khác nhau trên toàn Silver (710 từ đầu thỏa); tính trên dòng có key thuộc các từ đầu đó.

## 3. product_split.csv

Giai đoạn `published_date` ≥ 2024-10-01 (630.485 dòng). 100 `equipment_name` nhiều dòng nhất (hạ chữ thường, gộp khoảng trắng; đúng chuỗi, chưa gộp biến thể; xếp theo mọi dòng trong giai đoạn, không chỉ identified). Mỗi tên liệt kê các `comparison_key` của dòng identified thuộc tên đó trong giai đoạn: tổng 9.629 dòng CSV, 9.064 key khác nhau. `so_dong_cua_key_trong_ten` chỉ đếm dòng của key nằm trong tên đó và giai đoạn đó (key có thể có thêm dòng ở tên khác hoặc trước 2024-10). `*_pho_bien` = mode trong cùng phạm vi.

## 4. random_identified.csv

500 dòng identified chọn theo `hash(source_id || '20261112')` nhỏ nhất (cố định, lặp lại được); lấy từ toàn kỳ (2024-01-17 đến 2026-10-17).
