# Kiểm thử 20 mặt hàng tự động: tìm từ khóa ngây thơ (A) so với hệ thống (B) — 05/12/2026

Task ngày 05/12 (kiểm thử 20 ca tự động). **Chỉ đọc**: không sửa `src/`, `config/`, `sql/gold/`, `scripts/`; không chạy Gold, Silver, crawler; không sửa `bo_de_20.xlsx`. Mọi số dưới đây do script chạy thật trên Gold PostgreSQL hiện hành và Silver hiện hành trong phiên này (nhãn: **đã chạy thật, đã đếm lại bằng đường độc lập**; chưa có người chấm "tương tự").

## 1. Cái được đo và cách đo

Cái đo là **độ đúng của giá tham khảo**: nếu chỉ tìm theo từ khóa (cách trang web làm) thì kết quả lẫn bao nhiêu thứ không so được, trung vị lệch bao nhiêu; hệ thống sửa được bao nhiêu. Không đo thời gian (máy luôn nhanh hơn người); các cột `TAY_` của kế hoạch cũ bỏ.

- **Dữ liệu**: Silver run `20261129_213201_453812` (1.031.433 dòng); Gold hiện hành (lượt 29/11, 1.031.433 dòng fact, loại hàng v5 theo `reports/powerbi_check/dap_an.md`).
- **Ngày mốc thật**: `max(published_date)` của Silver = `max(ngày)` của fact Gold = **28/11/2026** (đối chiếu hai nguồn, cùng ngày). Cửa sổ 12 tháng = từ **28/11/2025** (`ngày >= mốc − 12 tháng`, cùng công thức `sql/gold/03_loai_hang.sql`). Cả hai cách dùng cùng cửa sổ. (Khác khung 23/11/2025–22/11/2026 của kế hoạch tra tay.)
- **Cách A (mô phỏng ô tìm)**: từ khóa = tên hàng của bộ đề, chữ thường (NFC). Lấy mọi dòng trong cửa sổ có **tên hàng gốc** (`equipment_name_raw` của Silver) chứa từ khóa (chuỗi con, không phân biệt hoa thường). Không lọc đơn vị, không loại cờ giá, không gộp cách viết. Thống kê (P25, trung vị, P75, phân vị nội suy tuyến tính) trên **đơn giá gốc** (`don_gia` = `unit_price`), chỉ các dòng có đơn giá > 0 (9.598/9.657 dòng A). Biến thể **bỏ dấu**: bỏ dấu cả từ khóa lẫn tên hàng (`đ` → `d`), báo cả hai.
- **Cách B (hệ thống = logic Power BI)**: ánh xạ mặt hàng → loại hàng bằng bộ máy hiện hành `src/loai_hang.py` theo cơ chế `vidu_match.py` (xét tên trước; không ra mới xét tên + mô tả của dòng yêu cầu báo giá); đơn vị gốc của bộ đề = chuẩn hóa bằng `src/equipment_normalization/units.py` (`Ml`, `ML` → `ml`; `Cái` → `cái`...); giá lấy từ `gold.v_tra_cuu_loai_hang` (dòng sạch `price_flag = 'none'`, cửa sổ 12 → 24 → 36 tháng khi dưới 3 dòng sạch). Không có loại hàng thì ghi "Không có loại hàng", không tự gán.
- **Nguồn số B**: SQL trên PostgreSQL `gold` (kết nối được từ sandbox). Câu SQL là `kiem_thu_20.sql`; kết quả thô `kiem_thu_20_ketqua_sql.txt`. Không phải tái dựng từ Silver.
- **Nhãn đối chiếu** (4 mức như hệ thống): dưới 3 kết quả; ≥ 10× hoặc ≤ 0,1× trung vị; trong P25–P75; ngoài P25–P75. Kiểm theo thứ tự đó.
- **Đếm đơn vị khác bộ đề**: chuẩn hóa chỉ để đếm (`unit_standard` của Silver so với đơn vị chuẩn của bộ đề); đơn vị không chuẩn hóa được cũng tính là "khác" (cột riêng ghi số này).

