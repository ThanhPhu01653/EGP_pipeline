# Loại hàng v4: báo cáo hoàn tất (đo 23-24/11, hoàn tất 29/11)

Silver: run `20261123_231420_184449` (211.850 sản phẩm identified, 669.130 dòng identified). Tiêu chí độ phủ: "họ + trục, mọi đơn vị gốc", dòng identified, giống v2, v3.
Mọi nhãn đúng/sai trong báo cáo này là nhãn AI (chưa duyệt), chủ dự án đã chốt dùng.
Bảng quyết định chủ dự án (29/11): bỏ hẳn công cụ rà báo giá (không mục E, không sửa `reports/tra_danh_muc/`, không `check_quotes.py`).

## 1. Hiện trạng v4 khi bắt đầu 29/11 (đã kiểm tra, không đoán)

| Phần | Trạng thái |
| --- | --- |
| A (danh từ đầu: 38 từ duyệt, nhóm dùng chung, dung sai, nhãn danh sách, nhiều ranh giới mở đầu) | Code + config xong, đã đo 23/11 |
| B (phủ định, cụm ghép, nhiều chất, lĩnh vực, khoảng giá trị, loại mẫu SH) | Code + config xong, đã đo 23/11 |
| 4 giá trị vai trò mới (thuốc, latex, reagent, chính) | Xong (`gen_v4_vai_tro.py`) |
| C (luật mặc định theo dữ liệu) | **Dở**: `default_rule_v4.py` chạy KHÔNG `--write`; config còn 4 dòng ghi `CHO_DO`. Xem mục 6 |
| D (Gold) | **Chưa làm** lúc bắt đầu; xong hôm nay (mục 4) |
| E | Bỏ theo chỉ đạo |
| F (`display_name_token_mat.csv`) | Có sẵn, 65 dòng (66 dòng gồm tiêu đề), chưa sửa |
| Test của cơ chế v4 | **Chưa có** (không test nào gọi phủ định, cụm ghép, nhiều chất, lĩnh vực, nhóm danh từ đầu, dung sai); 3 test cũ của v3 hỏng vì v4 đổi cấu hình (cột `nguon`, họ HH-RUA, cột `mac_dinh_khi_khong_ghi`). Đã thêm `tests/test_loai_hang_v4.py` và sửa 3 test cũ |
| `REPORT_v4.md`, mục progress, docs | Chưa có; xong hôm nay |

## 2. Phần đã đo 23-24/11 (v3 → v4, cùng Silver mới)

Độ phủ: v3 trên Silver mới 23.614 sản phẩm / 117.592 dòng = 17,57%; v4 23.351 / 116.143 = **17,36%** (giảm 0,22 điểm; ngưỡng dừng 3). Số loại hàng 154 → 174. `review_queue` 18 → 17 cặp.

| Cơ chế (bản v4 tắt cơ chế đó so với v4) | Sản phẩm đổi | Dòng đổi | Gán thêm / bỏ gán |
| --- | --- | --- | --- |
| A1 áp 38 danh từ đầu đã duyệt | 91 | 229 | +91 / -0 |
| A2 nhóm danh từ đầu dùng chung (test nhanh, ống thông) | 94 | 937 | +6 / -88 |
| A3 dung sai lỗi gõ (bản 23/11) | 3 | 6 | +3 / -0 |
| A4 bỏ nhãn danh sách trước khi tách danh từ đầu | 6 | 16 | +4 / -2 |
| A5 danh từ đầu sau mọi ranh giới từ mở đầu | 5 | 28 | +5 / -0 |
| B1 phủ định | 44 | 136 | +1 / -40 |
| B2 cụm ghép gạch nối | 21 | 57 | +6 / -15 |
| B3 danh sách nhiều chất | 28 | 129 | +23 / -0 |
| B4 lĩnh vực | 73 | 126 | +0 / -73 |
| B5 khoảng giá trị trục | 15 | 33 | +2 / -13 |
| B6 trục loại mẫu của họ SH | 58 | 229 | +0 / -25 |

