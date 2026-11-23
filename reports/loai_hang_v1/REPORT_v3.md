# Loại hàng v3 (23/11/2026)

Nguồn: `docs/prompts/task_2311_loai_hang_v3.md`. Silver run `20261123_125221_299319`, 212.062 sản phẩm, 1.030.452 dòng. Mọi nhãn đúng/sai do trợ lý AI chấm đều là **chưa duyệt**. Gold đầy đủ **không chạy** (chỉ `gold_load.py --sample 24`).

Số liệu từ `v3_metrics.json` (`evaluate_v3.py`). Báo cáo này chỉ nêu kết quả đo, không kết luận hộ chủ dự án.

## 1. Kết quả chính

| | v2 | v3 |
|---|---|---|
| Phủ dòng identified (cùng tiêu chí v2: họ + trục, mọi đơn vị gốc, mốc 120.070 dòng = 17,94%) | 120.070 dòng, 24.497 sản phẩm | 117.604 dòng, 23.634 sản phẩm = **17,57%** (giảm 0,37 điểm, dưới ngưỡng dừng 3 điểm) |
| `review_queue` (ngưỡng P75/P25) | 22 cặp, ngưỡng 5,62 (311 cặp đủ ≥ 10 dòng sạch) | 18 cặp, ngưỡng 5,32 (300 cặp) |
| Test | 317 OK | **339 OK** |
| `gold_load.py --sample 24` | 42/42 | 42/42 (126.381 dòng, `reconcile_20261123_223726_sample.json`; không đổi tên sang `gold`) |

Mức giảm phủ theo từng bước (bật dần, mỗi bước có file liệt kê TOÀN BỘ sản phẩm đổi `v3_step_changes_<n>.csv`):

| Bước | Sản phẩm | Dòng | % | Sản phẩm đổi so với bước trước (dòng) |
|---|---|---|---|---|
| S1 dòng config mới (vai trò, loại trừ) | 24.376 | 119.550 | 17,86 | 125 (537) |
| S2 + mã Latin chỉ khớp từ không dấu | 24.225 | 119.190 | 17,80 | 157 (366) |
| S3 + danh từ đầu | 23.674 | 117.634 | 17,57 | 571 (1.580) |
| S4 + combo | 23.616 | 117.482 | 17,55 | 58 (152) |
| S5 + tên hiển thị v3 | 23.634 | 117.604 | 17,57 | 55 (370) |

Phần lớn mức giảm đến từ danh từ đầu (S3). Đây là số bị loại, chưa nói loại đúng hay oan: xem mẫu 20 ở mục 2.

## 2. Danh từ đầu của họ (mục 1)
- Cơ chế chung trong `src/loai_hang.py`: `head_noun` (bỏ từ mở đầu chung rồi lấy từ đầu), `Catalog.heads` theo họ, `all_heads`. Thêm biến thể = thêm dòng config, không thêm ngoại lệ trong code.
- Config: `loai_hang_tu_mo_dau.csv` (6 từ mở đầu chung), `loai_hang_dau_danh_tu.csv` (321 dòng; 81 dòng `cho_phep = 1` ở 52 họ; sinh bởi `gen_v3_config.py`).
- Quy tắc sinh: một danh từ đầu của họ được phép nếu chiếm ≥ **X = 10%** sản phẩm của họ (bản thử đầu dùng 25%, đổi sang 10%), HOẶC là từ đầu của từ khóa chủ dự án khai báo trong `tu_bat_buoc`/tên họ. X = 10% là tham số do tôi chọn, chưa duyệt; đo bằng `v3_steps.py`; số liệu của các lượt thử X khác không được lưu, chỉ còn kết quả X = 10%.
- Họ theo chất phân tích (SH, SH-DTS, HH, PCR*) có danh từ đầu phân tán (hóa chất, dung dịch, test...) nên **không áp dụng** (`dau_danh_tu_ho_khong_ap_dung.csv`, 15 họ). Chủ dự án duyệt/ chỉnh `dau_danh_tu_review.csv` (88 dòng, cột `cho_phep`).
- Mẫu 20 sản phẩm bị loại bởi luật này: `rot_dau_danh_tu_sample.csv` (cột `loai_oan` để trống cho chủ dự án). Toàn bộ: **501 sản phẩm, 1.486 dòng**. Lưu ý: trường `ly_do` = `dau_danh_tu` ở 151.506 sản phẩm là nhãn "họ nhận ra nhưng danh từ đầu không phải của họ", gồm cả sản phẩm vốn không thuộc loại hàng nào; con số thật sự bị loại oan/đúng là 501.
- Bỏ `phu_kien` được không? Đo: bỏ hoàn toàn danh sách `phu_kien` chỉ đổi 54 sản phẩm (64 dòng) khi đã có luật danh từ đầu (`v3_phu_kien_bo_di.csv`). **Không tự bỏ**; chủ dự án xem file rồi quyết định.

