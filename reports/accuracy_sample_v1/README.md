# Mẫu kiểm tra độ chính xác (Tầng 4) — v1

Nguồn: Silver run `20261031_112520_812384` (1.001.706 dòng), chỉ đọc. Script rút: `draw_sample.py`. Seed cố định: **20261031** (`random.Random`). Chạy lại cùng Silver cho cùng mẫu (đã kiểm: 2 lần chạy cho cùng md5).

## Cách rút
Với mỗi tầng, lấy danh sách `source_id` thỏa điều kiện, sắp theo `source_id`, rồi `rng.sample` (không hoàn lại) trên những dòng chưa được tầng trước chọn. Mỗi dòng chỉ thuộc 1 tầng. Thứ tự rút = thứ tự bảng dưới (tầng A rút trước nên là mẫu đều trên toàn bộ identified).

| Tầng | Điều kiện | Quần thể (dòng) | Rút |
|---|---|---|---|
| A_identified_bat_ky | `identity_tier='identified'` | 643.152 | 60 |
| B_identified_alias_hang | identified và `manufacturer_rule='manufacturer_alias_v1'` (hãng bị gộp alias) | 18.983 | 30 |
| C1_nhan_xuat_xu_O1 | `origin_rule='origin_labeled_v1'`, lý do không chứa `(O1b)` | 31.686 | 10 |
| C2_nhan_xuat_xu_O1b | `origin_rule='origin_labeled_v1'`, `origin_reason` chứa `(O1b)` | 5.853 | 10 |
| D_quy_cach_package_parsed | `unit_status='package_parsed'` | 3.641 | 20 |
| E_extracted_single_rule_cu | `origin_status='extracted_single'` và rule thuộc `origin_manufacturer_suffix_v2`, `origin_country_first_v1`, `origin_organization_tail_v1`, `origin_simple_structure_v1` | 113.436 | 20 |

Tổng 150 dòng.

Quyết định diễn giải (người dùng có thể đổi):
- O1b không có rule id riêng; nó dùng chung `origin_labeled_v1` và chỉ phân biệt bằng chữ `(O1b)` trong `origin_reason`. Yêu cầu "20 dòng O1 hoặc O1b" được chia 10 O1 + 10 O1b để cả hai đều có mặt (rút ngẫu nhiên gộp sẽ gần như chỉ ra O1, chiếm 84%).
- "Rule cũ chưa từng soát" = 4 rule extracted_single trên. Không gồm `origin_labeled_v1` (đã có 20 dòng xem trước) và `origin_territory_paren_v1` (O3, rule mới 31/10, 465 dòng).
- Tầng C, D, E không giới hạn identity_tier, nên có dòng không có `comparison_key` (trong mẫu: 43/150); với các dòng đó cột `nhom_dong_nhat` để trống.

## Cột
- Nhận diện: `id` (= `source_id`), `tang_mau`.
- Giá trị gốc (từ Bronze, đã làm sạch khoảng trắng): `tenThietBi` (`equipment_name`), `hangSanXuat_goc` (`manufacturer_raw`), `kyMaHieu_goc` (`model_raw`), `donViTinh_goc` (`unit_raw`), `xuatXu_goc` (`origin_raw`).
- Kết quả: `manufacturer_key`, `model_match_key`, `unit_compare`, `origin_standard`, `comparison_key`; thêm ngữ cảnh `manufacturer_rule`, `origin_rule`, `unit_status`, `identity_tier`.
- Nhóm: `so_dong_cung_key` (số dòng identified trong toàn Silver có cùng `comparison_key`; 0 nếu không có key) và 3 dòng khác cùng key (`cung_key_k_tenThietBi`, `_hang_goc`, `_donGia`), chọn ngẫu nhiên có seed theo từng `id`. Nếu nhóm < 4 dòng thì ít hơn 3 (32 dòng trong mẫu là nhóm chỉ có chính nó, không có gì để so).
- Cột cho người soát (trống): `hang_dung`, `don_vi_dung`, `xuat_xu_dung`, `nhom_dong_nhat` (Đ/S/?), `ghi_chu`.

## Gợi ý tiêu chí soát (để thống nhất; chủ dự án chốt)
- `hang_dung`: `manufacturer_key` đúng là hãng sản xuất thực của dòng (có tính alias).
- `don_vi_dung`: `unit_compare` đúng đơn vị bán/so sánh của mặt hàng (với package_parsed: đúng quy cách).
- `xuat_xu_dung`: `origin_standard` đúng nước xuất xứ.
- `nhom_dong_nhat`: dòng này và 3 dòng cùng key là cùng một sản phẩm cùng đơn vị bán.

## Tính độ chính xác sau khi điền (chưa chạy trên dữ liệu soát thật)
`cd /project && .venv-docker/bin/python reports/accuracy_sample_v1/evaluate_accuracy.py` → in và ghi `accuracy_result.csv`: theo từng tầng và từng cột, Đ/S/?/trống, độ chính xác = Đ/(Đ+S), khoảng Wilson 95%. `?` và trống không vào mẫu số. Chỉ tầng A cho phép ngoại suy lên quần thể identified; tầng B–E là độ chính xác trong tầng được chọn có chủ đích. Với 60 dòng, khoảng tin cậy còn rộng (khoảng ±10 điểm %).
Script đã được chạy thử một lần trên dữ liệu điền ngẫu nhiên giả (`/tmp`, đã bỏ) chỉ để kiểm tra không lỗi cú pháp/logic; kết quả đó không có ý nghĩa.