## 2. Kết quả 20 dòng (rút gọn; đủ 55 cột ở `kiem_thu_20_ketqua.csv/.xlsx`)

`A: dòng` = số dòng tìm thấy; `A: khác ĐV` = số dòng đơn vị khác bộ đề; giá tính bằng đồng; `*` = loại hàng khớp nhờ mô tả của dòng yêu cầu báo giá.

| # | Mặt hàng (đơn vị) | Giá báo | A: dòng | A: khác ĐV | A: trung vị | B: loại hàng | B: dòng (cửa sổ) | B: trung vị | A/B | Nhãn A | Nhãn B |
|---|---|---:|---:|---:|---:|---|---:|---:|---:|---|---|
| 1 | CHOLESTEROL (Ml) | 7.000 | 2300 | 1505 | 992.500 | SH.CHOL.THUOC_THU | 161 (12T) | 5.240 | 189 | Nghi sai | Trong |
| 2 | Creatinine Jaffe (Ml) | 10.500 | 7 | 5 | 546.000 | SH.CREA.THUOC_THU | 165 (12T) | 4.305 | 127 | Nghi sai | Ngoài |
| 3 | Glucose-GOD PAP (Ml) | 5.800 | 0 | 0 | – | SH.GLU.THUOC_THU | 170 (12T) | 3.500 | – | <3 | Trong |
| 4 | GOT(ASAT) IFCC (Ml) | 7.000 | 0 | 0 | – | SH.AST.THUOC_THU | 167 (12T) | 6.500 | – | <3 | Trong |
| 5 | Triglycerides (Ml) | 10.500 | 329 | 209 | 2.700.000 | SH.TRIG.THUOC_THU | 125 (12T) | 10.437 | 259 | Nghi sai | Trong |
| 6 | Urea-UV (Ml) | 14.000 | 2 | 2 | 3.795.000 | SH.UREA.THUOC_THU | 149 (12T) | 6.800 | 558 | <3 | Ngoài |
| 7 | HDL-Direct (Ml) | 63.000 | 4 | 3 | 4.482.500 | SH.HDL.THUOC_THU | 142 (12T) | 44.000 | 102 | Nghi sai | Ngoài |
| 8 | Calib (ML) | 250.000 | 1021 | 602 | 1.549.375 | SH-DTS.HIEU_CHUAN.DA_THONG_SO | 236 (12T) | 131.100 | 11,8 | Ngoài | Trong |
| 9 | Găng tay không tiệt trùng (Hộp) | 138.000 | 1 | 1 | 987 | GT.KHAM | 4 (12T) | 81.250 | 0,0 | <3 | Ngoài |
| 10 | Khẩu trang N95 (Cái) | 3.000 | 27 | 0 | 2.375 | KT.N95 | 17 (12T) | 2.500 | 0,9 | Trong | Trong |
| 11 | Ống falcon (Cái) | 6.000 | 61 | 23 | 4.000 | FALCON | 72 (12T) | 2.500 | 1,6 | Trong | Ngoài |
| 12 | Dung dịch pha loãng (ml) | 150 | 1326 | 850 | 1.275.000 | HH.PHA_LOANG * | 176 (12T) | 150 | 8.500 | Nghi sai | Trong |
| 13 | Dung dịch rửa (ml) | 700 | 4149 | 2762 | 609.000 | HH-RUA.THUONG_XUYEN * | 24 (12T) | 762 | 799 | Nghi sai | Ngoài |
| 14 | Chủng chuẩn Escherichia coli ATCC (Bộ) | 14.333.000 | 13 | 12 | 940.000 | ATCC.ECOLI | 3 (24T) | 2.950.000 | 0,3 | Nghi sai | Ngoài |
| 15 | Giường bệnh nhân (Cái) | 10.500.000 | 101 | 9 | 6.590.000 | GIUONG-BN | 45 (12T) | 6.499.500 | 1,0 | Trong | Ngoài |
| 16 | Tủ đầu giường (Cái) | 3.500.000 | 81 | 5 | 1.760.000 | TU-DAUGIUONG | 25 (12T) | 1.750.000 | 1,0 | Ngoài | Ngoài |
| 17 | Xe tiêm (Cái) | 4.100.000 | 88 | 6 | 3.430.000 | XE-TIEM | 37 (12T) | 3.700.000 | 0,9 | Trong | Trong |
| 18 | Xe đẩy bệnh nhân nằm (Cái) | 8.500.000 | 5 | 0 | 7.530.000 | XE-DAY.NAM | 5 (12T) | 5.200.000 | 1,4 | Ngoài | Ngoài |
| 19 | Máy điện châm (Máy) | 1.500.000 | 141 | 124 | 1.520.000 | DIEN-CHAM | 5 (12T) | 1.850.000 | 0,8 | Trong | Ngoài |
| 20 | Bóng đèn Halogen 12V20W (Cái) | 5.500.000 | 1 | 0 | 1.500.000 | BONGDEN-HAL | – | – | – | <3 | Không có dữ liệu |

