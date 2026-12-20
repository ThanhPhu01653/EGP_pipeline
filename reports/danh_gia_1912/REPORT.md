# Đánh giá mở rộng theo góp ý giảng viên (19/12/2026)

Chỉ đọc Gold và Silver đã đóng băng; mọi mã mới nằm ở `reports/danh_gia_1912/`; không sửa `src/`, `config/`, `sql/gold/`, `tests/`, không chạy Gold hay Silver, không sửa luật hay từ điển theo bộ đề mới. Số trong báo cáo này do `tao_report.py` đọc từ các tệp kết quả (CSV/JSON) cùng thư mục; mã tính từng việc ghi ở mục 8.

## 0. Dữ liệu và hai bộ đề

- **Dữ liệu đóng băng**: Gold lượt `20261213_021701`, Silver `20261213_022504_307584` (1.041.138 dòng), **ngày mốc duy nhất 11/12/2026** (ngày đăng lớn nhất). Mọi cửa sổ thời gian tính lùi từ ngày này. `scripts/kiem_dong_bang.py` chạy đầu phiên: KHỚP bản kê `docs/dong_bang_1912.md` (mã nguồn, Silver 190 tệp, dump Gold). Số liệu lấy từ bản sao chỉ đọc `logs/kt20_cache.duckdb` (dựng 13/12 từ đúng Gold này) và `logs/dg1912_cache.duckdb` (cùng bản sao + cột Silver `quantity`, `identity_tier`); đối chiếu đơn vị-giá-ngày với Gold qua `gold.v_tra_cuu_loai_hang` (mục 7).
- **Bộ "trong mẫu"** = 50 dòng `vidu.xlsx` (yêu cầu báo giá thật, 22/11/2026). **Toàn bộ 50 dòng này là nguồn viết luật loại hàng** (`reports/loai_hang_v1/REPORT.md`: "48 luật nguồn `vidu` (mọi mặt hàng khác nhau trong `vidu.xlsx`)"; `config/loai_hang_rules.csv` có cột `nguon = vidu` cho 23 họ luật; 49/50 mặt hàng nằm trong họ luật nguồn `vidu`; `vidu.xlsx` còn được chạy lại ở v2 và v3 (23–25/11)). Vì vậy **kết quả trên bộ này là kết quả "trong mẫu"**: nó đo hệ thống trên đúng dữ liệu đã dùng để thiết kế luật, không phải khả năng tổng quát hóa. Vẫn tách "cũ/mới" theo từng mặt hàng (mục 1) như đã làm, nhưng ranh giới đó chỉ là mức lộ ở cấp tên hàng; ở cấp họ luật cả 50 đều đã lộ.
- **Bộ "ngoài mẫu"** = `docs/references/50Bo_moi.xlsx`: 50 dòng, 5 yêu cầu báo giá (RQ2600122789, RQ2600123094, RQ2600123236, RQ2600123279, RQ2600124467), 5 đơn vị mua khác hoàn toàn với `vidu.xlsx`, đăng 18–19/12/2026, cùng định dạng cột. Nguồn: mục "Giá từ yêu cầu báo giá" trên Hệ thống mạng đấu thầu quốc gia, chủ dự án xuất ngày 18/12/2026 (ghi cả ở `docs/progress.md`). Dựng thành `bo_de_50_ngoai_mau.xlsx` bằng `dung_bo_de.py` (loại hàng gán tự động bằng bộ máy hiện hành, không gán tay; nhóm thô theo nhóm của loại hàng, mặt hàng không có loại hàng thì theo quy tắc cố định ở `nguon_nhom`). **Không sửa luật, config hay từ điển theo bộ này**; mọi lỗi thấy được ghi ở mục 6.
- Hai bộ được báo song song ở mọi bảng của Việc 3–5. Mã nhận tệp bộ đề làm tham số (`--bo-de đường_dẫn.xlsx[:tên]`).

## 1. Việc 1: mặt hàng nào đã "lộ" khi phát triển (trước 05/12/2026)

Chi tiết: `kiem_tra_lo_du_lieu.md`, `mat_hang_cu_moi.csv` (bằng chứng từng mặt hàng). Theo từng mặt hàng (tên xuất hiện ở tệp git đã theo dõi trước 05/12, bỏ các tệp liệt kê cả bộ): **cũ 22, không xác định 11, mới 17** (50 dòng); riêng 20 mặt hàng của `bo_de_20`: cũ 12, không xác định 4, mới 4. Khi phân tầng, "không xác định" xếp vào **cũ** (cũ 33, mới 17; chủ dự án chốt 19/12). Mã loại hàng của 50 tên không đổi từ 02/12 đến nay (0/50); các thay đổi luật sau 05/12 (v7, sửa sau chấm, NFC, tên nhóm) chỉ đổi tập sản phẩm trong loại hàng và chữ hiển thị. Giới hạn: ngày commit không phải ngày viết; nhiều tên là danh từ chung; không thấy dấu vết khác chưa từng thấy.

## 2. Việc 2: mẫu chấm độc lập

Mẫu 100 dòng, 43 mặt hàng (seed 20261219), tầng nhóm thô × cũ/mới: Hóa chất cũ 21; Hóa chất mới 25; Thiết bị cũ 19; Vật tư cũ 25; Vật tư mới 10. Gán loại hàng tự động cho 20 mặt hàng cũ khác `kiem_thu_20_ketqua.csv`: 0/20. Hai bản `mau_cham_doc_lap_nguoi_1.xlsx`/`_2.xlsx` giống hệt, không giá và không loại hàng; hướng dẫn gửi cho người chấm là `huong_dan_cham_de_hieu.pdf` (cùng tiêu chí với `huong_dan_cham.md`). Mẫu 100 dòng đã gửi giữ nguyên, không rút thêm.

### 2.1 Độ đồng thuận giữa hai người chấm (tính trên nhãn độc lập, trước khi thống nhất)

