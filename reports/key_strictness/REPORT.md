# Độ "gắt" của comparison_key — Silver run 20261031_112520_812384

Chỉ đọc, chỉ dòng identified (643.152 dòng, 238.761 key). Script `key_strictness.py`; số liệu `summary.json`; bảng CSV cùng thư mục. Không đề xuất sửa code. Không có năm 2023 vì không có dòng identified.

## 1. Số dòng mỗi key (`1_phan_bo_dong_moi_key.csv`)
| Dòng/key | Key | % key | Dòng | % dòng |
|---|---|---|---|---|
| 1 | 160.663 | 67,29 | 160.663 | 24,98 |
| 2 | 32.970 | 13,81 | 65.940 | 10,25 |
| 3–4 | 20.699 | 8,67 | 69.489 | 10,80 |
| 5–9 | 14.147 | 5,93 | 90.872 | 14,13 |
| ≥10 | 10.282 | 4,31 | 256.188 | 39,83 |

Tức 35,2% dòng identified nằm trong key 1–2 dòng (không so sánh giá được). Theo năm (key tính riêng trong năm): dòng trong key 1 dòng 40,9% (2024), 32,1% (2025), 34,4% (2026); key ≥10 dòng chứa 19,4% / 27,1% / 24,9% số dòng.

## 2. Model dạng danh sách/khoảng (`2a`, `2b`)
Dòng identified có `model_match_key` thuộc ≥ 1 mẫu: **134.162 (20,86%)**; mẫu không loại trừ nhau: dấu `,`/`;` 63.118 (9,81%); `/` 34.901 (5,43%); " đến " 895; "xx" 26.782 (4,16%); ≥ 2 token có chữ số 90.163 (14,02%).
Trong key 1 dòng: **42,67%** số dòng dạng danh sách/khoảng so với **20,32%** ở phần còn lại (gấp ~2,1 lần). Chỉ báo thô: "xx" và "/" có thể là mã hợp lệ (vd `cn-xxxx`, `d810/va/cerium`), "nhiều token có số" gồm cả model có khoảng trắng bình thường. 20 ví dụ (seed 20261031) ở `2b_20_vi_du.csv`: danh sách dài mã vít/nẹp (abbott vascular, surgtech, boston scientific, mentor), khoảng "lps3510s ~ lps3580s", cả cụm "chủng loại: … mã sản phẩm: 182220" và "cồn iod 1%, chai 500 ml" nằm trong cột model.

## 3. Nới dấu câu (model_loose = bỏ mọi ký tự không phải chữ/số, trong cùng manufacturer_key và unit_compare)
- Key: 238.761 → 223.908, **gộp thêm 14.853 key**. (294 dòng có model_loose rỗng, không xét.)
- **16.974 dòng (2,64% identified)** chuyển từ key 1–2 dòng sang key ≥3 dòng (8.532 từ key 1 dòng, 8.442 từ key 2 dòng; 12.753 key cũ).
- 11.303 nhóm loose có ≥ 2 `model_match_key` khác nhau (25.986 model); 20.270 cặp model khác nhau có giá trung vị cả hai phía.
- Tỷ lệ giá giữa hai model (max/min của trung vị giá mỗi model): **trung vị 1,053**; p25 1,000; p75 1,181; p90 1,422. Phân bố (`3a`): 1–1,1: 62,4%; 1,1–1,25: 18,7%; 1,25–2: 16,0%; 2–5: 2,5%; 5–10: 0,26%; ≥10: 0,15% (31 cặp).
- 20 cặp ngẫu nhiên: `3b_20_cap_mau.csv`; 20 cặp nhiều dòng nhất: `3c_20_cap_nhieu_dong_nhat.csv` (kèm tên thiết bị). Quan sát: đa số cặp mẫu là cùng mã chỉ khác dấu cách/chấm/gạch ("284001" vs "284 001", "cf579595" vs "cf-579-595", "gptgloves" vs "﻿gptgloves" — có ký tự BOM U+FEFF đầu chuỗi), tên thiết bị giống nhau, tỷ lệ giá ≈ 1. Cặp đáng ngờ: `dược phẩm cửu long|bt.vkc.01` (model "quá chung") ghép "bơm tiêm 10ml" với "bơm tiêm 50cc"/"1ml" (tỷ lệ 2,7 và 1,8) — các cặp này vốn đã cùng một key lỏng lẻo ở bước khác; `sysmex|cf579595` ghép "dung dịch rửa máy" với "hóa chất rửa máy huyết học"; `nam khoa|mi007ab` ghép "cefuroxime" với "khoanh giấy cefuroxim 30µg" (tên khác nhau). Mẫu 20 cặp không đủ để kết luận tỷ lệ gộp sai; chưa soát tay.
- Giới hạn: chỉ so giá trung vị theo model, không kiểm tra cùng quy cách/kích cỡ; nhóm loose không có nhóm nào > 20 model nên không bỏ nhóm nào.

## 4. Cùng (hãng, model) nhưng nhiều unit_compare (`4_top20_to_hop_don_vi.csv`)
- **27.966 nhóm** (hãng, model) trên tổng 200.982 (13,9%) có ≥ 2 unit_compare; chứa **351.142 dòng = 54,6% identified**. Số unit_compare mỗi nhóm: 2 → 20.847; 3 → 5.217; 4 → 1.359; 5 → 376; 6–12 → 167. Có 1.601 tổ hợp đơn vị khác nhau.
- Top tổ hợp (nhóm / dòng): hộp|ml 3.487 / 30.901; hộp|test 2.862 / 32.712; bộ|cái 2.764 / 19.848; cái|hộp 844 / 6.757; sợi|tép 841 / 6.024; hộp|lọ|ml 839 / 22.138; cái|máy 793 / 3.613; lọ|ml 686 / 3.465; cái|cây 647 / 7.940; cái|miếng 572 / 4.365; cái|ống 491 / 4.494; cái|sợi 402 / 3.389. Phần lớn là quy cách (hộp, lọ, chai) cạnh đơn vị nội dung (ml, test, lít) — đúng nhóm kiểm ở `reports/package_base_check/`; còn lại là các cặp đồng nghĩa/đồng dạng chưa gộp (bộ|cái, sợi|tép, cái|cây, cái|ống, cái|miếng).
