# Khảo sát định hướng bệnh viện (17/11/2026) — chỉ đọc

Nguồn: Gold `gold` qua ATTACH READ_ONLY, Silver run `20261115_184419_043679`, Bronze 183 file. Không sửa `src/`, `config/`, Silver, Gold. Script ở thư mục này; đầu ra thô: `q1_nhom_output.txt`, `q1b_group_source_output.txt`, `q2_bronze_fields_output.txt`, `q3q4_output.txt`. Chạy: `PGHOST=host.docker.internal PYTHONPATH=src:reports/hospital_orientation .venv-docker/bin/python reports/hospital_orientation/<script>.py`.

## 1. Danh mục (`dim_nhom_hang`)
- **Nguồn**: 20 nhóm + dòng -1 = 21 dòng (`gold_load.py`, `d_group`: các cặp `product_group_l1`/`product_group_l2` phân biệt của Silver). Cột `ma_nhom_phu_luc` chỉ có giá trị cho `N01`–`N09`.
- **Luật gán nhóm cho từng dòng Silver** (`product_groups.py`, `config/product_group_rules.json`): mã HS (`maHs`) hợp lệ → keyword trên tên thiết bị → nhóm đa số ≥ 60% trong cùng `comparison_key` → `Chưa phân loại`. Nguồn gán (Silver, 1.001.706 dòng): keyword 44,47%, hs 30,99%, unclassified 18,73%, key_majority 5,81%.
- **`config/reference/bhyt_phu_luc_01.csv`**: 351 mục (351 mã `ma` khác nhau, dạng `N01.01.010`), 9 nhóm `N01`–`N09`, 35 nhóm con (`nhom_con`), cột `don_vi_tinh`, `ghi_chu` (27 mục), `muc_thanh_toan_dong` (20), `muc_thanh_toan_don_vi` (18), `trang_pdf`. Đây là Phụ lục 01 (danh mục vật tư y tế thanh toán BHYT, TT 04/2017/TT-BYT hợp nhất 14/VBHN-BYT 2025): chỉ có vật tư y tế; KHÔNG có hóa chất xét nghiệm, thuốc, máy.
- **Có cột nối sản phẩm với mã danh mục BHYT không?** Không. Chỉ có nhóm cấp 1 (`N01`–`N09`) gắn qua từ khóa; mã mục 351 dòng và 35 nhóm con không có trong Silver, Gold hay view. CSV chỉ dùng để sinh từ khóa (`keyword_origin`: 401 cụm từ khóa).
- **Độ phủ** (`q1_nhom_output.txt`): mọi dòng fact có `group_key` ≠ -1 (0 dòng -1); 206.205/206.205 sản phẩm có nhóm (nhóm xuất hiện nhiều nhất của sản phẩm). Nhưng 187.595 dòng (18,73%) ở `Vật tư, vật phẩm khác / Chưa phân loại`, thêm 4.654 dòng (0,46%) ở `Khác`; ở mức sản phẩm 61.894/206.205 (30,0%) có nhóm chính là `Chưa phân loại`. Phân bố dòng: Hóa chất xét nghiệm 348.673 (34,81%); Chưa phân loại 187.595 (18,73%); N07 83.487 (8,33%); N03 59.610 (5,95%); N05 39.800; N04 38.407; Máy, thiết bị 33.185 (3,31%); N06 31.820; N02 30.999; còn lại dưới 3% mỗi nhóm. Một sản phẩm có thể có dòng thuộc nhiều nhóm: 194.986 sản phẩm một nhóm, 10.288 hai nhóm, 931 từ ba nhóm trở lên.