Nguồn: `da_cham_mau_cham_doc_lap_nguoi_1.xlsx`, `da_cham_mau_cham_doc_lap_nguoi_2.xlsx` (nhãn ở cột I, giữ nguyên, không sửa nhãn nào); mã `tinh_dong_thuan.py` (kết quả đầy đủ ở `ket_qua_cham/`: `ket_qua_dong_thuan.md`, `ma_tran_nham_lan.csv`, `bat_dong.csv`). Mọi dòng đều có nhãn hợp lệ của cả hai người (100/100; không có ô trống, không có nhãn lạ).

- **Tỷ lệ đồng ý thô**: 93,0% (93/100 dòng).
- **Cohen's kappa, 3 nhãn (đúng / không / chưa rõ)**: 0,815 (bootstrap 95% theo dòng 0,670 đến 0,930; 5.000 lần lấy mẫu lại, seed 20261219).
- **Cohen's kappa, gộp "đúng" so với còn lại ("không" và "chưa rõ" gộp)**: 0,865 (bootstrap 95% 0,728 đến 0,970); tỷ lệ đồng ý khi gộp: 95,0%.
- Cách đọc (Landis và Koch, chỉ là quy ước tham khảo): 0,61–0,80 khá, > 0,80 rất tốt. Cả hai kappa nằm quanh ngưỡng 0,8; khoảng bootstrap rộng (khoảng 0,3 điểm) vì chỉ 100 dòng và nhãn lệch nặng về "đúng" và "chưa rõ".

**Ma trận lệch** (hàng = người 1, cột = người 2):

| | đúng | không | chưa rõ | tổng |
|---|---|---|---|---|
| **đúng** | 73 | 1 | 3 | 77 |
| **không** | 0 | 0 | 2 | 2 |
| **chưa rõ** | 1 | 0 | 20 | 21 |
| tổng | 74 | 1 | 25 | 100 |

Gộp "đúng" so với còn lại: cùng "đúng" 73, cùng "khác" 22, người 1 đúng / người 2 khác 4, người 1 khác / người 2 đúng 1.

**Dòng hai người lệch nhau (7 dòng)** (nguyên văn ghi chú của hai người; `bat_dong.csv` có thêm tên, hãng, model, quy cách của dòng trúng thầu):

| Mã dòng | Mặt hàng cần mua | Dòng trúng thầu (tên gốc, rút gọn) | Nhãn người 1 | Ghi chú người 1 | Nhãn người 2 | Ghi chú người 2 |
|---|---|---|---|---|---|---|
| D009 | Dung dịch ly giải (ml) | Hóa chất xác định nồng độ hemoglobin trong máu | đúng | — | chưa rõ | cần dd ly giải, hồ sơ chỉ ghi dd pha loãng |
| D015 | Ống nghiệm PCR 0.1ml (Hộp) | Ống phản ứng realtime PCR 0.1ml (Ống đục) | chưa rõ | ống nghiệm khác ống phản ứng khôgn? | đúng | — |
| D024 | Control P (ML) | Vật liệu kiềm soát chất lượng FT3, FT4, TSH ở nồng độ thấp | không | đây là control L | chưa rõ | nồng độ thấp có phải control P không ?? |
| D047 | Tủ đựng thuốc (Cái) | Tủ đựng tài liệu nhựa 2 buồng KT 186x1200 | không | tủ đựng tài liệu không phải tủ đựng thuốc | chưa rõ | đựng thuốc đi đựng tài liệu |
| D048 | Hộp lưu mẫu (Cái) | Hộp lấy mẫu | đúng | — | chưa rõ | hộp lưu mẫu khác hộp lấy mẫu, quy cách ghi chưa rõ |
| D054 | Amylase (Ml) | Thuốc thử xét nghiệm định lượng Amylase | đúng | — | chưa rõ | vừa dùng được cho máy huyết học và máy sinh hóa??? |
| D079 | Calib (ML) | Chất kiểm chuẩn mức bình thường cho các xét nghiệm đông máu aPTT, PT,  | đúng | — | không | calib (chất chuẩn) khác chất kiểm chuẩn (control) |

Nhận xét (từ bảng trên, chưa kết luận gì thêm): 7 dòng lệch gồm 3 dòng (người 1 "đúng" / người 2 "chưa rõ"), 2 dòng ("không" / "chưa rõ"), 1 dòng ("chưa rõ" / "đúng") và 1 dòng ("đúng" / "không"); phần lớn lệch nằm ở ranh giới "chưa rõ" với hai nhãn kia, chỉ 1 dòng lệch thẳng "đúng" / "không" (D079: chất kiểm chuẩn so với "Calib"). Nhãn "không" rất hiếm (2 và 1 dòng), nên kappa 3 nhãn nhạy với từng dòng. Hai người đã thống nhất lại 7 dòng này (mục 2.2).

### 2.2 Độ chính xác của nhãn "hàng tương tự" (nhãn thống nhất)

Nhãn thống nhất = nhãn chung ở 93 dòng hai người đồng ý + nhãn hai người chốt lại ở 7 dòng lệch (chủ dự án chuyển kết quả: D009 đúng, D015 đúng, D024 chưa rõ, D047 chưa rõ, D048 chưa rõ, D054 đúng, D079 không); tệp `ket_qua_cham/thong_nhat.csv` (100 dòng). Số liệu đầy đủ: `ket_qua_cham/do_chinh_xac.csv`, `ket_qua_dong_thuan.md`. **Định nghĩa**: chặt = đúng / tất cả dòng ("chưa rõ" tính không đạt); lỏng = đúng / (đúng + không), **bỏ dòng "chưa rõ" khỏi mẫu số** ("chưa rõ" không tính là đạt; cùng định nghĩa với kiểm thử 20 mặt hàng trước đây); Wilson 95% coi dòng độc lập, lỏng tính theo mẫu số mới (cột "Mẫu số lỏng"); bootstrap theo mặt hàng lấy mẫu lại cả mặt hàng (mỗi mặt hàng tối đa 3 dòng).

