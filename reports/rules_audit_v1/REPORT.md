# Kiểm kê luật Silver/Gold, 23/11/2026 (task `task_2311_rules_audit.md`)

**[proposed]**: CHỈ ĐỌC. Không sửa `config/`, `src/`, `data/`, schema Gold; không chạy lại Silver/Gold. Mốc đo: Silver run `20261123_125221_299319` (1.030.452 dòng). Mọi số có script trong `scripts/`.

**Nhãn của ai:** phần PHÂN LOẠI (4 loại, T1–T5, cơ chế, giờ công, ưu tiên) là nhận định của trợ lý AI, **chủ dự án chưa duyệt**. Nhãn "gộp/không gộp" dùng trong M2 là của chủ dự án. M3, M4, M5, hàng chờ M8 chưa có nhãn người, nên chỉ báo "đồng thuận với luật hiện tại" hoặc "số ứng viên", không báo độ chính xác.

Lưu ý đọc cột `dong_anh_huong` của `inventory.csv`: nghĩa khác nhau theo mục (dòng đổi key khi bỏ riêng mục; dòng khớp từ điển; dòng của key đích, là cận trên). Cột `cach_do` ghi rõ từng mục. Các mục trong cùng nhóm chồng nhau nên **không cộng**.

## 1. Đếm theo loại (46 dòng `inventory.csv`, gom theo nhóm cấu hình; cột `so_muc` là số phần tử bên trong)

| Loại | Số dòng kiểm kê | Số phần tử bên trong | Ghi chú |
|---|---|---|---|
| `tu_dien` | 25 | 1.128 | Token pháp nhân, đơn vị, xuất xứ, từ khóa nhóm, họ/trục loại hàng. 5 mục nằm trong `.py` (PLACE_NAMES, COMPOUND_TOKENS, `_SEPARATED_FORMS`, BASE_UNIT_CONVERSION, NGHI_QUYET) |
| `tong_quat` | 7 | 124 | `strip_manufacturer_labels`, `model_mo_ta`, đơn vị tương đương, 13 luật xuất xứ, `key_majority`, ngưỡng Gold, literal kỹ thuật |
| `quyet_dinh_duyet` | 3 | 2.465 | Alias cụm v4b/v5 (1.674), duyệt hãng (228 cặp + 363 cụm), 200 ghi đè tên hiển thị |
| `va` | 11 | 168 | Xem mục 2 |

Hàng chờ ứng viên (T4): có cho alias hãng, địa danh, từ khóa dự phòng nhóm hàng; **chưa có** cho đơn vị, xuất xứ, cụm tham chiếu, placeholder model, token pháp nhân (mục M8).

Top 20 mục theo số dòng cho các từ điển nằm trong `top20_tu_dien.csv` (đơn vị, xuất xứ, địa danh, token pháp nhân). Ví dụ: đơn vị chuẩn `cái` 327.824 dòng; alias đơn vị `chiếc` 14.241; xuất xứ chuẩn `việt nam` 164.479; token pháp nhân `ltd` đổi key 135.709 dòng khi bỏ.

## 2. `va` theo số dòng ảnh hưởng

| id | Mục | Dòng | T2 (theo vị trí) | T3 (vị trí ngoại lệ) | Cơ chế |
|---|---|---|---|---|---|
| R21 | `BRIDGE_ROCHE` rank 55, 83, 91 | 34.694 (cận trên: toàn bộ dòng hãng đích; 4 key đổi cụm) | có | code | M1 |
| R16 | 136 alias cụm v1.5 khóa theo rank | 12.166 (7 alias không còn dòng nào) | có | config không có lý do | M1 |
| R39 | `DUYET_GHI_DE` mã 411 → Huế | 9.566 | không | code | M1 |
| R17 | 3 alias gõ tay (`mpv`, `nhựa y tế việt nam mpv`, `poly medicure limidted`) | 7.228 | không | config không có lý do | M4, M5 |
| R18 | `NO_MERGE` rank 73, 78, 128, 211, 89 | 3.955 (12 key đổi cụm nếu bỏ) | có | code | M1 |
| R34 | Ngoại lệ HS: `override_n01` 1.039 dòng + `override_n09` 11 dòng | 1.050 | không | config không có lý do | M1 |
| R20 | `BRIDGE_106` rank 107, 126, 136, 151, 162, 213 | 599 (6 key) | có | code | M1 |
| R12 | Chữ `İ` xử lý riêng (`identity.py:35`) | 477 (113 giá trị chứa İ) | không | code | khác |
| R08 | `FIXED_GENERIC_NAMES` {prime, biotech, demo, suture, sản xuất thương mại} | 361 | không | code | M3 (không đạt) |
| R22 | `MANUAL_ALIASES` 5 alias Nhựa y tế Việt Nam | 94 dòng được alias | không | code | M5 |
| R19 | `FORCE_MERGE` rank 79 | **0** | có | code | M1 (xóa) |

Phát hiện: `FORCE_MERGE` rank 79 là ghi đè chết, vì hai key cuối đã trùng nhau do luật chung. Mục 13 (An Phú) nằm trong alias v4b/v5 "dịch đích" (2 alias, 838 dòng), không còn là `va`.

