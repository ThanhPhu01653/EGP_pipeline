# Việc 1: kiểm tra quá khứ — mặt hàng nào đã "lộ" khi phát triển (ngày cắt: trước 05/12/2026)

Chỉ đọc. Mã: `viec1_lo_du_lieu.py` (tìm tên), `phan_loai_2_phien_ban.py` + `viec1_bao_cao.py` (loại hàng hai phiên bản, ảnh hưởng thay đổi sau 05/12). Bảng chi tiết: `mat_hang_cu_moi.csv` (50 dòng, mỗi dòng có bằng chứng).

## 1. Kết luận chính (quan sát)

1. **Cả bộ 50 dòng `vidu.xlsx` đã được dùng khi phát triển luật loại hàng, ở mức bộ đề.** `reports/loai_hang_v1/REPORT.md` ghi: "48 luật nguồn `vidu` (mọi mặt hàng khác nhau trong `vidu.xlsx`)"; `config/loai_hang_rules.csv` còn cột `nguon=vidu` cho 23 họ luật; `reports/loai_hang_v1/vidu_compare.md` đối chiếu cả 50 dòng (23/11/2026); `vidu.xlsx` được chạy lại ở v2 và v3 (`REPORT_v2.md`, `REPORT_v3.md`). Với 49/50 mặt hàng, họ luật của loại hàng được gán có nguồn `vidu`. Nên về mặt tổ chức, **không có mặt hàng nào trong 50 dòng là "chưa từng thấy" theo nghĩa nghiêm ngặt**; cột cũ/mới bên dưới chỉ đo mức lộ theo từng mặt hàng (tên xuất hiện ở ví dụ, test, báo cáo, commit), không đo mức lộ ở cấp họ luật.
2. **Theo từng mặt hàng (tên xuất hiện ở tệp git theo dõi trước 05/12, loại các tệp liệt kê cả bộ):** cũ 22, không xác định 11, mới 17 (trong 50). Riêng 20 mặt hàng của `bo_de_20.xlsx`: cũ 12, không xác định 4, mới 4.
3. **Mã loại hàng gán cho 50 tên không đổi từ 02/12 (commit `8767eee`) đến nay** (so sánh hai bản `src/`+`config/`: 0/50 khác). Các thay đổi luật sau 05/12 không đổi việc gán loại hàng của bộ 50; chúng đổi **tập sản phẩm trong loại hàng** (luật lệch giá v7, luật 2 tên hứa) và tên hiển thị (xem mục 4).

## 2. Định nghĩa phân loại

- Khớp: tên hàng của bệnh viện (NFC, chữ thường), cả cụm, ranh giới từ, trong nội dung mọi tệp git theo dõi ở các commit có ngày tác giả trước 05/12/2026 00:00 (+07), thuộc `config/ src/ sql/ docs/ reports/ tests/ powerbi/ scripts/ README.md`; cộng thông điệp commit.
- Loại tệp liệt kê cả bộ (một tệp khớp ≥ 8 mặt hàng khác nhau, vì nó chỉ là đầu vào hay bảng kết quả của chính bộ đề, không phải ví dụ riêng của mặt hàng): 9 tệp theo dõi và 27 tệp chưa commit (danh sách ở `viec1_tep_liet_ke_ca_bo.json`).
- **cũ**: có khớp ở tệp theo dõi thuộc `tests/ docs/ reports/ powerbi/` hoặc trong thông điệp commit, hoặc tên ≥ 2 từ khớp ở `config/ src/ sql/`.
- **không xác định**: chỉ khớp ở tệp `config/ src/ sql/` với tên một từ (có thể là nhắc chung, không phải ví dụ), hoặc chỉ khớp ở tệp CHƯA commit (ngày chỉ có mtime, không đáng tin).
- **mới**: không khớp ở đâu.
- `cu_moi_nhi_phan` (dùng để phân tầng ở Việc 2–5): "không xác định" xếp vào **cũ** (thận trọng: giả định đã lộ). Đây là lựa chọn của trợ lý, chủ dự án có thể đổi.

## 3. Giới hạn của phép kiểm