## 2. Bronze: trường nhóm TBYT / phân loại / số lưu hành (1.001.706 dòng, toàn bộ 183 file)
Không có trường riêng cho nhóm 1–6 hay phân loại A/B/C/D. Trường liên quan và tỷ lệ khác rỗng: `maHs` 47,77%; `soLuuHanh` 5,85%; `chungLoai` 3,05% (đọc 25 giá trị phổ biến nhất: hầu hết là rác như "-", ".", "Theo KQLCNT", "xxx", tên hãng; KHÔNG phải phân loại); `cauHinh` 71,47%; `kyMaHieu` 69,72%; `nhanHieu` 69,65%; `hangSanXuat` 69,90%; `namSanXuat` 64,27%; `decisions` 4,85%. `type` và `tab` là hằng số (`HANG_HOA`, `THIET_BI_VAT_TU_Y_TE`). Trong văn bản tự do: "phân loại ... loại A/B/C/D" ở `cauHinh` 2.109 dòng (0,21%) và ở `kyMaHieu`, `chungLoai`, `tenThietBi` dưới 400 dòng mỗi trường; "nhóm 1–6" 484 dòng ở tên (0,05%), đa số là nhóm khác nghĩa (nhóm chất chuẩn). Kết luận: phân loại theo Thông tư quản lý TTBYT (A–D) và nhóm thầu 1–6 không có trong dữ liệu nguồn để khai thác có hệ thống.

## 3. Vật tư tiêu hao hay thiết bị lớn (dòng sạch `price_flag = 'none'`; 450.805 dòng)
Định nghĩa: SP>=3 / SP>=10 = sản phẩm có từ 3 / 10 dòng sạch (toàn cục); `% dòng` = tỷ lệ MỌI dòng của nhóm nằm trong các sản phẩm đó; `nhiều mã` = `model_raw` có dấu `,` `;` `/` hoặc xuống dòng giữa hai đoạn chữ (cận trên: dấu `/` có thể nằm trong một mã), tính trên dòng có model. Khoảng giá = P25–P75 của trung vị giá từng sản phẩm (đồng).

| Nhóm | Dòng | SP>=3 | SP>=10 | % dòng SP>=3 | % dòng SP>=10 | Trung vị giá dòng sạch | Khoảng giá SP (P25–P75) | % nhiều mã |
|---|---|---|---|---|---|---|---|---|
| Hóa chất, sinh phẩm | 348.673 | 17.930 | 5.515 | 53,6 | 37,7 | 483.000 | 50.925–3.330.000 | 5,5 |
| Chưa phân loại | 187.595 | 7.118 | 812 | 19,2 | 6,6 | 283.395 | 49.500–2.700.000 | 15,8 |
| N07 (TB chuyên khoa) | 83.487 | 5.708 | 1.369 | 48,1 | 26,5 | 1.670.000 | 451.000–7.500.000 | 46,5 |
| N03 (bơm kim tiêm, dây truyền, găng) | 59.610 | 2.491 | 811 | 54,6 | 43,5 | 2.940 | 2.270–360.000 | 19,7 |
| N05 (kim, chỉ khâu) | 39.800 | 2.488 | 647 | 51,4 | 31,3 | 55.000 | 24.758–281.500 | 13,3 |
| N04 (ống thông, dẫn lưu) | 38.407 | 2.017 | 657 | 50,7 | 37,1 | 15.750 | 10.500–2.900.000 | 35,0 |
| Máy, thiết bị y tế | 33.185 | 1.764 | 322 | 31,1 | 14,5 | 27.200.000 | 4.172.740–360.000.000 | 15,5 |
| N06 (cấy ghép) | 31.820 | 2.495 | 630 | 49,0 | 26,0 | 12.000.000 | 2.890.000–38.300.000 | 48,6 |
| N02 (băng, gạc) | 30.999 | 1.685 | 514 | 51,0 | 35,6 | 11.700 | 2.500–82.200 | 6,8 |
| Vật tư phòng xét nghiệm | 28.935 | 1.309 | 446 | 58,2 | 45,8 | 840 | 649–60.500 | 4,0 |
| Dung dịch rửa máy, khử khuẩn | 27.343 | 1.717 | 644 | 53,7 | 40,5 | 550.000 | 20.991–1.950.000 | 4,4 |
| N01 (bông, sát khuẩn) | 18.215 | 1.102 | 319 | 46,3 | 30,3 | 55.775 | 14.500–143.500 | 5,0 |
| Dụng cụ phẫu thuật | 16.657 | 1.413 | 426 | 41,5 | 24,4 | 1.807.500 | 299.125–6.500.000 | 28,5 |