| Nhóm | Số dòng | Đúng | Chưa rõ | Không | Chặt | Wilson 95% (chặt) | Mẫu số lỏng | Lỏng | Wilson 95% (lỏng) | Bootstrap mặt hàng (chặt) | Bootstrap mặt hàng (lỏng) |
|---|---|---|---|---|---|---|---|---|---|---|
| Tất cả | 100 | 76 | 23 | 1 | 76,0% | 66,8%–83,3% | 77 | 98,7% | 93,0%–99,8% | 65,6%–85,6% | 95,9%–100,0% |
| Hóa chất | 46 | 28 | 17 | 1 | 60,9% | 46,5%–73,6% | 29 | 96,6% | 82,8%–99,4% | 43,2%–77,3% | 89,3%–100,0% |
| Thiết bị | 19 | 17 | 2 | 0 | 89,5% | 68,6%–97,1% | 17 | 100,0% | 81,6%–100,0% | 75,0%–100,0% | 100,0%–100,0% |
| Vật tư | 35 | 31 | 4 | 0 | 88,6% | 74,0%–95,5% | 31 | 100,0% | 89,0%–100,0% | 72,7%–100,0% | 100,0%–100,0% |
| Mặt hàng cũ | 65 | 53 | 11 | 1 | 81,5% | 70,4%–89,1% | 54 | 98,1% | 90,2%–99,7% | 69,2%–91,9% | 94,1%–100,0% |
| Mặt hàng mới | 35 | 23 | 12 | 0 | 65,7% | 49,2%–79,2% | 23 | 100,0% | 85,7%–100,0% | 45,7%–83,3% | 100,0%–100,0% |
| Hóa chất × cũ | 21 | 15 | 5 | 1 | 71,4% | 50,0%–86,2% | 16 | 93,8% | 71,7%–98,9% | 44,4%–91,7% | 81,2%–100,0% |
| Hóa chất × mới | 25 | 13 | 12 | 0 | 52,0% | 33,5%–70,0% | 13 | 100,0% | 77,2%–100,0% | 29,2%–73,1% | 100,0%–100,0% |
| Thiết bị × cũ | 19 | 17 | 2 | 0 | 89,5% | 68,6%–97,1% | 17 | 100,0% | 81,6%–100,0% | 75,0%–100,0% | 100,0%–100,0% |
| Vật tư × cũ | 25 | 21 | 4 | 0 | 84,0% | 65,3%–93,6% | 21 | 100,0% | 84,5%–100,0% | 64,0%–100,0% | 100,0%–100,0% |
| Vật tư × mới | 10 | 10 | 0 | 0 | 100,0% | 72,2%–100,0% | 10 | 100,0% | 72,2%–100,0% | 100,0%–100,0% | 100,0%–100,0% |

**Đọc kết quả.** Trên mẫu 100 dòng: chặt 76,0% (Wilson 66,8%–83,3%), lỏng 98,7% trên mẫu số 77 dòng, đã bỏ 23 dòng "chưa rõ" (Wilson 93,0%–99,8%); chỉ 1 dòng bị chấm "không" (D079). Nhóm Hóa chất thấp hơn (chặt 60,9%) và phần lớn nhãn "chưa rõ" nằm ở đó (17/23); mặt hàng "mới" thấp hơn "cũ" ở độ chính xác chặt (65,7% so với 81,5%) nhưng hai khoảng Wilson chồng nhau mạnh, và phần chênh chủ yếu đến từ nhóm Hóa chất mới (12 dòng "chưa rõ"), nên chưa kết luận mặt hàng mới khó hơn.

**Giới hạn.** (1) Độ chính xác lỏng chỉ tính trên dòng đã có kết luận (đúng hoặc không): nó gần 100% vì chỉ 1 dòng "không", còn khoảng 23% dòng "chưa rõ" bị bỏ khỏi mẫu số; nên đọc cùng độ chính xác chặt và tỷ lệ "chưa rõ", không đọc riêng. (2) Mẫu là mẫu phân tầng theo mặt hàng (2–3 dòng mỗi mặt hàng, 43 mặt hàng, tầng nhóm × cũ/mới), không phải mẫu ngẫu nhiên đơn từ toàn bộ dòng trúng thầu; các tỷ lệ là của mẫu này, không ngoại suy chính xác cho cả Gold. (3) Chỉ có hai nhãn "không" ở nhãn cá nhân và một nhãn "không" sau thống nhất, nên không ước lượng được tỷ lệ sai thật của hệ thống. (4) Nhóm dưới 30 dòng có khoảng rộng, chỉ đọc như dấu hiệu. (5) Người chấm thứ hai không có chuyên môn y tế; "chưa rõ" phản ánh cả giới hạn thông tin của hồ sơ lẫn mức hiểu thuật ngữ. (6) Nhãn "đúng" là nhãn hai người đồng ý hoặc chốt lại, không có chuyên gia y tế kiểm lại.

## 3. Việc 3: kiểm thử 50 mặt hàng, hai cách A và B, hai cách hiểu độ phủ