Mặt hàng 20: loại hàng `BONGDEN-HAL` có một sản phẩm, 2 dòng, cả hai `price_flag = no_group` (không phải dòng sạch), nên B không có giá; cách tìm theo tên sản phẩm cũng không ra dòng sạch nào.

## 3. Tổng hợp

| Chỉ số | Kết quả |
|---|---|
| Hệ thống trả lời được | **Theo loại hàng 19/20** (đủ ≥ 3 dòng sạch); chỉ theo sản phẩm 0/20; không 1/20 (mặt hàng 20) |
| Trong 19 ca đó | 18 ca đủ 12 tháng; 1 ca phải mở lên 24 tháng (mặt hàng 14, 3 dòng, 1 sản phẩm); 2 ca đơn vị gốc là bao bì không rõ quy cách (9, 14; cờ `don_vi_dong_goi`); 4 ca ít dòng (9: 4, 14: 3, 18: 5, 19: 5) |
| Khớp loại hàng | 18 theo tên, 2 nhờ mô tả (12, 13); 0 mặt hàng không khớp loại hàng nào |
| Cách A: số dòng | 9.657 dòng cho 20 từ khóa (0 đến 4.149 mỗi mặt hàng); 4 mặt hàng có ≤ 1 dòng (3, 4: 0 dòng; 9, 20: 1 dòng) |
| **Tỷ lệ dòng A khác đơn vị của bộ đề** | **6.118/9.657 = 63,4%** (trung vị theo mặt hàng 63,8%; hóa chất, dung dịch, calib theo `ml` (1, 2, 5, 6, 7, 8, 12, 13) có 59–100% dòng khác đơn vị; vật tư và thiết bị theo `cái` chỉ 0–9%, ngoại lệ Ống falcon 38% và Máy điện châm (`máy`) 88%) |
| Dòng A không phải dòng sạch | 3.233 dòng (33,5%) có `price_flag` khác `none`, trong đó chỉ 10 dòng mang cờ giá thật (`price_outlier`, `suspected_total`); phần còn lại là `no_group`, `not_evaluated` (chưa có cơ sở để so) |
| Dòng A thuộc loại hàng khác / chưa có loại hàng | 1.210 dòng thuộc loại hàng khác loại hàng của B; 6.843 dòng chưa được gán loại hàng (loại hàng mới phủ khoảng 18% dòng identified, nên con số này không nói là sai) |
| Tỷ số trung vị A / B | Xét 15 mặt hàng có cả B và A ≥ 3 dòng: **trung vị 1,6; khoảng 0,32 đến 8.500**; 7/15 lệch ≥ 10× hoặc ≤ 0,1× (mặt hàng 1, 2, 5, 7, 8, 12, 13: toàn bộ là hóa chất, dung dịch, calib theo `ml`); 5/15 trong 0,8–1,25 (10, 15, 16, 17, 19: thiết bị và vật tư một đơn vị) |
| **Nhãn đối chiếu đổi** | **15/19 đổi, 4/19 không đổi** (10, 16, 17, 18). Trong 15 ca A có ≥ 3 dòng: 11 đổi, 4 không. 4 ca còn lại đổi vì A không đủ 3 dòng (3, 4, 6, 9) nên A không ra nhãn so giá |
| Chiều đổi | A "nghi sai số/đơn vị" 7 ca: 3 ca B nói giá báo **trong** P25–P75 (1, 5, 12), 4 ca B nói **ngoài** (2, 7, 13, 14); A "trong" → B "ngoài" 3 ca (11, 15, 19); A "ngoài" → B "trong" 1 ca (8) |
| Độ nhạy bỏ dấu | Thêm 55 dòng A (9.712 so với 9.657), ở 4 mặt hàng (2: +2, 12: +11, 13: +40, 19: +2); **không nhãn nào đổi**; tỷ số trung vị gần như không đổi (12: 1.275.000 → 1.245.150; 19: 1.520.000 → 1.499.900) |