10 ví dụ mỗi cơ chế: `v4_co_che.csv`. Mẫu bị loại oan: 11/11 ca S được gán lại, 8/8 ca D vẫn bị loại. Mẫu v3: 5/5 ca S hết sai (đổi khỏi loại sai của v3).

Kết quả mẫu v4 (30 cặp, nhãn AI): 26 D, 4 S = **86,7%**, Wilson 70,3–94,7% (v3: 82,1%). 4 ca S là cái 29/11 sửa.

## 3. Phần sửa 29/11

Cách đo: bản "v4" là cấu hình hiện tại với mọi thay đổi 29/11 hoàn nguyên trong bộ nhớ (`evaluate_v5.py`, hàm `build(revert=...)`); nó tái hiện ĐÚNG 23.351 sản phẩm / 116.143 dòng của `v4_metrics.json` (có assert). Mỗi thay đổi đo bằng cách hoàn nguyên riêng nó khỏi v5.

Độ phủ cùng tiêu chí: v4 17,36% → **v5 17,41%** (+0,05 điểm; điều kiện dừng 3 điểm: không chạm). Tổng đổi so với v4: 279 sản phẩm, 856 dòng (204 được gán thêm, 35 bị bỏ gán, 40 đổi loại). Số loại hàng 174 → 176. Chi tiết từng sản phẩm: `v5_doi_so_voi_v4.csv`.

| Thay đổi | Sản phẩm đổi | Dòng | Gán thêm / bỏ gán | Ca mẫu v4 |
| --- | --- | --- | --- | --- |
| 1. Dung sai lỗi gõ: dạng có dấu + từ hiếm | 1 | 1 | +0 / -1 | (xem 3.1) |
| 2.1 "chưa" là phủ định (+ `chua tiet trung` ở GT) | 57 | 188 | +5 / -33 | mẫu 21 hết sai |
| 2.2 nhiều loại mẫu bệnh phẩm = dùng chung (mặc định) | 34 | 105 | +26 / -0 | mẫu 2 hết sai |
| 2.3 chất Microalbumin trong từ điển SH | 191 | 576 | +172 / -0 | mẫu 14 hết sai |
| 2.4 COMBO đòi cả kháng nguyên lẫn kháng thể | 1 | 5 | +0 / -1 | mẫu 29 hết sai |
| (3.1) hai từ thật làm danh từ đầu: catheter, thanh | 3 | 3 | +3 / -0 | giữ 2 ca D |

### 3.1 Dung sai lỗi gõ

- Nguyên nhân: so khoảng cách sửa trên chuỗi đã bỏ dấu. Âm tiết không dấu ngắn và dày đặc: nhuộm/nhóm, bình/định, khẩu/khay chỉ cách 1 ký tự.
- Luật mới (`Catalog.head_allowed`): so trên dạng CÓ DẤU, và chỉ cho khi từ trong tên là từ hiếm (không có trong `config/loai_hang_tu_pho_bien.csv`). Không nạp file này thì không dung sai.
- **Ngưỡng N = 10 sản phẩm** (sinh bởi `gen_tu_pho_bien.py`, 2.644 từ). Lý do đo từ dữ liệu: lỗi gõ thật nhãn D có tối đa 5 sản phẩm (canul 5, tess 2, text 2, tesr 1, dđịnh 1, điịnh 1), còn từ thật bị cho qua oan phổ biến hơn nhiều (nhuộm 1.397, bình 2.093, khẩu 531, khăn 976, chai 532, etest 92).
- Giới hạn của tần suất: một số từ thật HIẾM (tert 3, diph 3, phanh 2, nhím 1, khanh 1) không tách được khỏi lỗi gõ bằng tần suất. Chúng được thêm cưỡng bức vào danh sách từ phổ biến theo nhãn S (cột `nguon = nhan_S_claude_29_11`; mọi cách viết có dấu hoặc không của từ đó). Nghĩa là con số "0/42 ca S" dưới đây một phần là do danh sách này; luật tần suất đơn thuần còn để lọt 7 ca S (18 sản phẩm, 26 dòng).
- Hai ca D là từ thật chứ không phải lỗi gõ: `catheter` (1.918 sản phẩm) và `thanh` (thanh thử nhanh). Chúng được khai báo trực tiếp (config: `KIM-LUON, catheter`; nhóm `test_nhanh`, `thanh`), không qua dung sai. Đây là quyết định cần chủ dự án xác nhận.

