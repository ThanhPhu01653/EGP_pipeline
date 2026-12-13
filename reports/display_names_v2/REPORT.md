# Tên hiển thị v2: làm sạch tên hãng, model, tên sản phẩm ở Gold bằng luật chung (07/12/2026, task ngày 06/12)

Nhãn đúng/sai trong báo cáo là nhận định của máy (chưa ai duyệt) trừ khi ghi khác. Phạm vi: chỉ sửa lỗi hiển thị, không đổi khóa, giá, loại hàng, Silver.
**Đã làm tới mức nào**: mã, config, test (498 OK) và `gold_load.py --sample 24` (đối chiếu 42/42) xong; số đo bước 0 và sau trên **toàn Silver hiện hành** bằng DuckDB (cùng hàm của `gold_load.py`, không phải Gold đầy đủ). **Chưa chạy Gold đầy đủ** (chủ dự án chạy tay `--only gold` thứ Tư 09/12, nạp cả loại hàng v7 và task này). Chưa chuyển Power BI sang cột mới (việc riêng, xem mục 8).

## 1. Mốc đo

Gold hiện hành (lượt tự động 06/12): Silver `20261206_022532_261903`, dữ liệu đến 05/12/2026, 1.037.255 dòng fact, 20.238 hãng (không tính dòng -1), 213.367 sản phẩm. Đọc bằng PostgreSQL chỉ đọc vào `data/work_display_0612.duckdb` (`build_work.py`; số hãng, sản phẩm, dòng fact khớp Gold). Tên hãng, model, tên sản phẩm không phụ thuộc loại hàng v6 hay v7.

Phát hiện khác với mô tả của task: luật hiện hành của hãng **đã** chọn tên từ các cách ghi gốc (`display_names.manufacturer_display_name`), không lấy từ mã hãng bị cắt. Số liệu: 192 hãng có mã dài đúng 40 ký tự (giới hạn cắt của Silver, 11.025 dòng) nhưng chỉ **42 hãng (1.379 dòng)** có tên hiển thị hiện hành chỉ là chuỗi mã bị cắt trong khi có cách ghi gốc dài hơn. Phần lớn lỗi của hãng nằm ở chỗ khác: nhãn (1.789 giá trị), ký tự đầu dòng/nháy (364), quá dài (2.526), ô nhiều hãng (237). Vì vậy luật mới làm sạch trên biến thể gốc nhưng vẫn giữ cách chọn đại diện của luật cũ (xem mục 3).

## 2. Bước 0: lỗi lớn đến đâu (`do_truoc.md`)

Số giá trị phân biệt và số dòng fact (Gold hiện hành). Kiểu lỗi đo bằng một hàm (`display_clean.error_kinds`) dùng chung cho đo trước, đo sau và đối chiếu của `gold_load.py`. Danh sách nhãn **sinh từ dữ liệu theo tần suất** (`gen_nhan.py`: cụm đứng trước dấu ":", ≥ 5 giá trị gốc khác nhau; `nhan_ung_vien_{hang,model,ten}.csv`), rồi duyệt chọn vào `config/display_labels.csv` (84 nhãn: 29 hãng `lay`, 11 hãng `chu_so_huu`, 9 hãng `bo`, 27 model, 8 tên... duyệt bởi trợ lý, chưa phải chủ dự án).

| Kiểu lỗi | Hãng: giá trị / dòng | Model: giá trị / dòng | Tên sản phẩm: giá trị / dòng |
| --- | --- | --- | --- |
| Đầu dòng hoặc nháy ở đầu | 364 / 595 | 3.935 / 5.636 | 0 / 0 |
| Có nhãn | 1.789 / 3.356 | 10.187 / 12.775 | **0 / 0** |
| Danh sách / nhiều mục | 237 / 577 | 40.413 / 82.094 | 92 / 224 |
| Quá dài (hãng > 60, model > 40, tên > 100) | 2.526 / 7.439 | 31.386 / 59.516 | 3.677 / 10.688 |
| Viết hoa toàn bộ (≥ 80% chữ cái, dài > 20) | 489 / 4.159 | 20.172 / 43.778 | 483 / 1.008 |
| Giữ chỗ (số thuần với hãng; "Không có mã", "Theo E-HSDT"...) | 14 / 140 | 322 / 605 | 1 / 2 |
| Khoảng trắng thừa | 0 | 22.491 / 37.282 | 0 |
| Unicode dạng tổ hợp (NFD) | 79 / 170 | 342 / 429 | 4.196 / 11.410 |
| Chỉ cho hãng: mã hãng bị cắt ở 40 ký tự / tên còn là chuỗi cụt | 192 / 11.025 và 42 / 1.379 | | |
| Chỉ cho hãng: ô nhiều hãng theo cờ Silver (≥ 50% số dòng của key) | 242 / 714 | | |
| Chỉ cho model: cờ `model_nhieu_ma` / `model_mo_ta` | | 32.765 / 70.965 và 21.272 / 31.281 | |
| **Có ít nhất một kiểu** | 3.771 (18,63%) / 23.866 (3,41%) | 67.717 (31,74%) / 128.240 (18,98%) | 8.058 (3,78%) / 21.979 (3,25%) |