Đọc kết quả: cách A gần cách B ở thiết bị và vật tư tính theo `cái` (tỷ số 0,8–1,6, nhưng nhãn vẫn đổi ở 3 trong 7 ca vì khoảng P25–P75 của A rộng hơn nhiều); cách A hỏng ở hóa chất và dung dịch tính theo `ml`, vì cùng từ khóa lẫn hộp, lọ, test, lít với ml. Hệ thống sửa được bằng cách gom theo loại hàng và chỉ so trong cùng đơn vị gốc.

## 4. Ba ví dụ rõ nhất (số lấy từ `kiem_thu_20_ketqua.csv`)

1. **CHOLESTEROL (Ml), giá báo 7.000 đ/ml.** Cách A: 2.300 dòng, 25 đơn vị tính khác nhau, 1.505 dòng đơn vị khác, 837 dòng thuộc loại hàng khác, 964 dòng không sạch; trung vị **992.500 đ** (P25 40.530; P75 5.500.000) → giá báo bằng 0,7% trung vị, nhãn "nghi sai số/đơn vị". Cách B: 161 dòng sạch 12 tháng theo `ml`, P25/trung vị/P75 = 3.500 / **5.240** / 8.829 → giá báo cao hơn trung vị 33,6%, **trong P25–P75**. (Số B khớp `dap_an.md`.)
2. **Glucose-GOD PAP (Ml), giá báo 5.800 đ/ml.** Cách A: **0 dòng** (cả biến thể bỏ dấu), không có giá để so. Cách B: 170 dòng sạch, P25/trung vị/P75 = 2.100 / **3.500** / 5.880 → giá báo cao hơn trung vị 65,7%, trong P25–P75. Lưu ý giới hạn ở mục 6: từ khóa là cả cụm "glucose-god pap"; từ khóa ngắn "glucose" sẽ ra dòng (không đo ở đây).
3. **Dung dịch pha loãng (ml), giá báo 150 đ/ml.** Cách A: 1.326 dòng, 51 đơn vị tính, 850 dòng đơn vị khác, 78 dòng loại hàng khác; trung vị 1.275.000 đ. Cách B (`HH.PHA_LOANG`, khớp nhờ mô tả): 176 dòng sạch, 35 sản phẩm, P25/trung vị/P75 = 133,5 / **150** / 160,7 → tỷ số A/B = **8.500**; giá báo đúng bằng trung vị B. Ngược lại, ở **Giường bệnh nhân (Cái)** A gần B (6.590.000 so với 6.499.500, tỷ số 1,01) nhưng nhãn vẫn đổi: A có khoảng P25–P75 rộng 3,43–15 triệu nên giá 10,5 triệu "trong", còn B (4,0–8,8 triệu) cho "ngoài".

## 5. Kiểm tra đã chạy

