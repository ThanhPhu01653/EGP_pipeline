# Khảo sát giá nghi nhập thành tiền (Phần C) và số lưu hành (Phần D) — chỉ đọc

Nguồn: Silver run `20261026_001547_109203` (1.001.706 dòng). Script: `survey_price_reg.py` (cùng thư mục; `.venv-docker/bin/python reports/survey_price_reg/survey_price_reg.py`, seed 20261026). Không sửa file ngoài hai thư mục output. Số chi tiết ở các CSV và `summary.json`.

## Phần C — giá nghi bị nhập thành tiền

Phương pháp (đúng đặc tả): quần thể P = identified, quantity > 1, unit_price > 0 → **597.548 dòng**. Chỉ comparison_key có >= 3 dòng trong P (**42.521 nhóm**, **393.192 dòng được đánh giá**); r = giá / trung vị giá nhóm (trung vị tính trên P). Nhãn: `suspected_total` nếu |r/quantity − 1| ≤ 0,1; `price_outlier` nếu r ≥ 10 mà không phải suspected_total. Biến thể kiểm tra độ bền: trung vị tính trên mọi quantity (≥ 1) của key (396.270 dòng được đánh giá).

### C1–C3. Số dòng và phân bố

| Nhãn | Dòng | % dòng đánh giá | % quần thể P |
|---|---|---|---|
| suspected_total (ngưỡng 0,1) | **166** | 0,0422% | 0,0278% |
| price_outlier (r ≥ 10) | **260** | 0,0661% | 0,0435% |

Phân bố theo quantity (`C_quantity_distribution.csv`, `C_suspected_total_top_quantities.csv`):

| quantity | Dòng đánh giá | suspected_total | % trong nhóm quantity | price_outlier | % |
|---|---|---|---|---|---|
| 2 | 17.508 | 101 | 0,577% | 32 | 0,183% |
| 3 | 10.319 | 15 | 0,145% | 12 | 0,116% |
| 4 | 10.097 | 13 | 0,129% | 10 | 0,099% |
| 5 | 13.409 | 12 | 0,090% | 18 | 0,134% |
| 6–10 | 32.222 | 11 | 0,034% | 16 | 0,050% |
| 11–20 | 33.902 | 5 | 0,015% | 18 | 0,053% |
| 21–50 | 46.324 | 2 | 0,004% | 37 | 0,080% |
| 51–100 | 32.462 | 2 | 0,006% | 17 | 0,052% |
| > 100 | 196.815 | 3 | 0,0015% | 100 | 0,051% |

Quan sát: 101 trong 166 dòng suspected_total có quantity = 2 (và 141 có quantity ≤ 5); tỷ lệ giảm nhanh khi quantity tăng. Nếu lỗi nhập "tổng tiền thay đơn giá" xảy ra đều theo quantity thì tỷ lệ không giảm như vậy; hình dạng này gợi ý phần lớn là **trùng ngẫu nhiên** (giá thật ≈ 2–5 lần trung vị vì khác quy cách/chất lượng) hơn là lỗi hệ thống. Chưa có bằng chứng từ hồ sơ gốc để kết luận từng dòng.
Mẫu (seed cố định): `C_sample_suspected_total_20.csv` (20 dòng), `C_sample_price_outlier_10.csv` (10 dòng). Một số mẫu suspected_total có r ≈ 2,0 ở q = 2 ("phim xq răng 3 x 4cm" 1.300.000 vs trung vị 650.000; "giường xoa bóp bấm huyệt" 9.800.000 vs 4.900.000; "hóa chất..." r = 1,9–2,0); một số mẫu nằm trong key rác (xem Quan sát thêm). Mẫu price_outlier ở quantity lớn có tỷ giá 12–65 lần trung vị ("test nhanh xét nghiệm hbsag" 50 × 475.000 vs 8.450; "ống mao dẫn lấy mẫu" 300 × 27.510 vs 420) — dạng sai đơn vị/quy cách (giá hộp thay giá test) hơn là "tiền tổng".

### C4. Độ nhạy theo ngưỡng (`C_sensitivity.csv`)

| Ngưỡng | suspected_total | % đánh giá | price_outlier | suspected_total (biến thể) | price_outlier (biến thể) |
|---|---|---|---|---|---|
| 0,05 | 100 | 0,0254% | 264 | 100 | 257 |
| 0,1 | 166 | 0,0422% | 260 | 183 | 254 |
| 0,2 | 359 | 0,0913% | 252 | 394 | 245 |

Kết quả ít nhạy với cách tính trung vị (biến thể cho cùng bậc độ lớn).