## 3. Mã Latin ngắn khớp có dấu (mục 2)
- `norm_latin` giữ ký tự có dấu thành `§`; mã Latin ngắn (toàn ASCII) chỉ khớp từ gốc không dấu, trừ mã nằm trong `config/loai_hang_tu_viet.csv` (42 từ, sinh từ dữ liệu: mã ngắn mà đa số xuất hiện dưới dạng từ tiếng Việt có dấu, như `con`, `gac`, `bong`). Ví dụ `gót` không còn khớp `GOT`.
- Số sản phẩm đổi: 157 (366 dòng) ở S2; toàn bộ trong `v3_step_changes_2.csv`.

## 4. Combo (mục 3)
- `is_combo`: tách theo `+` nằm ngoài ngoặc, ≥ 2 vế, mỗi vế phải bắt đầu bằng danh từ đầu (≥ 2 chữ cái) của MỘT HỌ BẤT KỲ. Các dấu `+` không phải combo (`D(+)`, `Anti-D IgM + IgG`, `5+1`, `(que + kim)`) được test. Combo nhận ra trước các lý do khác khi họ đã nhận tên.
- 353 sản phẩm lý do `combo`; S4 đổi 58 sản phẩm (152 dòng): `v3_step_changes_4.csv`.

## 5. Vai trò (mục 4)
- Nguyên nhân mẫu 8: trục `vai_tro` có `thuốc thử` là giá trị mặc định kèm mẫu nhận diện riêng, còn `hiệu chuẩn` có mẫu `chat chuan`; khi cả hai cùng khớp thì chọn một. Sửa chung: **mọi trục có ≥ 2 giá trị khớp là mâu thuẫn** (`mau_thuan_truc:<họ>.<trục>`), không gán. 150 sản phẩm lý do này.
- Thêm vào `loai_hang_truc.csv` (bằng chứng ở cột `ghi_chu`): `controls`, `ctl` (kiểm chuẩn); `hieu chung`, `(chuan)` (hiệu chuẩn); loại `hydroxide|hydroxit|hydroxid|dien cuc` khỏi `SH.chat.CA` (calcium hydroxide vật liệu nha khoa, dung dịch châm điện cực canxi). `calibrator`, `cal` đã có sẵn.
- Ứng viên token vai trò mới (xuất hiện nhiều, chưa nằm trong mẫu): `vai_tro_ung_vien_review.csv` (65 dòng) để chủ dự án duyệt, chưa áp.

## 6. Đề xuất trục (mục 5), không áp dụng: `de_xuat_truc_v3.csv`
Tỷ số P75/P25 (giá/đơn vị gốc, dòng sạch); "sau" là trung bình có trọng số số dòng theo từng nhóm tách (nhóm ≥ 3 dòng). Mẫu nhận diện là mẫu tôi soạn từ khảo sát tên, **chưa duyệt**.

| Id | Loại hàng (đơn vị) | Dòng sạch | Trước | Sau | Nhận xét |
|---|---|---|---|---|---|
| DX1 | HH.RUA (ml): rửa định kỳ/đậm đặc vs thường xuyên | 645 | 52,49 | 18,12 | giảm mạnh nhưng vẫn còn lớn |
| DX2 | LAM-KINH (cái): lam thường vs tích điện/hóa mô | 262 | 22,33 | 1,56 | giảm mạnh |
| DX3 | ONG-LYTAM (cái): theo dung tích | 39 | 9,47 | 9,47 | tên không ghi ml, không tách được |
| DX4 | KIM-LUON.* (cái): an toàn vs thường | 779 | 5,58 | 5,88 | **không giảm** — số liệu không ủng hộ đề xuất |
| DX5 | MASK* (bộ): mask thở không xâm nhập | 28 | 3,11 | 1,46 | giảm |
| DX6 | HH.PHA_LOANG (ml): ngân hàng máu / hồng cầu lưới | 614 | 19,11 | 1,40 | giảm mạnh |

DIEN-CHAM (máy): `dien_cham_trung_vi_theo_san_pham.csv` — trung vị theo từng sản phẩm, không kết luận. Cột `ghi_chu_chu_du_an` để chủ dự án điền.