**Định nghĩa.** Cách A = tìm từ khóa (tên mặt hàng, NFC chữ thường) trong tên gốc, 12 tháng gần ngày mốc, đơn giá > 0, mọi đơn vị, mọi cờ. Cách B = hệ thống: giá theo (loại hàng, đơn vị gốc), dòng sạch (`price_flag = none`, giá theo đơn vị gốc > 0), cửa sổ 12 tháng, dưới 3 dòng sạch thì 24, rồi 36. Đường theo sản phẩm (SP) = ô tìm tên hiển thị, 36 tháng mở rộng 12/24/36, cùng đơn vị gốc, dòng sạch.
- **Cách hiểu 1 (theo tầng tra cứu).** (a) = % mặt hàng có giá tham khảo ở tầng loại hàng (≥ 3 dòng sạch trong cửa sổ 12/24/36, cùng đơn vị gốc). (b) = % mặt hàng mà trong loại hàng đó có ít nhất một sản phẩm cụ thể đủ ≥ 3 dòng sạch (cùng cửa sổ của loại hàng), tức xuống được tầng sản phẩm.
- **Cách hiểu 2 (theo đơn vị đếm).** (a) = % số mặt hàng có giá tham khảo (ở loại hàng hoặc ở đường SP). (b) = % tổng thành tiền báo giá (giá báo × khối lượng) của các mặt hàng đó. Cột "chỉ loại hàng" ở (b) bỏ đường SP.

**Độ phủ của cách B (hệ thống), hai cách hiểu**

| Nhóm | n trong / ngoài | 1a trong | 1a ngoài | 1b trong | 1b ngoài | 2a trong | 2a ngoài | 2b trong | 2b ngoài | 2b chỉ loại hàng trong | 2b chỉ loại hàng ngoài |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Tất cả | 50 / 50 | 90,0% | 22,0% | 88,0% | 22,0% | 90,0% | 40,0% | 98,6% | 31,9% | 98,6% | 18,1% |
| Hóa chất | 20 / 17 | 100,0% | 47,1% | 100,0% | 47,1% | 100,0% | 58,8% | 100,0% | 94,8% | 100,0% | 60,3% |
| Vật tư | 19 / 13 | 78,9% | 23,1% | 73,7% | 23,1% | 78,9% | 61,5% | 75,7% | 89,9% | 75,7% | 71,8% |
| Thiết bị | 11 / 20 | 90,9% | 0,0% | 90,9% | 0,0% | 90,9% | 10,0% | 98,6% | 6,1% | 98,6% | 0,0% |
| Mặt hàng cũ (trong mẫu) | 33 / — | 90,9% | — | 87,9% | — | 90,9% | — | 98,2% | — | 98,2% | — |
| Mặt hàng mới (trong mẫu) | 17 / — | 88,2% | — | 88,2% | — | 88,2% | — | 99,2% | — | 99,2% | — |

Với bộ ngoài mẫu không có "cũ/mới" (cả bộ là mới theo nghĩa chưa từng thấy); hàng "mặt hàng cũ/mới" chỉ có ở bộ trong mẫu.

**Nhãn so với giá báo của bệnh viện (số mặt hàng)**: nhãn tính như `kiem_thu_20.py`; "ngoài khoảng" tách thành giá báo **trên P75** và **dưới P25**; "nghi sai số/đơn vị" = giá báo ≥ 10× hoặc ≤ 0,1× trung vị; "dưới 3 kết quả" = không đủ dữ liệu.

| Bộ | Cách | Trong P25–P75 | Trên P75 | Dưới P25 | Nghi sai số/đơn vị | Dưới 3 kết quả | Tổng |
|---|---|---|---|---|---|---|---|
| trong mẫu | A | 8 | 7 | 3 | 13 | 19 | 50 |
| trong mẫu | B | 17 | 23 | 5 | 0 | 5 | 50 |
| ngoài mẫu | A | 6 | 7 | 2 | 10 | 25 | 50 |
| ngoài mẫu | B | 4 | 14 | 1 | 1 | 30 | 50 |

**Cách A so với cách B: các chỉ số còn lại** (trung bình trên mặt hàng có kết quả)

| Bộ | Chỉ số | Cách A | Cách B |
|---|---|---|---|
| trong mẫu | % dòng khác đơn vị bộ đề (cách A, trung bình mặt hàng có dòng) | 54,5% | 0% (cùng đơn vị gốc theo xây dựng; kiểm 100,0% cùng đơn vị gốc) |
| trong mẫu | số mặt hàng có ≥ 3 dòng giá > 0 | 31 | 45 (tầng loại hàng) |
| trong mẫu | trung vị số dòng dùng tính giá (mặt hàng có kết quả) | 73 | 37 |
| trong mẫu | trung vị tỷ số P75/P25 | 5,18 | 1,86 |
| trong mẫu | trung vị chênh lệch tuyệt đối (%) của giá báo so với trung vị | 98% | 43% |
| ngoài mẫu | % dòng khác đơn vị bộ đề (cách A, trung bình mặt hàng có dòng) | 58,7% | 0% (cùng đơn vị gốc theo xây dựng; kiểm 100,0% cùng đơn vị gốc) |
| ngoài mẫu | số mặt hàng có ≥ 3 dòng giá > 0 | 25 | 11 (tầng loại hàng) |
| ngoài mẫu | trung vị số dòng dùng tính giá (mặt hàng có kết quả) | 13 | 190 |
| ngoài mẫu | trung vị tỷ số P75/P25 | 11,64 | 1,73 |
| ngoài mẫu | trung vị chênh lệch tuyệt đối (%) của giá báo so với trung vị | 98% | 44% |

Chi tiết từng mặt hàng (P25, trung vị, P75, số dòng, nhãn của A, B và SP): `viec3_trong_mau.csv`, `viec3_ngoai_mau.csv`; tổng hợp theo nhóm và cũ/mới: `viec3_*_tong_hop.json`.

## 4. Việc 4: ablation