(Các nhóm nhỏ hơn: xem `q3q4_output.txt`.) Toàn bộ dòng sạch: 100% nằm trong sản phẩm có ≥ 3 dòng sạch (hệ quả của luật `no_group`), 65,5% trong sản phẩm ≥ 10.

Đọc kết quả (nhận định, chưa kiểm với người dùng bệnh viện): giá tham khảo đáng tin hơn ở nhóm mua lặp lại nhiều, ít ô nhiều mã, giá thấp: vật tư phòng xét nghiệm, N03, N02, N01, dung dịch rửa máy/khử khuẩn, hóa chất xét nghiệm (nhiều dòng lặp, 5,5% nhiều mã, nhưng khoảng giá giữa các sản phẩm rất rộng nên phải tra theo sản phẩm, không theo nhóm). Nên chỉ liệt kê, kèm cảnh báo: máy/thiết bị lớn (14,5% dòng ở SP>=10; giá phụ thuộc cấu hình), N06 và N07 (46–49% ô model nhiều mã), dụng cụ phẫu thuật, và `Chưa phân loại` (6,6%).

## 4. Xuất xứ
- **Độ phủ** trên 642.858 dòng identified: 625.056 (97,23%) có nước xác định; 17.802 (2,77%) `Không xác định`. `dim_xuat_xu` 78 dòng.
- **Dòng sạch theo vùng** (identified): Việt Nam 88.150 (trung vị 9.150 đ); Trung Quốc 70.616 (30.000); Âu–Mỹ–Nhật–Úc 231.574 (1.370.628); khác 53.204 (180.000); không xác định 7.261. Các trung vị này KHÔNG so sánh được vì khác loại hàng (Âu–Mỹ chủ yếu hóa chất/thiết bị đắt).
- **So sánh trên cùng loại hàng**: (A) cùng `product_key` ở ≥ 2 vùng, mỗi vùng ≥ 3 dòng sạch: chỉ 2 sản phẩm (Việt Nam vs Trung Quốc) và 17 (Việt Nam vs Âu–Mỹ–Nhật), 1 (vs khác) toàn bộ nhóm: không đủ để kết luận, vì `product_key` đã chứa hãng nên mỗi sản phẩm gần như chỉ có một xuất xứ. (B) cùng tên hàng hóa (chữ thường) và đơn vị so sánh, khác hãng: trung vị tỷ lệ giá vùng/Việt Nam (khoảng P25–P75), số cặp tên-đơn vị: Trung Quốc 0,86 (0,64–1,19), 272 cặp; Âu–Mỹ–Nhật–Úc 1,40 (1,07–2,29), 196 cặp; vùng khác 1,12 (0,81–1,64), 199 cặp. Theo nhóm: Trung Quốc rẻ hơn ở N05 (0,60) và N02 (0,60), N03 (0,77), Hóa chất (0,85), nhưng đắt hơn ở N07 (1,20) và Máy (1,25, 13 cặp); Âu–Mỹ–Nhật đắt hơn Việt Nam ở mọi nhóm đo được (N03 1,96, Hóa chất 1,34, Máy 1,87, N07 1,28). Nhiều nhóm chỉ có vài cặp (N06: 1–2 cặp): không dùng.
- **Hạn chế**: cặp (B) chỉ khớp khi tên giống hệt, không bảo đảm cùng quy cách/cấu hình/thương hiệu; chỉ ~200–270 cặp so với hàng chục nghìn tên; xuất xứ gần như trùng với hãng (chênh lệch giá là chênh lệch thương hiệu, không chỉ nước); dòng `price_flag='none'` đã lọc theo trung vị từng sản phẩm; trung vị của các tỷ lệ không có khoảng tin cậy chính thức; nhãn vùng "Âu–Mỹ–Nhật–Úc" tôi tự chọn danh sách nước (xem script) — chủ dự án chưa duyệt.

