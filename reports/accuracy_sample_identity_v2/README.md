# Mẫu soát độ chính xác cho đợt sửa định danh (A, B) — v2

Nguồn: so sánh Silver run `20261115_184419_043679` (hiện hành) với bản sao Silver trước đợt sửa (run `20261031_222552_210629`), ghép theo `source_id` (1.001.706 dòng, `identity_tier` không đổi). Chỉ đọc; không ghi PostgreSQL. Script rút mẫu: `draw_sample.py` (DuckDB 1 GB, 1 luồng). **Seed cố định: 20261115** (`random.Random`); ứng viên sắp theo `source_id` trước khi rút. Đã chạy hai lần cho cùng md5 của `sample_to_review.csv` (`draw_summary.json`).

## Cách rút
Mỗi dòng chỉ thuộc một tầng (B rút trước; A rút sau và bỏ dòng đã chọn). Mẫu rút **theo dòng** (không theo cụm/nhóm), nên cụm lớn xuất hiện nhiều hơn.

| Tầng | Điều kiện | Quần thể (dòng) | Rút |
|---|---|---|---|
| `B_nhom` | identified, `manufacturer_key` đổi so với bản trước; cụm gốc được duyệt theo nhóm (70.320 dòng) hoặc không nằm trong `merge_review_v3.csv` (22.906 dòng) | 93.226 | 40 |
| `B_tay` | như trên nhưng cụm gốc được duyệt tay từng cụm | 7.539 | 20 |
| `A_don_vi` | identified, `unit_compare` đổi do bước A (đơn vị đếm tương đương theo giá) | 10.500 | 40 |

Tổng 100 dòng. Trong mẫu: `B_nhom` 28 dòng duyệt theo nhóm + 12 dòng ngoài review, thuộc 31 cụm; `B_tay` thuộc 8 cụm; `A_don_vi` thuộc 37 cặp (hãng, model) của 24 hãng. Quần thể B = 100.765 dòng, A = 10.500 dòng (5 dòng tầng A trong mẫu cũng thuộc quần thể B nhưng không bị chọn ở tầng B). Cụm gốc của một dòng B xác định theo `manufacturer_key` cũ trong `reports/identity_fix_sim/v3/merge_review_v3.csv`.

## Cột
- Nhận diện: `source_id`, `tang`, `nhom_duyet` (chỉ tầng B: `duyet_theo_nhom` / `ngoai_review` / `duyet_tay`), `cum_v4b` (số cụm trong `reports/identity_fix_sim/v4b/B_clusters_v4b.csv`).
- Giá trị gốc: `ten_hang_hoa` (`equipment_name`), `manufacturer_raw`, `model` (`model_raw`), `unit_raw`; khoảng trắng và xuống dòng được gộp thành một dấu cách.
- Kết quả cũ → mới: `manufacturer_key_cu` → `manufacturer_key_moi`; `unit_compare_cu` → `unit_compare_moi` (luôn là giá trị thật của dòng: tầng B chủ yếu đổi hãng, tầng A chỉ đổi đơn vị).
- Giá: `don_gia`; `trung_vi_don_gia_key_moi` (trung vị `unit_price` > 0 của các dòng identified cùng `comparison_key` mới); `so_dong_key_moi` (số dòng identified của key mới).
- Ngữ cảnh: `cac_ten_khac_trong_cum` (tối đa 4 tên khác cùng cụm, kèm số dòng; tầng B), `bang_chung_gia_a` (các đơn vị của cùng hãng mới và `model_loose` trước bước A, kèm số dòng và trung vị giá; tầng A).
- Cột cho người soát (trống): `dung_sai` (Đ / S / ?), `ghi_chu`.

## Tiêu chí soát đề xuất (chủ dự án chốt)
- Tầng B: Đ nếu hãng thực của dòng cùng hãng hoặc cùng chủ sở hữu thương hiệu với `manufacturer_key_moi` (nhà máy, công ty con cùng chủ gộp được theo luật đã chốt); S nếu là hãng khác (gộp nhầm); ? nếu không đủ thông tin.
- Tầng A: Đ nếu `unit_compare_cu` và `unit_compare_moi` thực chất là cùng một đơn vị bán của mặt hàng (ví dụ cái/chiếc, một bộ gồm một cái); S nếu khác (ví dụ một bộ gồm nhiều cái); ? nếu không rõ. Có thể tham chiếu `don_gia` so với `trung_vi_don_gia_key_moi`.

## Tính kết quả (đã chạy 17/11 trên `sample_reviewed.csv`; kết quả và phương pháp chấm: `accuracy_result.md`)
`cd /project && .venv-docker/bin/python reports/accuracy_sample_identity_v2/evaluate_accuracy.py` → in và ghi `accuracy_result.csv`: theo từng tầng, đúng/sai/không chắc/chưa điền, tỷ lệ đúng = Đ/(Đ+S) và khoảng Wilson 95%; thêm dòng `B_tong_uoc_luong` (ước lượng cho quần thể B theo trọng số quy mô tầng; khoảng gần đúng). `?` và ô trống không vào mẫu số. Với 60 và 40 dòng, khoảng tin cậy còn rộng (khoảng ±10 điểm %). Script chỉ được thử trên nhãn giả trong thư mục tạm (đã xóa) để kiểm tra không lỗi; kết quả đó không có ý nghĩa và không được lưu.
