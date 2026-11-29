# Loại hàng v6: báo cáo (29/11/2026, task `task_2911_powerbi_prep.md` phần B)

Silver/work: run `20261123_231420_184449` (bảng `data/work_loai_hang.duckdb`, cùng v4 và v5; 211.850 sản phẩm identified, 669.130 dòng). Tiêu chí độ phủ: "họ + trục, mọi đơn vị gốc", dòng identified, giống v2–v5.
Mọi nhãn đúng/sai là nhãn AI (Claude chấm mẫu v5, chủ dự án chốt dùng); **mẫu v6 chưa chấm, chưa duyệt**.
Cổng trước khi sửa: `etl.etl_run_log` có lượt `20261129_224103` `success` bắt đầu 22:41:03 (sau 22:40) → được sửa `src/` và `config/`.

## 1. Kết quả

| | Sản phẩm | Dòng | Độ phủ dòng |
| --- | --- | --- | --- |
| v5 (tái dựng bằng hoàn nguyên mọi thay đổi v6; khớp đúng `v5_metrics.json`: 23.520 / 116.499) | 23.520 | 116.499 | **17,4105%** |
| v6 | 24.061 | 120.917 | **18,0708%** (+0,66 điểm; ngưỡng dừng giảm quá 3 điểm: không chạm) |

Tổng đổi so với v5: 649 sản phẩm, 4.759 dòng (563 được gán thêm, 22 bị bỏ gán, 64 đổi loại). Số loại hàng có sản phẩm: 176 → 171. Chi tiết từng sản phẩm: `v6_doi_so_voi_v5.csv`; số liệu: `v6_metrics.json`. Lệnh: `PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/evaluate_v6.py` (log `logs/v6_evaluate_2.log`).

## 2. Từng thay đổi (hoàn nguyên MỘT thay đổi khỏi v6; 10 ví dụ mỗi cơ chế: `v6_co_che.csv`)

| # | Thay đổi | Sản phẩm đổi | Dòng | Gán thêm / bỏ gán / đổi loại | Mẫu v5 sửa |
| --- | --- | --- | --- | --- | --- |
| 1 | Danh sách nhiều chất theo CẤU TRÚC (vai trò hiệu chuẩn/kiểm chuẩn) | 625 | 4.708 | +562 / −0 / 63 | mẫu 2, mẫu 6 |
| 2 | Tách "Cal" dính CamelCase (TruCal) | 2 | 5 | +1 / −0 / 1 | mẫu 17 |
| 3 | Họ SH không nhận danh từ đầu "ống" | 11 | 22 | +0 / −11 / 0 | mẫu 30 |
| 4 | Bơm tiêm: loại trừ "khí máu" | 11 | 24 | +0 / −11 / 0 | mẫu 5 |
| 5 | Bỏ khai báo trực tiếp `catheter` của KIM-LUON | 0 | 0 | 0 | (không mẫu) |