## 3. Mô phỏng M1–M8

| Cơ chế | Kết quả đo | Kết luận |
|---|---|---|
| **M1** quyết định theo nội dung (`config/review_decisions.csv`) | 251 quyết định sinh từ `alias_pairs_resolved.csv` + 5 nhóm ghi đè. Dựng lại cụm chỉ từ bảng: **115/115 cụm trùng 100%**; 5 alias tay khớp config; 0 cặp thiếu key. Chuyển nguyên trạng được cả 5 nhóm `va` của union-find (NO_MERGE 5, FORCE_MERGE 1, BRIDGE_106 6, BRIDGE_ROCHE 3, MANUAL_ALIASES 5). | Khả thi. Hạn chế: bảng sinh từ chính dữ liệu cũ, nên chỉ chứng minh biểu diễn không mất thông tin, **không chứng minh quyết định đúng**. Chưa mô phỏng cho `DUYET_GHI_DE` và ngoại lệ HS (cùng dạng) |
| **M2** tên riêng | 182 cặp (161 gộp, 21 không gộp; 46 cặp đã được luật chung gộp nên không vào ma trận). Tốt nhất N=500, ngưỡng 85: TP 156, FN 5, FP 14, TN 7. Giữ 96,9% cạnh gộp, tự loại 33,3% cặp không gộp; đồng thuận 89,6% (gộp tất cả: 88,5%). Bảng đủ N trong `M2_confusion.csv` | **Không đạt 95%, không đề xuất.** Cặp fuzzy ≥ 90% đã khó (vd `anh phát`/`an phát`); tên riêng khác nhau 1 ký tự không phân biệt được bằng độ giống |
| **M3** tên trần theo cấu trúc | Hiện 48 key (1.260 dòng). Phương án A (địa danh + từ chung theo tần suất): bắt 43/48, **0/5 tập cố định**; thêm 316 key / 9.352 dòng (N=100), 93 key / 1.370 dòng (N=500), gồm tên công ty thật (`nhựa y tế việt nam`, `đầu tư y tế an phú`). 174 ứng viên chưa có nhãn (`duyet` trống) | **Không đạt, không đề xuất.** Chưa đo độ chính xác vì thiếu nhãn |
| **M4** lỗi gõ token pháp nhân | 75 key / 228 dòng (`corporation`: coporation, corperation...; `limited`: limted, limidted...). 19 key đã có alias lẻ. Danh sách đủ: `M4_candidates.csv` | Đề xuất duyệt tay danh sách, rồi đưa vào M1 |
| **M5** viết tắt trong ngoặc | 451 giá trị có `(ABC)`; 44 cặp / 237 dòng mà bỏ ngoặc thì trùng key đã có (`M5_candidates.csv`). Có ca là địa danh (HUAIAN), nên không tự gộp | Chỉ đưa vào hàng chờ duyệt |
| **M6** cụm tham chiếu | Thêm lại `mua tại` + điều kiện "không còn token riêng": **0/5 ví dụ đã biết bị bắt nhầm**. Nhưng áp điều kiện này cho cả 8 cụm hiện có thì bỏ gắn 81/85 giá trị (1.262/1.424 dòng) vốn là câu tham chiếu thật. `mua tại` gắn 4 giá trị / 213 dòng | Chỉ dùng cho cụm yếu như `mua tại`; chưa nhãn người cho 213 dòng này |
| **M7** lãnh thổ O3 | `origins.py:_territory_origin` đọc `ORIGIN_RULES['territory_rules']` (config, 2 luật, 472 dòng) | **Không phải `va`** |
| **M8** hàng chờ chung | Đã có: alias hãng, địa danh. Chưa có (số chờ ước tính): đơn vị 4.323 giá trị / 19.675 dòng; xuất xứ đầu hàng 279 giá trị / 13.526 dòng; placeholder model 173 / 22.612; token pháp nhân 148 / 6.561; cụm tham chiếu 161 / 14.670. Mẫu 150 dòng: `M8_queue_samples.csv` | Định dạng chung đề xuất: `loai, gia_tri, so_dong, so_gia_tri_lien_quan, vi_du, de_xuat, trang_thai, nguoi_duyet, ngay` |

Quyết định lỗi thời (`stale_decisions.csv`, 12 dòng): 7 alias v1.5 không còn dòng; 3/363 cụm v3 `dong_y` mà key hai phía nay đã khác; 2/228 cặp cạnh gộp mất key; 0/200 ghi đè tên hiển thị mất key; 27 cụm `loai_ten` và 10 cụm `tach` nhất quán.

Đo thêm (không thuộc 4 loại cần xử lý): ngưỡng Gold (`G_thresholds.csv`, 27 tổ hợp) trùng reconcile 23/11 (no_group 195.387, suspected_total 71, price_outlier 774). Đổi n tối thiểu 3→2 làm no_group 195.387→135.403; 3→5 làm 263.264. Ngoại lệ loại trừ của loại hàng (`LH_exclusions.csv`): 36 họ, bỏ hết thì 3.851 dòng đổi (cộng theo họ).

