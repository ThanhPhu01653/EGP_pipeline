# Kết quả điều tra nhóm dòng thiếu cả manufacturer và model (Phần B)

Ngày: 2026-10-23. Chỉ đọc, không ghi đè dữ liệu. Script: `analyze_identity_missing.py` (cùng thư mục).
Định nghĩa nhóm (trên Bronze, trường thô): nhóm "thiếu cả hai" = không có `hangSanXuat`
và không có model (lấy `kyMaHieu`/`nhanHieu`); nhóm "có đủ" = có cả hai. Đọc từng dòng
JSONL, không nạp toàn bộ vào RAM.

## 1. Quy mô nhóm
- Tổng 1.001.706 dòng / 183 file.
- Thiếu cả hai: **301.421** (30,09%) — khớp bối cảnh 301.497 (chênh lệch nhỏ do định nghĩa
  nhóm trên trường thô so với định nghĩa manufacturer/model sau chuẩn hóa).
- Có đủ: 698.945; thiếu hãng mà có model: 121; có hãng mà thiếu model: 1.219.

## 2. Trường vắng hẳn vs rỗng (số dòng: absent / empty / nonempty)

| Trường | Thiếu cả hai | Có đủ |
|---|---|---|
| hangSanXuat | 301.346 / 75 / 0 | 0 / 0 / 698.945 |
| kyMaHieu | 301.346 / 75 / 0 | 0 / 596 / 698.349 |
| nhanHieu | 301.345 / 76 / 0 | 1 / 1.361 / 697.583 |
| cauHinh | 284.377 / 856 / 16.188 | 256 / 328 / 698.361 |
| chungLoai | 287.858 / 821 / 12.742 | 207.593 / 473.506 / 17.846 |
| soLuuHanh | 284.251 / 844 / 16.326 | 204.387 / 452.302 / 42.256 |
| xuatXu | 321 / 14 / 301.086 | 0 / 3 / 698.942 |

Quan sát: `hangSanXuat` và `kyMaHieu` ở nhóm thiếu hầu như VẮNG HẲN khỏi JSON
(không phải rỗng). `xuatXu` vẫn có ở 301.086/301.421 dòng thiếu. `cauHinh`,
`chungLoai`, `soLuuHanh` vẫn có giá trị ở một bộ phận (5–5,5%) của nhóm thiếu.

## 3. Phân bố theo tháng ngayDangTaiKqlcnt
- Nhóm thiếu tập trung 2023-08 → 2024-01 (top: 2023-12: 35.829; 2024-01: 29.044;
  2023-08: 27.101; 2023-11: 23.325; 2023-10: 23.048; 2023-09: 22.834).
- Nhóm có đủ tập trung 2024-10 → 2025-12 (top: 2024-12: 39.283; 2025-06: 31.306;
  2025-12: 30.993; 2024-11: 30.822; 2025-03: 30.274; 2024-10: 29.783).

## 4. Phân bố theo bidForm
- Nhóm thiếu: DTRR 260.417 (86,4%), CHCT 31.715 (10,5%), CHCTRG 9.289 (3,1%). Không có CGTT.
- Nhóm có đủ: DTRR 637.657 (91,2%), CHCT 61.217 (8,8%), CGTT 71. Không có CHCTRG.
- Quan sát: CHCTRG chỉ xuất hiện ở nhóm thiếu.

## 5. type/tab
- Cả hai nhóm đều 100% HANG_HOA/THIET_BI_VAT_TU_Y_TE → không phân biệt theo type/tab.

## 6. Tỷ lệ có donGiaDuThau
- Nhóm thiếu: 1/301.421 (0,0003%).
- Nhóm có đủ: 396.920/698.945 (56,79%).

## 7. Tập trung theo maCdt (top 10 nhóm thiếu)
| maCdt | dòng thiếu | % nhóm thiếu | tổng dòng của CDT |
|---|---|---|---|
| vn3600360747 | 6.589 | 2,19% | — |
| vn0301465062 | 5.600 | 1,86% | — |
| vn0302203609 | 4.379 | 1,45% | — |
| vn0100923097 | 3.062 | 1,02% | — |
| vnz000023759 | 2.965 | 0,98% | — |
| vnz000012296 | 2.923 | 0,97% | — |
| vn0102251531 | 2.841 | 0,94% | — |
| vn4600417297 | 2.626 | 0,87% | — |
| vn1800271748 | 2.537 | 0,84% | — |
| vn0100914889 | 2.412 | 0,80% | — |