### 2.1 Danh sách nhiều chất theo cấu trúc (mẫu 2, 6)
- Cơ chế (`Catalog.list_size`, cờ `FEATURES["nhieu_chat_cau_truc"]`): chỉ cho vai trò hiệu chuẩn/kiểm chuẩn (luật `da_thong_so` của `loai_hang_nhieu_chat.csv`). Danh sách = phần sau dấu ":" cuối, hoặc (không có ":") phần sau từ chỉ vai trò. Các mục cách nhau bởi `,` `;` `/` `và`; nội dung trong ngoặc bỏ. Một mục tính khi có 1–3 từ (mục đầu không dấu ":" chỉ lấy từ cuối, vì phía trước là chữ đệm "xét nghiệm") và không có từ nào thuộc `config/loai_hang_muc_khong_phai_chat.csv` (mức, huyết thanh, nước tiểu, hộp, chữ đệm...). Mỗi mục quy về một danh tính: chất của từ điển mà nó khớp (ALT và GPT là một; CRP và CRP-hs là một), không khớp thì từ gốc. Từ 2 danh tính khác nhau là đa thông số. Không cần chất có trong từ điển (Iron, Cholinesterase, P.Amy).
- Bản đầu (chỉ tách theo dấu) gán oan 1.010 sản phẩm: mục "huyết thanh và huyết tương", "nước tiểu/dịch não tủy", "mức thấp/cao", "hộp ≥ 20 ml" bị đếm như chất. Đã thêm danh sách từ không phải chất, đếm theo danh tính; còn 625.
- **Kiểm ca gán oan**: xem 45 sản phẩm ngẫu nhiên (seed 7) trong `v6_da_thong_so_moi.csv` (625 dòng, cột nhãn trống để chủ dự án chấm). Theo đọc của tôi (nhãn AI, chưa duyệt): khoảng 2–3/45 đáng ngờ, ví dụ `Control máy Ion đồ/ Wash Solution` (Control và dung dịch rửa, không phải hai chất). Trong 64 ca đổi loại trước đó, tôi thấy khoảng 6 đáng ngờ: `Urea/bun` (hai tên một chất, không nhận ra "bun" cùng chất Urea), `HCG, beta-HCG` (một chất, hai tên), `Dung dịch kiểm chuẩn ... Chứa muối, dung dịch đệm, Albumin` (liệt kê thành phần), `CRP Turbi WR Calibrator SET ... /TA105S/Arc hem...` (mã hãng), `Total Protein in Urine/CSF`. Ước lượng độ chính xác khoảng 90–95%, **chưa có nhãn của chủ dự án**; cách giảm tiếp: thêm từ vào `loai_hang_muc_khong_phai_chat.csv` (không cần sửa code).
- Hạn chế: không có "và" tiếng Anh (`and`); nếu từ chỉ vai trò chỉ khớp bằng mã Latin ngắn (qc, ctl, cal) và không có ":" thì không tìm được danh sách; tên có danh sách đứng trước từ vai trò không nhận.

### 2.2 "Cal" dính liền (mẫu 17)
- Đo mọi token chứa "cal" trong tên (`v6_explore.py cal`, 91 token khác nhau): **tiền tố `cal-` bắt nhầm** calcium (330 sản phẩm), calci (109), calcitonin, calprotectin...; **hậu tố `-cal` bắt nhầm** medical (15), decal (15), trocal (10), clinical, optical, surgical, pathological, conical, helical... Nên không dùng mẫu "cal dính đầu/cuối" theo chữ thường.
- Chốt: chỉ tách khi "Cal" **viết hoa chữ đầu và dính CamelCase** (`[a-z]Cal(?![a-z])` hoặc `Cal(?=[A-Z])`), thành "Tru Cal" rồi dùng luôn từ vai trò `cal` có sẵn (`config/loai_hang_tach_camel.csv`, cờ `tach_camel`). Trong tên thật chỉ có 3 kiểu: TruCal (6), DutchCal (1), NormaCal3 (1; tách thành "Norma Cal3" nhưng "cal3" không khớp từ vai trò `cal`, nên không đổi). Medical, decal, calcium, MEDICAL, AUTOCAL giữ nguyên (test).
- Giới hạn: tên viết hoa toàn bộ (`AUTOCAL H`, `MULTICAL`, 10 sản phẩm) không bắt được. Kết quả: 2 sản phẩm đổi, cả hai đúng (TruCal Albumin → hiệu chuẩn Albumin; `... (TruCal U)` nhiều chất → đa thông số), `v6_cal_token.csv`.