### C5. Ảnh hưởng lên 20 comparison_key nhiều dòng nhất (`C_impact_top20_keys.csv`)
- Quần thể: dòng identified, giá > 0, mọi quantity; loại các dòng suspected_total (ngưỡng 0,1) khỏi key.
- **Cả 20 key đều có 0 dòng suspected_total bị loại** → trung vị và trung bình trước/sau giống hệt nhau (ví dụ `nhựa y tế việt nam|kr|cái` 327 dòng: trung vị 1.300, trung bình 1.415,31; `dược phẩm cửu long|bt.vkc.01|cái` 702 dòng: 595 / 837,11).
- Điều đáng chú ý ở top 20 không phải suspected_total mà là chênh trung bình–trung vị do outlier khác: `tanaphar|bt5.vhk|cái` (261 dòng) trung vị 552 nhưng trung bình 56.567,99 — dạng price_outlier (không bị loại theo đặc tả), cho thấy trung bình rất nhạy với vài dòng giá lớn.

## Phần D — số lưu hành `soLuuHanh` (cột `registration_number_raw`)

### D1. % dòng có soLuuHanh không rỗng
- Toàn bộ: **58.585/1.001.706 = 5,8485%**.
- Theo identity_tier (`D1_nonempty_by_identity_tier.csv`): identified 38.077/641.278 (**5,9377%**); unidentified 18.759/328.130 (5,7169%); pending 1.749/32.298 (5,4152%).
- Theo năm-tháng (`D1_nonempty_by_year_month.csv`, published_date): **0% từ 2023-01 đến 2023-08**; bắt đầu 2023-09 (2,02%) rồi dao động 2,9%–13,45% (cao nhất 2026-06: 13,45%; 2026-10: 10,77%; 2024-01: 11,94%).

### D2. Giá trị khác nhau và dạng định dạng (`D2_format_shapes_top30.csv`)
- 19.423 giá trị khác nhau (sau trim); 19.247 sau chuẩn hóa nhẹ (trim, gộp khoảng trắng, chữ hoa); **3.631 dạng định dạng**.
- Top dạng (chữ số → 9): `9999999ĐKLH/BYT-HTTB` 5.213 (vd 1500164ĐKLH/BYT-HTTB); `999999999/PCBB-HCM` 4.785; `999999999/PCBA-HCM` 4.778; `999999999/PCBB-HN` 4.504; `999999999/PCBB-BYT` 3.460; `999999999/PCBA-HN` 3.282; `9999999ĐKLH/BYT-TB-CT` 2.210; `99999NK/BYT-TB-CT` 1.846; **`-` 992**; `9999NK/BYT-TB-CT` 957; `9999999ĐKLH/BYT-HTTB ngày 99/99/9999` 818; **`.` 813**; ...; **`theo E-HSDT` 438**; **`Theo KQLCNT` 369**.
- Nhận xét: phần lớn là mã đăng ký/công bố (ĐKLH = đăng ký lưu hành, PCBA/PCBB = phân loại/công bố trang thiết bị, NK = nhập khẩu) cộng giá trị giữ chỗ ("-", ".", "theo E-HSDT", "KHÔNG ÁP DỤNG"...). Cùng một số có thể xuất hiện ở nhiều biến thể ("SỐ: ... NGÀY ...").