Kết quả trên `v4_dung_sai_claude.csv` (51 ca, cột `v5_dung_sai.csv`):

| | v4 | v5 chỉ theo tần suất | v5 (có danh sách cưỡng bức) |
| --- | --- | --- | --- |
| Số ca dung sai cho qua | 51 | 14 | 7 |
| Sản phẩm / dòng cho qua | 6.299 / 17.201 | 18 / 26 | 8 / 12 |
| Ca S còn được cho qua | 42 | 7 | **0** |
| Ca D còn được cho qua | 8 | 6 (+ 2 khai báo trực tiếp) | 6 (+ 2 khai báo trực tiếp) |
| Ca "?" | 1 | 1 | 1 (`antin` ~ `anti`, 1 sản phẩm, 1 dòng: giữ, báo riêng) |

**Mức ảnh hưởng thật.** Bản v4 cho 6.297 sản phẩm qua bước danh từ đầu của một họ nhờ dung sai (6.299 theo từng cặp họ-từ), và 527 sản phẩm trong số đó có một loại hàng nào đó (`dung_sai_anh_huong_v4.json`). Nhưng 527 KHÔNG phải mức ảnh hưởng: hoàn nguyên riêng dung sai khỏi v5 chỉ đổi kết quả của **1 sản phẩm (1 dòng)**, "Bộ khăn sinh mổ kèm 4 áo phẫu thuật có khẩu trang" (gán KT.Y_TE, nay không gán). Với 526 sản phẩm còn lại, loại hàng được gán không phụ thuộc dung sai. Nói cách khác, lỗi làm sai bước kiểm danh từ đầu của hàng nghìn sản phẩm nhưng gần như mọi sản phẩm đó vẫn bị các điều kiện khác chặn lại (thường `thieu_truc`), nên độ phủ gần như không đổi. Số đúng là 1 sản phẩm, 1 dòng.

Giới hạn còn lại: từ thật hiếm và từ không dấu chưa gặp trong mẫu nhãn có thể vẫn lọt (độ rộng tối đa đã đo: 18 sản phẩm, 26 dòng).

### 3.2 Bốn lỗi của mẫu v4

1. **"chưa" là phủ định** (mẫu 21): thêm `chua` vào `loai_hang_phu_dinh.csv`; ở GT thêm `chua tiet trung` cạnh `khong tiet trung` ở hai chỗ loại trừ/nhận diện. "Găng phẫu thuật chưa tiệt trùng" nay không gán (`thieu_truc:GT.loai`), "Găng tay y tế chưa tiệt trùng" từ GT.PHAU_THUAT sang GT.KHAM.
2. **Nhiều loại mẫu** (mẫu 2): cột mới `khi_nhieu_gia_tri = mac_dinh` ở `loai_hang_truc.csv`; giá trị `HUYET_THANH` có mẫu nhận diện riêng (huyết thanh, huyết tương, serum, plasma). Tên nêu từ 2 loại mẫu trở lên dùng giá trị mặc định thay vì mâu thuẫn. Cơ chế đòi trục có giá trị mặc định (kiểm khi nạp config).
3. **Danh sách nhiều chất** (mẫu 14): nguyên nhân là từ điển chất SH chưa có Microalbumin (chỉ "Creatinine" được nhận ra nên `n = 1`, không phải danh sách). Thêm chất `MALB` (nguồn: chính tên ở mẫu 14), và cho `ALB` loại trừ `microalbumin|micro albumin` vì "Albumin (microalbumin)" là một chất, không phải hai (lần đo đầu thấy 12 sản phẩm như vậy chuyển sang mâu thuẫn; đã sửa rồi đo lại).
4. **COMBO** (mẫu 29): bỏ mẫu `combo` trần của giá trị COMBO ở TN-DENGUE, TN-COVID, TN-CUM (cả ba cùng lỗi); COMBO nay đòi cả kháng nguyên lẫn kháng thể (mọi mẫu của COMBO có ≥ 2 thành phần, có test).
   Kiểm mọi loại hàng có tên hứa một thuộc tính mà điều kiện không đòi (`audit_hua_thuoc_tinh.py` → `audit_hua_thuoc_tinh.csv`, 9 dòng, chỉ liệt kê): ngoài COMBO ở ba họ nói trên chỉ còn ba dạng, đều không phải lỗi: `SH-DTS.DA_THONG_SO` (mẫu tự mô tả "đa thông số"), `ONG-NGHIEM.CITRAT` (citrat ~ citrate), `ONG-THONG-DAHAY` (từ "da" trong "dạ dày"). Phép kiểm là heuristic theo token, không chứng minh không còn lỗi khác.