## 7. `review_queue` 22 cặp cũ: trước/sau (`review_queue_v3_22_cap_cu.csv`, `review_queue_v3.csv`)
Ngưỡng v2 5,62 → v3 5,32; 22 cặp cũ → 18 cặp.
Đổi đáng kể (tỷ số v2 → v3): `MASK.THO_OXY`/bộ 130,68 → 3,11; `PHIM-XQ`/cái 71,21 → 1,31; `SH.AST.THUOC_THU`/bộ 7,85 → 5,71; `SH.HBA1C.*`/ml 11,66 → 11,56 và 9,82 → 9,71 (gần như không đổi).
Hết cặp (dưới 10 dòng sạch hoặc không còn loại hàng này): `DAY-NOI-BTD`/bộ, `SH.CA.THUOC_THU`/lọ, `DIEN-CHAM`/bộ.
Không đổi (vẫn trong hàng đợi): `DIEN-CHAM`/máy 58,02 (chờ chủ dự án xem trung vị theo sản phẩm), `HH.RUA` 52,49, `NM.D`/hộp 29,37, `LAM-KINH` 22,33, `HH.PHA_LOANG` 19,11, `PCR-HBV`/hộp 9,5, `ONG-LYTAM` 9,47, `PCR-HCV`/hộp 9,23, `BONG`/gói 8,89, `KIM-LUON.24G` 7,44, `SH.UREA.THUOC_THU` 7,42, `DAY-TRUYENMAU`/sợi 6,75, `SH.CREA.THUOC_THU` 6,71, `PCR-ONG.0.2` 6,41. Các cặp này chờ đề xuất ở mục 6 hoặc cần model/mô tả.

## 8. 2 ca sai của mẫu v2 (stt 4 và 8)
- stt 4 `Đệm giường bệnh nhân`: v2 gán `GIUONG-BN`; v3 **không gán** (`dau_danh_tu`: danh từ đầu `dem` không thuộc họ).
- stt 8 `Bộ thuốc thử, chất chuẩn xét nghiệm định lượng Glucose`: v2 gán `SH.GLU.HIEU_CHUAN`; v3 **không gán** (`mau_thuan_truc:SH.vai_tro`).
- Cả hai hết sai nhờ cơ chế chung. 3 cặp sai của v1 (stt 22, 29, 56): `Nước cất 1 lần` → `NUOCCAT.1`, `Test … Dengue` → `TN-DENGUE.KHANG_NGUYEN`, `Nắp ống PCR 0.1mL` → không gán (phụ kiện). Kiểm bằng test chạy trên tên trong mẫu; nhãn đúng/sai gốc do AI chấm, chưa duyệt.

## 9. Mẫu mới: `sample_to_review_v3.csv`
30 cặp (seed 20261126, bỏ 80 sản phẩm đã có trong mẫu v1/v2). Cột `dung_sai` để trống cho chủ dự án. Chưa có nhãn AI.

## 10. Đơn vị đóng gói không rõ (mục 6): **CHƯA LÀM**
Task chỉ yêu cầu làm khi chủ dự án đã chốt. Tôi không tìm thấy quyết định trong `docs/` hay prompt nên không đổi nhãn/cột. Chỉ đo: dùng đúng danh sách bao bì trong `config/units_rules.json` (`chai, lọ, can, hộp, túi, gói, bộ, bình, thùng`), có **193 cặp (loại hàng, đơn vị gốc)** với ≥ 3 dòng sạch, **30.702 dòng sạch** (2.642 sản phẩm), trên tổng **400 cặp / 97.286 dòng sạch**. Cần chủ dự án chốt trước khi làm.

