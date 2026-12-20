# Đo lại số liệu trên bản đóng băng (dữ liệu đến 11/12/2026)

Chỉ đọc dữ liệu; không sửa luật, config, `src/`, `sql/`. Cách đo giữ nguyên lúc đầu (mã tái dùng ở `reports/loai_hang_v1/` và `reports/display_names_v2/`, chỉ đổi bảng làm việc sang dữ liệu đóng băng).

- **Dữ liệu**: Silver `20261213_022504_307584` (190 tệp, 1.041.138 dòng, 679.255 dòng identified); Gold `20261213_021701`; mốc dữ liệu `max(published_date)` = 2026-12-11. `scripts/kiem_dong_bang.py` báo KHỚP bản kê đóng băng trước khi đo.
- **Kiểm chéo với Gold** (PostgreSQL chỉ đọc): bộ gán loại hàng tính lại từ config hiện hành = `gold.dim_san_pham.ma_loai_hang` hoàn toàn (24.103 sản phẩm, 172 loại hàng, 0 khác biệt về tập sản phẩm và mã); luật lệch giá bỏ 123 sản phẩm / 31 loại hàng, đúng `reports/gold_load/reconcile_20261213_023011.json`; tên hiển thị hãng mới tính lại khớp Gold 20.318/20.318, tên sản phẩm và model hiển thị khớp 214.191/214.191 (23 sản phẩm không có tên gốc nên không có tên mới ở cả hai phía).
- **Quy ước**: "số cũ (ngày dữ liệu cũ) → số mới (11/12)". Số cũ lấy đúng như chủ dự án nêu, đối chiếu với tệp nguồn nếu có.
- **Mã và kết quả thô**: `do_lai_1112_ac.py` → `so_do_lai_1112_ac.json`; `do_lai_1112_b.py` → `so_do_lai_1112_b.json`; `do_lai_1112_d.py` → `so_do_lai_1112_d.json`, `do_lai_1112_d/do_truoc.md`, `do_lai_1112_d/do_sau.md`; bảng làm việc `do_lai_1112_dung_bang.py` (tệp `data/work_*_1112.duckdb`, `data/` không commit).

## a. "Đè lưỡi gỗ" theo cái, 12 tháng (cửa sổ 11/12/2025 → 11/12/2026, dòng sạch, đơn vị gốc "cái")

Số 288 lần của số cũ là bộ luật **v6** (trước v7), không phải bộ luật hiện hành tắt một luật; hai trạng thái được đo riêng bên dưới. Tất cả đo trên cùng bảng dòng sạch.

- Trúng hợp lệ, bộ luật hiện hành (luật lệch giá v7 bật = Gold đóng băng): 280 lần, 17 sản phẩm (05/12, `REPORT_v7.md` mục 6: 280 lần, 17 sản phẩm) → 280 lần, 17 sản phẩm.
- Trung vị giá, bộ luật hiện hành: 280 đồng (05/12) → 280 đồng (P25 250, P75 310, thấp nhất 202, cao nhất 2.700; 1 dòng trên 1.000 đồng là 2.700 đồng, đè lưỡi gỗ Hoàng Sơn, có từ trước).
- Bộ luật v6 (dựng lại từ git `38ad878`, đúng cách của số cũ): 288 lần, 21 sản phẩm, trung vị 280 đồng (05/12) → 288 lần, 21 sản phẩm, trung vị 280 đồng. Trùng số vì 5 dòng rời cửa sổ (05–10/12/2025) và 5 dòng vào (06–11/12/2026); đã đếm lại theo ngày, không phải đọc nhầm dữ liệu cũ.
- Tắt luật lệch giá v7, giữ phần còn lại của bộ luật hiện hành: số dòng dụng cụ inox lọt vào 3 dòng (05/12, cách tắt tính trên v6) → **0 dòng** (11/12); số dòng lọt vào nói chung 0; tập vẫn 280 lần, trung vị 280 đồng, trung bình 290,54 đồng. Lý do 0: luật 2 của v7 ("tên hứa thì luật đòi", cần chữ "gỗ") đã loại các sản phẩm này trước khi luật lệch giá chạy, nên tắt luật lệch giá không làm chúng lọt lại (`REPORT_v7.md` mục 2 cũng ghi hai luật độc lập cùng bắt ca này). Hai luật độc lập này không tách được thêm từ tệp này; chưa đo "v6 chỉ bật luật lệch giá" ở 11/12.
- Khoảng giá các dòng lọt vào ở bộ luật v6: 3 dòng B. Braun 8,7–9,8 triệu đồng (05/12) → 3 dòng B. Braun 8.681.902 đến 9.770.448 đồng (11/12). Cùng bộ luật v6 còn 5 dòng khác so với bộ hiện hành: Simaeco Traders 3 dòng (39.900–52.920 đồng), Prime Tech Surgico "Đè lưỡi Inox" 1 dòng (55.000 đồng), Đất Việt Thành 1 dòng (276 đồng, que đè lưỡi gỗ thật, mất loại hàng do luật 2).
- Trung bình giá, bộ luật v6: trên 90.000 đồng (05/12) → 95.182,99 đồng (11/12); cùng định nghĩa là trung bình cả tập 288 dòng.

## b. Model KR (kẹp rốn)

Đo trên cột `model_match_key = 'kr'`, đúng định nghĩa `docs/report_facts.md` mục "Định danh — case study KR". Số của `report_facts.md` cho bản đóng băng (365/29/2/1) **khớp** kết quả đo lại, nên dùng.

