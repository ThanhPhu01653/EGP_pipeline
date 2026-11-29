# Đo và mô phỏng trước khi chạy lại Silver (23/11/2026) — chỉ đọc

Số đo trên Silver run `20261115_184419_043679` (1.001.706 dòng; identified 642.858), KHÔNG phải Bronze mới. Không sửa `src/`, `config/`, `tests/`; không chạy Silver/Gold; không ghi Bronze/checkpoint. Mỗi mục có script (`tN_*.py`), báo cáo (`tN_*.md`) kèm 50 mẫu ngẫu nhiên (seed 20261123) + 30 mẫu nhiều dòng nhất trước/sau. Chạy: `PGHOST=host.docker.internal PYTHONPATH=src:reports/silver_rerun_prep .venv-docker/bin/python reports/silver_rerun_prep/<script>.py`. Mọi nhãn đúng/sai là của trợ lý AI, chưa được chủ dự án duyệt.

## 0. Bronze mới (`t0_bronze_delta_output.txt`)
Bronze 187 file / 1.030.452 dòng (id đều phân biệt); chunk cuối `2026-11-17_2026-11-24` coverage đến 2026-11-22, chưa đóng. So với Silver: 4 chunk mới (23.633 dòng), 10 chunk cũ đổi số dòng, 31.117 id mới, 2.371 id của Silver không còn trong Bronze (cổng đã bỏ/đổi khi crawl lại).

## 6. Reconcile `reconcile_20261117_103542.json`
Lượt nạp ĐẦY ĐỦ 17/11 10:35–10:38 (`mode: full`, 183/183 file, 1.001.706 dòng fact), `passed_swapped`, 22/22, RAM đỉnh 793,3 MB. Cờ giá giống lượt 15/11. `gold.v_tra_cuu_gia` có 23 cột gồm `ten_hang_hoa_dai_dien`, `model_hien_thi` (206.205 dòng, 0 NULL). Tức hai cột mới ĐÃ có trên `gold`.

## 1. Tên hiển thị (`t1_display_name_first_line.md`, `..._join_short.md`)
- Luật mô phỏng đổi tên của 3.878 dòng identified (0,60%) ở phương án "chỉ dòng đầu": dòng đầu 3.235, mã catalogue trùng model 263, `(n)` 211, `n.` 120, gạch đầu dòng 79, nháy 29.
- Hóa chất bắt đầu bằng số: 726 dòng; 244 tên dạng `1-butanol`, `0,45%`, `2.7 mm`... chỉ 2 bị đổi (cả hai là tên nhiều dòng bị cắt về dòng đầu; 0 ở phương án nối), 369 tên bắt đầu bằng số bị đổi là số thứ tự (40 tên mẫu đều đúng); lần chạy đầu luật mã catalogue từng cắt nhầm `2-Aminoethyldiphenyl borate` → `borate`, đã siết (mã phải có ≥ 4 chữ số hoặc ≥ 40% chữ số). Tiêu chí: chỉ bỏ số khi sau gạch đầu dòng, dạng `(n)`, hoặc `n.`/`n)` + khoảng trắng + chữ cái.
- **Phát hiện**: "chỉ lấy dòng đầu" làm CỤT tiêu đề bị ngắt dòng ("Thuốc thử xét nghiệm định lượng\nurea" → "Thuốc thử xét nghiệm định lượng"): 2.850/3.456 tên nhiều dòng (82%) khác nhau giữa hai phương án. Phương án nối dòng ngắn (≤ 120 ký tự, dòng sau không mở đầu bằng gạch/số thứ tự) chỉ còn 292 dòng bị cắt về dòng đầu.
- **Phát hiện**: luật "hòa → tên ngắn hơn" đổi tên đại diện của 17.417 sản phẩm (8,4%) chỉ do hòa; còn đổi do làm sạch/đếm lại: 2.043 (dòng đầu) hoặc 1.247 (nối). Nhiều ca đổi sang tên khác nghĩa ("Ống nghiệm nhựa có nắp" → "Ống nghiệm nước tiểu", "Hóa chất control huyết học mức cao" → "Testpoint High").
- Đề xuất (chủ dự án quyết): nối tiêu đề ngắn; giữ hòa theo thứ tự chữ (hoặc quy tắc khác).

## 2. Hãng (`t2_manufacturer.md`)
- Khung mô phỏng: tính lại `manufacturer_key` bằng `identity.manufacturer_key` với alias hiện hành khớp Silver 700.360/700.360 dòng. (Lưu ý: hàm có `lru_cache`, phải `cache_clear()` khi vá alias.)
- (a) An Phú: bỏ alias `an phú`, `dược phẩm và thiết bị y tế an phú`, `dược phẩm và tbyt an phú` đổi key của 1.356 dòng (1.234 identified; 378 comparison_key cũ → 482 mới, 80 key bị tách): 565 dòng sang `dược phẩm và thiết bị y tế an phú`, 247 sang `dược phẩm và tbyt an phú`, 544 sang `an phú` (key trần). Phương án a2 (gộp hai tên dược phẩm vào `cpdp và tbyt an phú`): 433 key mới. Key `đầu tư y tế an phú` còn 1.939 dòng, trong đó 1.930 dòng có chữ "đầu tư" trong chuỗi gốc.
- (b) Danh sách đánh số: 268 chuỗi / 713 dòng (671 identified); 9 chuỗi nghi dương tính giả; đề xuất chỉ gắn cờ, không đổi key.
- (c) Địa danh trần: 48 key / 1.248 dòng đã nằm trong luật; 174 ứng viên mới (52.730 dòng, lẫn thương hiệu thật như `abbott`, `mindray`) cần duyệt tay; đích alias là địa danh trần: chỉ `ningbo`. Tên hiển thị bằng regex: đổi 9.255/20.017 key nhưng còn lỗi (`wujiang` → "Wujiang", An Phú vẫn "An Phú"); danh sách tay phủ top 100/500/1000 key = 46,8%/73,5%/83,3% dòng có hãng.
- (d) Sterimed: bỏ alias chuỗi ghép `s.r.o ... sas` đổi 10 dòng. Chuỗi `STERIMED s.r.o` (3 dòng) và `Sterimed` (19 dòng, xuất xứ Ấn Độ) cùng core key `sterimed` nên alias không tách được.