Tắt **từng** thành phần một, các thành phần khác giữ nguyên, tính lại bằng SQL/DuckDB trên bản sao Gold đóng băng (không sửa pipeline). Cách tắt: (1) đơn vị: dùng đúng chữ đơn vị của bộ đề, giá theo đơn vị thô; (2) lớp loại hàng: cách A; (3) cờ giá Tầng 3: giữ cả `price_outlier` và `suspected_total`; (4) cửa sổ: chỉ 12 tháng; (5) luật lệch giá v7: trả loại hàng cho 123 sản phẩm bị loại ở bản cuối (`v7_lech_gia.csv` trừ `sua_sau_cham_luat1_duoc_giu.csv`); (6) định danh/tên hiển thị: khóa thô (tên gốc|hãng|model|đơn vị gốc) cho độ phủ tầng sản phẩm và ô tìm tên gốc cho đường SP. Chỉ số backtest: gộp 7 mốc T, chỉ cặp (loại hàng, đơn vị gốc) của bộ đề; cấu hình 1 và 6 **không chạy backtest** (cần dựng lại cặp khóa/đơn vị theo từng T).

**Bộ trong mẫu** (cột Δ = chênh so với hệ thống đầy đủ, điểm phần trăm; tỷ số P75/P25 chênh tuyệt đối)