### 2.3 Danh từ đầu họ SH (mẫu 30) và mã Latin ngắn "Alt"
- **Vì sao qua được**: họ SH (và SH-DTS) không có dòng `cho_phep = 1` trong `loai_hang_dau_danh_tu.csv` (họ theo chất phân tích: danh từ đầu là chính chất), nên `head_allowed` trả `khong_kiem`; chỉ còn danh sách phụ kiện chặn ở đầu tên, mà "ống nghiệm" không có trong đó. Tên có "Alt" (nhận ALT qua mã Latin) + "nước tiểu" + mặc định thuốc thử → `SH.ALT.THUOC_THU.NIEU`.
- **Sửa ở mức luật**: `config/loai_hang_dau_danh_tu_chan.csv` (họ khai báo danh từ đầu KHÔNG nhận; cờ `chan_dau`): SH và SH-DTS không nhận "ống". Ảnh hưởng 11 sản phẩm, 22 dòng, đều là ống thật: Ống nghiệm Glucose (6 tên, trước đây thành `SH.GLU.THUOC_THU`), ống nhựa môi trường nuôi cấy, ống nước tuần hoàn HbA1c, bộ ống dẫn canxi, mẫu 30.
- **Mã Latin ngắn có khớp "Alt" viết hoa chữ đầu không**: có (`norm_latin` hạ chữ thường rồi so). Đã thử hai cách, **không giữ cái nào**:
  - bỏ mọi token ASCII 2–4 chữ viết Hoa chữ đầu (Alt, Glu, Cre): 1.244 sản phẩm, 5.636 dòng mất loại hàng (Phim, Urea, Mask, Uric... cũng viết Hoa chữ đầu), `v6_explore.py title`;
  - coi từ ngay sau "máy"/"hệ thống" là tên máy: chỉ đổi 2 sản phẩm, không ca nào đúng (`Bơm tiêm dùng cho máy 50ml` mất BT.50, `Mặt nạ thở máy CPAP` đổi họ). Đã bỏ khỏi code.
  Kết luận: mẫu 30 được xử lý bằng chặn danh từ đầu, không bằng luật mã Latin.
- Đề xuất ngoài phạm vi, **chưa làm**: cùng lỗ hổng cho họ không có danh sách còn thấy ở `Chỉ tan tổng hợp ... Calcium Stearate` (chỉ khâu, `SH.CA.THUOC_THU`, 12 sản phẩm) và `Đường glucose` (đường uống nghiệm pháp, `SH.GLU.THUOC_THU`, khoảng 20 sản phẩm); "chỉ" trùng với "chỉ số" nên cần chặn theo cụm hai từ.

### 2.4 Bơm tiêm lấy khí máu (mẫu 5)
Thêm `khi mau` vào `tu_loai_tru` của họ BT (một dòng config, có lý do trong cột ghi chú). 11 sản phẩm (24 dòng) hết bị gộp vào bơm tiêm thường; không sản phẩm nào được gán mới.

### 2.5 Bỏ `catheter` của KIM-LUON
Xóa dòng `KIM-LUON,catheter` (giữ `thanh` của nhóm test nhanh). Đo: **0 sản phẩm đổi** trên dữ liệu 23/11. Tên "Bộ catheter tĩnh mạch trung tâm" không được gán KIM-LUON dù có hay không có dòng đó (kiểm thủ công), nên giả thuyết "dòng này kéo bộ catheter vào" **không có bằng chứng trên dữ liệu**; vẫn bỏ theo chỉ đạo. Hệ quả: hai test của v4/v5 giữ ca D "Bộ catheter đo ALTMTT kim luồn 16G" phải sửa (`tests/test_loai_hang_v4.py`); ca đó không còn qua kiểm danh từ đầu.

## 3. Kiểm các mẫu cũ (cấu hình v6)

| Mẫu | Kết quả |
| --- | --- |
| v5 (30 cặp, 25 D, 5 S) | **5/5 ca S hết sai** (mẫu 2, 5, 6, 17, 30); 25/25 ca D giữ đúng (`mau_v5_kiem_v6.csv`) |
| v4 (30 cặp, 26 D, 4 S) | 26/26 D giữ đúng; 4/4 S hết sai (`mau_v4_kiem_v6.csv`) |
| v3 | 23/23 D giữ đúng; 5/5 S hết sai; 2 ca nhãn "?" (1 đổi, 1 không đổi) (`mau_v3_kiem_v6.csv`) |
| Mẫu bị loại oan (danh từ đầu) | 11/11 ca S được gán; 8/8 ca D vẫn bị loại (`rot_dau_danh_tu_v6_kiem.csv`) |

Ghi chú: nhãn v5 của mẫu 2 và 6 là "S" chính vì những lỗi v6 sửa, nên "hết sai" ở đây là kiểm lại từng ca đã biết, không phải đo độ chính xác tổng quát.

