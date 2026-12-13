# Loại hàng v7: hai luật chung chống "lẫn sản phẩm khác loại" và hai lỗi mẫu v6 (06/12/2026, task ngày 06/12)

Nhãn đúng/sai trong báo cáo này là nhãn AI (chưa duyệt) trừ khi ghi khác. Phạm vi: chỉ sửa lỗi, không thêm họ hàng mới. Silver không đổi; chỉ đổi cách dựng Gold.
**Đã làm tới mức nào**: mã + config + test đã viết và chạy; số liệu do tôi chạy trên toàn bộ Silver hiện hành bằng DuckDB (không phải bằng Gold đầy đủ); `gold_load.py --sample 24` đạt 34/34. **Chưa chạy Gold đầy đủ** (chủ dự án chạy tay giữa tuần).

## 1. Mốc so sánh và kết quả

Silver hiện hành: run `20261206_022532_261903`, 1.037.255 dòng, 675.570 dòng identified, 213.367 sản phẩm identified, dữ liệu đến 05/12/2026 (`data/work_loai_hang_0612.duckdb`, dựng bằng `v7_build_work.py` bằng đúng hàm của `gold_load.py`).
Kiểm tra bảng làm việc khớp Gold: dòng sạch 477.390 và số dòng từng cờ giá khớp `reconcile_20261206_023052.json`; **v6 chạy lại cho đúng 24.135 sản phẩm có loại hàng và 170 loại hàng, đúng số của Gold 06/12** (nên Gold hiện hành chắc chắn đang là v6). Tiêu chí độ phủ như v2–v6: "họ + trục, mọi đơn vị gốc", tỷ lệ theo dòng identified.

| Bước (cùng một Silver) | Sản phẩm | Dòng identified | Độ phủ | Loại hàng |
| --- | --- | --- | --- | --- |
| A. v6 (mốc, = Gold 06/12) | 24.135 | 121.452 | **17,9777%** | 170 |
| B. v6 + lỗi mẫu (GA, "máu", khớp cụm dài nhất) | 24.135 | 121.452 | 17,9777% | 172 |
| C. v6 + luật 2 | 24.147 | 121.756 | 18,0227% | 170 |
| D. v7 trước luật 1 (= config hiện hành) | 24.147 | 121.756 | 18,0227% | 172 |
| E. **v7** = D + luật 1 | 23.986 | 120.582 | **17,8489%** | 172 |

Số 18,07% của v6 là đo trên Silver 23/11; trên Silver hiện hành v6 là 17,9777%. **v7 so với v6 cùng Silver: −0,1288 điểm** (ngưỡng dừng 3 điểm: không chạm). Số liệu: `v7_metrics.json`.

| Nguồn thay đổi | Độ phủ | Sản phẩm / dòng |
| --- | --- | --- |
| Luật 1 (lệch giá) | **−0,1738** sau luật 2 (−0,1776 nếu chạy riêng trên v6) | 161 sản phẩm / 1.174 dòng, 41 loại hàng, 53 cặp (mục 2) |
| Luật 2 (tên hứa thì luật đòi) | **+0,0450** | gỗ: −50 sản phẩm / −84 dòng; citrate +60 / +386; acetylene +2 / +2 |
| Lỗi mẫu v6 (Glycated Albumin, "máu") | 0,0000 | 6 sản phẩm / 10 dòng đổi loại hàng, không đổi tổng |
| Khớp cụm dài nhất đứng riêng (không GA) | 0,0000 | 0 sản phẩm đổi |

Tổng đổi so với v6: 279 sản phẩm / 1.656 dòng (gán thêm 62, bỏ gán 211, đổi loại 6): `v7_doi_so_voi_v6.csv` (cột `nguyen_nhan`).

## 2. Luật 1: sản phẩm lệch giá quá xa loại hàng thì không thuộc loại hàng đó

