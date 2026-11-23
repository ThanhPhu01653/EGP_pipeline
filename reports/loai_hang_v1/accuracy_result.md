# Kết quả soát mẫu loại hàng v1 (bản nháp 126 luật)

Mẫu: `sample_to_review.csv`, 60 cặp (sản phẩm, loại hàng): 30 từ 20 loại lớn, 30 từ loại nhỏ; 50 loại hàng khác nhau; seed 20261123.
File mẫu GIỮ NGUYÊN, không sửa (cột `dung_sai` ghi `D` = đúng, `?` = chưa rõ).

## Phương pháp chấm
- Chủ dự án (Phú Thanh) chấm 60 cặp: 50 đúng, 10 "?".
- Trợ lý AI giải 10 ô "?", chủ dự án duyệt (23/11/2026). Đây là nhãn của trợ lý được chủ dự án xác nhận, không phải nhãn độc lập của chuyên gia ngoài.

## Kết quả

| | Số cặp |
|---|---:|
| Đúng (chủ dự án chấm trực tiếp) | 50 |
| Đúng (trợ lý giải "?", chủ dự án duyệt) | 7 |
| Sai | 3 |
| Tổng | 60 |

Độ chính xác 57/60 = 95,0% (khoảng tin cậy Wilson 95%: 86,3% – 98,3%).

## 10 ô "?" đã giải
| stt | Sản phẩm → luật | Kết luận | Lý do |
|---:|---|:---:|---|
| 6, 35 | Găng tay "chăm sóc", "không bột" → găng khám không tiệt trùng | Đúng | Găng tiệt trùng luôn ghi rõ "tiệt trùng/vô khuẩn" |
| 9, 23, 44, 55, 58 | "thuốc thử" / "hóa chất" / "xét nghiệm định lượng X" → thuốc thử X | Đúng | Trong mua sắm IVD đây là cùng một thứ: thuốc thử đo chỉ số X trên máy |
| 22 | Nước cất 1 lần → luật "Nước cất 2 lần" | **Sai** | Bỏ qua thuộc tính số lần cất |
| 29 | Test nhanh kháng NGUYÊN Dengue → luật gộp NS1 với IgG/IgM | **Sai** | Kháng nguyên và kháng thể là hai mặt hàng khác nhau |
| 56 | NẮP ống PCR 0.1 mL → luật "Ống PCR 0,1 ml" | **Sai** | Nhầm bộ phận/phụ kiện với sản phẩm chính |

## Hai kiểu lỗi chung và cách sửa (quyết định 23/11)
- (A) Khớp nhầm phụ kiện/bộ phận → nguyên tắc danh từ chính: tên bắt đầu bằng từ chỉ bộ phận/phụ kiện (`config/loai_hang_phu_kien.csv`) không khớp họ của sản phẩm chính.
- (B) Bỏ qua thuộc tính phân biệt → định dạng HỌ HÀNG + TRỤC THUỘC TÍNH (`config/loai_hang_rules.csv`, `config/loai_hang_truc.csv`); thiếu hoặc mâu thuẫn một trục thì không gán.
- (C) Kiểm tra tự động độ đồng nhất: `review_queue.csv`.
Không sửa bằng ngoại lệ riêng từng ca. Kết quả sau sửa: xem `REPORT_v2.md`.

Giới hạn: mẫu 60 cặp chọn từ bản nháp, không đại diện cho mọi sản phẩm được gán; mẫu v2 (20 cặp) chờ chủ dự án chấm.