## 4. Mẫu mới và kiểm tra

- Mẫu 30 cặp mới: `sample_to_review_v6.csv` (seed 20261130; loại 170 sản phẩm đã vào mẫu v1–v5; 166 loại hàng ứng viên). Cột nhãn để trống: **chờ chủ dự án (hoặc AI được chủ dự án giao) chấm**.
- Test: `tests/test_loai_hang_v6.py` (19 test: mẫu 2, 5, 6, 17, 30; ca đối chứng calcium, medical, decal; mục không phải chất; công tắc); toàn bộ 423 test OK (404 trước; sửa 2 test v4 liên quan catheter).
- `gold_load.py --sample 24` (`logs/gold_sample24_v6.log`, `reconcile_20261129_231823_sample.json`): đối chiếu 34/34, `loai_hang_co_san_pham` 149 (mẫu). **Không chạy Gold đầy đủ**; `gold` hiện hành vẫn là lượt v5 (kiểm lại: 1.031.433 dòng).

## 5. Lịch chạy Chủ nhật 6/12 có tự nạp mã v6 không? **CÓ, nếu để nguyên.**

**Cập nhật 29/11 (task 5)**: chủ dự án quyết GIỮ lịch; lượt 6/12 sẽ nạp luật v6 hoặc v7 vào Gold. Các cách chặn dưới đây không áp dụng; mục giữ lại làm bằng chứng cơ chế.

- Chuỗi: Task Scheduler → `scripts\run_pipeline.ps1` → `src/run_pipeline.py` → `src/gold_load.py` → `default_catalog(ROOT)` đọc `src/loai_hang.py` và `config/loai_hang_*.csv` **từ thư mục làm việc trên Windows** (không qua git). Silver không bị ảnh hưởng (chỉ Gold gọi loại hàng).
- Vì vậy **"tạm không commit" KHÔNG chặn được**: file đã nằm trong thư mục repo (thư mục `/project` của sandbox là thư mục repo trên Windows), lượt 02:17 Chủ nhật sẽ nạp luật v6 vào `gold` khi mẫu v6 chưa duyệt.
- Cách chặn, chủ dự án chọn một (tôi chưa làm cái nào):
  1. Tắt lịch tới khi duyệt: `Disable-ScheduledTask -TaskPath '\EGP\' -TaskName 'run_pipeline'` (bật lại: `Enable-ScheduledTask`).
  2. Đưa các file v6 ra khỏi thư mục làm việc tới khi duyệt: `git stash push` (hoặc nhánh riêng) cho `src/loai_hang.py`, `config/loai_hang_rules.csv`, `config/loai_hang_dau_danh_tu.csv` và bốn file `config/loai_hang_muc_khong_phai_chat.csv`, `loai_hang_tach_camel.csv`, `loai_hang_dau_danh_tu_chan.csv` (file mới chưa theo dõi: `git stash push -u`). Khi đó `tests/test_loai_hang_v6.py` và `test_loai_hang_v4.py` cũng phải theo, nếu không test lỗi.
  3. Nếu muốn giữ mã trong cây làm việc: tôi thêm một công tắc `config` mặc định TẮT cho ba cơ chế mã (2 dòng config bơm tiêm và catheter phải hoàn nguyên tay). Chưa làm vì cần chủ dự án quyết.
- Lưu ý cho sáng thứ Hai: Gold hiện hành là v5, nên `dap_an.md` còn đúng 15 dòng. Sau khi v6 vào Gold, dòng `SH.GLU.THUOC_THU` / `cái` (toàn bộ là "Ống nghiệm Glucose (Glucose tubes)", 12 dòng sạch trong 36 tháng) sẽ biến mất (14 dòng còn lại không đổi theo đo trên các cặp đó).

## 6. Chưa làm / chờ
- Chủ dự án chấm `sample_to_review_v6.csv` (30 cặp) và `v6_da_thong_so_moi.csv` (hoặc một phần).
- Quyết định chặn lịch 6/12 (mục 5).
- `docs/data_rules.md` chưa cập nhật (luật v6 chưa duyệt).