- **Đếm lại cách A bằng đường độc lập** (`kt20_kiem_A.py`: đọc thẳng Parquet Silver, lọc chuỗi con bằng Python, không qua bộ nhớ đệm hay Gold): số dòng A, số dòng A bỏ dấu, P25, trung vị, P75 của **20/20 mặt hàng khớp**; ngày mốc từ Parquet cũng là 28/11/2026.
- **Cách B**: đếm lại số dòng sạch, P25, trung vị, P75 từ `fact` + `dim_san_pham` (bộ nhớ đệm) cho 19 mặt hàng có B: **19/19 khớp** `v_tra_cuu_loai_hang` (cột `B: đếm lại ...` trong CSV).
- **Đối chiếu `dap_an.md`**: 5 cặp (loại hàng, đơn vị) trùng: Cholesterol/ml (161; 3.500 / 5.240 / 8.829), Glucose/ml (170; 2.100 / 3.500 / 5.880), GT.KHAM/hộp (4; 81.250 / 81.250 / 81.437,5), GIUONG-BN/cái (45; 4.000.000 / 6.499.500 / 8.775.000), DIEN-CHAM/máy (5; 1.600.000 / 1.850.000 / 1.942.500): **5/5 khớp, không lệch**.
- Bộ nhớ đệm khớp nguồn: 1.031.433 dòng cả Gold fact và Silver, `source_id` duy nhất, ngày fact = `published_date` ở mọi dòng, `don_gia` = `unit_price` ở mọi dòng.
- Không chạy `pytest` (không sửa mã dự án), không chạy Gold.

## 6. Giới hạn (đọc trước khi trích số)

- **Cách A chỉ mô phỏng ô tìm**, không phải giao diện web thật (mục tra cứu đơn giá trúng thầu khóa sau đăng nhập). Từ khóa là cả cụm tên bộ đề, tìm chuỗi con trong tên hàng gốc. Web thật có thể tách từ, tìm cả mô tả, có bộ lọc ngày và đơn vị; các tên kiểu "Glucose-GOD PAP", "GOT(ASAT) IFCC" ít xuất hiện nguyên cụm nên A ra 0 dòng, còn từ khóa ngắn hơn thì ra nhiều dòng hơn. Chưa đo từ khóa ngắn.
- **B không phải sự thật**: B chỉ nói hệ thống trả gì. Việc các dòng B là "hàng tương tự" (TT 43/2026) **chưa được chấm**; `mau_cham_100.csv` để chủ dự án chấm (cột `dung_hang_tuong_tu` trống; người chấm là sinh viên đóng vai cán bộ mua sắm, ghi rõ trong báo cáo).
- **Ánh xạ mặt hàng → loại hàng do bộ máy tự gán, tôi chưa duyệt từng ca**: 2 ca nhờ mô tả (12, 13). Mặt hàng 8 "Calib" (tên trơ) được gán `SH-DTS.HIEU_CHUAN.DA_THONG_SO` (chất hiệu chuẩn đa thông số): nên xem lại trước khi trích số B của ca này. Mặt hàng 9 và 14 có đơn vị gốc là bao bì không rõ quy cách (`hộp`, `bộ`): giá B chưa so được chặt với giá báo.
- **Giá báo mặt hàng 10 (Khẩu trang N95) 3.000 đ ghi "CẦN XÁC NHẬN"** trong bộ đề (Excel đọc `3.000` thành 3); nhãn của ca này nhạy với sai số đó.
- **Gold hiện hành là loại hàng v5**. Lượt Task Scheduler 06/12 02:17 nạp luật mới (v6/v7) và đổi số B; chạy lại ba lệnh ở mục 8 sau lượt đó. Mốc dữ liệu 28/11 khác ngày báo giá 22/11 của bộ đề.
- Bộ 20 mặt hàng lấy từ **một** yêu cầu báo giá, thiên về hóa chất sinh hóa (8/20) và đơn vị `ml`; 20 mẫu không đủ để suy ra tỷ lệ cho toàn bộ danh mục.
- Cờ giá: chỉ 10/9.657 dòng A mang cờ giá thật; hệ thống chủ yếu "sửa" A bằng cách chọn loại hàng và đơn vị, không phải bằng loại outlier.