Ba điều đo ra mà task chưa biết:
1. **Tên sản phẩm gần như sạch**: không tên nào bắt đầu bằng nhãn hay ký tự đầu dòng. Lỗi thật là quá dài (3.677), viết hoa (483) và 4.196 tên ở dạng NFD (nhìn giống hệt nhưng khác chuỗi tìm kiếm). Luật bỏ nhãn đầu tên có trong code và config nhưng **0 ca thật** để kiểm: test dùng ví dụ tự tạo ("Tên hàng hóa: Găng tay y tế").
2. **Model là trường lỗi nhất**: gần một phần ba giá trị có lỗi, chủ yếu danh sách nhiều mã và khoảng trắng; quá dài chiếm 14,7%.
3. Mốc "ô nhiều hãng" 789 dòng của task là dòng Silver có cờ; 242 key / 714 dòng fact là phần đã vào `dim_hang` (hãng accepted).

## 3. Luật đã làm (`src/display_clean.py`, config `display_labels.csv`, `display_rules.csv`)

Tất cả là luật chung; danh sách nhãn, giới hạn độ dài, tiền tố, hậu tố nằm ở config. Ghi đè tay `config/manufacturer_display_overrides.csv` vẫn thắng luật tự động.

**Hãng** (`dim_hang.ten_hien_thi`, cột mới `la_nhieu_hang`, `hang_tim_kiem`):
- Làm sạch trên **từng cách ghi gốc**: tách theo nhãn, ưu tiên nhãn hãng sản xuất (`lay`; "Hãng sản xuất:", "HSX:", "Máy chính:"), chỉ khi không có mới lấy chủ sở hữu (`chu_so_huu`), bỏ hẳn nhãn nước và số giấy phép (`bo`). Rồi dùng lại luật cũ: dòng đầu, bỏ " / nước", bỏ hậu tố pháp lý.
- **Chọn đại diện giữ đúng cách của luật cũ**: chuỗi đã làm sạch phổ biến nhất, hòa thì ngắn hơn. Bản thử đầu gộp theo chữ thường làm đổi tên của hàng trăm hãng vốn ổn (Omiga, Jeol...); đã bỏ, và bản đầu còn cắt tên ở " - " làm hỏng "Sản xuất Dược - Mỹ phẩm Gamma"; hai lỗi này do chính bước đo bắt được và có test hồi quy (`RegressionFromMeasurementTests`).
- Danh sách đánh số hoặc cờ Silver: "Nhiều hãng: A, B" (bỏ tên trùng sau khi gọn tên, cắt ranh giới từ). `la_nhieu_hang` đúng khi từ 50% số dòng của key là ô nhiều hãng. **Quyết định cần chủ dự án biết**: 4 key có cờ nhưng dưới 50% số dòng (ví dụ "medtronic sofamor danek deggendorf": 926 dòng, 80 dòng có cờ) **không** bị đánh dấu nhiều hãng và hiện tên hãng thật ("Medtronic"); đánh dấu chúng sẽ loại một hãng thật khỏi biểu đồ.
- Ô chỉ có nhãn ("Hãng sản xuất:") hiện "Không rõ hãng" (config `ten_hang_khong_ro`).

**Model** (`model_hien_thi`, `model_tim_kiem`; `model_goc` giữ nguyên):
- Bỏ nhãn, ký tự đầu dòng, nháy bao ngoài, gộp khoảng trắng, nối dòng. Không cắt `+`, `.`, `…` cuối mã ("DRYVIEW DVB+", "Polypure 18 S+" là mã thật).
- Nhiều mã: mã đầu + " (+n mã)", đếm bằng **đúng** `identity_fixes.split_model_codes` (hàm của cờ). Mô tả hoặc dài hơn 40: cắt ranh giới từ.
- Model chỉ có nhãn ("Model:") để trống.

