# Độ phủ cho trang "giá tham khảo 12 tháng"

Chỉ đọc Silver run `20261031_222552_210629`. Script `reports/gold_prep/reference_price_coverage.py`; số máy đọc `reference_price_coverage.json`. Chưa sửa config/src/dữ liệu.

## Định nghĩa

- Mốc = `published_date` lớn nhất = **2026-10-17**. Cửa sổ 12 tháng = `published_date` trong (2025-10-17, 2026-10-17] (không tính ngày 2025-10-17).
- Phạm vi dòng: `identity_tier = 'identified'` và `unit_price > 0` và trong cửa sổ. Một dòng Silver = một kết quả.
- "Sản phẩm" = một nhóm theo mức gom. "≥k" = nhóm có ít nhất k dòng trong cửa sổ.
- % dòng = tỷ lệ dòng nằm trong các nhóm có ≥k dòng, so với (i) dòng thuộc phạm vi của mức đó và (ii) toàn bộ dòng đủ điều kiện trong cửa sổ.

Dòng trong cửa sổ, đủ điều kiện (identified, giá > 0): **260.610**. Để so: mọi dòng trong cửa sổ 281.206; có giá > 0 (mọi tầng) 280.723. Toàn kỳ: identified 642.858 (642.064 có giá > 0).

## Kết quả

### (a) comparison_key

Phạm vi: 260.610 dòng (100,00% dòng đủ điều kiện); **113.508 sản phẩm**; số dòng/sản phẩm: trung vị 1, P90 4, lớn nhất 260.

| Ngưỡng | Sản phẩm | % sản phẩm | Dòng | % dòng trong phạm vi | % dòng đủ điều kiện (toàn cửa sổ) |
|---|---:|---:|---:|---:|---:|
| ≥1 kết quả | 113.508 | 100,00% | 260.610 | 100,00% | 100,00% |
| ≥3 kết quả | 20.263 | 17,85% | 151.871 | 58,28% | 58,28% |
| ≥5 kết quả | 10.159 | 8,95% | 117.884 | 45,23% | 45,23% |

Thêm cho mức (a) — số đơn vị mua (`buyer_code`) phân biệt trong nhóm:

| Ngưỡng | Sản phẩm | % sản phẩm | Dòng | % dòng trong phạm vi |
|---|---:|---:|---:|---:|
| ≥1 đơn vị mua khác nhau | 113.508 | 100,00% | 260.610 | 100,00% |
| ≥3 đơn vị mua khác nhau | 18.245 | 16,07% | 143.954 | 55,24% |
| ≥5 đơn vị mua khác nhau | 9.025 | 7,95% | 110.548 | 42,42% |

### (b) manufacturer_key | model_loose | base_unit

Phạm vi: 260.610 dòng (100,00% dòng đủ điều kiện); **112.837 sản phẩm**; số dòng/sản phẩm: trung vị 1, P90 4, lớn nhất 260.

| Ngưỡng | Sản phẩm | % sản phẩm | Dòng | % dòng trong phạm vi | % dòng đủ điều kiện (toàn cửa sổ) |
|---|---:|---:|---:|---:|---:|
| ≥1 kết quả | 112.837 | 100,00% | 260.610 | 100,00% | 100,00% |
| ≥3 kết quả | 20.323 | 18,01% | 152.661 | 58,58% | 58,58% |
| ≥5 kết quả | 10.199 | 9,04% | 118.600 | 45,51% | 45,51% |

### (c) nhóm cấp 1 + cấp 2 (cả 'Chưa phân loại')

Phạm vi: 260.610 dòng (100,00% dòng đủ điều kiện); **20 sản phẩm**; số dòng/sản phẩm: trung vị 7.056, P90 26.242, lớn nhất 89.670.

| Ngưỡng | Sản phẩm | % sản phẩm | Dòng | % dòng trong phạm vi | % dòng đủ điều kiện (toàn cửa sổ) |
|---|---:|---:|---:|---:|---:|
| ≥1 kết quả | 20 | 100,00% | 260.610 | 100,00% | 100,00% |
| ≥3 kết quả | 20 | 100,00% | 260.610 | 100,00% | 100,00% |
| ≥5 kết quả | 20 | 100,00% | 260.610 | 100,00% | 100,00% |

### (c') nhóm cấp 1 + cấp 2 (bỏ 'Chưa phân loại')

Phạm vi: 218.209 dòng (83,73% dòng đủ điều kiện); **19 sản phẩm**; số dòng/sản phẩm: trung vị 6.604, P90 16.902, lớn nhất 89.670.

| Ngưỡng | Sản phẩm | % sản phẩm | Dòng | % dòng trong phạm vi | % dòng đủ điều kiện (toàn cửa sổ) |
|---|---:|---:|---:|---:|---:|
| ≥1 kết quả | 19 | 100,00% | 218.209 | 100,00% | 83,73% |
| ≥3 kết quả | 19 | 100,00% | 218.209 | 100,00% | 83,73% |
| ≥5 kết quả | 19 | 100,00% | 218.209 | 100,00% | 83,73% |

## Kiểm tra và lưu ý

- Trong cửa sổ: thiếu `comparison_key` 0; thiếu `manufacturer_key` 0, `model_loose` 0, `base_unit` 0 dòng; dòng 'Chưa phân loại' 42.401; thiếu `buyer_code` 0; 1.208 đơn vị mua phân biệt.
- Trên cùng 260.610 dòng có đủ cả hai khóa: mức (a) cho 113.508 sản phẩm, mức (b) cho 112.837 sản phẩm. Khác biệt do (a) dùng `model_match_key` + `unit_compare`, (b) dùng `model_loose` + `base_unit`.
- Mức (c) là nhóm hàng (vài chục nhóm), không phải sản phẩm: ≥k gần như luôn đạt; chỉ cho ngữ cảnh, không phải giá tham khảo của một mặt hàng.
- 'Có ≥k kết quả' mới là độ phủ số lượng; chưa đo mức đồng nhất giá trong nhóm (xem `reports/key_strictness`: model_loose có thể gộp mặt hàng khác nhau) và chưa lọc `price_outlier`/`suspected_total`.