Quan sát ngoài phạm vi (không sửa): ở mẫu 29, "SARS-CoV-2" không bị loại bởi `tu_loai_tru: sars` của TN-CUM theo code, quy tắc cụm ghép gạch nối (B2) áp cho cả mục loại trừ. Chưa kiểm bằng cách khác, chưa đo ảnh hưởng.

### 3.3 Kiểm tra theo bảng

| Mẫu | Kết quả |
| --- | --- |
| Mẫu bị loại oan (`rot_dau_danh_tu_v5_kiem.csv`) | 11/11 ca S được gán; 8/8 ca D vẫn bị loại |
| Mẫu v3 (`mau_v3_kiem_v5.csv`) | 23/23 D giữ đúng; 5/5 S hết sai; 2 ca "?" (ca 5 "Ống PCR 0.1-0.2 mL" nay không gán vì khoảng giá trị; ca 25 không đổi) |
| Mẫu v4 (`mau_v4_kiem_v5.csv`) | 26/26 D giữ đúng; 4/4 S hết sai |
| `review_queue` (`review_queue_v5.csv`) | 17 → 18 cặp (ngưỡng 5,03 → 5,04); cặp mới: `SH.MALB.KIEM_CHUAN.NIEU` / ml (20 dòng, tỷ số 8,89) |
| Mẫu mới 30 cặp | `sample_to_review_v5.csv` (seed 20261129, 172 loại hàng ứng viên, loại 140 sản phẩm đã có ở mẫu v1–v4); chờ chấm |

## 4. Mục D: view Gold (`sql/gold/03_loai_hang.sql`)

Chỉ phần Gold. Không có nhãn báo giá, không `check_quotes.py`.

`v_tra_cuu_loai_hang` có thêm hai cột:
- `khoang_gia_chua_dong_nhat`: cặp (loại hàng, đơn vị gốc) có ≥ 10 dòng sạch trong cửa sổ và P75/P25 ≥ ngưỡng. Ngưỡng = max(hàng rào Tukey trên của log tỷ số P75/P25 của mọi cặp ≥ 10 dòng, 5,0): cùng công thức với `review_queue` (`evaluate_v4.py`, `evaluate_v5.py`). Khác biệt: view tính trên cửa sổ 12/24/36 tháng của chính nó, còn `review_queue.csv` tính trên mọi dòng sạch không cửa sổ, nên hai danh sách có thể lệch một ít cặp. Không bao giờ NULL (`COALESCE(..., FALSE)`).
- `don_vi_dong_goi`: đơn vị gốc nằm trong nhóm `package` của `packaging_pattern` trong `config/units_rules.json` (chai, lọ, can, hộp, túi, gói, bộ, bình, thùng). Danh sách đọc ra bằng `gold_load.packaging_units()` rồi thay vào `{{DON_VI_DONG_GOI}}` (một nguồn sự thật). Cờ này đứng riêng, không phụ thuộc cờ khoảng giá.