- Số dòng: 397 (05/12) → 400 dòng có `model_match_key = 'kr'`, trong đó 397 dòng có `comparison_key`. Số cũ 397 so với tổng 363+28+2+1 = 394 cho thấy số cũ đếm cả dòng chưa có khóa so sánh (chênh 3), nên so 397 → 400; riêng dòng có khóa: 394 → 397.
- Số cách ghi hãng (`manufacturer_raw` khác nhau): 76 (05/12) → 76 (75 cách thuộc hãng accepted).
- Số khóa hãng sau chuẩn hóa: 3 (05/12) → 3 (`nhựa y tế việt nam`, `nhựa y tế sài gòn`, `tanaphar`).
- Khóa so sánh kèm số dòng: 4 khóa, 363 / 28 / 2 / 1 (05/12) → 4 khóa, 365 / 29 / 2 / 1 (11/12): `nhựa y tế việt nam|kr|cái` 365; `nhựa y tế sài gòn|kr|cái` 29; `tanaphar|kr|cái` 2; `nhựa y tế việt nam|kr|cây` 1.

## c. Luật lệch giá (luật 1 của loại hàng v7, bỏ qua đơn vị bao bì, ngưỡng 10, trung vị cặp tính theo dòng)

- Số sản phẩm bị loại: 123 (05/12) → 123.
- Số dòng (dòng identified của các sản phẩm đó): 999 (05/12) → 1.003.
- Số loại hàng bị loại: 31 (05/12) → 31.
- Tham khảo (cùng đo): nếu không bỏ qua bao bì 161 sản phẩm, 1.174 → 1.178 dòng, 41 loại hàng (05/12 → 11/12); được giữ nhờ bỏ qua bao bì 38 sản phẩm, 175 dòng, 17 loại hàng (05/12 → 11/12, trùng).

## d. Lỗi tên gốc (cùng đo với `reports/display_names_v2/do_loi.py`; Bảng 3.10)

Gold đóng băng đã mang tên hiển thị mới, nên "trước" = tên theo luật cũ tính từ Silver đóng băng (cột `ten_cu` của `tinh_moi.py`; ở 06/12 cột này trùng Gold lúc đó 100%: 20.238/20.238 hãng, 213.343/213.343 sản phẩm) cộng model gốc; "sau" = tên mới, đã đối chiếu khớp Gold đóng băng (xem đầu tệp). Số cũ lấy từ `reports/display_names_v2/REPORT.md` (bảng "Giá trị có ≥ 1 kiểu lỗi"). Số dòng fact không đưa vào vì không nằm trong yêu cầu; có ở `do_lai_1112_d/do_truoc.md`, `do_sau.md`.

- Hãng, giá trị có ít nhất một kiểu lỗi: 3.771 (18,63%) → 3.797 (18,69%) trên 20.318 giá trị; sau luật: 955 → 962.
- Hãng, đổi tên hiển thị mà không thuộc kiểu lỗi nào: 96 → 108 (0,53% giá trị). Ghi chú: tệp `do_sau.md` cũ trong `reports/display_names_v2/` ghi 109, vì REPORT.md chốt số trước khi sửa sau chấm 07/12; số mới 108 cùng cách đo với 109.
- Model, giá trị có ít nhất một kiểu lỗi: 67.717 (31,74%) → 68.028 (31,76%) trên 214.214 giá trị; sau luật: 57.119 → 57.352.
- Model, đổi không thuộc kiểu lỗi nào: 98 → 132 (0,06% giá trị). Ghi chú: `do_sau.md` cũ ghi 132 (số 98 của REPORT.md đứng trước sửa sau chấm); so với số 132 của `do_sau.md` là không đổi.
- Tên sản phẩm, giá trị có ít nhất một kiểu lỗi: 8.058 (3,78%) → 8.075 (3,77%) trên 214.214 giá trị (trong đó 214.191 giá trị có tên); sau luật: 551 → 550.
- Tên sản phẩm, đổi không thuộc kiểu lỗi nào: 5 → 5.
- Tên sản phẩm ở dạng NFD (khác NFC): 4.196 → 4.215 (sau luật: 0; hãng NFD 79 → 79, sau luật 0).
- Model có ngoặc hở, trước sửa 07/12: 1.575 giá trị → **không đo lại được**: "trước" của số này là tên model hiển thị của bản v2 chưa sửa, mã bản đó không còn trong git (lịch sử gộp thành một commit `82f0dbc`) và Gold đóng băng đã mang bản sửa, nên không dựng lại được bản v2 cũ. Model có ngoặc hở, sau: 108 giá trị (165 dòng fact) (05/12) → 108 giá trị (165 dòng).
- Model có ký tự thừa ở cuối (`/ ; , -` thừa trước "(+n mã)" hoặc cuối chuỗi), trước sửa 07/12: 735 → **không đo lại được** (cùng lý do). Sau: 0 → 0.
- Tham khảo, KHÔNG cùng định nghĩa với "trước" ở trên: trên model gốc (`dim_san_pham.model_goc`, chưa làm sạch) có 108 giá trị ngoặc hở (171 dòng) và 1.626 giá trị ký tự thừa ở cuối (2.674 dòng). Nghĩa là 108 ngoặc hở còn lại ở "sau" là lỗi có sẵn ở dữ liệu gốc; còn 1.626 ký tự thừa ở dữ liệu gốc đã về 0.