### D3. Số manufacturer_key trên mỗi soLuuHanh (chỉ identified; `D3_*`)
- 38.077 dòng identified có soLuuHanh, **13.764 giá trị khác nhau** (chuẩn hóa nhẹ). Phân bố số manufacturer_key: 1 key — 12.745 giá trị (27.343 dòng); 2 key — 804 (5.719 dòng); 3 — 139; 4 — 43; 5 — 6; ... tối đa 240. **1.019 giá trị có >= 2 key**; sau khi chỉ giữ giá trị có >= 5 chữ số còn **931**. Giá trị không có >= 5 chữ số (giữ chỗ): 638 giá trị / 4.050 dòng identified.
- Top 20 chung (`D3_soLuuHanh_with_2plus_manufacturer_keys_top20.csv`) bị chiếm bởi giá trị giữ chỗ: "-" 240 key, "." 210, "KHÔNG ÁP DỤNG" 80, "THEO E-HSDT" 55, "NHƯ TRONG HSDT" 49... → bản chỉ giá trị có số `D3_..._digits_only.csv`.
- Top (chỉ giá trị có số) — ứng viên gộp sót / dùng chung đăng ký: `2300949ĐKLH/BYT-HTTB` (15 key, 22 dòng; các key kiểu "hãng sản xuất rolan thuộc ackermann", "hãng sản xuất anton hipp" — key hãng chứa chuỗi mô tả chưa sạch); `220000/256/PCBMB-ĐNA` (11 key); `180001893/PCBA-HCM` (7 key, 45 dòng: "nam khoa", "dịch vụ và thương mại nam khoa biotek"); `220001804/PCBB-BYT` (5 key: "mani hanoi co ltd pho yen factory" / "mani ha noi ..."); `240000049/PCBA-HCM` (ningbo greetmed medical instrument ...); `2100032ĐKLH/BYT-TB-CT` (4 key: "dược phẩm cửu long", "cửu long", "cpdp cửu long"); `170000953/PCBA-HCM` ("ningbo greetmed medical instrument" 22 / "greetmed" 4 / "ningbo greetmed"); `250003210/PCBB-HCM` và `240000007/PCBB-BYT` (các biến thể Sysmex); `190001447/PCBA-HN` ("đầu tư y tế an phú" nhiều dòng); `220000004/PCBB-NĐ` ("an lành" / "đầu tư và thương mại an lành").
- Quan sát: có hai loại nguyên nhân khác nhau — (a) biến thể tên cùng công ty (cửu long, greetmed, an lành, an phú, mani ha noi/hanoi) → ứng viên cho alias; (b) số đăng ký của **đơn vị nhập khẩu/phân phối** (PCBA/PCBB do nhà phân phối công bố) dùng chung cho nhiều hãng sản xuất khác nhau (nam khoa, sysmex...) → soLuuHanh không đồng nghĩa một hãng, không nên dùng để gộp tự động.

### D4. Số soLuuHanh khác nhau trên mỗi comparison_key (`D4_*`)
- 25.445 comparison_key identified có soLuuHanh: **21.930 key (86,2%) chỉ 1 giá trị**; 2 giá trị — 2.436 key; 3 — 696; 4 — 257; 5 — 82; 6 — 29; 7 — 11; 8 — 4. **3.515 key có >= 2 giá trị**.
- Top 20 key nhiều soLuuHanh nhất (8–6 giá trị; `D4_comparison_keys_with_most_soLuuHanh_top20.csv`): chủ yếu key Nhựa y tế Việt Nam (`btk10: mpv|cái`, `btk5: mpv|cái`, `mpv|cái`, `odd: mpv|cái`, `dhd: mpv|cái`, `btk20: mpv|cái`, `kt01: mpv|cái` — các chuỗi: "NHƯ TRONG HSDT", "B03/2022/PL-MPV NGÀY ...", 220000012/PCBB-NB...), `công nghệ y tế i med|imed|đôi` (8), `merufa|gsa-3006|can` (7), `medicon|ideng-402|test` (7: SPCĐ-TTB-712-19, 2403123ĐKLH/BYT-HTTB...), `tanaphar|đlg.tnp|cái` (7), `roche diagnostic|03045846122|ml` (7), `intec product|itp01003-ds50|test` (7).
- Nhận xét: nhiều "khác nhau" chỉ là biến thể ghi cùng một số ("180000507/PCBA-HN" với tiền tố "SỐ:", hậu tố ngày, ngoặc kép) hoặc nhiều lần cấp/gia hạn; cần tách token số đăng ký chuẩn trước khi kết luận gộp nhầm. Không dùng được soLuuHanh để kết luận gộp nhầm khi chưa chuẩn hóa token.

## Quan sát thêm (ngoài đặc tả, chỉ ghi nhận)
- Trong tập identified có các `manufacturer_key` thực chất là câu tham chiếu hồ sơ, ví dụ "tham chiếu bảng chào giá" (83 dòng), "hàng thông dụng mua tại việt nam" (82), "đính kèm files theo hsdt" (67), "theo biểu đáp ứng yêu cầu kỹ thuật của e hsdt" (44), "theo bảng đáp ứng thông số kỹ thuật của hàng hóa" (30)… (ít nhất 473 dòng với các mẫu đã thử). Các key này xuất hiện trong mẫu suspected_total và làm "nhóm" so sánh giá không có ý nghĩa.

## Hạn chế
- Phần C dùng quần thể quantity > 1 nên bỏ các dòng quantity = 1; trung vị nhóm tính trên quần thể này (đã có biến thể trung vị mọi quantity).
- `suspected_total` dựa vào quan hệ r ≈ quantity, không phân biệt được "giá thật gấp q lần trung vị".
- Phần D nhóm theo chuỗi soLuuHanh đã chuẩn hóa nhẹ (không tách token số đăng ký; một ô có thể chứa nhiều số).