## 3. Model nhiều mã (`t3_model_nhieu_ma.md`)
- Đếm chính xác: 66.478 dòng (6,64% Silver; 10,19% identified) có ≥ 2 mã (40.642 model phân biệt), so với regex thô 109.244 dòng (thừa ~42,8 nghìn). `/` trong một mã (`9003/003`, `5/0`) không tách; dạng `A / B` nhập nhằng 3.573 dòng tính riêng.
- Phương án 1 (chỉ cờ `model_nhieu_ma`, `so_ma_model`): không đổi key hay giá; 32.089 sản phẩm (15,56%) có dòng nhiều mã; hiện giá tham khảo (≥ 3 dòng sạch): 44.508 sản phẩm → 39.291 nếu bỏ sản phẩm có ≥ 50% dòng nhiều mã (mất 5.217), 38.728 nếu bỏ sản phẩm có bất kỳ dòng nhiều mã (mất 5.780).
- Phương án 2 (tách mã, trọng số 1/n; mã ≤ 50): 62.240 dòng → 504.166 dòng ảo (+441.926, đổi hạt của fact); 136.677 key, 9.051 trùng key có sẵn, 127.626 key mới (39.154 có ≥ 3 dòng ảo); 1.305 key có sẵn nhận thêm dòng sạch, trung vị đổi > 5% ở 157 key, > 20% ở 30 key. Giả định giá chung cho mọi mã trong ô.
- KHÔNG chọn thay chủ dự án.

## 4. Nhóm hàng (`t4_group_rules.md`, `t4_group_rules_proposal.json`)
- `unclassified` 187.595 dòng (18,73%; 97.587 tên phân biệt); 300 tên đầu (`t4_unclassified_top300.md`) chỉ phủ 10,3%.
- 186 từ khóa + 12 cụm "bắt đầu bằng" (máy): phân loại thêm 43.506 dòng (23,2% phần chưa phân loại; 4,34% Silver; 22.141 dòng identified); `unclassified` còn 14,38% Silver (chưa tính bước đa số theo key). Đích lớn: hóa chất 13.122, N07 5.939, vật tư phòng xét nghiệm 5.896, N03 4.453.
- Tác dụng phụ: nếu trộn vào `keywords` chính thì 3.132 dòng đã có nhóm đổi (điện cực xét nghiệm từ Linh kiện sang Hóa chất là LỖI do từ khóa chung `định lượng`); đặt vào mục riêng `keywords_fallback` (chỉ dùng khi luật cũ không khớp) thì 0 dòng đổi theo cấu tạo.
- 50 mẫu (nhãn trợ lý): 39 đúng, 0 sai, 11 chưa chắc (N03/N04, kẹp rốn, dầu parafin...). Lần rút đầu có 2 sai (khay/giếng pha loãng) do bỏ qua luật `keyword_requires_any` nên đã bỏ hai cụm `pha loãng`; còn 1.586 dòng "pha loãng" không có "xét nghiệm" chưa xếp (chủ dự án quyết).

## 5. Vùng xuất xứ (`t5_origin_regions.md`, `origin_regions_proposal.csv`)
77 giá trị `origin_standard` → 5 vùng. Dòng Silver: G7 32,0%; Việt Nam 16,0%; Trung Quốc 13,7%; Khác 11,6%; EU ngoài G7 8,1%; chưa xác định 18,7%. Identified: G7 39,0%, Việt Nam 18,7%, Trung Quốc 16,7%, Khác 14,4%, EU ngoài G7 8,6%, chưa xác định 2,8% (độ phủ 97,2%). G7 = Mỹ, Nhật, Đức, Pháp, Ý, Anh, Canada (Đức/Pháp/Ý không tính EU ngoài G7). `litva` (Lithuania) thuộc EU. Các nước "Khác" lớn: Ấn Độ 27.418, Hàn Quốc 17.610, Pakistan 13.694, Thổ Nhĩ Kỳ 12.231, Đài Loan 5.747, Thụy Sĩ 5.186. Chỉ cần thêm cột ở Gold, không cần chạy lại Silver.

## Câu hỏi cần chủ dự án duyệt (từng mục)
1. Tên: nối tiêu đề ngắn hay chỉ dòng đầu; hòa theo tên ngắn hay giữ thứ tự chữ.
2. Hãng: An Phú tách đơn thuần (a1) hay gộp hai tên dược phẩm vào `cpdp và tbyt an phú` (a2); duyệt danh sách địa danh trần; tên hiển thị hãng bằng regex hay danh sách tay cho ~500 key.
3. Model nhiều mã: chỉ cờ (PA1) hay tách 1/n (PA2); nếu PA1: ngưỡng loại sản phẩm (≥ 50% dòng hay bất kỳ dòng).
4. Nhóm hàng: có áp 186 từ khóa vào `keywords_fallback`; xử lý nhóm "pha loãng" không có "xét nghiệm".
5. Xuất xứ: Đài Loan / Hồng Kông thuộc Khác hay Trung Quốc.
