# Thử đổi culture mô hình Power BI sang en-US (hướng A) — 07/12/2026

**Kết luận: hướng A nguyên trạng KHÔNG đạt tiêu chí "0 sản phẩm hụt". Chưa áp gì vào bản chính; chờ chủ dự án quyết.**

Cách thử: bản sao PBIP ngoài repo, `culture: en-US`, 5 chỗ `FORMAT` gắn cố định `"vi-VN"`; mở song song với bản chính, cùng Gold mốc 05/12/2026. Chạy lại: `python reports/powerbi_culture/so_truoc_sau.py`, `python reports/powerbi_culture/do_huong_b.py`. Phía Power BI của phép đo ô tìm là truy vấn `SEARCH`, chưa phải truy vấn lấy từ log của text slicer.

## Tiêu chí

| Tiêu chí | Kết quả |
|---|---|
| 40 truy vấn + gõ dở: 0 hụt | **Không đạt**: còn 61 sản phẩm hụt so với `ILIKE` sau NFC (xem dưới) |
| Gõ không dấu như trước | Đạt: 38/39 phép giống hệt; `chi p` ở ô Tên tăng 2 → 9 (bằng `ILIKE`) |
| `kiem_dap_an.py` mọi khối KHỚP | Đạt: 27/27 (11c KHỚP); bản vi-VN 26/27 |
| Thứ tự sắp xếp | Đổi, chờ duyệt (dưới) |
| Định dạng số trên thẻ | Không đổi: **cả hai bản** hiện `1,037,255` và `35.8%` (ảnh chủ dự án chụp). Tiêu chí "chấm nghìn, phẩy thập phân" vốn đã không đạt trước khi thử. Chuỗi do `FORMAT` giữ kiểu vi-VN ở cả hai |

## Hụt theo ba phương án (60 truy vấn × 3 ô, so với `ILIKE` sau chuẩn hóa NFC)

| Ô | vi-VN hiện tại | A: en-US | B: vi-VN + cột tìm kép | A + chuẩn hóa NFC cột tìm |
|---|---|---|---|---|
| Tên | 25.632 | 58 | 1.009 | 0 (giả lập) |
| Hãng | 14.958 | 0 | 1.230 | 0 (giả lập) |
| Model | 2.013 | 3 | 106 | 0 (giả lập) |

- Bộ truy vấn: 20 từ khóa, 20 hãng nhiều dòng nhất, 7 kiểu gõ dở (`roc, nin, chỉ p, nam k, tanap, ho, roche`), 13 kiểu không dấu. Chi tiết: `o_tim_truoc.csv`, `o_tim_sau.csv`, `o_tim_huong_b.csv`. Tổng "hụt" bị `ho` chi phối.
- **A còn hụt:** `chất hiệu chuẩn` 9, `dung dịch rửa` 26, `giường bệnh nhân` 3 (ô Model thêm 2), `tủ đầu giường` 1 (Model), `chỉ p` 20: đều là tên lưu dấu rời (`docs/data_rules.md` mục i). 41 trong số đó bản vi-VN đang tìm được (chỗ lùi).
- So với `ILIKE` thô, A còn "hụt" `ho` 298 / 3 / 2: đó là `ILIKE` khớp nhầm chữ "hó…" lưu dấu rời thành "ho"; so sau NFC bằng 0.
- **B** vẫn hụt gần hết `chỉ p` (1.002 / 1.202 / 97), một ca bắt buộc của tiêu chí, cùng `roche` (28 ô Hãng, 9 ô Model) và `chi p` 7.
- **A + NFC** chưa dựng. Giả lập: 940 cặp (truy vấn, chuỗi dấu rời đã chuẩn hóa NFC) được `SEARCH` trên engine en-US, tìm thấy cả 940.

## Khác biệt khác của en-US

- **Thứ tự tên:** tỉnh 35/37 vị trí khác ("Thành phố …" lên trước "Tỉnh …"); loại hàng 122/171; đơn vị gốc 11/44; hãng 17.620/19.230 (lệch dây chuyền); nhóm cấp 1 không đổi. Danh sách đối chiếu: `sx_*.csv`.
- **Số giá trị chữ khác nhau:** tên sản phẩm 135.989 → 136.308, model 162.256 → 162.292, hãng 19.230 → 19.236, đơn vị mua 1.889 → 1.896. en-US không coi một số cặp dựng sẵn và dấu rời là một; ví dụ hãng trước đây gộp theo tên có thể tách làm hai trong biểu đồ nhóm theo tên.
- **Theo loại hàng** (đơn vị tính giá, số lần trúng, trung vị, hai dòng chữ): 171/171 giống hệt.

## Quan sát ngoài phạm vi (có ở cả hai bản, chưa sửa)

Trang "Tra theo sản phẩm" khi chưa tìm: các thẻ hiện `(Blank)` đè dưới câu nhắc, và dòng nhỏ "theo cái, phổ biến nhất · còn 42 đơn vị khác" vẫn hiện. Bộ lọc `Thẻ có số liệu` trên thẻ không đổi so với commit `7a6a590`.