Kiểm: 4 test SQL mới (DuckDB, `LoaiHangSqlTests`), thêm điều kiện đối chiếu (hai cột không NULL, cặp < 10 dòng không bị gắn), `gold_load.py --sample 24` (PostgreSQL thật): **34/34 điều kiện đạt**, 126.381 dòng, 158 loại hàng; 4 cặp `khoang_gia_chua_dong_nhat`, 81 cặp `don_vi_dong_goi` trong mẫu. View chạy được trên cả DuckDB và PostgreSQL. Gold đầy đủ KHÔNG chạy; view mới chỉ có trong `gold` sau khi chủ dự án nạp lại.

## 5. Mục F

`display_name_token_mat.csv`: 65 tên mới mất token định danh của tên cũ, để chủ dự án soát (cột `duyet`). Không sửa.

## 6. Mục C chưa ghi vào config: cần chủ dự án quyết

`default_rule_v4.py` đã đo, kết quả (`mac_dinh_v4.json`, `mac_dinh_ngam_v4.csv`): `LAM-KINH.loai_lam.THUONG` đạt, `DIEN-CHAM.kim.THUONG` đạt, **`SH.vai_tro.THUOC_THU` không đạt** (35% dòng ở cặp đồng nhất, cần 75%), **`SH.loai_mau.HUYET_THANH` không đạt** (41%).
Theo mục C của task v4, mặc định không đạt thì tên không ghi giá trị trục không được gán. Đo hôm nay (`c_mac_dinh_anh_huong.py`):

| Cấu hình | Sản phẩm | Dòng | Độ phủ |
| --- | --- | --- | --- |
| Hiện tại (cả 4 mặc định còn bật) | 23.351 | 116.143 | 17,36% |
| Tắt `SH.vai_tro` | 17.656 | 93.400 | 13,96% |
| Tắt `SH.loai_mau` | 15.028 | 80.983 | 12,10% |
| Tắt cả hai | 15.012 | 80.940 | **12,10%** |

Tắt hai mặc định không đạt làm độ phủ giảm 5,26 điểm, vượt ngưỡng dừng 3 điểm của task. Vì vậy cờ `mac_dinh_khi_khong_ghi` KHÔNG đổi. Hôm nay chỉ thay chữ `CHO_DO` ở 4 dòng bằng số đo thật (kèm lời ghi "KHÔNG ĐẠT" ở hai dòng không đạt). Quyết định cần chủ dự án: giữ (độ phủ cao nhưng giá lẫn nhiều thuốc thử/loại mẫu), hoặc tắt (sạch hơn, mất 5,26 điểm).

## 7. Kiểm tra cuối

- Toàn bộ test: `python -m unittest discover -s tests` → **381 OK** (v4 + v5 thêm 21 test cơ chế/config trong `tests/test_loai_hang_v4.py`, 4 test SQL, sửa 3 test cũ). Có test đọc `v4_dung_sai_claude.csv` (bỏ qua nếu file không có trong repo).
- `gold_load.py --sample 24` (PGHOST=host.docker.internal; lần đầu trong sandbox dùng `localhost` bị từ chối kết nối, ghi `reconcile_20261129_203828_sample.json` trạng thái `error`, không có tác dụng phụ): `reconcile_20261129_203840_sample.json`, `sample_reconcile_passed`, 34/34, run Silver `20261123_231420_184449`.
- Không chạy Gold đầy đủ, không chạy lại Silver (src của Silver không đổi hôm nay).

## 8. Chưa làm / chờ chủ dự án

- Quyết định mục C (mục 6).
- Xác nhận hai từ thật `catheter`, `thanh` khai báo trực tiếp và danh sách từ cưỡng bức (mục 3.1).
- Chấm `sample_to_review_v5.csv`; soát `display_name_token_mat.csv`; mọi nhãn AI ở trên chưa được chủ dự án duyệt.
- Nạp lại Gold đầy đủ để cột mới của view và loại hàng v5 vào PostgreSQL (task `run_pipeline` hướng dẫn lệnh).