## 7. File

- `kiem_thu_20_ketqua.csv` (UTF-8 có BOM) và `kiem_thu_20_ketqua.xlsx`: 20 dòng × 55 cột tên tiếng Việt (cột `A:`, `A bỏ dấu:`, `B:`, `SP:`, so sánh).
- `mau_cham_100.csv`: **92 dòng** (hạt giống `20261205`, `random.Random("20261205-<stt>")`, 5 dòng ngẫu nhiên mỗi mặt hàng có B trong các dòng B dùng để tính giá; ít hơn 5 thì lấy hết: mặt hàng 9 có 4, 14 có 3; 19 mặt hàng nên không đủ 100). Cột `dung_hang_tuong_tu` để trống.
- `kiem_thu_20.sql`, `kiem_thu_20_ketqua_sql.txt`, `kiem_thu_20_meta.json`.
- Script: `kt20_cache.py` (sao chép chỉ đọc Gold + Silver vào `logs/kt20_cache.duckdb`, không commit), `kiem_thu_20.py`, `kt20_kiem_A.py`.

## 8. Chạy lại

```
cd /project
PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/kich_ban_kiem_thu/kt20_cache.py
PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/kich_ban_kiem_thu/kiem_thu_20.py
PYTHONPATH=src .venv-docker/bin/python reports/kich_ban_kiem_thu/kt20_kiem_A.py
```
Cần `openpyxl` (đã thêm vào `requirements.txt`). Trên Windows (nếu muốn đối chiếu riêng cách B): chạy `kiem_thu_20.sql` bằng `psql` trên cơ sở dữ liệu `egp_gold` và so với `kiem_thu_20_ketqua_sql.txt`.

## Kết quả mốc 13/12

Chạy lại ba lệnh ở mục 8 ngày 13/12 sau lượt chốt. Dữ liệu: Silver run `20261213_022504_307584` (1.041.138 dòng); Gold lượt 13/12 (loại hàng v7 có luật bao bì, tên hiển thị v2, nhóm Phụ lục 01 có tên). **Ngày mốc** = `max(published_date)` = `max(ngày)` của fact = **2026-12-11**, cửa sổ 12 tháng từ **2025-12-11** (28/11: 2026-11-28, từ 2025-11-28). Đối chiếu độc lập `kt20_kiem_A.py`: 20/20 mặt hàng khớp, tổng lệch 0; cách B đếm lại từ fact: xem cột `B: đếm lại từ fact` (đều khớp). Mẫu chấm 92 dòng giữ nguyên, không rút mẫu mới (mục cuối).

### So với kết quả 28/11

| Chỉ số | 28/11 | 13/12 |
|---|---:|---:|
| Trả lời theo loại hàng / theo sản phẩm / không | 19 / 0 / 1 | 19 / 0 / 1 |
| Cách A: tổng số dòng cho 20 từ khóa | 9.657 | 9.661 |
| Cách A: dòng khác đơn vị bộ đề | 6.118 (63,4%) | 6.166 (63,8%) |
| Cách A: dòng không sạch (price_flag khác none) | 3.233 | 3.181 |
| Cách A: dòng mang cờ giá thật (price_outlier, suspected_total) | 10 | 11 |
| Cách A: dòng thuộc loại hàng khác / chưa có loại hàng | 1.210 / 6.843 | 1.292 / 6.751 |
| Tỷ số trung vị A/B: mặt hàng đủ hai phía; trung vị; khoảng | 15; 1,60; 0,32 → 8.500 | 15; 1,52; 0,32 → 8.587 |
| Mặt hàng lệch ≥ 10× hoặc ≤ 0,1× | 7/15 | 6/15 |
| Nhãn đối chiếu đổi / không đổi (A so với B) | 15 / 4 | 15 / 4 |

### Từng mặt hàng