**Mã**: `src/loai_hang_gia.py` (hàm thuần `find_mismatches`, `detect`), gọi từ `gold_load.drop_price_mismatches` trong `build_products`, nên Gold mới không có sản phẩm đó trong `dim_san_pham` với loại hàng; lý do không gán `lech_gia_loai_hang`.
- Đơn vị xét: sản phẩm đã có loại hàng và có ≥ 3 dòng sạch. Trung vị sản phẩm so với trung vị cặp (loại hàng, đơn vị gốc) tính trên dòng sạch, **một lượt** trước khi loại.
- **Ngưỡng không chép số**: `gold_load.PRICE_OUTLIER_RATIO = 10` (hằng số duy nhất; `classify_price` và biểu thức cờ giá trong DuckDB dùng chung; test `test_threshold_is_the_tang3_price_outlier_threshold` đọc `sql/gold/02_tang3.sql` và fail nếu SQL và hằng số lệch nhau). Lệch ≥ 10 lần hoặc ≤ 0,1 lần.
- Dòng sạch = `gold_load.clean_price_rows_sql()` (đúng định nghĩa `mv_dong_sach_loai_hang`, chưa cắt cửa sổ thời gian).

**Hai cách tính trung vị cặp, đo trên cùng bộ gán**: theo dòng (a) loại 161 sản phẩm / 1.174 dòng; trung vị của các trung vị sản phẩm (b) loại 150 / 1.297; chung 138, chỉ (a) 23, chỉ (b) 12 (danh sách `v7_explore2.py`). Cả hai cho đúng cùng kết quả trên ca bắt buộc (đè lưỡi: 5 sản phẩm; máy điện châm: 0). **Chọn (a) theo dòng**, lý do:
1. Đó là trung vị mà `v_tra_cuu_loai_hang` và Power BI hiển thị; sản phẩm bị loại đúng là sản phẩm làm trung vị hiển thị bị méo.
2. Cách (b) có trung vị cặp là trung bình hai số khi cặp chỉ có 2 sản phẩm đủ dòng, nên không bắt được sản phẩm đắt và lại có thể loại oan sản phẩm rẻ (test `test_methods_differ_when_one_product_dominates_the_rows` ghi cả điểm yếu ngược của (a): một sản phẩm chiếm đa số dòng thì kéo trung vị về phía nó).
3. Điểm yếu của (a) hiếm trên dữ liệu thật: chỉ 3/55 cặp bị tác động có một sản phẩm chiếm > 50% dòng sạch (`v7_explore7.py`); (b) yếu ở 1/55 cặp có ≤ 2 sản phẩm đủ dòng. Phần khác biệt giữa hai cách (35 sản phẩm) tôi đọc tên thì không cho thấy bên nào đúng hơn rõ ràng (cả hai có ca đúng và ca nghi oan); đây là lý do chọn theo nguyên tắc chứ không theo số bắt được. Đổi cách là một dòng: `gold_load.LOAI_HANG_GIA_METHOD`.