## 4. Đề xuất pha 2

Tiêu chí: `va` có T2 hoặc T3 = code (nằm trong `.py`), hoặc ≥ 1.000 dòng. Cả 11 `va` đạt. Đề xuất gộp thành 4 việc:

1. **`config/review_decisions.csv` (M1)** thay NO_MERGE, FORCE_MERGE (xóa vì chết), BRIDGE_106, BRIDGE_ROCHE, MANUAL_ALIASES, `DUYET_GHI_DE`, ngoại lệ HS n01/n09, cùng 136 alias v1.5 (R16, R18–R22, R34, R39). Thêm cột lý do, người duyệt, ngày. Kiểm bằng cách dựng lại cụm và so với alias hiện tại, phải trùng 100%.
2. **Lỗi gõ và viết tắt (M4, M5)** cho R17: duyệt tay `M4_candidates.csv` (75 key) và `M5_candidates.csv` (44 cặp), đưa vào bảng M1.
3. **Chuyển tập cố định sang bảng quyết định** (R08): M3 không đạt nên không thay bằng cấu trúc; chỉ chuyển 5 mục sang bảng có lý do.
4. **Chữ `İ`** (R12): thay bằng quy tắc Unicode chung. Chưa mô phỏng quy tắc chung; cần đo trước khi sửa.

M2, M3: không đồng thuận ≥ 95% với nhãn người, **không** đưa vào pha 2. M6: chỉ đưa lại `mua tại` nếu chủ dự án duyệt 213 dòng.

## 5. Hạn chế đã biết (cho báo cáo đồ án)

- 25 `tu_dien` nhìn chung ổn nhưng 5 mục nằm trong code (PLACE_NAMES, COMPOUND_TOKENS, `_SEPARATED_FORMS`, BASE_UNIT_CONVERSION, NGHI_QUYET) và 5 từ điển không có hàng chờ ứng viên (M8). Cơ chế đề xuất: chuyển sang `config/reference/` + hàng chờ chung.
- Alias hãng 1.818 mục chưa có cột lý do/người duyệt; cơ chế đề xuất: M1.
- `model_mo_ta` (ngưỡng ≥ 3 từ có dấu, ≥ 60% trùng tên) và ngưỡng `key_majority` là tham số chưa có nhãn người.
- 186 + 12 từ khóa dự phòng nhóm hàng: nhãn do trợ lý AI chấm (39 đúng / 0 sai / 11 không rõ), chưa duyệt.
- `alias_representative_rules.json` (từ chỉ địa điểm) và `NGHI_QUYET`: `chua_do` (cần dựng lại cụm / chưa đo số dòng Gold).
- M1: bảng mô phỏng lấy từ chính nguồn cũ; chưa kiểm tính đúng của từng quyết định.
- Hai ca chưa đo được rẻ: hiệu ứng thật (không phải cận trên) của `BRIDGE_ROCHE`/`MANUAL_ALIASES` lên số dòng; chỉ biết số key đổi cụm.

## 6. Công và rủi ro (so với code freeze 13/12; pha 2 xong trước 06/12)

Ước lượng của trợ lý AI (cột `cong_uoc_tinh_gio`, chưa kiểm chứng): pha 2 (11 mục `va`) ≈ 18,5 giờ; toàn bộ 46 mục ≈ 62,5 giờ, nên chỉ làm pha 2.

| Việc | Giờ | Rủi ro |
|---|---|---|
| 1. M1 bảng quyết định + đọc lại trong `identity` + test + chạy lại Silver MỘT lần | 10 | Trung bình: đổi nguồn alias, phải đối chiếu 100% (đã mô phỏng 115/115); Silver chạy ~6,5 phút nhưng Docker từng mất |
| 2. M4/M5 duyệt tay | 4 | Thấp (chủ dự án duyệt) |
| 3. Tập cố định → bảng | 2 | Thấp |
| 4. `İ` quy tắc chung | 2,5 | Trung bình: đổi key 477 dòng, cần đo trước |

Còn khoảng 3 tuần đến 13/12; pha 2 làm được trước 06/12 nếu chủ dự án duyệt trong tuần này. Silver chạy lại sau pha 2 kéo theo Gold nạp lại.

## Câu hỏi cho chủ dự án

1. Duyệt đưa 11 mục `va` vào pha 2 như mục 4?
2. Duyệt tay 75 key M4 và 44 cặp M5?
3. Có muốn đưa lại `mua tại` (213 dòng, chưa nhãn)?
4. Bản đối chiếu mô phỏng M1 100% có đủ để chuyển, hay cần duyệt lại từng quyết định?

## File

`inventory.csv`, `M2_confusion.csv`, `M3_agreement.csv`, `M4_candidates.csv`, `M5_candidates.csv`, `stale_decisions.csv`, `top20_tu_dien.csv`, các `M*_result.json`, `G_thresholds.csv`, `LH_exclusions.csv`, `PG_branches.csv`, `scripts/*.py`, `PROGRESS.md` (nhật ký tạm dừng).