- Lịch sử git chỉ có 65 commit, trong đó 23–29/11 gộp thành vài commit lớn ngày 29/11 (ví dụ `38ad878`): **ngày commit không phải ngày viết**. Bằng chứng "sau 05/12" dựa trên ngày commit có thể muộn hơn ngày làm thật (v7 làm 06/12, commit 11/12).
- Nhiều tên là danh từ chung (`Dung dịch rửa`, `Amylase`, `Cholesterol`): khớp có thể do chính dữ liệu Silver (tệp mẫu `reports/*/sample*.csv`, `config/product_group_rules.json`) chứa tên đó, không phải do ai lấy bộ đề ra làm ví dụ. Cột `bang_chung_theo_doi` cho từng đường dẫn để chủ dự án tự xét.
- Không thấy dấu vết ≠ chưa từng thấy: tên có thể đã được xem trong cuộc trò chuyện với trợ lý hay trên màn hình mà không lưu vào tệp.
- Tệp chưa commit: ngày lấy mtime của tệp (có thể bị ghi đè khi sao chép).

## 4. Thay đổi luật SAU 05/12 và mặt hàng bị ảnh hưởng

Commit chạm `config/ src/ sql/` từ 05/12 (ngày commit): `2073057`, `630ef4d` (08/12, chuẩn NFC cột hiển thị/tìm kiếm), `82f0dbc` (11/12, loại hàng v7 + cấu hình tên hiển thị + cột mới), `d4e4c44` (12/12, chỉ đổi chữ mô tả), `608f5d6` (13/12, tên nhóm N01–N09). Theo `docs/progress.md`, công việc thật: v7 06/12, tên hiển thị v2 07/12, sửa sau chấm 07/12 tối, NFC 08/12, tên nhóm 12/12; lượt Silver+Gold chạy lại 13/12.

| Thay đổi | Tác động tới 50 mặt hàng | Bằng chứng |
|---|---|---|
| Gán loại hàng (mọi thay đổi `src/loai_hang*.py`, `config/loai_hang_*.csv`) | 0/50 đổi mã loại hàng | `phan_loai_2_phien_ban.py` chạy ở `8767eee` và HEAD |
| Luật lệch giá v7 (`loai_hang_gia.py`) loại sản phẩm khỏi loại hàng | 11/50 mặt hàng thuộc loại hàng có sản phẩm bị loại: GIUONG-BN, GT.KHAM, HH.LY_GIAI, HH.PHA_LOANG, SH-DTS.HIEU_CHUAN.DA_THONG_SO, SH-DTS.KIEM_CHUAN.DA_THONG_SO, SH.GLU.THUOC_THU, SH.UREA.THUOC_THU, TIP-LOC.200 | `reports/loai_hang_v1/v7_lech_gia_theo_loai_hang.csv` (số đo 06/12, trước "sửa sau chấm" 07/12 làm 161→123 sản phẩm; chưa tính lại cho bản cuối: **không xác định** chính xác từng cặp) |
| Luật 2 "tên hứa" (`loai_hang_hua.py`) thêm sản phẩm vào loại hàng | 2/50 mặt hàng thuộc loại hàng có sản phẩm mới | `v7_doi_so_voi_v6.csv` |
| Tên hiển thị v2, NFC, tên nhóm | không đổi giá hay tập dòng của mặt hàng; đổi chữ hiển thị và cột tìm kiếm (ảnh hưởng ô tìm Power BI, không ảnh hưởng thống kê giá theo loại hàng) | `docs/progress.md` các mục 07/12, 08/12, 12/12 |

Chi tiết từng mặt hàng ở các cột `v7_lech_gia_loai_san_pham`, `v7_doi_so_voi_v6` của `mat_hang_cu_moi.csv`.

## 5. Bảng 50 mặt hàng