**Ca kiểm bắt buộc (không vá riêng)**
- Đè lưỡi gỗ / cái: B. Braun OM177R, inox Prime Tech, Simaeco, đè lưỡi bằng inox Minh Hưng (10 dòng) và "Đè lưỡi các loại" bị luật 1 loại (5 sản phẩm); hàng gỗ giữ. Luật 2 cũng loại chúng (mục 3), nên hai luật độc lập cùng bắt được ca này.
- Máy điện châm: 96 sản phẩm DIEN-CHAM ở cả v6 và v7, 0 sản phẩm đổi, 0 bị luật 1. Trục "không kim" không bị ảnh hưởng.
- **Phổ biến hay không**: không riêng đè lưỡi. 41 loại hàng bị luật 1 tác động (161 sản phẩm, 1.174 dòng): nhiều nhất `SH-DTS.HIEU_CHUAN.DA_THONG_SO` (17 sản phẩm / 227 dòng), `NOI-KHI-QUAN` (26 / 111), `HH-HCL` (6 / 79), `SH-DTS.KIEM_CHUAN.DA_THONG_SO` (6 / 72), `HH-RUA.DINH_KY_DAM_DAC` (5 / 54), `HH.PHA_LOANG` (3 / 49), `DAY-TRUYENDICH` (9 / 47), `BT.10` (3 / 40). Danh sách đủ: `v7_lech_gia_theo_loai_hang.csv`; từng sản phẩm: `v7_lech_gia.csv` (tên hiển thị, hãng, model, số dòng, trung vị sản phẩm, trung vị cặp, tỷ số; sắp theo số dòng). Cùng kiểu: "ống nội khí quản lò xo/2 nòng", "bơm tiêm áp lực cao cho can thiệp mạch", "dây truyền dịch cho hóa trị" gộp vào loại hàng thường.
- **Mẫu 20 sản phẩm bị loại để chủ dự án chấm**: `v7_lech_gia_sample.csv`, hạt giống `20261206`, cột nhãn trống (`D` loại đúng / `S` loại oan). Đọc sơ bộ của tôi (chưa phải nhãn): phần lớn là sản phẩm khác loại thật (ống nội khí quản lò xo, bơm tiêm can thiệp mạch, "Total Protein" dạng bộ lớn); một số là thuốc thử/chất hiệu chuẩn giá chênh do đóng gói, nên có thể loại oan.

## 3. Luật 2: tên loại hàng hứa thuộc tính nào thì luật phải đòi thuộc tính đó

**Mã**: `src/loai_hang_hua.py` (`check_config`) và test `tests/test_loai_hang_v7.py::HuaThuocTinhTests::test_real_config_has_no_unmet_promise` (fail nếu còn từ như vậy; đây là ràng buộc của config, thêm loại hàng mới cũng bị kiểm). Từ tên loại hàng (đúng như `Catalog.name_of` dựng: mẫu tên bỏ chỗ `{trục}`, hoặc tên họ, cộng tên giá trị trục không bị ẩn) bị bỏ khi nằm trong: (1) từ bắt buộc của họ; (2) mẫu nhận diện của giá trị trục; (3) **danh từ đầu được phép của họ** (tôi thêm: luật đòi tên bắt đầu bằng danh từ đó nên đó cũng là điều kiện đòi; không có mục này thì "Găng tay", "Xe đẩy" bị bắt oan vì luật chỉ đòi "găng", "xe"); (4) danh sách từ chung.

**Danh sách từ chung (`config/loai_hang_tu_chung.csv`, 347 từ, sinh bằng `gen_tu_chung.py`, không viết tay)**: từ xuất hiện ≥ 10 sản phẩm và trong sản phẩm của ≥ 5 họ khác nhau. Không dùng `loai_hang_tu_pho_bien.csv` vì file đó chỉ giữ từ ≥ 4 ký tự (làm tay dung sai lỗi gõ): từ ngắn thật sự chung (máy, tay, cho, bộ) lọt ra và bị coi là thuộc tính, còn `inox`, `nhựa` bị coi là chung. Đếm theo số họ vì "gỗ" có 362 sản phẩm nhưng chỉ ở 1 họ (thuộc tính), còn "máy" 21.927 sản phẩm ở 32 họ. **Ngưỡng 5 họ là quy ước**: số họ phân bố liên tục, không có khoảng trống để chọn; thử 5/8/10/12 cho 12/17/18/21 vi phạm (`v7_explore5.py`), ngưỡng cao làm lộ cả từ ngữ pháp ("tay", "lấy", "gan"). Hạn chế: `inox` (6 họ) và `nhựa` (17 họ) vẫn bị coi là từ chung, nên loại hàng mới tên "X inox" mà luật không đòi inox sẽ KHÔNG bị test bắt.

**Kết quả**: config v6 có 14 từ vi phạm ở 13 họ/giá trị; bảng quyết định đầy đủ (số sản phẩm có/không có từ, cặp dùng để quyết, trung vị hai nhóm, tỷ số): `v7_hua_thuoc_tinh.csv`. Quy tắc: nhóm có và không có từ chênh trung vị ≥ 3 lần thì (b), còn lại (a); đo trên v6 trước luật 1.