| STT | Mặt hàng | A dòng 28/11 → 13/12 | A trung vị 28/11 → 13/12 | B loại hàng | B dòng sạch 28/11 → 13/12 | B trung vị 28/11 → 13/12 | Nhãn B 28/11 → 13/12 |
|---|---|---|---|---|---|---|---|
| 1 | CHOLESTEROL | 2.300 → 2.312 | 992.500 → 1.162.003 | SH.CHOL.THUOC_THU | 161 → 159 | 5.240 → 5.240 | Trong khoảng P25–P75 → Trong khoảng P25–P75 |
| 2 | Creatinine Jaffe | 7 → 7 | 546.000 → 546.000 | SH.CREA.THUOC_THU | 165 → 161 | 4.305 → 4.305 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 3 | Glucose-GOD PAP | 0 → 0 | — → — | SH.GLU.THUOC_THU | 170 → 165 | 3.500 → 3.200 | Trong khoảng P25–P75 → Trong khoảng P25–P75 |
| 4 | GOT(ASAT) IFCC | 0 → 0 | — → — | SH.AST.THUOC_THU | 167 → 163 | 6.500 → 6.300 | Trong khoảng P25–P75 → Trong khoảng P25–P75 |
| 5 | Triglycerides | 329 → 331 | 2.700.000 → 2.711.310 | SH.TRIG.THUOC_THU | 125 → 116 | 10.437 → 10.437 | Trong khoảng P25–P75 → Trong khoảng P25–P75 |
| 6 | Urea-UV | 2 → 1 | 3.795.000 → 3.990.000 | SH.UREA.THUOC_THU | 149 → 143 | 6.800 → 6.800 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 7 | HDL-Direct | 4 → 4 | 4.482.500 → 4.482.500 | SH.HDL.THUOC_THU | 142 → 140 | 44.000 → 44.000 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 8 | Calib | 1.021 → 1.002 | 1.549.375 → 1.600.000 | SH-DTS.HIEU_CHUAN.DA_THONG_SO | 236 → 509 | 131.100 → 240.000 | Trong khoảng P25–P75 → Trong khoảng P25–P75 |
| 9 | Găng tay không tiệt trùng | 1 → 2 | 987 → 1.218 | GT.KHAM | 4 → 4 | 81.250 → 81.250 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 10 | Khẩu trang N95 | 27 → 26 | 2.375 → 2.438 | KT.N95 | 17 → 17 | 2.500 → 2.500 | Trong khoảng P25–P75 → Trong khoảng P25–P75 |
| 11 | Ống falcon | 61 → 59 | 4.000 → 3.800 | FALCON | 72 → 74 | 2.500 → 2.500 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 12 | Dung dịch pha loãng | 1.326 → 1.323 | 1.275.000 → 1.245.150 | HH.PHA_LOANG | 176 → 163 | 150 → 145 | Trong khoảng P25–P75 → Trong khoảng P25–P75 |
| 13 | Dung dịch rửa | 4.149 → 4.181 | 609.000 → 630.000 | HH-RUA.THUONG_XUYEN | 24 → 25 | 762 → 762 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 14 | Chủng chuẩn Escherichia coli ATCC | 13 → 13 | 940.000 → 940.000 | ATCC.ECOLI | 3 → 3 | 2.950.000 → 2.950.000 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 15 | Giường bệnh nhân | 101 → 96 | 6.590.000 → 6.875.000 | GIUONG-BN | 45 → 37 | 6.499.500 → 5.150.000 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 16 | Tủ đầu giường | 81 → 75 | 1.760.000 → 1.782.000 | TU-DAUGIUONG | 25 → 25 | 1.750.000 → 1.750.000 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 17 | Xe tiêm | 88 → 83 | 3.430.000 → 3.688.000 | XE-TIEM | 37 → 33 | 3.700.000 → 3.900.000 | Trong khoảng P25–P75 → Trong khoảng P25–P75 |
| 18 | Xe đẩy bệnh nhân nằm | 5 → 5 | 7.530.000 → 7.530.000 | XE-DAY.NAM | 5 → 5 | 5.200.000 → 5.200.000 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 19 | Máy điện châm | 141 → 140 | 1.520.000 → 1.509.950 | DIEN-CHAM | 5 → 4 | 1.850.000 → 1.725.000 | Ngoài khoảng P25–P75 → Ngoài khoảng P25–P75 |
| 20 | Bóng đèn Halogen 12V20W | 1 → 1 | 1.500.000 → 1.500.000 | BONGDEN-HAL | — → — | — → — | Không có dữ liệu theo đơn vị này → Không có dữ liệu theo đơn vị này |