## 11. Tên hiển thị (mục 7)
- `src/display_names.py`: loại ứng viên có nhãn `Nhãn:` trong 30 ký tự đầu (`SPEC_LABEL`); loại ứng viên chung (≤ 2 từ, toàn từ chung, có ≥ 1 từ rất chung; "từ chung" theo tần suất xuất hiện: DF ≥ 0,1%, "rất chung" DF ≥ 5%, không viết tay); ưu tiên ứng viên chứa **token định danh** (token có chữ và số, hoặc toàn chữ hoa ≥ 2 ký tự, hoặc công thức hóa học) khi tên cũ có token đó. Ngưỡng 0,1%/5%/2 từ do tôi chọn theo phân phối tần suất, chưa duyệt.
- 637 sản phẩm (4.355 dòng) đổi tên v2 → v3 (`build_display_table.py prod3`). Đo cách nhận biết token định danh trên 637 tên đổi: 406 tên mới có thêm token định danh so với tên cũ, **65 tên mới mất token định danh** mà tên cũ có (cần xem lại, chưa liệt kê riêng). Câu thông số (`Nhãn:` trong 30 ký tự đầu) còn ở tên hiển thị: 620 (v2) → 527 (v3); 93 trong 637 tên đổi có tên cũ là câu thông số. Còn 527 vì sản phẩm đó không có ứng viên nào khác.
- Trong `display_name_review_claude.csv` (chấm bởi AI, chưa duyệt): 23 ca `S` hoặc `?` (15 `S`, 8 `?`); tên đổi ở 12 trong 23 ca, 11 giữ nguyên. Chưa chấm lại ca nào đúng hơn. Ví dụ đổi: `Chất liệu: …` → `Sonde Foley`; `Hóa chất … đái tháo đường` → `… HbA1c`; G6PD; `Dung dịch NaOH`. Các ca sau `Máy chính → Máy Laser phẫu thuật`, `Tủ bảo quản thuốc → TỦ LẠNH ÂM SÂU`, `Test giang mai → Test nhanh chẩn đoán HbsAg` vẫn có vẻ sai vì **key Silver gộp nhiều sản phẩm** (không sửa ở task này).
- Ghi vào `reports/rules_audit_v1/phat_hien_moi.csv` (17 dòng, `phat_hien_moi.py`): các ca key gộp nhiều sản phẩm (model là tên hãng, quy cách, câu tham chiếu), kèm 2 ca hãng: key chứa `tkhq số …` và `erba lachemma` so với `erba lachema`. Không sửa Silver.

## 12. `check_quotes.py` (mục 8)
- `--don-vi-tien {dong,nghin_dong}`, mặc định `dong`, áp cho cả file; chuỗi có dấu chấm nghìn luôn là đồng; không đoán theo độ lớn.
- Ô số thuần < 1.000 có phần thập phân → "Cần xác nhận đơn vị tiền", không tự nhân 1.000.
- Chạy lại `vidu.xlsx` (50 dòng; kết quả `reports/tra_danh_muc/vidu_ket_qua_v3.xlsx`, so sánh `vidu_so_sanh_v3.csv`): loại hàng không đổi ở cả 50 dòng; **7 dòng đổi nhãn** (so với v2, nơi "số thuần < 1.000.000 coi là nghìn đồng") khi dùng mặc định `dong`: dòng 4, 5, 6, 7 (đầu típ có lọc, ô 205), 11 (hộp lưu mẫu, 183), 24 (khẩu trang N95, 3) chuyển thành "Nghi sai số hoặc sai đơn vị", dòng 15 (xe đẩy 8.500.000) từ "Trong mức phổ biến" thành "Cao hơn mức phổ biến". Với `--don-vi-tien nghin_dong` chỉ dòng 15 đổi. Tức là file ví dụ nhiều khả năng nhập theo nghìn đồng; chủ dự án cần xác nhận rồi chạy với `--don-vi-tien nghin_dong`.

## 13. `origin_regions.csv` thiếu (mục 9)
`gold_load.py`: `origin_standard` chưa có trong config → nhóm `Chưa phân nhóm` (khác `Chưa xác định` của dòng không có nước), không dừng lượt nạp; `reconcile.warnings` ghi số giá trị và số dòng; ghi `reports/gold_load/origin_regions_missing.csv` (`--sample` ghi `origin_regions_missing_sample.csv`). Có 4 test mới trong `tests/test_gold_load.py`. Lượt `--sample 24` không có xuất xứ thiếu.

## 14. Việc cần chủ dự án quyết định/duyệt
1. `dau_danh_tu_review.csv` (88 dòng) và X = 10%; mẫu `rot_dau_danh_tu_sample.csv` (20) — loại oan hay đúng.
2. `vai_tro_ung_vien_review.csv`; 3 loại trừ hydroxide/điện cực.
3. `de_xuat_truc_v3.csv` (6 đề xuất; DX4 số liệu không ủng hộ), `dien_cham_trung_vi_theo_san_pham.csv`.
4. Có làm đơn vị đóng gói không rõ (mục 10) không.
5. `vidu.xlsx` tính theo `dong` hay `nghin_dong`.
6. Chấm `sample_to_review_v3.csv` (30) và `sample_to_review_v2.csv` (20, còn tồn).
7. Gold trên PostgreSQL hiện là lượt 18:37 (`reconcile_20261123_183700.json`, 33/33) dùng mã **v2**; v3 chưa vào Gold đầy đủ. Muốn có v3 trong Gold, chạy `python src\gold_load.py` trên Windows.

## 15. Chưa kiểm
Độ đúng của luật danh từ đầu, mã Latin, combo trên toàn bộ (chỉ có mẫu 20 chưa chấm); độ chính xác của loại hàng v3 trên mẫu mới; `build_product_group_rules.py` sau khi vá; soát mẫu độ chính xác trên Silver mới.