Top 10 chiếm 11,92% nhóm thiếu → phân bố khá trải, không tập trung vào ít chủ đầu tư.

## 8. Ba dòng mẫu mỗi nhóm (nguồn ghi trong từng bản ghi; đầy đủ trong
`identity_missing_report.json`)

Nhóm thiếu cả hai (cùng 1 file, năm 2023):
- File: `data/bronze/equipments/year_2023/month_1/equipments_2023-01-25_2023-01-31.jsonl`
  - id `15b21245-…`, "Chỉ tiêu tổng hợp số 2/0", maCdt vn0105391248, 2023-01-31,
    bidForm CHCT, donGia 68.250, xuatXu "DemTech/ Mỹ", cauHinh/chungLoai/soLuuHanh null.
  - id `cba07cde-…`, "Chỉ tiêu tổng hợp số 3/0", cùng đặc điểm.
  - id `3d0194b0-…`, "Chỉ  không tiêu số 3/0" (tên lỗi), cùng đặc điểm.

Nhóm có đủ (cùng 1 file, năm 2024):
- File: `data/bronze/equipments/year_2024/month_1/equipments_2024-01-17_2024-01-24.jsonl`
  - id `e30c0e28-…`, "Khí sử dụng cho máy phát tia Plasma…", hangSanXuat "Công ty Cổ phần
    Công nghệ Plasma Việt Nam", kyMaHieu "Khí AirMAC", donGiaDuThau null.
  - id `7383938a-…`, "Nước Rửa Tay Bảo Vệ Vượt Trội", hangSanXuat "Công ty TNHH Unilever
    Việt nam", kyMaHieu "Nước Rửa Tay Lifebuoy…", donGiaDuThau null.
  - id `f89901de-…`, "Máy đo huyết áp điện tử", hangSanXuat " Omron", kyMaHieu "JPN600",
    donGiaDuThau null.

## 9. Kết luận

**Quan sát (số liệu):**
1. Nhóm thiếu cả hai gần như tuyệt đối VẮNG trường `hangSanXuat`/`kyMaHieu` khỏi JSON
   (301.346/301.421 vắng hẳn, chỉ ~75 rỗng) — đây là dạng bản ghi thiếu cấu trúc,
   không phải thiếu ngẫu nhiên từng trường.
2. Nhóm thiếu gom mạnh vào 2023-08→2024-01; nhóm có đủ gom vào 2024-10→2025-12
   → khác biệt theo thời gian đăng tải.
3. CHCTRG (9.289 dòng) chỉ tồn tại ở nhóm thiếu; tỷ lệ DTRR/CHCT lệch nhẹ giữa hai nhóm.
4. donGiaDuThau gần như chỉ tồn tại ở nhóm có đủ (56,79% vs 0,0003%).
5. Không tập trung vào ít chủ đầu tư (top 10 chỉ 11,92%); 100% cùng type/tab.
6. `xuatXu` vẫn có ở 99,9% nhóm thiếu (301.086/301.421).

**Giả thuyết (chưa kiểm chứng):**
- (H1) Dữ liệu trước ~tháng 2024 (khoảng 2023-08→2024-01) được đăng tải ở một chế độ/cấu
  trúc khác trên nguồn API — thiếu hẳn các trường hãng/model — chứ không phải lỗi thu thập
  từng dòng. Bằng chứng gián tiếp: thời điểm phân tách rõ + CHCTRG chỉ có ở nhóm thiếu.
- (H2) donGiaDuThau là trường được thêm sau (bắt đầu ~10/2024), trùng thời điểm nhóm
  có đủ chiếm chủ đạo — khớp đo cũ "donGiaDuThau chỉ có ở 396.934 dòng".

**Cách kiểm chứng tiếp:**
- K1: Đếm theo ngày — tìm biên ngày chính xác (cột cắt nào) chuyển nhóm thiếu → có đủ
  (ví dụ theo ngày thay vì tháng).
- K2: So sánh số dòng/tháng giữa hai nhóm: nhóm thiếu có phải một giai đoạn "đơn giản hơn"
  (thiếu hẳn cấu trúc chi tiết) của cùng nguồn API, hay một gói dữ liệu/thiết lập payload khác.
- K3: Đối chiếu payload template (`config/payload_template.json`) và log crawler theo giai
  đoạn 2023-08→2024-01 để loại trừ nguyên nhân phía crawler.
- K4: Lấy mẫu 30 dòng nhóm thiếu 2023 có `cauHinh`/`soLuuHanh` có giá trị để xem có thể
  trích hãng/model từ trường văn bản tự do nào không.