| Cấu hình | 1a | Δ1a | 1b | Δ1b | 2a | Δ2a | 2b | Δ2b | cùng đơn vị | P75/P25 | ΔP75/P25 | backtest trong P25–P75 | Δ | backtest MdAPE (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Hệ thống đầy đủ | 90,0% | 0 | 88,0% | 0 | 90,0% | 0 | 98,6% | 0 | 100,0% | 1,86 | 0,00 | 46,4% | 0 | 41,7% |
| 1. Tắt chuẩn hóa đơn vị (đơn vị thô) | 90,0% | 0 | 84,0% | -4,0 đ.p. | 90,0% | 0 | 98,6% | 0 | 100,0% | 1,86 | 0,00 | không chạy | — | — |
| 2. Tắt lớp loại hàng (cách A, từ khóa) | 62,0% | -28,0 đ.p. | 48,0% | -40,0 đ.p. | 62,0% | -28,0 đ.p. | 78,5% | -20,1 đ.p. | 47,7% | 5,18 | 3,32 | 22,9% | -23,5 đ.p. | 1365,5% |
| 3. Tắt cờ giá Tầng 3 | 90,0% | 0 | 88,0% | 0 | 90,0% | 0 | 98,6% | 0 | 100,0% | 1,86 | 0,00 | 46,5% | +0,1 đ.p. | 41,8% |
| 4. Tắt tự mở rộng cửa sổ (chỉ 12 tháng) | 82,0% | -8,0 đ.p. | 80,0% | -8,0 đ.p. | 82,0% | -8,0 đ.p. | 97,5% | -1,1 đ.p. | 100,0% | 1,87 | 0,01 | 46,6% | +0,2 đ.p. | 41,8% |
| 5. Tắt luật lệch giá v7 (giữ sản phẩm bị loại) | 90,0% | 0 | 88,0% | 0 | 90,0% | 0 | 98,6% | 0 | 100,0% | 1,86 | 0,00 | 46,0% | -0,4 đ.p. | 43,4% |
| 6. Tắt định danh/tên hiển thị (khóa thô) | 90,0% | 0 | 56,0% | -32,0 đ.p. | 92,0% | +2,0 đ.p. | 98,7% | +0,1 đ.p. | 100,0% | 1,86 | 0,00 | không chạy | — | — |

**Cách gộp ở cột backtest** (Việc 4): gộp mọi dòng kiểm của các cặp thuộc bộ đề qua 7 mốc T thành MỘT tập dòng; "trong P25–P75" là tỷ lệ trên tập dòng đó; MdAPE là TRUNG VỊ trên các dòng gộp (mỗi dòng một sai số |trung vị − giá| / giá). Với cấu hình 2 (cách A) mỗi dòng kiểm so với trung vị từ khóa của mặt hàng tại mốc T tương ứng, chỉ tính mốc có ≥ 3 dòng giá > 0.

**Bộ ngoài mẫu** (cột Δ = chênh so với hệ thống đầy đủ, điểm phần trăm; tỷ số P75/P25 chênh tuyệt đối)

| Cấu hình | 1a | Δ1a | 1b | Δ1b | 2a | Δ2a | 2b | Δ2b | cùng đơn vị | P75/P25 | ΔP75/P25 | backtest trong P25–P75 | Δ | backtest MdAPE (%) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Hệ thống đầy đủ | 22,0% | 0 | 22,0% | 0 | 40,0% | 0 | 31,9% | 0 | 100,0% | 1,73 | 0,00 | 47,8% | 0 | 23,2% |
| 1. Tắt chuẩn hóa đơn vị (đơn vị thô) | 22,0% | 0 | 22,0% | 0 | 40,0% | 0 | 31,9% | 0 | 100,0% | 1,73 | -0,00 | không chạy | — | — |
| 2. Tắt lớp loại hàng (cách A, từ khóa) | 50,0% | +28,0 đ.p. | 24,0% | +2,0 đ.p. | 50,0% | +10,0 đ.p. | 64,0% | +32,1 đ.p. | 33,9% | 11,64 | 9,90 | 28,8% | -19,0 đ.p. | 55,9% |
| 3. Tắt cờ giá Tầng 3 | 22,0% | 0 | 22,0% | 0 | 40,0% | 0 | 31,9% | 0 | 100,0% | 1,76 | 0,02 | 48,3% | +0,5 đ.p. | 23,2% |
| 4. Tắt tự mở rộng cửa sổ (chỉ 12 tháng) | 22,0% | 0 | 22,0% | 0 | 30,0% | -10,0 đ.p. | 19,2% | -12,7 đ.p. | 100,0% | 1,73 | 0,00 | 47,8% | -0,0 đ.p. | 23,2% |
| 5. Tắt luật lệch giá v7 (giữ sản phẩm bị loại) | 22,0% | 0 | 22,0% | 0 | 40,0% | 0 | 31,9% | 0 | 100,0% | 1,83 | 0,10 | 47,8% | +0,0 đ.p. | 23,4% |
| 6. Tắt định danh/tên hiển thị (khóa thô) | 22,0% | 0 | 20,0% | -2,0 đ.p. | 44,0% | +4,0 đ.p. | 32,1% | +0,2 đ.p. | 100,0% | 1,73 | 0,00 | không chạy | — | — |

**Cách gộp ở cột backtest** (Việc 4): gộp mọi dòng kiểm của các cặp thuộc bộ đề qua 7 mốc T thành MỘT tập dòng; "trong P25–P75" là tỷ lệ trên tập dòng đó; MdAPE là TRUNG VỊ trên các dòng gộp (mỗi dòng một sai số |trung vị − giá| / giá). Với cấu hình 2 (cách A) mỗi dòng kiểm so với trung vị từ khóa của mặt hàng tại mốc T tương ứng, chỉ tính mốc có ≥ 3 dòng giá > 0.

Phân bố nhãn so với giá báo theo cấu hình (số mặt hàng): Hệ thống đầy đủ: 4/15/1/30; 1: 4/15/1/30; 2: 6/9/10/25; 3: 4/15/1/30; 4: 3/11/1/35; 5: 4/15/1/30; 6: 4/17/1/28 (thứ tự: Trong khoảng P25–P75, Ngoài khoảng P25–P75, Nghi sai số/đơn vị, Dưới 3 kết quả).

Đọc bảng: (cấu hình 6) khóa thô không đổi thống kê theo loại hàng (không dùng tên hiển thị); nó chỉ đổi 1b và đường SP (1b trong mẫu 88,0% → 56,0%; ngoài mẫu 22,0% → 20,0%). (Cấu hình 1) đơn vị thô: 1a, 2a, 2b giữ nguyên ở cả hai bộ vì chữ đơn vị của bộ đề trùng chữ đơn vị của các dòng cùng loại hàng; 1b trong mẫu 88,0% → 84,0%; chỉ số "cùng đơn vị" luôn 100% ở các cấu hình lấy theo đơn vị nên không phân biệt. (Cấu hình 2) cách A là thành phần có tác động lớn nhất ở cả hai bộ: tỷ số P75/P25 từ 1,86 lên 5,18 (trong mẫu) và từ 1,73 lên 11,64 (ngoài mẫu); chỉ 47,7% / 33,9% dòng của từ khóa cùng đơn vị với bộ đề; backtest trong P25–P75 giảm từ 46,4% xuống 22,9% và từ 47,8% xuống 28,8%. Độ phủ của cách A cao hơn ở bộ ngoài mẫu (1a 50,0% so với 22,0%) vì nó không cần loại hàng, nhưng đó là "có kết quả" chứ không phải kết quả đúng đơn vị. (Cấu hình 3, 5) cờ giá và luật lệch giá v7 gần như không đổi chỉ số của bộ đề (backtest chênh dưới 1 điểm phần trăm; tỷ số P75/P25 ngoài mẫu 1,73 → 1,76 khi tắt cờ, → 1,83 khi tắt v7). (Cấu hình 4) cửa sổ tự mở rộng cứu 8% mặt hàng trong mẫu và 10% ngoài mẫu (2a), tương ứng 12,7% thành tiền ngoài mẫu. Mọi thành phần đều tắt được; không thành phần nào bị bỏ vì không tắt được. Kết quả là số đo trên 50 mặt hàng, không phải bằng chứng nhân quả tổng quát.

## 5. Việc 5: backtest khoảng P25–P75

**Quy trình.** Mốc T: 01/01, 01/04, 01/07, 01/10/2025; 01/01, 01/04, 01/07/2026. Với mỗi T: chỉ dùng dòng đăng **trước T**; cờ giá (`price_outlier`, `suspected_total`, `no_group`) **tính lại chỉ bằng dữ liệu trước T** đúng công thức hiện hành (`sql/gold/02_tang3.sql`): kiểm tính lại bằng mọi dòng tái hiện 1.041.138/1.041.138 cờ của Gold; P25, trung vị, P75 theo (loại hàng, đơn vị gốc), cửa sổ 12 tháng lùi từ T, mở 24/36 nếu dưới 3 dòng sạch. Kiểm: dòng đăng trong 3 tháng sau T, có đơn vị gốc, giá gốc > 0, thuộc cặp có ≥ 3 dòng sạch trước T. Gán loại hàng chỉ dựa trên tên nên giữ nguyên bản Gold hiện hành (không tính lại theo T). Luật lệch giá v7 **không** tính lại theo T (xem mục 6). Chỉ số: % giá tương lai trong [P25, P75] (≈ 50% nếu khoảng đúng), dưới P25, trên P75, và sai số tuyệt đối tương đối |trung vị − giá| / giá (trung vị của sai số, MdAPE). Đường cơ sở: (a) giá của lần trúng gần nhất trước T trong cùng cặp (dòng sạch, mọi tuổi); (b) trung vị từ khóa (cách A) cho mặt hàng của bộ đề.

**5.1 Toàn bộ cặp (loại hàng, đơn vị gốc)**, gộp 7 mốc

| Nhóm | số dòng kiểm | trong P25–P75 | dưới P25 | trên P75 | MdAPE trung vị huấn luyện | MdAPE lần trúng gần nhất |
|---|---|---|---|---|---|---|
| Tất cả | 81.022 | 46,2% | 25,3% | 28,5% | 28,5% | 37,3% |
| nhóm: Hóa chất | 42.538 | 47,9% | 23,9% | 28,2% | 37,3% | 49,4% |
| nhóm: Vật tư | 36.648 | 44,4% | 26,7% | 28,9% | 23,2% | 28,6% |
| nhóm: Thiết bị | 1.836 | 42,7% | 28,5% | 28,8% | 18,4% | 24,0% |
| dòng bị cờ giá (price_outlier / suspected_total) | 99 | 6,1% | 41,4% | 52,5% | 98,4% | 95,7% |
| dòng cờ khác (no_group / not_evaluated) | 12.317 | 36,0% | 24,2% | 39,7% | 38,7% | 48,0% |
| dòng cờ none | 68.606 | 48,1% | 25,4% | 26,5% | 26,8% | 35,3% |

Trong P25–P75 toàn bộ: 46,2% (Wilson 95% theo dòng 45,9%–46,6%; bootstrap theo cặp 95% 45,3%–47,1%; khoảng theo dòng quá hẹp vì các dòng cùng cặp tương quan). 388 cặp có dòng kiểm; trung vị tỷ lệ trong khoảng theo cặp (cặp ≥ 10 dòng, 293 cặp): 44,5%. Dòng bị cờ giá ở bản cuối chiếm rất ít (99 dòng) nên số của chúng chỉ mang tính tham khảo. Số theo cặp: `viec5_theo_cap.csv`.

**5.2 Theo mốc T**

| T | số dòng kiểm | số cặp có ≥ 3 dòng sạch | trong P25–P75 | dưới | trên | MdAPE trung vị | MdAPE lần gần nhất |
|---|---|---|---|---|---|---|---|
| 2025-01-01 | 14.998 | 278 | 43,0% | 29,6% | 27,4% | 27,7% | 35,7% |
| 2025-04-01 | 14.556 | 324 | 44,2% | 28,4% | 27,4% | 28,9% | 36,0% |
| 2025-07-01 | 9.322 | 344 | 45,0% | 29,0% | 25,9% | 29,5% | 41,1% |
| 2025-10-01 | 9.283 | 360 | 47,4% | 25,0% | 27,6% | 29,1% | 37,4% |
| 2026-01-01 | 10.196 | 380 | 48,3% | 22,6% | 29,1% | 27,4% | 36,0% |
| 2026-04-01 | 11.133 | 393 | 48,8% | 20,8% | 30,4% | 28,7% | 37,3% |
| 2026-07-01 | 11.534 | 409 | 48,6% | 19,4% | 31,9% | 28,2% | 39,3% |

**5.3 Riêng các mặt hàng của hai bộ đề** (gộp 7 mốc, chỉ cặp của bộ đề)

| Bộ | mặt hàng có cặp | có dòng kiểm | số dòng kiểm gộp | trong P25–P75 | dưới | trên | MdAPE trung vị | MdAPE lần gần nhất | từ khóa (b): trong P25–P75 | từ khóa: MdAPE (trung vị theo mặt hàng, %) | hệ thống trên cùng mặt hàng: trong khoảng | giá báo trong P25–P75 tại T = 01/07/2026 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| trong mẫu | 50 | 43 | 9.943 | 46,4% | 23,4% | 30,2% | 41,7% | 57,6% | 22,9% (33 mặt hàng) | 732% | 47,4% | 16/45 |
| ngoài mẫu | 12 | 11 | 3.897 | 47,8% | 27,7% | 24,6% | 23,2% | 29,8% | 28,8% (2 mặt hàng) | 57% | 59,5% | 1/11 |

**Cách gộp ở 5.3.** Các cột của hệ thống (trong/dưới/trên, MdAPE) là trung vị/tỷ lệ trên dòng gộp (mọi dòng kiểm của mọi mặt hàng có cặp, qua 7 mốc T), cùng cách gộp với cột backtest của Việc 4. Riêng cột "từ khóa: MdAPE" là **trung vị theo mặt hàng** (mỗi mặt hàng một MdAPE trên các dòng của nó, rồi lấy trung vị các mặt hàng), còn "từ khóa: trong P25–P75" là trung bình có trọng số số dòng. Vì vậy MdAPE của từ khóa là 732% ở 5.3 (trung vị 33 mặt hàng, trong mẫu) nhưng 1365% ở Việc 4 (trung vị trên dòng gộp của cùng 33 mặt hàng). Hai con số cùng đo một đường cơ sở trên cùng tập dòng nhưng khác phép gộp, và phép gộp theo mặt hàng cho mỗi mặt hàng một phiếu dù nó có ít hay nhiều dòng kiểm (mặt hàng sai số rất lớn như Dung dịch pha loãng, từ khóa lẫn đơn vị, chỉ chiếm một phiếu). Kiểm thêm: trung vị theo mặt hàng có trọng số số dòng (xấp xỉ) là 898%, đã gần hơn nhưng vẫn thấp hơn 1365%; phần chênh còn lại là do phân bố sai số trong từng mặt hàng (trung vị của trung vị khác trung vị của gộp), chưa phân tích sâu hơn. Số nào cũng cho cùng kết luận: từ khóa sai lớn hơn nhiều so với hệ thống (42% trên cùng phép gộp dòng). Cột "hệ thống trên cùng mặt hàng" ở 5.3 vẫn là phép gộp theo dòng.

"Giá báo trong P25–P75 tại T = 01/07/2026": số mặt hàng có kết quả mà giá báo của bệnh viện (giá ghi trong yêu cầu báo giá) nằm trong khoảng; chi tiết `viec5_mat_hang_*.csv`. Giá báo đăng 11–12/2026, sau T; đây là so sánh giá báo với khoảng tính từ dữ liệu đến 01/07/2026, không phải backtest.

## 6. Giới hạn của phép đánh giá

1. **Bộ trong mẫu không đo khả năng tổng quát hóa.** Cả 50 dòng là nguồn viết luật; độ phủ 90% so với 22% ở bộ ngoài mẫu (cách hiểu 1a) là chênh lệch giữa "đã được thiết kế cho" và "chưa thấy".
2. **Bộ ngoài mẫu: nguyên nhân của độ phủ thấp** (chỉ ghi nhận, không sửa theo): 38/50 mặt hàng không được bộ máy gán loại hàng (không có luật khớp tên); 16/50 không có đơn vị gốc, trong đó 14 dòng ghi đơn vị `Máy'` (có dấu nháy đơn ở cuối, khác chữ `Máy`): lỗi ở dữ liệu nguồn, không làm sạch riêng cho bộ này. Bộ gồm 20 mặt hàng thiết bị, độ phủ 1a của nhóm Thiết bị = 0%; luật loại hàng nguồn `vidu` chỉ phủ vài loại thiết bị (giường, tủ đầu giường, xe tiêm, xe đẩy, tủ thuốc, máy điện châm, bóng đèn halogen). Không thêm luật, không sửa từ điển đơn vị theo yêu cầu.
3. **Nhóm thô của mặt hàng không có loại hàng** (bộ ngoài mẫu) gán bằng quy tắc cố định theo đơn vị và từ khóa tên (`nguon_nhom`); bổ sung từ khóa `máy`, `holter`, `hiển vi`, `bồn rửa`, `huyết áp để bàn` sau khi xem tên 50 mặt hàng, chỉ để phân tầng báo cáo, không đụng luật loại hàng. Nhóm thô của 30 dòng `vidu` ngoài `bo_de_20` lấy theo nhóm loại hàng của bộ máy; 20 dòng còn lại theo `bo_de_20.xlsx`.
4. **Backtest.** (a) Luật lệch giá v7 không tính lại theo T; sản phẩm v7 loại ở bản cuối vắng ở mọi T, và luật dựa trên toàn kỳ nên có thông tin tương lai ở phần gán loại hàng. Cấu hình 5 ở Việc 4 đo ảnh hưởng nhưng chỉ cho cặp của bộ đề. (b) Gán loại hàng và định danh sản phẩm (`product_key`) dựng từ toàn bộ Silver, không đổi theo T. (c) Dòng kiểm chỉ gồm cặp có ≥ 3 dòng sạch trước T; cặp mới xuất hiện sau T không được kiểm (không có dự báo). (d) Dòng bị cờ giá ở bản cuối: cờ này tính trên toàn kỳ, chỉ dùng để chia nhóm dòng kiểm (không dùng để chọn dòng huấn luyện). (e) Các dòng trong cùng cặp và cùng mốc tương quan, nên khoảng Wilson theo dòng quá hẹp; dùng bootstrap theo cặp. (f) Giá tương lai là giá đã trúng của các gói khác, không phải giá bệnh viện sẽ mua.
5. **Độ phủ** tính trên 50 mặt hàng mỗi bộ, mẫu nhỏ: khoảng tin cậy rộng (một mặt hàng = 2 điểm phần trăm ở 1a/2a); thành tiền ở 2b bị chi phối bởi vài mặt hàng giá lớn (bộ ngoài mẫu: nhiều máy giá hàng trăm triệu đồng, đến 825 triệu).
6. **Cách A** là bản mô phỏng tìm kiếm từ khóa của người dùng (khớp chuỗi con trên tên gốc), không phải mọi cách người dùng có thể tìm; số dòng khớp có thể cao vì tên ngắn trùng nhiều mặt hàng.
7. **Mẫu chấm "hàng tương tự"**: đã có độ đồng thuận (mục 2.1) và độ chính xác chặt/lỏng trên nhãn thống nhất (mục 2.2); mẫu chỉ 100 dòng phân tầng, 43 mặt hàng, khoảng bootstrap của kappa rộng; người chấm thứ hai không có chuyên môn y tế.
8. **Lịch sử git ngắn (65 commit)**, ngày commit ≠ ngày viết: Việc 1 chỉ cho biết dấu vết trong kho, không chứng minh chưa từng nhìn thấy tên hàng.

## 7. Kiểm độc lập

`kiem_doc_lap.md` (chạy `kiem_doc_lap.py`): cách A đếm lại bằng pandas (`str.contains` thay cho DuckDB `contains`) cho 100 mặt hàng; cách B đối chiếu `gold.v_tra_cuu_loai_hang` (số dòng, cửa sổ, trung vị) và đếm lại tầng sản phẩm bằng SQL riêng; độ phủ đếm lại từ CSV bằng pandas; backtest: tính lại cờ giá, cửa sổ, P25–P75 bằng pandas cho 12 cặp ngẫu nhiên ở hai mốc T và so với đường chính; tái hiện 100% cờ giá của Gold (1.041.138 dòng). Ngoài ra `viec3_*.csv` có cột `B_dem_lai_v_tra_cuu` và 20 mặt hàng cũ khớp `kiem_thu_20_ketqua.csv` (số dòng, trung vị cách A và B).

## 8. Tái lập và tệp

Thứ tự chạy (từ `/project`, `PYTHONPATH=src`): `viec1_lo_du_lieu.py` → `phan_loai_2_phien_ban.py` (hai bản mã) → `viec1_bao_cao.py` → `viec2_mau_cham.py` → `dung_bo_de.py --nguon docs/references/50Bo_moi.xlsx --ra reports/danh_gia_1912/bo_de_50_ngoai_mau.xlsx` → `dg_cache.py` → `viec3_kiem_thu.py --bo-de … --ten …` (hai bộ) → `viec5_backtest.py --bo-de …:trong_mau --bo-de …:ngoai_mau` → `viec4_ablation.py` (cùng tham số) → `kiem_doc_lap.py` → `tao_report.py`. Seed: Việc 2 = 20261219; bootstrap = 20261219; bootstrap kiểm độc lập = 7. Phụ lục tái lập: `phu_luc/README.md` (seed và danh sách khóa của mọi mẫu, tệp nhãn, bản PDF hướng dẫn chấm). Mẫu M01 có đủ tệp nhãn (`da_cham_mau_cham_doc_lap_nguoi_1.xlsx`, `_nguoi_2.xlsx`, `ket_qua_cham/thong_nhat.csv`) và `bang_thuat_ngu.pdf` (bổ sung 19/12, gửi cả hai người chấm).