## 5. Crawler (`src/equipments_crawl.py`)
- **Checkpoint** (`config/equipments_checkpoint.json`): 183 chunk, 1.001.706 dòng; chunk cuối `2026-10-17_2026-10-24` mới có `coverage.end = 2026-10-17`, 312 dòng, `closed: false`. Các chunk trước đó đã đóng.
- **Lệnh chạy**: file không có `argparse`; `main()` chạy cố định `CRAWL_START = 2023-01-01` đến `CRAWL_END = hôm qua` (tính từ `date.today()`), làm tròn theo khoảng 8 ngày. Trên Windows: `cd` vào thư mục dự án rồi `python src\equipments_crawl.py` (Python của dự án). Mỗi lần chạy duyệt lại cả 183+ chunk (một lần đếm số dòng mỗi chunk để so với checkpoint; chunk đã đóng và khớp thì bỏ qua), chạy lại 2 chunk cuối (`LOOKBACK_CHUNK = 2`) và chunk chưa đóng, rồi kéo các chunk mới; ghi `.tmp` rồi đổi tên sau khi số dòng khớp. Không nên chạy trong sandbox: đường dẫn trong checkpoint là Windows (`D:\...`), sẽ lệch với chunk đã đóng và dữ liệu thật nằm ở `data/bronze`.
- **Độ trễ**: `time.sleep(2)` trước MỌI request (kể cả request đếm), thêm `sleep(1)` sau mỗi chunk; `PAGE_SIZE = 2500`; timeout (10 s, 30 s); retry 3 lần (backoff 1 s) cho 429/5xx. Ước tính thời gian: ~183 chunk × (2 s đếm + 1 s) ≈ 10 phút để duyệt lại, cộng ~3 request/trang với chunk mới.
- **Thử API** (sandbox, 17/11 theo giờ máy: `date` = 22/11/2026, tức lệch ngày hội thoại; chỉ đếm với `pageSize` 1–5, KHÔNG ghi file Bronze, không ghi checkpoint; lệnh: `/tmp/probe.py`, `/tmp/probe2.py`): API còn trả dữ liệu, không cần đăng nhập, mỗi request ~2 s. `2026-10-17` → 312 dòng (khớp checkpoint); `2026-10-18` → 0 (Chủ nhật); `10-18..10-24` → 5.124; `10-25..10-31` → 2.254; `11-01..11-08` → 6.677; `11-09..11-16` → 6.389; `11-17..11-22` → 8.313 (thời điểm đo). Tổng khoảng 28.757 dòng mới so với Bronze hiện có, sẽ thay đổi khi crawl vì kết quả đăng muộn.
- Hệ quả khi kéo thêm: Silver đã đóng (run `20261115_184419_043679`) và Gold sẽ phải chạy lại để có dữ liệu mới; chưa quyết.

## Phát hiện chính và câu hỏi cần quyết
1. Danh mục BHYT chỉ gắn ở cấp nhóm N01–N09 (351 mục và 35 nhóm con chưa nối); hóa chất xét nghiệm (34,8% dòng) và máy không có danh mục tham chiếu trong repo; 18,7% dòng chưa phân loại.
2. Nguồn không có nhóm TTBYT 1–6 hay phân loại A–D dùng được (`chungLoai` 3,05%, phần lớn rác).
3. Độ tin cậy giá khác nhau rõ giữa nhóm (mục 3); N06, N07 và máy nên chỉ liệt kê.
4. So giá theo xuất xứ cùng sản phẩm gần như không đo được (xuất xứ trùng hãng); chỉ có chỉ báo thô theo tên hàng.
5. API còn kéo được, không cần đăng nhập; còn khoảng 28,8 nghìn dòng mới sau 17/10.
Câu hỏi: (a) kéo thêm Bronze rồi chạy lại Silver/Gold hay giữ mốc 17/10 cho đến sau demo; (b) nối mã mục BHYT (351 mục) bằng khớp tên: làm hay không, ngưỡng chấp nhận; (c) nhóm nào hiển thị giá tham khảo, nhóm nào chỉ liệt kê (mục 3); (d) xử lý 18,7% `Chưa phân loại` trước khi làm trang tra cứu theo danh mục.