| Họ / giá trị | Từ hứa | Chênh giá có/không có từ | Quyết định |
| --- | --- | --- | --- |
| DE-LUOI "Đè lưỡi gỗ" | gỗ | **82,7 lần** (266 đ so 22.000 đ; 759 và 31 dòng sạch) | **(b)** luật đòi `acc:gỗ\|go` |
| ATCC "Chủng chuẩn ATCC" | ATCC | 1,18 | (a) đổi tên "Chủng vi sinh ..." |
| KIM-LUON "Kim luồn tĩnh mạch" | tĩnh | 1,49 | (a) "Kim luồn" |
| SH HDL, LDL "…-Cholesterol" | cholesterol | 2,01; 1,06 | (a) "HDL", "LDL" |
| SH UREA "Urea (BUN)" | bun | 1,69 | (a) "Urea" |
| NM D "Anti-D (Rh)" | rh | 1,62 | (a) "Anti-D" |
| TN-DENGUE/COVID/CUM COMBO "kết hợp (…)" | kết | không có bằng chứng giá | (a) "kháng nguyên + kháng thể" |
| NHM-PHALOANG "…ngân hàng máu" | ngân, hàng | không có bằng chứng giá | (a) "(LISS, định nhóm máu)" |
| ONG-NGHIEM CITRAT "citrate" | citrate | (không áp quy tắc giá) | (b') thêm cách viết `citrate` vào mẫu |
| KHI-ACETYLEN "acetylene" | acetylene | (không áp quy tắc giá) | (b') thêm `acetylene` vào mẫu |

- **Hai lỗi thật lộ ra** ngoài gỗ: (1) **ATCC**: luật không đòi "atcc", nên "Chủng vi khuẩn E. coli" (không ghi chuẩn) bị gán "Chủng chuẩn Escherichia coli ATCC" (đúng ca "?" số 10 của mẫu v6); (2) **citrate/acetylene viết đúng chính tả không khớp**: mẫu `citrat` và `acetylen` khớp nguyên từ nên "Ống nghiệm Citrate" (87 sản phẩm có "citrate" và "ống" trong tên; **60 sản phẩm / 386 dòng được gán loại hàng mới**, `ONG-NGHIEM.CITRAT` đã có từ v6 nhưng chỉ cho cách viết "citrat") và "Bình khí acetylene" không được gán. Hai ca (b') không thể quyết bằng giá vì không phải thuộc tính mới mà là cách viết khác của thuộc tính luật đã đòi; sửa bằng một dòng mẫu và làm độ phủ **tăng** (+388 dòng), cần chủ dự án biết vì đây là mở rộng nhận diện, không chỉ là loại bỏ.
- **Kiểm trước (theo task)**: engine chỉ xét **tên hiển thị** (`gold_load.build_products` gọi `catalog.classify(tên hiển thị)`), không xét model. Hệ quả cho "gỗ": 5 sản phẩm / 10 dòng tên "Que đè lưỡi" mà model ghi "Que đè lưỡi gỗ" (hàng gỗ thật, 276 đ) mất loại hàng "Đè lưỡi gỗ" (DE-LUOI: 226 → 176 sản phẩm; 50 sản phẩm / 84 dòng mất loại hàng, trong đó 5 là gỗ thật). **Không đổi engine**: đọc cả model cho mọi họ có nguy cơ gán theo mã model/hãng, cần đo và duyệt riêng; đây là hạn chế đã biết, ghi vào `data_rules.md`.
- Đổi tên không đổi mã loại hàng (`ma_loai_hang` giữ nguyên), nên khóa nối không đổi; **19 loại hàng đổi `ten_loai_hang`** (`v7_doi_ten.py`): 4 `ATCC.*` ("Chủng chuẩn … ATCC" → "Chủng vi sinh …"), 4 `KIM-LUON.*` (bỏ "tĩnh mạch"), 6 `SH.HDL/LDL.*` (bỏ "-Cholesterol"), 2 `SH.UREA.*` (bỏ "(BUN)"), `NM.D` (bỏ "(Rh)"), `NHM-PHALOANG` ("(LISS, định nhóm máu)"), `TN-DENGUE.COMBO`; Power BI hiển thị tên mới sau lượt Gold kế tiếp.

## 4. Hai lỗi của mẫu v6

- **Mẫu 5 "Glycated Albumin" bị gán Albumin**: nguyên tắc **khớp cụm dài nhất trong một trục** (`Axis.match`, công tắc `FEATURES["khop_dai_nhat"]`): khi ≥ 2 giá trị cùng khớp mà cụm của một giá trị nằm trọn trong cụm dài hơn của giá trị khác thì bỏ giá trị cụm ngắn; hai cụm trùng hoặc chỉ giao nhau vẫn là nhiều giá trị. Thêm chất `GA` (Glycated Albumin; mẫu `glycated albumin|glycosylated albumin|glycoalbumin`; nguồn: GA là chỉ thị đường huyết 2–3 tuần, cách viết lấy theo tên thật trong dữ liệu) vào từ điển chất. Kết quả: 5 sản phẩm Glycated Albumin chuyển `SH.ALB.*` sang `SH.GA.*` (3 loại hàng mới `SH.GA.THUOC_THU/HIEU_CHUAN/KIEM_CHUAN`; `SH.AMY.THUOC_THU.NIEU` hết sản phẩm; `SH.ALB.*` vẫn còn sản phẩm khác; tổng 170 → 172 loại hàng). Cơ chế đứng riêng (không GA) đổi **0** sản phẩm trên dữ liệu thật; một test cũ phải sửa (`test_negation_word_blocks_the_following_pattern`: "Tip không filter" không nạp từ phủ định trước v7 là mâu thuẫn, nay "không filter" dài hơn "filter" nên thắng: kết quả đúng hơn).
- **Mẫu 24 "trong máu, nước tiểu" bị gán `.NIEU`**: thêm `máu` và `whole blood` vào mẫu loại mẫu huyết thanh. **Đo bắt nhầm**: nếu thêm "mau" không dấu, 7/9 sản phẩm SH có dấu hiệu nước tiểu sẽ bị gán sai (2 tên "đo màu" và 5 tên "MAU (Micro Albumin Urine)" bị coi là máu; chỉ 2 tên thật sự là máu; `v7_explore6.py`) vì `norm()` bỏ dấu nên máu, mẫu, màu giống nhau. Vì vậy thêm cơ chế chung **mục `acc:`** (khớp nguyên từ trên dạng CÓ DẤU; `Hay`, `acc_regex` trong `src/loai_hang.py`) và dùng `acc:máu`. Kết quả: 1 sản phẩm đổi (amylase, đúng như mẫu 24), "đo màu" và "MAU" giữ nguyên. Hạn chế: tên viết "mau" không dấu không nhận.

## 5. Kiểm lại các mẫu cũ (bộ luật v7 đầy đủ, `v7_kiem_mau_cu.csv`)

| Mẫu | Kết quả |
| --- | --- |
| v3 (nhãn AI) | 23/23 ca D giữ đúng; 5/5 ca S hết sai; 2 ca "?" (1 đổi, 1 không) |
| v4 | 26/26 D giữ đúng; 4/4 S hết sai |
| v5 | 25/25 D giữ đúng; 5/5 S hết sai |
| v6 | 27/27 D giữ đúng; **2/2 S hết sai** (mẫu 5 và 24); 1 ca "?" (mẫu 10, ATCC) không đổi mã nhưng tên loại hàng không còn hứa ATCC |
| Mẫu bị loại oan (danh từ đầu) | 11/11 ca S vẫn được gán; 8/8 ca D vẫn bị loại |

Giới hạn: đây là kiểm lại từng ca đã biết, không phải đo độ chính xác tổng quát. **Mẫu mới 30 cặp**: `sample_to_review_v7.csv` (hạt giống `20261206`, loại 200 sản phẩm đã vào mẫu v1–v6, 166 loại hàng ứng viên; cột nhãn trống).

## 6. Q5 đè lưỡi chạy lại theo luật v7

Cách tính: sandbox không có psql và Gold hiện hành là v6, nên tính bằng DuckDB trực tiếp từ toàn bộ Silver hiện hành (`v7_evaluate.py`, kết quả `v7_q5_truoc_sau.txt`), cửa sổ 12 tháng từ mốc 05/12/2026, dòng sạch = `clean_price_rows_sql()`. **Kiểm cách tính**: với luật v6 kết quả (mục 1 của `kiem_q5_de_luoi.sql`: từng hãng, từng nhóm nước, tổng) **khớp từng số** với kết quả PostgreSQL chạy trên Gold 06/12 (`v7_q5_truoc_gold_0612.txt`, chạy bằng `v7_chay_sql_gold.py`, chỉ đọc).

| | Dòng sạch | Sản phẩm | Trung vị | B. Braun | Ghi chú |
| --- | --- | --- | --- | --- | --- |
| Trước (Gold 06/12, v6) | 288 | 21 | 280 đ | 3 dòng, 8.681.904 đ | nhóm "G7" 3 dòng 8,68 triệu đ; nhóm "Khác" 4 dòng 50.960 đ |
| v6 + chỉ luật 1 | 281 | 18 | 280 đ | 0 | không còn B. Braun, Simaeco, Prime Tech |
| **v7** | **280** | **17** | **280 đ** | **0** | P25 250, P75 306,25; còn 1 dòng > 1.000 đ (2.700 đ, đè lưỡi gỗ Hoàng Sơn: có từ trước, không liên quan lỗi loại) |

Kiểm chéo bằng PostgreSQL trên `gold_staging` của lượt `--sample 24` (chỉ đọc): 42 sản phẩm DE-LUOI, 0 sản phẩm có tên không chứa "gỗ", 0 dòng B. Braun. Kỳ vọng của task đạt: không còn B. Braun hay inox, "Đè lưỡi gỗ / cái" vẫn 280 đ. "Đất Việt Thành" giảm 38 → 37 dòng (sản phẩm "Que đè lưỡi" model gỗ, xem mục 3).

## 7. Khối của `reports/powerbi_check/dap_an.md` sẽ đổi số vì v7

Không sửa `dap_an.md` và các file `*_ketqua.txt` (theo task). Tính lại 15 dòng của bảng đáp án trên Silver hiện hành, v6 so v7 (`v7_dap_an_anh_huong.csv`; số của v6 ở đây là trên Silver 06/12 nên khác số trong `dap_an.md` vốn đo trên Gold 29/11):
- **Đổi**: `SH.GLU.THUOC_THU` / ml (n12 172 → 170, trung vị 3.200 → 3.150), / hộp (332 → 330), / test (83 → 77; 15 → 12 sản phẩm; trung vị 1.801 → 1.790); `GT.KHAM` / đôi (523 → 518 dòng; trung vị 1.175 → 1.172,5); `GIUONG-BN` / cái (44 → 37 dòng; trung vị 6.479.750 → 5.150.000; đổi nhiều nhất).
- **Không đổi**: `SH.CHOL.THUOC_THU` (cả 4 đơn vị), `SH.GLU.THUOC_THU` / lọ và / cái, `GT.KHAM` / hộp và / cái, `DIEN-CHAM` / cái và / máy.
- Phần còn lại của tài liệu Power BI không nằm trong `dap_an.md` nhưng cũng đổi: biểu đồ theo hãng và theo nhóm nước của **Đè lưỡi gỗ** (`kiem_q5_de_luoi_ketqua.txt`: B. Braun và nhóm G7 biến mất).

## 8. Test và Gold mẫu

- Test: **448 OK** (423 + 25 mới `tests/test_loai_hang_v7.py`; sửa 1 test cũ của v4, mục 4). Log `logs/v7_unittest.log`.
- `gold_load.py --sample 24` (`logs/gold_sample24_v7.log`, `reports/gold_load/reconcile_20261206_230430_sample.json`): đối chiếu **34/34**, 160 loại hàng trong mẫu, luật lệch giá loại 11 sản phẩm khỏi 7 loại hàng (ghi trong `report["loai_hang_lech_gia"]` của file đối chiếu), số sản phẩm có loại hàng trong Gold khớp bảng dựng độc lập trong DuckDB (7.056 = 7.056). **KHÔNG chạy Gold đầy đủ.** Gold PostgreSQL (`gold`) vẫn là lượt 06/12 02:34 (v6); mẫu chỉ ghi `gold_staging`.

## 9. Chưa làm, hạn chế, chờ chủ dự án

- **Chờ chủ dự án chấm**: `v7_lech_gia_sample.csv` (20 sản phẩm: loại đúng/oan) và `sample_to_review_v7.csv` (30 cặp). Tôi chưa chấm hai file này và không gán nhãn thay.
- Chưa chạy Gold đầy đủ: chủ dự án chạy `--only gold` giữa tuần (09/12) sau v7 và task tên hiển thị; task tên hiển thị v2 so bất biến "gán loại hàng trùng 100%" với **kết quả v7 này** (loại hàng v7 trên Silver hiện hành: `v7_doi_so_voi_v6.csv`).
- Hạn chế: (1) luật 1 ngưỡng 10 lần là ngưỡng của cờ giá, không tối ưu riêng; sản phẩm đắt thật vì đóng gói lớn bị loại oan (mẫu 20 sẽ cho số); (2) luật 1 phụ thuộc dữ liệu giá nên một sản phẩm có thể vào/ra loại hàng giữa hai lượt Gold khi có thêm dòng sạch; (3) engine chỉ xét tên (mục 3); (4) danh sách từ chung ngưỡng 5 họ là quy ước và bỏ qua `inox`, `nhựa`; (5) đo trên bảng làm việc DuckDB, chưa phải Gold đầy đủ; (6) `gen_tu_chung.py` dùng họ của v6 (commit `38ad878`) nên danh sách ổn định khi config đổi.
- Thay đổi hành vi ngoài phạm vi chữ nghĩa của hai lỗi mẫu cần chủ dự án biết: **citrate** (+60 sản phẩm) và **acetylene** (+2) được gán loại hàng mới; **ATCC** đổi tên loại hàng từ "Chủng chuẩn … ATCC" thành "Chủng vi sinh …"; 19 loại hàng đổi tên hiển thị (mục 3).

## 10. Lệnh tái lập (chỉ đọc Silver)

```
PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/v7_build_work.py     # dựng bảng làm việc từ Silver hiện hành (~2 phút)
PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/v7_evaluate.py         # số liệu mục 1, 2, 5, 6 (~7 phút; log logs/v7_evaluate.log)
PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/v7_dap_an_anh_huong.py # mục 7
PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/loai_hang_v1/v7_chay_sql_gold.py reports/powerbi_check/kiem_q5_de_luoi.sql   # Q5 trên Gold (chỉ đọc)
PYTHONPATH=src .venv-docker/bin/python -m unittest discover -s tests
```
Các script `v7_explore1–8.py` là các phép đo trung gian đã dùng (so hai cách tính trung vị, ngưỡng từ chung, mẫu 24, khớp cụm dài nhất đứng riêng); `v7_hua_thuoc_tinh.py` ghi bảng quyết định luật 2; `v7_apply_config.py` ghi lại đúng các dòng config đã sửa và chia hai nhóm (luật 2, lỗi mẫu) để đo riêng.