**Tên sản phẩm** (`ten_hien_thi`, cột mới `ten_tim_kiem_gold`): giữ luật cũ; thêm bỏ nhãn đầu tên (config), bỏ nháy bao ngoài (dấu inch sau số như 0,018" được giữ), cắt ở 100 ký tự ranh giới từ, chuẩn NFC **sau khi chọn đại diện** (để cách chọn không đổi). Viết hoa toàn bộ: chỉ đo và xuất ví dụ, **không áp** (mục 7).

**Ba dạng mỗi trường**: gốc (`model_goc`, `ten_thiet_bi`, `ten_goc_pho_bien`; không sửa), hiển thị, tìm kiếm (chữ thường: tên hiển thị + tên hiển thị cũ + các cách ghi gốc + bản bỏ dấu, nối " | "; tối đa 8 phần, 1.200 ký tự).

**Tên dùng để phân loại giữ nguyên**: `gold_load.product_display_maps` chạy luật cũ và luật mới độc lập; loại hàng khớp trên tên của luật cũ. Reconcile kiểm số sản phẩm mà "tên phân loại" lệch đầu ra luật cũ: **0**.

## 4. Kết quả sau (`do_sau.md`)

| | Hãng | Model | Tên sản phẩm |
| --- | --- | --- | --- |
| Giá trị có ≥ 1 kiểu lỗi: trước → sau | 3.771 → 955 | 67.717 → 57.119 | 8.058 → 551 |
| Đầu dòng/nháy, nhãn, quá dài, khoảng trắng, NFD: sau | **0** | **0** | **0** |
| Giá trị đổi tên hiển thị | 3.242 (16,02%; 9.773 dòng) | 55.204 (25,87%; 104.462 dòng) | 7.545 (3,54%; 20.897 dòng) |
| Trong đó KHÔNG thuộc kiểu lỗi nào ở bước 0 | **96 (0,47%)** | **98 (0,05%)** | **5 (0,00%)** |

**Điều kiện dừng "> 5% đổi mà không thuộc kiểu nào": không chạm** (cao nhất 0,47%, hãng). Phần còn lại sau luật là cái luật không đụng tới theo thiết kế: danh sách còn 17 hãng, 53 model, 68 tên (cấu trúc lạ); viết hoa không đổi; cờ `nhieu_ma`/`mo_ta` của model còn nguyên vì chỉ gắn cờ; hãng có mã bị cắt vẫn 192 (mã hãng không đổi), còn **tên hiển thị cụt vẫn 42** (xem mục 9).

## 5. Bất biến (đối chiếu của `gold_load.py`, sample 24)

`reports/gold_load/reconcile_20261207_165233_sample.json`: **42/42** (34 điều kiện của v7 + 8 điều kiện mới ở dưới), 138.712 dòng Silver, trạng thái `sample_reconcile_passed`; không chạy Gold đầy đủ.
- Số dòng fact = số dòng Silver, số `product_key` = số `comparison_key`, số `manufacturer_id` = số key accepted (đã có từ trước, độc lập với phần tên): không đổi.
- Tổng `so_luong`, `don_gia`, số dòng từng cờ giá khớp tính độc lập trong DuckDB: không đổi.
- **Mới**: số sản phẩm có tên phân loại lệch luật cũ = 0; tên hãng, model, tên sản phẩm hiển thị không rỗng, không bắt đầu bằng ký tự đầu dòng, không chứa nhãn trong config, không vượt giới hạn = 0 ca; `la_nhieu_hang` đúng với mọi key có cờ ở ≥ 50% số dòng = 0 ca lệch; số hãng `la_nhieu_hang` ở PostgreSQL khớp DuckDB (41 trong mẫu); ba cột tìm kiếm không NULL; cột tìm kiếm chứa tên hiển thị của chính nó.
- Loại hàng giữ nguyên v7: luật lệch giá loại 11 sản phẩm (cùng số của mẫu v7); 7.056 sản phẩm có loại hàng khớp bảng DuckDB.
- "Gán loại hàng của từng sản phẩm trùng 100% với kết quả v7" được bảo đảm **theo cấu trúc** (cùng tên đầu vào, cùng hàm) và kiểm bằng số ca lệch tên phân loại (0), **chưa** so từng sản phẩm với Gold v7 vì Gold v7 chưa tồn tại; cách so từng sản phẩm sau lượt 09/12: `v7_doi_so_voi_v6.csv` cho phần đổi do v7.
- Ngoại lệ ghi nhận: trong cơ sở dữ liệu `lower()` của PostgreSQL không đổi chữ hoa có dấu (collation C), nên kiểm cột tìm kiếm so bằng Python.

## 6. Không mất định danh; tìm kiếm không hụt

**Token định danh** (tiêu chí `display_name_token_mat.csv`, so trên NFC; `token_mat.csv`): **707 sản phẩm, 2.745 dòng fact** mất ≥ 1 token (ví dụ "hcg nse psa" ở "Vật liệu kiểm soát các xét nghiệm định lượng AFP, CA 125, ..., HCG, NSE"). **Cả 707 là do cắt ở 100 ký tự** (tên mới kết thúc bằng "…"); không ca nào do luật khác. Token vẫn nằm ở `ten_thiet_bi` (gốc) và `ten_tim_kiem_gold`. Không tự sửa theo task; lựa chọn của chủ dự án: nâng giới hạn tên (vd 140) hoặc để vậy. 707 trong 213.343 tên (0,33%).

**Tìm kiếm** (`tim_kiem.csv`, cột cũ = đúng cột Power BI đang dùng, ô tìm "chứa" không phân biệt hoa thường; số sản phẩm):

| Truy vấn | Tên: cũ → mới | Hãng: cũ → mới | Model: cũ → mới | Mất |
| --- | --- | --- | --- | --- |
| túi đựng nước tiểu | 84 → 108 | 0 → 0 | 15 → 15 | 0 |
| roche | 18 → 30 | 3.475 → 3.736 | 24 → 24 | 0 |
| 09175130190 | 0 → 0 | 0 → 0 | 6 → 6 | 0 |
| tui dung nuoc tieu (không dấu) | 0 → 110 | 0 → 0 | 0 → 15 | 0 |

Tập mới **chứa** tập cũ ở cả 9 ô (0 mất); bản không dấu của cột mới chứa tập có dấu của cột cũ (84 ⊂ 110). Cột `hang_tim_kiem` cần thiết: nếu Power BI chỉ đổi sang tên hãng hiển thị mới (không dùng cột tìm kiếm), ô Hãng "roche" tìm được **3.469** sản phẩm, ít hơn 6 so với 3.475 trước đây; cột tìm kiếm cho 3.736. Đây là lý do mỗi trường giữ ba dạng.

## 7. Viết hoa toàn bộ: xem trước, KHÔNG áp (`viet_hoa_30.csv`)

483 sản phẩm (1.008 dòng) có tên viết hoa toàn bộ. 30 ví dụ ngẫu nhiên theo số dòng, cột "sau (đề xuất, không áp)". **Quy tắc của task (giữ token ≤ 5 chữ cái hoặc có chữ số) cho kết quả kém trên tiếng Việt**: "MÁY SƯỞI ẤM BỆNH NHÂN" giữ nguyên vì mọi từ tiếng Việt đều ≤ 5 chữ cái; "ASO/CRP/RF CONTROL LOW" thành "Aso/crp/rf control LOW" (hạ chữ viết tắt nối bằng "/"). Đề xuất: **không áp** quy tắc này; nếu muốn áp cần quy tắc khác (danh sách viết tắt từ dữ liệu, tách theo "/"). Chờ chủ dự án duyệt.

## 8. Mẫu cho chủ dự án chấm; khối Power BI sẽ đổi chữ

- `mau_soat.csv`: 60 dòng ngẫu nhiên theo trọng số số dòng (hạt giống 20261206; 20 hãng, 20 model, 20 tên) đúng như task. Vì chỉ khoảng 3% dòng fact đổi, mẫu này chỉ có **1/60** giá trị đã đổi; nên tôi thêm `mau_soat_da_doi.csv` (60 dòng, 20 hãng/model/tên, chọn trong các giá trị **đã đổi**, cùng trọng số) để soát chính luật mới. Cột nhãn của cả hai file để trống, chưa ai chấm.
- Khối kiểm Power BI (`kiem_tra_dap_an.dax`, `reports/powerbi_check/dap_an.md`, không sửa): số liệu giá **không đổi**; đổi chữ ở các khối hiện hãng, model, tên: khối tìm tên (5) và tìm theo model, hãng (11a–11c): nếu Power BI đọc cột hiển thị mới, "roche" ở ô Hãng 3.475 → 3.469 sản phẩm; nếu chuyển sang cột tìm kiếm mới 3.736. Q5 đè lưỡi: tên hãng trong 12 dòng hãng **không đổi** (kiểm từng tên). Biểu đồ giá theo hãng sẽ mất các "hãng" nhiều hãng khi lọc `la_nhieu_hang = sai` (242 key, 714 dòng fact).
- Việc chuyển Power BI sang cột mới (Claude Code làm, chưa làm; chờ Gold nạp bản mới): ghi ở `docs/powerbi_guide.md` mục 14, tiểu mục "Việc cho Power BI sau task tên hiển thị v2". `powerbi/` không bị sửa.

## 9. Phân loại bằng tên mới: chỉ đo, không áp (`phan_loai_ten_moi.csv`)

Nếu phân loại bằng tên hiển thị **mới** thì **53 sản phẩm (250 dòng fact)** đổi loại hàng (trước luật lệch giá). Cả 53 đều là tên bị cắt ở 100 ký tự (mất từ cuối nên luật không còn thấy trục: ví dụ "Vật liệu kiểm soát 2 mức nồng độ xét nghiệm ... Hemoglobin" mất `SH-DTS.KIEM_CHUAN.DA_THONG_SO`). Đây là lý do tên phân loại phải giữ riêng: dùng tên hiển thị cắt để phân loại sẽ làm hỏng loại hàng.

## 10. Hạn chế

1. Luật nhãn dựa trên 84 nhãn duyệt từ danh sách tần suất; nhãn lạ (ngoài config) còn lại như tên thật (vd "Pakistan Mua tại Việt Nam" từ "Xuất xứ: Pakistan\nMua tại Việt Nam").
2. Hàm đếm mã của cờ `model_nhieu_ma` coi dấu phẩy trong ngoặc là phân cách ("ONYXNG200xxX (xx: 08, 12, ...)" thành "ONYXNG200xxX (xx: 08 (+15 mã)"); theo task dùng đúng hàm đó nên không sửa; cần sửa ở `identity_fixes` và Silver.
3. 42 hãng vẫn có tên hiển thị là chuỗi mã cụt (cách ghi gốc của chính hãng đó chỉ có chuỗi đó hoặc bị ghi đè tay); 14 giá trị hãng là số thuần ("2024", "100"); viết hoa toàn bộ của hãng (514 giá trị) và model (6.122) không đổi.
4. Cắt tên ở 100 ký tự làm mất token cuối của 707 tên và đổi kết quả phân loại nếu dùng tên cắt (mục 6, 9).
5. Số đo trên bảng làm việc DuckDB, chưa phải Gold đầy đủ; hạt giống mẫu 20261206.
6. Thời gian dựng: tính tên hiển thị v2 cho toàn Silver mất khoảng 150 giây (hãng 21 giây, tên 107 giây, model 21 giây) và `gold_load` chạy thêm một lượt luật cũ để kiểm tên phân loại.

## 11. Tệp và lệnh tái lập

Mã: `src/display_clean.py` (mới), `src/gold_load.py`, `sql/gold/01_schema.sql`; config `config/display_labels.csv`, `config/display_rules.csv`; test `tests/test_display_clean.py` (50 test). Đo: `reports/display_names_v2/` (`build_work.py`, `gen_nhan.py`, `tinh_moi.py`, `do_loi.py`, `kiem_sau.py`, `do_truoc.md`, `do_sau.md`, các `.csv`).
```
PGHOST=host.docker.internal PYTHONPATH=src:reports/powerbi_check .venv-docker/bin/python reports/display_names_v2/build_work.py   # đọc Gold chỉ đọc + Silver
PYTHONPATH=src .venv-docker/bin/python reports/display_names_v2/gen_nhan.py
PYTHONPATH=src .venv-docker/bin/python reports/display_names_v2/tinh_moi.py     # ~2,5 phút
PYTHONPATH=src .venv-docker/bin/python reports/display_names_v2/do_loi.py truoc ; ... do_loi.py sau
PYTHONPATH=src .venv-docker/bin/python reports/display_names_v2/kiem_sau.py
PYTHONPATH=src .venv-docker/bin/python -m unittest discover -s tests            # 498 OK (448 + 50)
PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python src/gold_load.py --sample 24
```