| STT | Tên | Trong 20 | Cũ/mới | Nhị phân | Loại hàng | Luật nguồn | Bằng chứng (tệp theo dõi, rút gọn) |
|---|---|---|---|---|---|---|---|
| 1 | Bộ kít tách chiết DNA tự động |  | mới | mới | PCR-TC.TU_DONG | vidu |  |
| 2 | Bộ kit tách chiết thủ công DNA/RNA |  | mới | mới | PCR-TC.THU_CONG | vidu |  |
| 3 | Bộ xét nghiệm định lượng DNA của virus viêm gan B |  | mới | mới | PCR-HBV | vidu |  |
| 4 | Đầu típ 10µL có lọc tiệt trùng |  | mới | mới | TIP-LOC.10 | vidu |  |
| 5 | Đầu típ 100µL có lọc tiệt trùng |  | không xác định | cũ | TIP-LOC.100 | vidu |  |
| 6 | Đầu típ 200µL có lọc tiệt trùng |  | không xác định | cũ | TIP-LOC.200 | vidu |  |
| 7 | Đầu típ 1000µL có lọc tiệt trùng |  | không xác định | cũ | TIP-LOC.1000 | vidu |  |
| 8 | Ống nghiệm PCR 0.1ml |  | mới | mới | PCR-ONG.0.1 | vidu |  |
| 9 | Ống nghiệm PCR 0.2ml |  | mới | mới | PCR-ONG.0.2 | vidu |  |
| 10 | Ống ly tâm |  | cũ | cũ | ONG-LYTAM | vidu | docs/learning.md [820982a 2026-11-23] x1; docs/progress.md [820982a 2026-11-23] x1; reports/loai_hang_v1/de_xu |
| 11 | Hộp lưu mẫu |  | cũ | cũ | HOP-LUUMAU | vidu | reports/loai_hang_v1/REPORT_v3.md [4f0e758 2026-11-23] x1 |
| 12 | Giường bệnh nhân | co | cũ | cũ | GIUONG-BN | vidu | tests/test_check_quotes.py [a7b42ae 2026-11-23] x1; reports/loai_hang_v1/REPORT_v3.md [4f0e758 2026-11-23] x1; |
| 13 | Tủ đầu giường | co | không xác định | cũ | TU-DAUGIUONG | vidu |  |
| 14 | Xe tiêm | co | không xác định | cũ | XE-TIEM | vidu |  |
| 15 | Xe đẩy bệnh nhân nằm | co | không xác định | cũ | XE-DAY.NAM | vidu |  |
| 16 | Xe đẩy bệnh nhân ngồi |  | không xác định | cũ | XE-DAY.NGOI | vidu |  |
| 17 | Tủ đựng thuốc |  | cũ | cũ | TU-THUOC | vidu | reports/key_fragmentation/REPORT.md [1be0fbf 2026-11-12] x1; reports/key_fragmentation/conclusions.md [1be0fbf |
| 18 | Chủng chuẩn Escherichia coli ATCC | co | mới | mới | ATCC.ECOLI | vidu |  |
| 19 | Chủng chuẩn Staphylococcus aureus ATCC |  | không xác định | cũ | ATCC.SAUREUS | vidu |  |
| 20 | Chủng chuẩn Pseudomoas aeroginosa ATCC |  | mới | mới | ATCC.PSEUDO | vidu |  |
| 21 | Chủng chuẩn Enterococcus faecalis ATCC |  | không xác định | cũ | ATCC.EFAECALIS | vidu |  |
| 22 | Bình khí Acetylence |  | mới | mới | KHI-ACETYLEN | vidu |  |
| 23 | Găng tay không tiệt trùng | co | cũ | cũ | GT.KHAM | vidu | reports/powerbi_check/dap_an.md [e25284c 2026-11-29] x1 |
| 24 | Khẩu trang N95 | co | cũ | cũ | KT.N95 | vidu | reports/loai_hang_v1/REPORT_v3.md [4f0e758 2026-11-23] x1; tests/test_loai_hang_v4.py [7b868f8 2026-11-29] x1 |
| 25 | Ống falcon | co | cũ | cũ | FALCON | vidu | reports/accuracy_sample_v1/sample_to_review.csv [d10f3e8 2026-10-31] x1; docs/data_rules.md [820982a 2026-11-2 |
| 26 | Giá đựng ống falcon |  | cũ | cũ | GIA-FALCON | vidu | docs/data_rules.md [820982a 2026-11-23] x1 |
| 27 | Dung dịch pha loãng | co | cũ | cũ | HH.PHA_LOANG | vidu | config/product_group_rules.json [02ae76d 2026-10-31] x1; reports/accuracy_sample_v1/sample_to_review.csv [d10f |
| 28 | Dung dịch ly giải |  | cũ | cũ | HH.LY_GIAI | vidu | config/product_group_rules.json [02ae76d 2026-10-31] x2; reports/accuracy_sample_v1/product_group_sample.csv [ |
| 29 | Dung dịch rửa | co | cũ | cũ | HH-RUA.THUONG_XUYEN | v4 | src/full2/BAO_CAO.html [c5d2404 2026-10-04] x1; src/full2/table_catalog.json [c5d2404 2026-10-04] x1; config/p |
| 30 | Bóng đèn Halogen 12V20W | co | không xác định | cũ | BONGDEN-HAL | vidu |  |
| 31 | Dây bơm nhu động |  | cũ | cũ | DAY-BOM-NHUDONG | vidu | src/full2/BAO_CAO.html [c5d2404 2026-10-04] x2; src/full2/table_catalog.json [c5d2404 2026-10-04] x2 |
| 32 | CHOLESTEROL | co | cũ | cũ | SH.CHOL.THUOC_THU | vidu | src/full2/BAO_CAO.html [c5d2404 2026-10-04] x1; src/full2/table_catalog.json [c5d2404 2026-10-04] x1; reports/ |
| 33 | Creatinine Jaffe | co | cũ | cũ | SH.CREA.THUOC_THU | vidu | reports/silver_rerun_prep/t4_group_rules.md [35eb50d 2026-11-29] x1 |
| 34 | Glucose-GOD PAP | co | cũ | cũ | SH.GLU.THUOC_THU | vidu | reports/powerbi_check/dap_an.md [e25284c 2026-11-29] x1 |
| 35 | GOT(ASAT) IFCC | co | mới | mới | SH.AST.THUOC_THU | vidu |  |
| 36 | GPT(ALAT) IFCC |  | mới | mới | SH.ALT.THUOC_THU | vidu |  |
| 37 | g-GT IFCC |  | mới | mới | SH.GGT.THUOC_THU | vidu |  |
| 38 | Amylase |  | cũ | cũ | SH.AMY.THUOC_THU | vidu | src/full2/BAO_CAO.html [c5d2404 2026-10-04] x1; src/full2/table_catalog.json [c5d2404 2026-10-04] x1; config/l |
| 39 | Triglycerides | co | cũ | cũ | SH.TRIG.THUOC_THU | vidu | reports/accuracy_sample_v1/product_group_sample.csv [d10f3e8 2026-10-31] x1; reports/accuracy_sample_v1/sample |
| 40 | Urea-UV | co | mới | mới | SH.UREA.THUOC_THU | vidu |  |
| 41 | Uric Acid |  | cũ | cũ | SH.URIC.THUOC_THU | vidu | src/full2/BAO_CAO.html [c5d2404 2026-10-04] x1; src/full2/table_catalog.json [c5d2404 2026-10-04] x1; reports/ |
| 42 | CK-NAC IFCC |  | mới | mới | SH.CK.THUOC_THU | vidu |  |
| 43 | HDL-Direct | co | mới | mới | SH.HDL.THUOC_THU | vidu |  |
| 44 | LDL-Direct |  | mới | mới | SH.LDL.THUOC_THU | vidu |  |
| 45 | Calib | co | cũ | cũ | SH-DTS.HIEU_CHUAN.DA_THONG_SO | vidu | reports/accuracy_sample_v1/sample_to_review.csv [d10f3e8 2026-10-31] x1; src/display_names.py [a7b42ae 2026-11 |
| 46 | Control N |  | cũ | cũ | SH-DTS.KIEM_CHUAN.DA_THONG_SO | vidu | reports/silver_rerun_prep/t1_display_name_first_line.md [35eb50d 2026-11-29] x1; reports/silver_rerun_prep/t1_ |
| 47 | Control P |  | mới | mới | SH-DTS.KIEM_CHUAN.DA_THONG_SO | vidu |  |
| 48 | Máy điện châm | co | cũ | cũ | DIEN-CHAM | vidu | reports/loai_hang_v1/REPORT_v2.md [f3e6dc8 2026-11-23] x2; reports/loai_hang_v1/v3_head_explore.py [4f0e758 20 |
| 49 | Giường bệnh nhân |  | cũ | cũ | GIUONG-BN | vidu | tests/test_check_quotes.py [a7b42ae 2026-11-23] x1; reports/loai_hang_v1/REPORT_v3.md [4f0e758 2026-11-23] x1; |
| 50 | Tủ đầu giường |  | không xác định | cũ | TU-DAUGIUONG | vidu |  |