### Mẫu chấm 92 dòng (`mau_cham_100.csv`, giữ nguyên) so với tập dòng dùng để tính giá ở mốc 13/12

`fact_id` đổi sau lượt chạy mới (dòng mới chèn vào), nên khớp dòng mẫu với fact mới bằng khóa tự nhiên (`ma_tbmt`, ngày, đơn giá gốc, tên hàng gốc): 91/92 dòng còn trong fact; 1 dòng không còn (mẫu 28/11 có fact_id 1030017). Một dòng còn nằm trong tập B ở mốc 13/12 khi: cùng loại hàng và đơn vị gốc, `price_flag = none`, giá > 0 và ngày nằm trong cửa sổ B mới của mặt hàng đó (cửa sổ tính từ ngày mốc 2026-12-11).

- Còn cùng loại hàng và đơn vị gốc: 89/92; còn sạch (`none`): 91; còn trong cửa sổ: 85.
- **Còn nằm trong tập dùng để tính giá ở mốc mới: 83/92 dòng (90,2%).** Phần còn lại rời tập vì cửa sổ 12 tháng dịch từ 28/11/2025 sang 11/12/2025, hoặc vì loại hàng/đơn vị/cờ giá đổi.
- Số dòng đã chấm trong `mau_cham_100_da_cham.csv` (có nhãn `dung_hang_tuong_tu`): 92/92. Nhãn chấm giữ nguyên, không rút mẫu mới.

| STT | Mặt hàng | dòng mẫu | còn trong tập B |
|---|---|---:|---:|
| 1 | CHOLESTEROL | 5 | 5 |
| 2 | Creatinine Jaffe | 5 | 5 |
| 3 | Glucose-GOD PAP | 5 | 4 |
| 4 | GOT(ASAT) IFCC | 5 | 4 |
| 5 | Triglycerides | 5 | 5 |
| 6 | Urea-UV | 5 | 5 |
| 7 | HDL-Direct | 5 | 5 |
| 8 | Calib | 5 | 4 |
| 9 | Găng tay không tiệt trùng | 4 | 4 |
| 10 | Khẩu trang N95 | 5 | 4 |
| 11 | Ống falcon | 5 | 5 |
| 12 | Dung dịch pha loãng | 5 | 5 |
| 13 | Dung dịch rửa | 5 | 4 |
| 14 | Chủng chuẩn Escherichia coli ATCC | 3 | 3 |
| 15 | Giường bệnh nhân | 5 | 4 |
| 16 | Tủ đầu giường | 5 | 5 |
| 17 | Xe tiêm | 5 | 3 |
| 18 | Xe đẩy bệnh nhân nằm | 5 | 5 |
| 19 | Máy điện châm | 5 | 4 |

Mẫu mốc 13/12 không dùng (script tạo lại `mau_cham_100.csv` với 91 dòng đã bị bỏ; file mẫu 28/11 khôi phục từ `ket_qua_2811/`).

File: `so_sanh_moc_1312.py` sinh mục này (`so_sanh_moc_1312.md`); kết quả mốc 28/11 giữ ở `ket_qua_2811/` (CSV, meta, SQL, mẫu chấm, bản REPORT cũ). Các mục 1–8 ở trên là bản 28/11 (mục 6 còn ghi "Gold hiện hành là loại hàng v5": lỗi thời, mốc 13/12 là v7). Số mới ở mục này thay số tô vàng `[CẬP NHẬT 13/12]` của khung báo cáo.
