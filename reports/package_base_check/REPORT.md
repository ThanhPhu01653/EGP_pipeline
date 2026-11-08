# Kiểm chứng giả định quy đổi quy cách — Silver run 20261031_112520_812384

Chỉ đọc. Script `package_base_check.py`; số liệu trong `summary.json`, `groups_all.csv` (toàn bộ nhóm), `sample_20_groups.csv`, `distribution_ratio*.csv`.

## Phương pháp
- Dòng `unit_status = package_parsed`: 3.641; dùng được (có `manufacturer_key`, `model_match_key`, `unit_price > 0`): 2.141.
- Nhóm quy cách = (manufacturer_key, model_match_key, package_unit, package_content_amount, package_content_unit): 1.805 nhóm.
- Ghép với dòng "đơn vị nội dung" cùng hãng + model có `unit_standard` đúng bằng content_unit và `unit_status` ∈ {accepted, mapped}, giá > 0. Tỷ lệ = trung vị giá dòng quy cách / trung vị giá dòng đơn vị nội dung; "tỷ lệ/amount" = tỷ lệ chia package_content_amount.
- Kỳ vọng: tỷ lệ/amount ≈ 1 nếu donGia là giá cả bao (hộp/chai); tỷ lệ ≈ 1 (tức tỷ lệ/amount ≈ 1/amount) nếu donGia dòng quy cách thực ra là giá một đơn vị nội dung.

## Kết quả
- **893 nhóm** có cả hai phía (850 cặp hãng–model).
- Tỷ lệ/amount: trung vị **1,00** (p25 0,96; p75 1,05). 782/893 nhóm (87,6%) nằm trong 0,7–1,43; 94 nhóm khác lệch kiểu khác; chỉ 12 nhóm phù hợp mô hình "giá một đơn vị nội dung" (tỷ lệ ≈ 1; một số trong đó có amount nhỏ nên hai mô hình khó phân biệt). Phân bố: `distribution_ratio_over_amount.csv` (<0,01: 4; 0,01–0,1: 6; 0,1–0,5: 18; 0,5–0,7: 32; 0,7–1,43: 782; 1,43–2: 37; 2–10: 10; ≥100: 4).
- Theo đơn vị nội dung (số nhóm; trung vị tỷ lệ/amount): test 217 (1,000; 211 nhóm ≈ 1), ml 279 (1,00), lít 177 (1,00), cái 133 (1,00), g 31 (1,04), miếng 23 (0,90), kg 14 (1,00), đĩa 10, lọ 6, đôi 2, viên 1.
- Nhóm chắc hơn (≥ 3 dòng mỗi phía): 49 nhóm, **cả 49 nhóm** có tỷ lệ/amount trong 0,7–1,43 (trung vị 1,00).
- 20 nhóm mẫu (seed 20261031, chọn trong 49 nhóm trên): `sample_20_groups.csv` (hãng, model, đơn vị, amount, hai trung vị, tỷ lệ). Ví dụ: `lavitec|mf238050`, can 5 lít, 693.000 vs 143.325 → tỷ lệ 4,84, /amount 0,97; `nam khoa|mi005st`, chai 500 ml, 1.368.000 vs 2.800 → 488,6, /amount 0,98.

## Quan sát
- Dữ liệu ủng hộ giả định donGia của dòng quy cách là **giá cả bao**: giá một đơn vị nội dung suy ra = donGia / amount thì sát giá của dòng đơn vị nội dung (đặc biệt "test": 211/217 nhóm). Do đó chia donGia cho amount sẽ đưa dòng quy cách về cùng cơ sở với dòng "test"/"ml".
- Giới hạn: chỉ đo 893/1.805 nhóm quy cách (nhóm không có dòng đơn vị nội dung cùng hãng+model thì không kiểm được); trung vị theo ít dòng ở nhiều nhóm; chưa gộp ml với lít, g với kg khi ghép (chỉ đúng content_unit); 94 nhóm lệch cần xem tay (`groups_all.csv`, cột phân loại) — có thể do model dùng chung, khác dung tích thực hay lỗi nhập.
- ml~lít và g~kg: đã có trong `reports/rules_tuning_v1/sim/REPORT_AB.md` (U7): ml~lít 845 nhóm, tỷ lệ giá trung vị 0,0010 (0,0010–0,0011); g~kg 95 nhóm, 0,0010 (0,0009–0,0012) — khớp hệ số quy đổi 1000, nên cần quy đổi theo hệ số nếu muốn so sánh. Không đo lại ở đây.
- Không đề xuất sửa config.
