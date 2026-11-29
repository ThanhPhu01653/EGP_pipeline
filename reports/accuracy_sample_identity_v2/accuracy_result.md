# Kết quả soát mẫu độ chính xác — đợt sửa định danh (v2)

Chạy: `.venv-docker/bin/python reports/accuracy_sample_identity_v2/evaluate_accuracy.py reports/accuracy_sample_identity_v2/sample_reviewed.csv` (17/11/2026, trên toàn bộ 100 dòng đã chấm). Số liệu chi tiết: `accuracy_result.csv`. Mẫu rút bằng seed 20261115 (`draw_summary.json`).

## Phương pháp chấm
- **Chủ dự án chấm** cột `dung_sai` (Đ đúng / S sai / ? chưa chắc) cho cả 100 dòng, theo tiêu chí trong `README.md` của thư mục này, và ghi lý do vào `ghi_chu`.
- **Trợ lý AI chấm bổ sung** các dòng chủ dự án để chưa chắc và để lại ghi chú đánh dấu `Claude:` trong `ghi_chu` (7 dòng có dấu này: 1 dòng `B_nhom`, 6 dòng `B_tay`). Chủ dự án đã xem và duyệt các ghi chú này.
- Còn 2 dòng `B_tay` vẫn là `?` (cùng cụm `An Phú`); không vào mẫu số.
- Tỷ lệ đúng = Đ / (Đ + S); khoảng tin cậy Wilson 95% theo từng tầng. Dòng `B_tong_uoc_luong` ghép hai tầng B theo quy mô quần thể (B_nhom 93.226 dòng, B_tay 7.539 dòng); khoảng của dòng này chỉ gần đúng.

## Kết quả
| Tầng | Đúng | Sai | Chưa chắc | Tỷ lệ đúng | Wilson 95% |
|---|---|---|---|---|---|
| A_don_vi (gộp đơn vị) | 40 | 0 | 0 | 100,0% | 91,2–100% |
| B_nhom (gộp hãng, cụm duyệt theo nhóm / ngoài review) | 40 | 0 | 0 | 100,0% | 91,2–100% |
| B_tay (gộp hãng, cụm duyệt tay) | 15 | 3 | 2 | 83,3% | 60,8–94,2% |
| B gộp (ước lượng theo quần thể) | | | | 98,8% | 94,2–100% (gần đúng) |

Khớp kỳ vọng (A 40/40; B_nhom 40/40; B_tay 15 Đ / 3 S / 2 ?; B gộp khoảng 98%).

## Lỗi và hạn chế
- 3 dòng sai và 2 dòng chưa chắc cùng một nhóm cụm `An Phú`: `dược phẩm và thiết bị y tế an phú` (và `an phú` trần) bị gộp vào `đầu tư y tế an phú`; đây là pháp nhân khác. Chưa sửa (sửa alias thuộc `config/`, cần chạy lại Silver và Gold).
- Một số cụm có tên đại diện là pháp nhân con (Terumo Việt Nam, Becton Dickinson, Medtronic) dù việc gộp đúng; đây là lỗi tên hiển thị, không tính là sai ở bảng trên.
- Mẫu 100 dòng, rút theo dòng nên cụm lớn xuất hiện nhiều; tầng 40/40 vẫn chỉ cho cận dưới 91,2%.
