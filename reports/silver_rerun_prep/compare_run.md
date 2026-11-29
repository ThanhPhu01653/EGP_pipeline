# So sánh run Silver: trước (20261115_184419_043679) → mới (20261123_125221_299319)

A = run trước, toàn bộ. B = run mới chỉ trên các source_id có ở cả hai run (B−A = tác động của LUẬT MỚI). C = run mới, toàn bộ (C−B = tác động của DỮ LIỆU MỚI).

- id chung 2 run: 999,335; chỉ có ở run trước (biến mất khỏi Bronze): 2,371; chỉ có ở run mới (id mới): 31,117

| chỉ tiêu | A trước | B mới (id chung) | C mới (toàn bộ) | luật (B−A) | dữ liệu (C−B) |
|---|---:|---:|---:|---:|---:|
| số dòng | 1,001,706 | 999,335 | 1,030,452 | -2,371 | +31,117 |
| dòng identified | 642,858 (64.18%) | 640,644 (64.11%) | 669,471 (64.97%) | -0.07 đ.% | +0.86 đ.% |
| số comparison_key (identified; toàn bộ có thể có key null) | 206,205 | 205,772 | 212,088 | -433 | +6,316 |
| % dòng identified nằm trong key có ≥ 10 dòng | 296,235 (46.08%) | 294,829 (46.02%) | 311,273 (46.50%) | -0.06 đ.% | +0.47 đ.% |
| số key identified có ≥ 10 dòng | 11,199 | 11,164 | 11,734 | -35 | +570 |
| số key identified có ≥ 100 dòng | 289 | 288 | 318 | -1 | +30 |
| số key identified có ≥ 3 dòng | 44,693 | 44,595 | 46,541 | -98 | +1,946 |
| dòng nhóm hàng 'Chưa phân loại' (l2) | 187,595 (18.73%) | 143,198 (14.33%) | 147,946 (14.36%) | -4.40 đ.% | +0.03 đ.% |
| dòng nguồn nhóm 'unclassified' | 187,595 (18.73%) | 143,198 (14.33%) | 147,946 (14.36%) | -4.40 đ.% | +0.03 đ.% |

## Nguồn gán nhóm hàng (số dòng)

| nguồn | A trước | B (id chung) | C mới |
|---|---:|---:|---:|
| hs | 310,433 | 310,173 | 318,157 |
| key_majority | 58,212 | 44,275 | 46,087 |
| keyword | 445,466 | 444,056 | 459,242 |
| keyword_fallback | 0 | 57,633 | 59,020 |
| unclassified | 187,595 | 143,198 | 147,946 |

## Dòng đổi giá trị trên các id chung (luật mới; cùng dữ liệu thô)

- comparison_key: 1,716 dòng (0.17%)
- manufacturer_key: 1,350 dòng (0.14%)
- identity_tier: 0 dòng (0.00%)
- product_group_l2: 47,855 dòng (4.79%)
- model_loose: 0 dòng (0.00%)
- hãng đổi mà tier không đổi: 1,350
- nhóm hàng đổi từ nhóm có sẵn sang nhóm khác (kỳ vọng 0): 0
- nhóm hàng đổi ở dòng hs/keyword cũ (chi tiết): [('unclassified', 'keyword_fallback', 43423), ('key_majority', 'keyword_fallback', 3537), ('unclassified', 'key_majority', 712), ('key_majority', 'unclassified', 176), ('key_majority', 'key_majority', 7)]

## Dòng gắn mỗi cờ mới (run mới)

| cờ | toàn bộ | identified | trong id chung | id mới |
|---|---:|---:|---:|---:|
| manufacturer_nhieu_hang | 789 | 737 | 713 | 76 |
| model_nhieu_ma | 71,694 | 70,722 | 66,100 | 5,594 |

## Kiểm tra (DỪNG nếu sai)

- [OK] số dòng Silver (1,030,452) = số id duy nhất trong Bronze (1,030,452); id Bronze không có trong Silver: 0; source_id trùng trong Silver: 0
- [OK] Silver mới chỉ có một run: ['20261123_125221_299319']
- [OK] mỗi comparison_key (identified) có đúng 1 hãng, 1 model_loose, 1 unit_compare, 1 base_unit: 0
- [OK]   - số comparison_key có hơn 1 hãng: 0
- [OK]   - số comparison_key có hơn 1 model_loose: 0
- [OK]   - số comparison_key có hơn 1 unit_compare: 0
- [OK]   - số comparison_key có hơn 1 base_unit: 0
- [OK] comparison_key = hãng|model_loose|unit_compare ở mọi dòng identified: 0
- [OK] dòng không identified có comparison_key: 0
- [OK] dòng identified thiếu base_unit hoặc base_factor <= 0: 0
- [OK] source_id không trùng trong toàn bộ Silver (số dòng - số source_id phân biệt): 0
- [OK] tỷ lệ identified 64.18% → 64.97% (+0.79 điểm %); không giảm quá 1 điểm

KẾT LUẬN: ĐẠT cả 3 điều kiện
