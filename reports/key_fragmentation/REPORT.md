# Vì sao cùng một sản phẩm chỉ trùng vài lần — chẩn đoán (chỉ đọc)

Nguồn: Silver run `20261031_222552_210629` (1.001.706 dòng; identified 642.858; 222.665 `comparison_key`), `config/payload_template.json`, `src/`. Sinh bởi `reports/key_fragmentation/analyze.py`. Chỉ báo số và ví dụ, không đề xuất sửa quy tắc. `comparison_key` = `manufacturer_key|model_loose|unit_compare`, chỉ cho dòng `identified`.

## A. Phạm vi dữ liệu: có thuốc không?

### A1. Crawler lấy loại nào (đọc `config/payload_template.json`, `src/equipments_crawl.py`)

- Chỉ mục tìm kiếm: `es-smart-pricing`; `keyWord` rỗng (không lọc từ khóa); trường tìm: `ten_thiet_bi`, `ma_hs`, `xuat_xu`, `ma_tbmt`, `ky_ma_hieu`, `nhan_hieu`, `hang_san_xuat`.
- Bộ lọc cố định: `type` = ['HANG_HOA'], `tab` = ['THIET_BI_VAT_TU_Y_TE'], khoảng ngày theo `ngay_dang_tai_kqlcnt` (crawler chỉ thay `from`/`to` và `pageNumber`, `src/equipments_crawl.py` hàm `edit_payload`).
- Nghĩa: crawler lấy mục hàng hóa (`HANG_HOA`) của **tab `THIET_BI_VAT_TU_Y_TE`** trên Mua sắm công. Mã nguồn **không** có chỗ lấy tab thuốc; nhưng việc hệ thống nguồn xếp mặt hàng nào vào tab này là do phía nguồn quyết, đọc code không chứng minh được tab chỉ có thiết bị/vật tư. Phần A2 kiểm bằng dữ liệu.

### A2. Trên Silver: tên thiết bị chứa từ đặc trưng của thuốc (`equipment_name`, không phân biệt hoa/thường)

Tổng 1.001.706 dòng.

| từ/nhóm từ | số dòng |
|---|---|
| viên nén | 384 |
| viên nang | 10 |
| viên bao | 0 |
| viên sủi | 82 |
| thuốc viên | 2 |
| siro | 10 |
| thuốc tiêm | 11 |
| thuốc nhỏ mắt/mũi/tai | 5 |
| hoạt chất | 142 |
| thuốc mỡ / kem bôi | 20 |
| hỗn dịch uống/tiêm | 11 |
| bột pha tiêm / dung dịch tiêm | 6 |
| gói cốm / thuốc bột | 0 |
| -- hợp nhóm dạng bào chế ở trên (A) | 680 |
| hàm lượng (mg/mcg/iu) kèm dạng dùng (B) | 134 |
| từ 'thuốc' đứng riêng, trừ thuốc thử/nhuộm/cản quang/tẩy/sát khuẩn (tham khảo, nhiễu) | 8.487 |
| **A hoặc B** | 811 |

20 mẫu (chọn ngẫu nhiên có định thức theo `md5(source_id)` trong nhóm A hoặc B; đủ 20 dòng ở `A_drug_samples.csv`):

| equipment_name | manufacturer_raw | unit_raw | hs_code_raw |
|---|---|---|---|
| viên nén khử khuẩn |  | Viên | HS 3808.94.90 |
| dung dịch sát khuẩn, khử trùng bề mặt phương tiện, thiết bị y tế hoạt chất qac+chg+alcohol, chai 750 - 1000ml | Laboratoires Anios | Chai | 3808 |
| dung dịch ngâm rửa dụng cụ y tế hoạt chất protease enzyme ≥ 5% hoặc tương đương | Công ty TNHH MTV Sản xuất Dược - Mỹ phẩm | Lít | 3402 |
| viên nén khử khuẩn presept | Medentech/ J&J | Hộp |  |
| dây nối truyền thuốc tiêm tĩnh mạch áp lực cao | Công ty CP Nhà máy Trang thiết bị Y tế U | Cái | 9018 |
| viên nén khử khuẩn bề mặt, khử khuẩn dụng cụ và thiết bị y tế | Công ty cổ phần dịch vụ và thiết bị y tế | Viên |  |
| viên nén khử khuẩn bề mặt, dụng cụ |  | Viên |  |
| dung dịch tẩy rửa dụng cụ hoạt chất enzyme | Laboratoires Anios | Chai 1L |  |
| viên nén khử khuẩn bề mặt, khử khuẩn dụng cụ và thiết bị y tế | CÔNG TY CỔ PHẦN DỊCH VỤ VÀ THIẾT BỊ Y TẾ | Viên |  |
| viên nén chứa chất khử khuẩn dùng trong y tế | Công ty CP DV và thiết bị y tế An Sinh | Viên |  |
| kem bôi giảm đau thần kinh ngoại biên | Epitech Group S.p.A | Hộp |  |
| viên nén khử khuẩn | Intersan - plus | Viên | 3808 |
| viên nén khử khuẩn | Công ty Cổ Phẩn Dịch Vụ và Thiết Bị Y tế | Viên |  |
| dung dịch sát khuẩn, khử trùng trong phòng xét nghiệm, buồng mổ, buồng bệnh các loại. hoạt chất: hydrogen pero |  | Can | 3808.94.90 |
| viên nén khử khuẩn 5g | HOVID Berhad | Hộp |  |
| bơm tiêm chứa hoạt chất chống dính sau phẫu thuật 3ml | UNIMED Pharm Inc. | Bơm | 9018 |
| hóa chất khử khuẩn mức độ trung bình dạng viên nén chứa 2.5g troclosense sodium |  | Viên | 3808 |
| viên nén khử khuẩn |  | Viên | Không áp dụng |
| viên nén khử khuẩn bề mặt, khử khuẩn dụng cụ và thiết bị y tế |  | Viên |  |
| dây dẫn đường lấy nét xuyên tâm có lớp ái nước phủ m coat, lõi nitinol mặt ngoài phủ hoạt chất tungsten, 150cm | Công ty TNHH Terumo Việt Nam | Cái | 9018 |

Chéo kiểm bằng mã HS (`hs_code_raw`, chỉ 460.371/1.001.706 dòng có từ 4 chữ số). Chương 30 là dược phẩm; nhóm 3004 là thuốc đã đóng gói, 3005/3006 là băng gạc, chỉ khâu, vật liệu y tế (không phải thuốc):

| 4 chữ số đầu HS (bắt đầu bằng 30) | số dòng |
|---|---|
| 3006 | 20.870 |
| 3005 | 13.492 |
| 3002 | 1.994 |
| 3004 | 1.372 |
| 3001 | 89 |
| 3080 | 9 |
| 3071 | 6 |
| 3008 | 5 |

- Dòng có HS 3003/3004 (thuốc): 1.372 (0.14% tổng dòng). 12 mẫu:

| equipment_name | manufacturer_raw | hs_code_raw |
|---|---|---|
| gel đắp vết thương loại bỏ biofilm |  | 30049099 |
| bột nahco3 | Fresenius Medical Care SMAD | 3004 |
| dung dịch a dùng trong lọc máu |  | 30049089 |
| dịch thận nhân tạo thẩm phân máu b (túi 900 g) |  | 30049089 |
| dung dịch thẩm phân máu đậm đặc (bicarbonat) | Công ty TNHH AEONMED Việt Nam/ Việt | 3004 |
| dung dịch thẩm phân máu đậm đặc a | Công ty TNHH Aeonmed Việt Nam | 3004.90.99 |
| chất làm đầy, bôi trơn khớp | Tiss'You S.r.l | 30049099 |
| dung dịch thẩm phân máu đậm đặc (acid) (can ≥ 10 lít) | Công ty TNHH B.Braun Việt Nam | 3004 |
| dung dịch ngâm tẩy rửa dụng cụ loại 03 enzym, can 5 lít |  | 3004 |
| dịch lọc thận a | Công ty TNHH B. Braun Việt Nam; Côn | 3004 |
| dung dịch dùng trong lọc máu nhân tạo i (dịch a) | Công ty TNHH B. Braun Việt Nam | 3004 |
| sản phẩm phòng chống loét |  | 3004 |

### A3. Tên hoạt chất thuốc phổ biến (kiểm bổ sung, vì thuốc có thể chỉ ghi tên hoạt chất, không có chữ "viên"/"siro")

Từ khóa: paracetamol, amoxicillin, omeprazol, metformin, ibuprofen, diclofenac, cefalexin, ceftriaxon, vitamin, insulin, ringer, lidocain, morphin, atropin, amlodipin. Số dòng khớp: 5.465 (0.55%). 15 mẫu (chọn có định thức theo `md5(source_id)`):

| equipment_name | manufacturer_raw | unit_raw |
|---|---|---|
| hoá chất nội kiểm tra vitamin d | Roche Diagnostics GmbH | Hộp |
| bơm tiêm nhựa insulin 1ml các loại | Công ty cổ phần nhựa y tế Việt Nam  | Cái |
| chất chuẩn vitamin b12 | Beckman Coulter, Inc., Mỹ | Hộp |
| thuốc thử xét nghiệm định lượng yếu tố tăng trưởng giống insulin-1 (igf-1) | Roche Diagnostics GmbH | Hộp |
| hóa chất pha loãng dùng cho xét nghiệm vitamin d |  | Hộp |
| test morphin 5 chân | Hãng sản xuất: CN Công ty CP SXKD S | Hộp |
| định lượng vitamin b12 | Beckman Coulter, Inc., Mỹ | Test |
| test thử heroin morphin | Công ty CP SXKD CPCĐYT Việt Mỹ | Test |
| hóa chất kiểm tra chất lượng xét nghiệm cho vitamin b12, ferritin, p1np, vitamin d | Roche Diagnostics GmbH | Hộp |
| hóa chất xét nghiệm yếu tố nội miễn dịch vi hạt hoá phát quang để định lượng vitamin b12 trong huyết | Abbott Ireland Diagnostics Division | Test |
| bơm tiêm tiểu đường (bơm tiêm insulin) | Công ty cổ phần Nhựa y tế Việt Nam  | Cái |
| bơm tiêm insulin các loại, các cỡ(ống tiêm insulin 100ui/ml <> hoặc tương đương) |  | Cái |
| thuốc thử xét nghiệm định lượng insulin | Roche Diagnostics (Suzhou) Ltd., Ch | Test |
| chất chuẩn vitamin b12 | Beckman Coulter, Inc., Mỹ | Hộp |
| khoanh giấy kháng sinh amoxicillin/acid clavulanic | Himedia | khoanh |

## B. Vì sao cùng sản phẩm lại ít trùng

### B0. Độ dày dữ liệu theo sản phẩm (`comparison_key` hiện tại và hai cách gom thử ở B3)

Toàn kỳ (2024-01-17 → 2026-10-17, không giới hạn 12 tháng); chỉ 642.858 dòng identified. "Sản phẩm" = một khóa theo định nghĩa ở từng dòng; "lượt trúng thầu" = số dòng của khóa. K1 dùng `base_unit` (NULL thay bằng `unit_compare`).

| định nghĩa khóa | số sản phẩm | ≥10 lượt | ≥50 lượt | ≥100 lượt | ≥500 lượt |
|---|---|---|---|---|---|
| K0 hiện tại: (hãng, model_loose, unit_compare) | 222.665 | 10.784 sp / 42.07% dòng | 1.023 sp / 13.96% dòng | 216 sp / 5.47% dòng | 3 sp / 0.29% dòng |
| K1: (hãng, model_loose, base_unit) | 220.770 | 10.848 sp / 42.40% dòng | 1.041 sp / 14.17% dòng | 221 sp / 5.56% dòng | 3 sp / 0.29% dòng |
| K2: (hãng, model_loose), bỏ đơn vị | 184.449 | 11.478 sp / 51.57% dòng | 1.405 sp / 21.71% dòng | 457 sp / 11.78% dòng | 3 sp / 0.32% dòng |

**Top 50 khóa nhiều dòng nhất — K0 hiện tại: (hãng, model_loose, unit_compare)** (tên = `equipment_name` phổ biến nhất; số tỉnh = số tỉnh mới phân biệt trong mọi địa điểm của các dòng, ánh xạ `tinh_cu_moi.csv`; đơn vị ở K2 = đơn vị phổ biến nhất kèm số đơn vị khác bị gộp; đủ ở `B0_top50_K0.csv`):

| # | tên thiết bị | hãng | model | đơn vị | dòng | đơn vị mua | tỉnh | năm |
|---|---|---|---|---|---|---|---|---|
| 1 | bơm tiêm 10ml | dược phẩm cửu long | BT.VKC.01 | cái | 754 | 203 | 32 | 2024–2026 |
| 2 | phim x- quang các loại, các cỡ | fujifilm material manufacturing | DI-HL | tờ | 565 | 254 | 33 | 2024–2026 |
| 3 | ống thông dạ dày | nhựa y tế việt nam | ODD: MPV | cái | 560 | 349 | 34 | 2024–2026 |
| 4 | túi đựng nước tiểu | nhựa y tế việt nam | TNT | cái | 395 | 304 | 34 | 2024–2026 |
| 5 | bơm tiêm 5ml | nhựa y tế việt nam | BTK5: ECO | cái | 382 | 303 | 30 | 2024–2026 |
| 6 | găng tay phẫu thuật tiệt trùng | merufa | GPT | đôi | 373 | 274 | 32 | 2024–2026 |
| 7 | dây hút nhớt các số | nhựa y tế việt nam | DHD: ECO | cái | 358 | 227 | 31 | 2024–2026 |
| 8 | bơm cho ăn 50ml | nhựa y tế việt nam | BCA | cái | 353 | 274 | 34 | 2024–2026 |
| 9 | kẹp rốn | nhựa y tế việt nam | KR | cái | 350 | 263 | 33 | 2024–2026 |
| 10 | bơm tiêm 5ml | nhựa y tế việt nam | BTK5: MPV | cái | 340 | 238 | 32 | 2024–2026 |
| 11 | bơm tiêm nhựa 10ml | nhựa y tế việt nam | BTK10: ECO | cái | 336 | 274 | 30 | 2024–2026 |
| 12 | găng tay khám | công nghệ y tế i med | IMED | đôi | 334 | 227 | 32 | 2024–2026 |
| 13 | băng keo lụa | urgo healthcare product | Urgosyval | cuộn | 334 | 228 | 32 | 2024–2026 |
| 14 | găng tay phẫu thuật tiệt trùng | công nghệ y tế i med | GPTGLOVES | đôi | 333 | 232 | 32 | 2024–2026 |
| 15 | kim lấy thuốc | nhựa y tế việt nam | KT01: MPV | cái | 325 | 236 | 30 | 2024–2026 |
| 16 | bơm tiêm 10ml | nhựa y tế việt nam | BTK10: MPV | cái | 311 | 234 | 33 | 2024–2026 |
| 17 | dây nối bơm tiêm điện | nhựa y tế việt nam | ECO | cái | 303 | 214 | 31 | 2024–2026 |
| 18 | ống nội khí quản các số | ningbo great mountain medical instrument | GM-001-012 | cái | 295 | 182 | 30 | 2024–2026 |
| 19 | mặt nạ xông khí dung | nhựa y tế việt nam | MNKD01: MPV | cái | 282 | 194 | 31 | 2024–2026 |
| 20 | đè lưỡi gỗ | tanaphar | ĐLG.TNP | cái | 282 | 227 | 32 | 2024–2026 |
| 21 | bơm tiêm 20ml | nhựa y tế việt nam | BTK20: MPV | cái | 278 | 206 | 33 | 2024–2026 |
| 22 | bơm tiêm 5ml | tanaphar | BT5.VHK | cái | 278 | 213 | 29 | 2024–2026 |
| 23 | bơm tiêm nhựa 20ml | nhựa y tế việt nam | BTK20: ECO | cái | 271 | 224 | 32 | 2024–2026 |
| 24 | test nhanh chẩn đoán viêm gan c | intec product | ITP01102-DS50 | test | 263 | 204 | 33 | 2024–2026 |
| 25 | ống nghiệm heparin | nhựa y tế việt nam | ON-09: MPV | ống | 261 | 219 | 33 | 2024–2026 |
| 26 | bơm tiêm 1ml | nhựa y tế việt nam | BTK1: ECO | cái | 257 | 215 | 30 | 2024–2026 |
| 27 | đầu col xanh | ningbo greetmed medical instrument | GT205-413 | cái | 257 | 134 | 18 | 2024–2026 |
| 28 | nhiệt kế thủy ngân | jiangsu yuyue medical instrument | CRW-23 | cái | 255 | 223 | 33 | 2024–2026 |
| 29 | dây hút nhớt các số | nhựa y tế việt nam | DHD: MPV | cái | 244 | 168 | 31 | 2024–2026 |
| 30 | bơm tiêm 1ml | nhựa y tế việt nam | BTK1: MPV | cái | 243 | 188 | 32 | 2024–2026 |
| 31 | găng khám | merufa | GKTCB | đôi | 236 | 191 | 32 | 2024–2026 |
| 32 | bơm tiêm 10ml | tanaphar | BT10.VHK | cái | 232 | 183 | 27 | 2024–2026 |
| 33 | đầu côn vàng | jiangsu huida medical instrument | HDTG02 | cái | 231 | 178 | 22 | 2024–2026 |
| 34 | kim châm cứu | jiangsu tianxie medical instrument | Banapha | cái | 230 | 147 | 30 | 2024–2026 |
| 35 | đầu côn xanh | jiangsu huida medical instrument | HDTG03 | cái | 224 | 176 | 22 | 2024–2026 |
| 36 | gạc hút | đầu tư và thương mại an lành | GH2 | m | 220 | 171 | 31 | 2024–2026 |
| 37 | bơm tiêm 50ml | nhựa y tế việt nam | BTK50: MPV | cái | 219 | 155 | 31 | 2024–2026 |
| 38 | kim cánh bướm | nhựa y tế việt nam | KCB02: ECO | cái | 219 | 176 | 30 | 2024–2026 |
| 39 | test hbsag | medicon | IHBSG-301 | test | 216 | 177 | 31 | 2024–2026 |
| 40 | kim châm cứu các số | suzhou medical appliance factory | Hwato | cái | 215 | 147 | 27 | 2024–2026 |
| 41 | canuyn mayo | ningbo greetmed medical instrument | GT016-100 | cái | 212 | 158 | 26 | 2024–2026 |
| 42 | test nhanh chẩn đoán sốt xuất huyết | medicon | IDENG-402 | test | 206 | 170 | 29 | 2024–2026 |
| 43 | gel siêu âm | merufa | GSA-3006 | can | 200 | 163 | 29 | 2024–2026 |
| 44 | ống nghiệm edta | nhựa y tế việt nam | ON-04: MPV | ống | 190 | 162 | 31 | 2024–2026 |
| 45 | test nhanh chẩn đoán giang mai | intec product | ITP03004-DS50 | test | 189 | 154 | 31 | 2024–2026 |
| 46 | kim cánh bướm | nhựa y tế việt nam | KCB01: MPV | cái | 188 | 140 | 29 | 2024–2026 |
| 47 | bơm tiêm nhựa 50ml | nhựa y tế việt nam | BTK50: ECO | cái | 187 | 159 | 30 | 2024–2026 |
| 48 | bơm tiêm điện 50ml | nhựa y tế việt nam | BTLL50: ECO | cái | 187 | 143 | 30 | 2024–2026 |
| 49 | kim châm cứu | jiangsu tianxie medical instrument | Banapha | cây | 186 | 75 | 12 | 2024–2026 |
| 50 | bơm tiêm 1ml | tanaphar | BT1.VHK | cái | 184 | 153 | 30 | 2024–2026 |

**Top 50 khóa nhiều dòng nhất — K1: (hãng, model_loose, base_unit)** (tên = `equipment_name` phổ biến nhất; số tỉnh = số tỉnh mới phân biệt trong mọi địa điểm của các dòng, ánh xạ `tinh_cu_moi.csv`; đơn vị ở K2 = đơn vị phổ biến nhất kèm số đơn vị khác bị gộp; đủ ở `B0_top50_K1.csv`):

| # | tên thiết bị | hãng | model | đơn vị | dòng | đơn vị mua | tỉnh | năm |
|---|---|---|---|---|---|---|---|---|
| 1 | bơm tiêm 10ml | dược phẩm cửu long | BT.VKC.01 | cái | 756 | 204 | 32 | 2024–2026 |
| 2 | phim x- quang các loại, các cỡ | fujifilm material manufacturing | DI-HL | tờ | 565 | 254 | 33 | 2024–2026 |
| 3 | ống thông dạ dày | nhựa y tế việt nam | ODD: MPV | cái | 560 | 349 | 34 | 2024–2026 |
| 4 | túi đựng nước tiểu | nhựa y tế việt nam | TNT | cái | 395 | 304 | 34 | 2024–2026 |
| 5 | bơm tiêm 5ml | nhựa y tế việt nam | BTK5: ECO | cái | 382 | 303 | 30 | 2024–2026 |
| 6 | găng tay phẫu thuật tiệt trùng | merufa | GPT | đôi | 373 | 274 | 32 | 2024–2026 |
| 7 | dây hút nhớt các số | nhựa y tế việt nam | DHD: ECO | cái | 358 | 227 | 31 | 2024–2026 |
| 8 | bơm cho ăn 50ml | nhựa y tế việt nam | BCA | cái | 353 | 274 | 34 | 2024–2026 |
| 9 | kẹp rốn | nhựa y tế việt nam | KR | cái | 350 | 263 | 33 | 2024–2026 |
| 10 | bơm tiêm 5ml | nhựa y tế việt nam | BTK5: MPV | cái | 340 | 238 | 32 | 2024–2026 |
| 11 | bơm tiêm nhựa 10ml | nhựa y tế việt nam | BTK10: ECO | cái | 336 | 274 | 30 | 2024–2026 |
| 12 | găng tay khám | công nghệ y tế i med | IMED | đôi | 334 | 227 | 32 | 2024–2026 |
| 13 | băng keo lụa | urgo healthcare product | Urgosyval | cuộn | 334 | 228 | 32 | 2024–2026 |
| 14 | găng tay phẫu thuật tiệt trùng | công nghệ y tế i med | GPTGLOVES | đôi | 333 | 232 | 32 | 2024–2026 |
| 15 | kim lấy thuốc | nhựa y tế việt nam | KT01: MPV | cái | 325 | 236 | 30 | 2024–2026 |
| 16 | bơm tiêm 10ml | nhựa y tế việt nam | BTK10: MPV | cái | 311 | 234 | 33 | 2024–2026 |
| 17 | dây nối bơm tiêm điện | nhựa y tế việt nam | ECO | cái | 303 | 214 | 31 | 2024–2026 |
| 18 | ống nội khí quản các số | ningbo great mountain medical instrument | GM-001-012 | cái | 295 | 182 | 30 | 2024–2026 |
| 19 | đè lưỡi gỗ | tanaphar | ĐLG.TNP | cái | 284 | 229 | 32 | 2024–2026 |
| 20 | mặt nạ xông khí dung | nhựa y tế việt nam | MNKD01: MPV | cái | 283 | 195 | 31 | 2024–2026 |
| 21 | bơm tiêm 5ml | tanaphar | BT5.VHK | cái | 279 | 214 | 29 | 2024–2026 |
| 22 | bơm tiêm 20ml | nhựa y tế việt nam | BTK20: MPV | cái | 278 | 206 | 33 | 2024–2026 |
| 23 | bơm tiêm nhựa 20ml | nhựa y tế việt nam | BTK20: ECO | cái | 271 | 224 | 32 | 2024–2026 |
| 24 | test nhanh chẩn đoán viêm gan c | intec product | ITP01102-DS50 | test | 263 | 204 | 33 | 2024–2026 |
| 25 | ống nghiệm heparin | nhựa y tế việt nam | ON-09: MPV | ống | 261 | 219 | 33 | 2024–2026 |
| 26 | bơm tiêm 1ml | nhựa y tế việt nam | BTK1: ECO | cái | 257 | 215 | 30 | 2024–2026 |
| 27 | đầu col xanh | ningbo greetmed medical instrument | GT205-413 | cái | 257 | 134 | 18 | 2024–2026 |
| 28 | nhiệt kế thủy ngân | jiangsu yuyue medical instrument | CRW-23 | cái | 255 | 223 | 33 | 2024–2026 |
| 29 | dây hút nhớt các số | nhựa y tế việt nam | DHD: MPV | cái | 244 | 168 | 31 | 2024–2026 |
| 30 | bơm tiêm 1ml | nhựa y tế việt nam | BTK1: MPV | cái | 243 | 188 | 32 | 2024–2026 |
| 31 | găng khám | merufa | GKTCB | đôi | 236 | 191 | 32 | 2024–2026 |
| 32 | bơm tiêm 10ml | tanaphar | BT10.VHK | cái | 232 | 183 | 27 | 2024–2026 |
| 33 | đầu côn vàng | jiangsu huida medical instrument | HDTG02 | cái | 231 | 178 | 22 | 2024–2026 |
| 34 | kim châm cứu | jiangsu tianxie medical instrument | Banapha | cái | 230 | 147 | 30 | 2024–2026 |
| 35 | đầu côn xanh | jiangsu huida medical instrument | HDTG03 | cái | 224 | 176 | 22 | 2024–2026 |
| 36 | gạc hút | đầu tư và thương mại an lành | GH2 | m | 220 | 171 | 31 | 2024–2026 |
| 37 | bơm tiêm 50ml | nhựa y tế việt nam | BTK50: MPV | cái | 219 | 155 | 31 | 2024–2026 |
| 38 | kim cánh bướm | nhựa y tế việt nam | KCB02: ECO | cái | 219 | 176 | 30 | 2024–2026 |
| 39 | test hbsag | medicon | IHBSG-301 | test | 216 | 177 | 31 | 2024–2026 |
| 40 | kim châm cứu các số | suzhou medical appliance factory | Hwato | cái | 215 | 147 | 27 | 2024–2026 |
| 41 | canuyn mayo | ningbo greetmed medical instrument | GT016-100 | cái | 212 | 158 | 26 | 2024–2026 |
| 42 | test nhanh chẩn đoán sốt xuất huyết | medicon | IDENG-402 | test | 206 | 170 | 29 | 2024–2026 |
| 43 | gel siêu âm | merufa | GSA-3006 | can | 200 | 163 | 29 | 2024–2026 |
| 44 | ống nghiệm edta | nhựa y tế việt nam | ON-04: MPV | ống | 190 | 162 | 31 | 2024–2026 |
| 45 | test nhanh chẩn đoán giang mai | intec product | ITP03004-DS50 | test | 189 | 154 | 31 | 2024–2026 |
| 46 | kim cánh bướm | nhựa y tế việt nam | KCB01: MPV | cái | 188 | 140 | 29 | 2024–2026 |
| 47 | bơm tiêm nhựa 50ml | nhựa y tế việt nam | BTK50: ECO | cái | 187 | 159 | 30 | 2024–2026 |
| 48 | bơm tiêm điện 50ml | nhựa y tế việt nam | BTLL50: ECO | cái | 187 | 143 | 30 | 2024–2026 |
| 49 | kim châm cứu | jiangsu tianxie medical instrument | Banapha | cây | 186 | 75 | 12 | 2024–2026 |
| 50 | bơm tiêm 1ml | tanaphar | BT1.VHK | cái | 184 | 153 | 30 | 2024–2026 |

**Top 50 khóa nhiều dòng nhất — K2: (hãng, model_loose), bỏ đơn vị** (tên = `equipment_name` phổ biến nhất; số tỉnh = số tỉnh mới phân biệt trong mọi địa điểm của các dòng, ánh xạ `tinh_cu_moi.csv`; đơn vị ở K2 = đơn vị phổ biến nhất kèm số đơn vị khác bị gộp; đủ ở `B0_top50_K2.csv`):

| # | tên thiết bị | hãng | model | đơn vị | dòng | đơn vị mua | tỉnh | năm |
|---|---|---|---|---|---|---|---|---|
| 1 | bơm tiêm 10ml | dược phẩm cửu long | BT.VKC.01 | cái (+4 đơn vị khác) | 796 | 213 | 32 | 2024–2026 |
| 2 | phim xq 25x30cm | fujifilm material manufacturing | DI-HL | tờ (+2 đơn vị khác) | 653 | 296 | 33 | 2024–2026 |
| 3 | ống thông dạ dày | nhựa y tế việt nam | ODD: MPV | cái (+4 đơn vị khác) | 624 | 388 | 34 | 2024–2026 |
| 4 | dây hút nhớt các số | nhựa y tế việt nam | DHD: ECO | cái (+5 đơn vị khác) | 434 | 281 | 32 | 2024–2026 |
| 5 | túi đựng nước tiểu | nhựa y tế việt nam | TNT | cái (+2 đơn vị khác) | 432 | 333 | 34 | 2024–2026 |
| 6 | kim châm cứu | jiangsu tianxie medical instrument | Banapha | cái (+3 đơn vị khác) | 426 | 216 | 31 | 2024–2026 |
| 7 | bơm tiêm 5ml | nhựa y tế việt nam | BTK5: ECO | cái (+3 đơn vị khác) | 408 | 320 | 31 | 2024–2026 |
| 8 | gel siêu âm | merufa | GSA-3006 | can (+10 đơn vị khác) | 391 | 320 | 30 | 2024–2026 |
| 9 | ống nghiệm heparin | nhựa y tế việt nam | ON-09: MPV | ống (+3 đơn vị khác) | 388 | 310 | 33 | 2024–2026 |
| 10 | mặt nạ xông khí dung | nhựa y tế việt nam | MNKD01: MPV | cái (+3 đơn vị khác) | 385 | 269 | 32 | 2024–2026 |
| 11 | đè lưỡi gỗ | tanaphar | ĐLG.TNP | cái (+6 đơn vị khác) | 382 | 311 | 33 | 2024–2026 |
| 12 | găng tay phẫu thuật tiệt trùng | merufa | GPT | đôi (+1 đơn vị khác) | 374 | 275 | 32 | 2024–2026 |
| 13 | bơm cho ăn 50ml | nhựa y tế việt nam | BCA | cái (+2 đơn vị khác) | 359 | 280 | 34 | 2024–2026 |
| 14 | kẹp rốn | nhựa y tế việt nam | KR | cái (+2 đơn vị khác) | 353 | 265 | 33 | 2024–2026 |
| 15 | bơm tiêm nhựa 10ml | nhựa y tế việt nam | BTK10: ECO | cái (+3 đơn vị khác) | 352 | 285 | 30 | 2024–2026 |
| 16 | dây nối bơm tiêm điện | nhựa y tế việt nam | ECO | cái (+3 đơn vị khác) | 348 | 246 | 31 | 2024–2026 |
| 17 | bơm tiêm 5ml | nhựa y tế việt nam | BTK5: MPV | cái (+2 đơn vị khác) | 345 | 241 | 32 | 2024–2026 |
| 18 | kim lấy thuốc | nhựa y tế việt nam | KT01: MPV | cái (+2 đơn vị khác) | 344 | 247 | 30 | 2024–2026 |
| 19 | găng tay khám | công nghệ y tế i med | IMED | đôi (+2 đơn vị khác) | 339 | 229 | 32 | 2024–2026 |
| 20 | băng keo lụa | urgo healthcare product | Urgosyval | cuộn (+1 đơn vị khác) | 335 | 229 | 32 | 2024–2026 |
| 21 | găng tay phẫu thuật tiệt trùng | công nghệ y tế i med | GPTGLOVES | đôi | 333 | 232 | 32 | 2024–2026 |
| 22 | hóa chất kiểm chuẩn mức thấp | r d system | 3D506 | lọ (+5 đơn vị khác) | 326 | 159 | 33 | 2024–2026 |
| 23 | dung dịch vệ sinh điện cực chọn lọc ion, cốc pha loãng và ốn | roche diagnostic | 11298500316 | hộp (+3 đơn vị khác) | 322 | 165 | 29 | 2024–2026 |
| 24 | cơ chất phát quang | beckman coulter | 81906 | hộp (+3 đơn vị khác) | 316 | 183 | 32 | 2024–2026 |
| 25 | bơm tiêm 10ml | nhựa y tế việt nam | BTK10: MPV | cái (+1 đơn vị khác) | 314 | 237 | 33 | 2024–2026 |
| 26 | ống nội khí quản các số | ningbo great mountain medical instrument | GM-001-012 | cái (+2 đơn vị khác) | 308 | 192 | 31 | 2024–2026 |
| 27 | dung dịch rửa | beckman coulter ireland | 66039 | bình (+6 đơn vị khác) | 305 | 197 | 34 | 2024–2026 |
| 28 | ống nghiệm edta | nhựa y tế việt nam | ON-04: MPV | ống (+3 đơn vị khác) | 297 | 242 | 32 | 2024–2026 |
| 29 | bơm tiêm 5ml | tanaphar | BT5.VHK | cái (+4 đơn vị khác) | 290 | 223 | 29 | 2024–2026 |
| 30 | định lượng free t4 | beckman coulter | 33880 | hộp (+2 đơn vị khác) | 281 | 164 | 32 | 2024–2026 |
| 31 | bơm tiêm 20ml | nhựa y tế việt nam | BTK20: MPV | cái (+1 đơn vị khác) | 280 | 208 | 33 | 2024–2026 |
| 32 | vật liệu kiểm soát các xét nghiệm miễn dịch | roche diagnostic | 11731416190 | hộp (+3 đơn vị khác) | 278 | 147 | 29 | 2024–2026 |
| 33 | dung dịch khử khuẩn mức độ cao | công nghệ lavitec | MF238050 | can (+4 đơn vị khác) | 277 | 192 | 30 | 2024–2026 |
| 34 | bơm tiêm nhựa 20ml | nhựa y tế việt nam | BTK20: ECO | cái (+3 đơn vị khác) | 277 | 227 | 32 | 2024–2026 |
| 35 | đầu col xanh | ningbo greetmed medical instrument | GT205-413 | cái (+4 đơn vị khác) | 274 | 137 | 18 | 2024–2026 |
| 36 | nhiệt kế thủy ngân | jiangsu yuyue medical instrument | CRW-23 | cái (+1 đơn vị khác) | 268 | 234 | 33 | 2024–2026 |
| 37 | dây hút nhớt các số | nhựa y tế việt nam | DHD: MPV | cái (+4 đơn vị khác) | 268 | 185 | 32 | 2024–2026 |
| 38 | bơm tiêm 1ml | nhựa y tế việt nam | BTK1: ECO | cái (+3 đơn vị khác) | 267 | 223 | 30 | 2024–2026 |
| 39 | test nhanh chẩn đoán viêm gan c | intec product | ITP01102-DS50 | test (+1 đơn vị khác) | 266 | 207 | 34 | 2024–2026 |
| 40 | đo hoạt độ ggt (gama glutamyl transferase) | beckman coulter ireland | OSR6120 | hộp (+5 đơn vị khác) | 265 | 164 | 31 | 2024–2026 |
| 41 | chất chuẩn free t4 | beckman coulter | 33885 | hộp (+2 đơn vị khác) | 263 | 162 | 32 | 2024–2026 |
| 42 | vật liệu kiểm soát xét nghiệm nhóm ung thư | roche diagnostic | 11776452122 | hộp (+3 đơn vị khác) | 256 | 139 | 29 | 2024–2026 |
| 43 | hóa chất kiểm chứng mức 1 cho xét nghiệm ammonia, ethanol và | biosystems | 18063 | hộp (+3 đơn vị khác) | 253 | 165 | 33 | 2024–2026 |
| 44 | hóa chất kiểm chứng mức 2 cho xét nghiệm ammonia, ethanol và | biosystems | 18064 | hộp (+3 đơn vị khác) | 250 | 163 | 33 | 2024–2026 |
| 45 | kim châm cứu các số | suzhou medical appliance factory | Hwato | cái (+3 đơn vị khác) | 250 | 163 | 31 | 2024–2026 |
| 46 | định lượng afp | beckman coulter | 33210 | hộp (+1 đơn vị khác) | 249 | 149 | 31 | 2024–2026 |
| 47 | hóa chất hiệu chuẩn cho xét nghiệm ammonia, ethanol và co2 | biosystems | 18065 | hộp (+3 đơn vị khác) | 247 | 160 | 33 | 2024–2026 |
| 48 | que thử tồn dư peroxide | serim research | 5105 | test (+5 đơn vị khác) | 247 | 181 | 33 | 2024–2026 |
| 49 | bơm tiêm 1ml | nhựa y tế việt nam | BTK1: MPV | cái (+1 đơn vị khác) | 246 | 191 | 32 | 2024–2026 |
| 50 | đầu côn vàng | jiangsu huida medical instrument | HDTG02 | cái (+2 đơn vị khác) | 241 | 187 | 23 | 2024–2026 |

Phân bố theo năm đăng kết quả (toàn Silver, để thấy khoảng thời gian có dữ liệu định danh):

| năm | dòng | hãng accepted | %  | model present | %  | identified | %  |
|---|---|---|---|---|---|---|---|
| 2023 | 175.880 | 0 | 0.00% | 0 | 0.00% | 0 | 0.00% |
| 2024 | 296.215 | 160.984 | 54.35% | 166.280 | 56.13% | 154.513 | 52.16% |
| 2025 | 308.524 | 293.669 | 95.19% | 302.715 | 98.12% | 283.332 | 91.83% |
| 2026 | 221.087 | 210.945 | 95.41% | 218.529 | 98.84% | 205.013 | 92.73% |

### B1. 30 mặt hàng phổ biến nhất (theo `equipment_name` đã hạ chữ thường, gộp khoảng trắng; đúng chuỗi, chưa gộp biến thể)

Cột "key lớn nhất" là số dòng **toàn tập** của key lớn nhất trong mặt hàng (key có thể chứa cả dòng của tên thiết bị khác). "% dòng identified trong key ≥2 dòng" tính theo cỡ key toàn tập.

| mặt hàng | dòng | identified | % identified | manufacturer_key | comparison_key | dòng của key lớn nhất | % dòng identified trong key ≥2 dòng |
|---|---|---|---|---|---|---|---|
| gel siêu âm | 1.664 | 1.100 | 66.11% | 67 | 250 | 200 | 86.91% |
| dung dịch pha loãng | 1.071 | 692 | 64.61% | 91 | 352 | 146 | 84.39% |
| dung dịch rửa | 992 | 615 | 62.00% | 104 | 304 | 155 | 87.97% |
| dây truyền máu | 936 | 588 | 62.82% | 59 | 182 | 303 | 84.86% |
| trang thiết bị y tế | 889 | 420 | 47.24% | 59 | 420 | 175 | 94.05% |
| cồn 70 độ | 880 | 596 | 67.73% | 71 | 213 | 76 | 83.56% |
| dây truyền dịch | 817 | 504 | 61.69% | 65 | 197 | 127 | 84.13% |
| đầu côn vàng | 798 | 549 | 68.80% | 51 | 129 | 257 | 90.53% |
| túi đựng nước tiểu | 794 | 518 | 65.24% | 33 | 98 | 395 | 91.89% |
| đầu côn xanh | 724 | 487 | 67.27% | 49 | 120 | 257 | 89.12% |
| dây garo | 683 | 406 | 59.44% | 32 | 112 | 152 | 86.95% |
| dung dịch rửa máy | 669 | 389 | 58.15% | 98 | 249 | 175 | 85.60% |
| que thử đường huyết | 649 | 386 | 59.48% | 62 | 191 | 85 | 77.98% |
| dây nối bơm tiêm điện | 646 | 431 | 66.72% | 59 | 153 | 395 | 86.08% |
| bơm tiêm 5ml | 623 | 413 | 66.29% | 14 | 53 | 754 | 96.61% |
| khẩu trang y tế | 622 | 419 | 67.36% | 82 | 223 | 56 | 75.66% |
| giấy điện tim 6 cần | 611 | 377 | 61.70% | 29 | 160 | 60 | 78.51% |
| đè lưỡi gỗ | 601 | 399 | 66.39% | 29 | 98 | 282 | 89.47% |
| cồn 90 độ | 585 | 371 | 63.42% | 51 | 151 | 35 | 81.13% |
| lam kính | 585 | 388 | 66.32% | 38 | 154 | 90 | 84.79% |
| bơm tiêm 10ml | 580 | 371 | 63.97% | 16 | 53 | 754 | 96.77% |
| giấy in nhiệt | 574 | 326 | 56.79% | 45 | 179 | 54 | 72.39% |
| gel bôi trơn | 570 | 376 | 65.96% | 36 | 117 | 87 | 85.37% |
| cồn tuyệt đối | 569 | 366 | 64.32% | 46 | 153 | 28 | 77.87% |
| bộ nhuộm gram | 559 | 380 | 67.98% | 33 | 87 | 111 | 89.47% |
| kẹp rốn | 558 | 368 | 65.95% | 8 | 33 | 350 | 97.28% |
| ống nghiệm heparin | 554 | 365 | 65.88% | 22 | 82 | 261 | 91.78% |
| kim chích máu | 538 | 372 | 69.14% | 47 | 136 | 80 | 83.33% |
| bao cao su | 535 | 365 | 68.22% | 24 | 85 | 73 | 87.67% |
| dung dịch sát khuẩn tay nhanh | 515 | 361 | 70.10% | 42 | 174 | 48 | 78.39% |

### B2. 10 hãng lớn nhất trong 30 mặt hàng ở B1 (xếp theo số dòng identified thuộc 30 mặt hàng đó)

Mọi số liệu cột 3 trở đi tính trên **toàn bộ dòng identified của hãng**. Một `(hãng, model_loose)` chỉ có thể tách thành nhiều `comparison_key` theo `unit_compare` (hãng và `model_loose` đã nằm trong key). Hai cột "tách" phân loại các model có ≥2 key: `base_unit` (đơn vị gốc; NULL thay bằng `unit_compare`) giống hay khác nhau. Tách vì **model ghi khác** nằm ở B5 (cột cuối B2 là số hãng khác ratio ≥90 từ B4).

| manufacturer_key | dòng trong 30 mặt hàng | dòng identified | model_loose | comparison_key | key/model | model 1 key | model 2 key | model ≥3 key | % dòng trong model ≥2 key | model tách: cùng base_unit | model tách: khác base_unit | hãng khác ratio ≥90 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| nhựa y tế việt nam | 1.389 | 13.411 | 492 | 717 | 1.46 | 358 | 73 | 61 | 94.06% | 0 | 134 | 2 |
| merufa | 825 | 2.683 | 292 | 359 | 1.23 | 258 | 22 | 12 | 70.74% | 0 | 34 | 1 |
| tanaphar | 527 | 3.800 | 347 | 448 | 1.29 | 283 | 36 | 28 | 80.39% | 0 | 64 | 3 |
| jiangsu huida medical instrument | 504 | 1.378 | 113 | 147 | 1.30 | 95 | 8 | 10 | 86.07% | 0 | 18 | 13 |
| hóa chất và trang thiết bị y tế thuận phát | 346 | 972 | 147 | 234 | 1.59 | 89 | 39 | 19 | 82.20% | 5 | 53 | 11 |
| đầu tư y tế an phú | 311 | 1.879 | 187 | 264 | 1.41 | 127 | 50 | 10 | 90.21% | 0 | 60 | 2 |
| đất việt thành | 237 | 1.552 | 314 | 405 | 1.29 | 254 | 39 | 21 | 66.43% | 0 | 60 | 1 |
| thuận phát | 227 | 648 | 154 | 222 | 1.44 | 109 | 26 | 19 | 74.54% | 3 | 42 | 2 |
| ningbo greetmed medical instrument | 218 | 4.040 | 532 | 717 | 1.35 | 410 | 81 | 41 | 73.32% | 0 | 122 | 22 |
| tianjin grand paper industry | 210 | 1.548 | 450 | 502 | 1.12 | 405 | 38 | 7 | 27.52% | 0 | 45 | 9 |

#### 15 ví dụ cụ thể (model có ≥2 key; mỗi dòng là một `comparison_key`; raw = giá trị gốc phổ biến nhất của key đó)

| manufacturer_key | model_loose | unit_compare | base_unit | dòng | manufacturer_raw | model_raw | unit_raw |
|---|---|---|---|---|---|---|---|
| nhựa y tế việt nam | oddmpv | cái | cái | 560 | Công ty cổ phần Nhựa y tế Việt Nam  | ODD: MPV | Cái |
| nhựa y tế việt nam | oddmpv | sợi | sợi | 56 | Công ty CP Nhựa Y tế Việt Nam | ODD: MPV | Sợi |
| nhựa y tế việt nam | oddmpv | ống | ống | 4 | Công ty Cổ phần Nhựa Y tế Việt Nam  | ODD: MPV | Ống |
| nhựa y tế việt nam | oddmpv | bộ | bộ | 3 | Công ty cổ phần Nhựa y tế Việt Nam  | ODD: MPV | Bộ |
| nhựa y tế việt nam | oddmpv | gói | gói | 1 | Công ty CP Nhựa y tế Việt Nam | ODD: MPV | Gói |
| merufa | gsa3006 | can | can | 200 | Merufa | GSA-3006 | Can |
| merufa | gsa3006 | lít | ml | 129 | Merufa | GSA-3006 | Lít |
| merufa | gsa3006 | bình | bình | 26 | Merufa | GSA-3006 | Bình |
| merufa | gsa3006 | kg | g | 14 | Merufa | GSA-3006 | Kg |
| merufa | gsa3006 | can 5 lít | ml | 7 | Merufa | GSA-3006 | Can 5 lít |
| merufa | gsa3006 | thùng | thùng | 5 | Merufa | GSA-3006 | Thùng |
| merufa | gsa3006 | ml | ml | 3 | Công ty CP Merufa | GSA-3006 | ml |
| merufa | gsa3006 | hộp | hộp | 3 | Merufa | GSA-3006 | Hộp |
| merufa | gsa3006 | bình 5 lít | ml | 2 | Công ty CP Merufa | GSA-3006 | Bình / 5 lít |
| merufa | gsa3006 | chai | chai | 1 | Công Ty Cổ Phần Merufa | GSA-3006 | Chai |
| merufa | gsa3006 | thùng 5 lít | ml | 1 | Công ty Cổ phần MERUFA | GSA-3006 | Thùng 5 lít |
| tanaphar | đlgtnp | cái | cái | 282 | Tanaphar | ĐLG.TNP | Cái |
| tanaphar | đlgtnp | hộp | hộp | 49 | Tanaphar | ĐLG.TNP | Hộp |
| tanaphar | đlgtnp | que | que | 28 | Tanaphar | ĐLG.TNP | Que |
| tanaphar | đlgtnp | cây | cây | 20 | Tanaphar | ĐLG.TNP | Cây |
| tanaphar | đlgtnp | hộp 100 cái | cái | 1 | Công ty CP Tanaphar | ĐLG.TNP | Hộp/100 cái |
| tanaphar | đlgtnp | gói 1 cái | cái | 1 | Tanaphar | ĐLG.TNP | Gói/1 cái |
| tanaphar | đlgtnp | gói | gói | 1 | Tanaphar - Việt Nam | ĐLG.TNP | gói |
| jiangsu huida medical instrument | hdtg02 | cái | cái | 231 | Jiangsu Huida Medical Instruments C | HDTG02 | Cái |
| jiangsu huida medical instrument | hdtg02 | túi | túi | 9 | Jiangsu Huida Medical Instruments C | HDTG02 | Túi |
| jiangsu huida medical instrument | hdtg02 | gói | gói | 1 | Jiangsu Huida Medical Instrument Co | HDTG02 | Gói |
| hóa chất và trang thiết bị y tế thuận phát | ce70 | lít | ml | 49 | Công ty TNHH hóa chất và trang thiế | CE70° | Lít |
| hóa chất và trang thiết bị y tế thuận phát | ce70 | chai | chai | 25 | Công ty TNHH Hóa chất và Trang thiế | CE70° | Chai |
| hóa chất và trang thiết bị y tế thuận phát | ce70 | ml | ml | 6 | Công ty TNHH Hoá chất và Trang thiế | CE70° | ml |
| hóa chất và trang thiết bị y tế thuận phát | ce70 | chai 500 ml | ml | 2 | Công ty TNHH Hóa chất và Trang thiế | CE70° | Chai 500ml |
| đầu tư y tế an phú | apmgs1 | can | can | 142 | Công ty Cổ phần Đầu tư y tế An Phú | APM-GS1 | Can |
| đầu tư y tế an phú | apmgs1 | lít | ml | 72 | Công ty cổ phần đầu tư y tế An Phú | APM-GS1 | Lít |
| đầu tư y tế an phú | apmgs1 | ml | ml | 7 | Công ty cổ phần đầu tư y tế An Phú  | APM-GS1 | ml |
| đầu tư y tế an phú | apmgs1 | can 5 lít | ml | 4 | Công ty cổ phần đầu tư y tế AN PHÚ | APM-GS1 | Can 5L |
| đầu tư y tế an phú | apmgs1 | kg | g | 3 | Công ty cổ phần đầu tư y tế An Phú | APM-GS1 | Kg |
| đầu tư y tế an phú | apmgs1 | hộp | hộp | 1 | Công ty cổ phần đầu tư y tế An Phú | APM-GS1 | Hộp |
| đầu tư y tế an phú | apmgs1 | bình | bình | 1 | Công ty cổ phần Đầu tư Y tế An Phú | APM-GS1 | Bình |
| đất việt thành | dauconđvt | cái | cái | 123 | Công ty Cổ phần Đất Việt Thành | DAUCON_ĐVT | Cái |
| đất việt thành | dauconđvt | túi | túi | 4 | Đất Việt  Thành | DAUCON_ĐVT | Túi |
| đất việt thành | dauconđvt | ống | ống | 2 | Công ty Cổ phần Đất Việt Thành | DAUCON_ĐVT | Ống |
| đất việt thành | dauconđvt | gói | gói | 1 | Công ty Cổ phần Đất Việt Thành | DAUCON_ĐVT | gói |
| đất việt thành | dauconđvt | cây | cây | 1 | Đất Việt Thành | DAUCON_ĐVT | cây |
| thuận phát | javen | lít | ml | 48 | Thuận Phát | Javen | Lít |
| thuận phát | javen | ml | ml | 2 | Thuận Phát/ Việt Nam | Javen | ml |
| thuận phát | javen | kg | g | 2 | Thuận Phát | Javen | kg |
| thuận phát | javen | can | can | 1 | Thuận Phát | Javen | Can |
| thuận phát | javen | chai | chai | 1 | Thuận Phát | Javen | Chai |
| ningbo greetmed medical instrument | gt205413 | cái | cái | 257 | Ningbo Greetmed Medical Instruments | GT205-413 | Cái |
| ningbo greetmed medical instrument | gt205413 | gói | gói | 11 | Ningbo Greetmed Medical Instruments | GT205-413 | Gói |
| ningbo greetmed medical instrument | gt205413 | túi | túi | 3 | Ningbo Greetmed Medical Instruments | GT205-413 | túi |
| ningbo greetmed medical instrument | gt205413 | ống | ống | 2 | Ningbo Greetmed Medical Instruments | GT205-413 | Ống |
| ningbo greetmed medical instrument | gt205413 | hộp | hộp | 1 | Ningbo Greetmed Medical Instruments | GT205-413 | Hộp |
| tianjin grand paper industry | upp110s | cuộn | cuộn | 84 | Tianjin Grand Paper Industry Co., L | UPP-110S | Cuộn |
| tianjin grand paper industry | upp110s | hộp | hộp | 1 | Tianjin Grand Paper Industry Co., L | UPP-110S | Hộp |
| tianjin grand paper industry | upp110s | tập | tập | 1 | Tianjin Grand Paper Industry Co., L | UPP-110S | Tập |
| nhựa y tế việt nam | dhdeco | cái | cái | 358 | Công ty cổ phần Nhựa y tế Việt Nam  | DHD: ECO | Cái |
| nhựa y tế việt nam | dhdeco | sợi | sợi | 64 | Công ty cổ phần Nhựa y tế Việt Nam  | DHD: ECO | Sợi |
| nhựa y tế việt nam | dhdeco | bộ | bộ | 8 | Công ty cổ phần Nhựa y tế Việt Nam  | DHD: ECO | Bộ |
| nhựa y tế việt nam | dhdeco | ống | ống | 2 | Công ty cổ phần Nhựa y tế Việt Nam | DHD:ECO | Ống |
| nhựa y tế việt nam | dhdeco | dây | dây | 1 | Công ty CP Nhựa Y tế Việt Nam | DHD:ECO | Dây |
| nhựa y tế việt nam | dhdeco | m | m | 1 | Công ty cổ phần Nhựa y tế Việt Nam | DHD : ECO | mét |
| merufa | gpt | đôi | đôi | 373 | Merufa | GPT | Đôi |
| merufa | gpt | cái | cái | 1 | Merufa | GPT | cái |
| tanaphar | bt5vhk | cái | cái | 278 | Công ty cổ phần Tanaphar | BT5.VHK | Cái |
| tanaphar | bt5vhk | cây | cây | 5 | Công ty Cổ phần Tanaphar | BT5.VHK | Cây |
| tanaphar | bt5vhk | hộp | hộp | 4 | Tanaphar | BT5.VHK | Hộp |
| tanaphar | bt5vhk | ống | ống | 2 | Tanaphar | BT5.VHK | Ống |
| tanaphar | bt5vhk | hộp 100 cái | cái | 1 | Tanaphar | BT5.VHK | Hộp 100 cái |
| jiangsu huida medical instrument | hdtg03 | cái | cái | 224 | Jiangsu Huida Medical Instruments C | HDTG03 | Cái |
| jiangsu huida medical instrument | hdtg03 | túi | túi | 12 | Jiangsu Huida Medical Instruments C | HDTG03 | Túi |
| hóa chất và trang thiết bị y tế thuận phát | javen | lít | ml | 50 | Công ty TNHH Hóa chất và Trang thiế | Javen | Lít |
| hóa chất và trang thiết bị y tế thuận phát | javen | can | can | 2 | Công ty TNHH hóa chất và trang thiế | Javen | Can |
| hóa chất và trang thiết bị y tế thuận phát | javen | chai | chai | 1 | Công ty TNHH hóa chất và trang thiế | Javen | Chai |

### B3. Phân rã trên toàn tập identified: đổi định nghĩa khóa thì phân bố số dòng thay đổi thế nào

Tập: 642.858 dòng identified (cùng một tập cho mọi định nghĩa; đây là mô phỏng chỉ đọc, không thay `comparison_key` trong Silver). 0 dòng (0.00%) có `base_unit` NULL: ở K1 các dòng này dùng `unit_compare` thay thế (không gộp thêm). "Theo key" = thống kê trên danh sách các key; "theo dòng" = thống kê trên cỡ key của từng dòng (dòng nằm trong key cỡ bao nhiêu).

| định nghĩa khóa | số key | trung vị cỡ key | P90 cỡ key | trung vị theo dòng | P90 theo dòng | % dòng trong key ≥2 | ≥3 | ≥10 | ≥100 | % key chỉ 1 dòng | % key ≥2 dòng |
|---|---|---|---|---|---|---|---|---|---|---|---|
| K0 hiện tại: (hãng, model_loose, unit_compare) | 222.665 | 1 | 5 | 6 | 67 | 77.49% | 67.65% | 42.07% | 5.47% | 64.98% | 35.02% |
| K1: (hãng, model_loose, base_unit) [NULL -> unit_compare] | 220.770 | 1 | 5 | 6 | 67 | 77.76% | 67.99% | 42.40% | 5.56% | 64.77% | 35.23% |
| K2: (hãng, model_loose), bỏ đơn vị | 184.449 | 1 | 6 | 10 | 113 | 81.84% | 73.84% | 51.57% | 11.78% | 63.29% | 36.71% |

Phân bố % dòng theo cỡ key:

| định nghĩa khóa | key 1 dòng | key 2 dòng | key 3 dòng | key 4–9 | key 10–99 | key ≥100 |
|---|---|---|---|---|---|---|
| K0 hiện tại: (hãng, model_loose, unit_compare) | 22.51% | 9.85% | 6.21% | 19.36% | 36.60% | 5.47% |
| K1: (hãng, model_loose, base_unit) [NULL -> unit_compare] | 22.24% | 9.76% | 6.19% | 19.40% | 36.84% | 5.56% |
| K2: (hãng, model_loose), bỏ đơn vị | 18.16% | 8.00% | 5.15% | 17.12% | 39.78% | 11.78% |

### B4. Hãng: cặp `manufacturer_key` giống nhau nhưng chưa gộp

Phương pháp: `rapidfuzz.fuzz.ratio` (0–100) trên mọi cặp trong 21.431 `manufacturer_key` trạng thái `accepted` (đã qua alias duyệt nên mọi cặp ở đây **chưa** được gộp). Ngưỡng liệt kê ≥ 85. Số cặp: ≥85: 16.234; ≥90: 9.671; ≥95: 4.292; ≥98: 901. 50 cặp đầu xếp theo điểm giảm dần, hòa thì theo tổng số dòng giảm dần (500 cặp ở `B4_manufacturer_pairs_top.csv`). Chỉ xét cặp mà cả hai key dài ≤80 ký tự: có 43 cặp điểm ≥99 bị loại vì key dài hơn 80 ký tự (thực chất là chuỗi ghép nhiều công ty/cấu hình, không phải tên hãng), không liệt kê. Lưu ý: điểm cao không chứng minh cùng một hãng (vd tên hãng chỉ khác một ký tự nhưng là hai công ty).

| # | ratio | manufacturer_key A | dòng A | manufacturer_key B | dòng B |
|---|---|---|---|---|---|
| 1 | 99.37 | life technologie corporation also trading as invitrogen thermo fisher scientific | 11 | life technologie corporation also trading as invitrogen thermofisher scientific | 6 |
| 2 | 99.36 | fujifilm healthcare manufacturing corporation analytical system kashiwa factory | 40 | fujifilm heathcare manufacturing corporation analytical system kashiwa factory | 1 |
| 3 | 99.36 | bd biosciences pharmigen a unit of becton dickinson and company bd bioscienses | 3 | bd biosciences pharmingen a unit of becton dickinson and company bd bioscienses | 3 |
| 4 | 99.36 | medtronic puerto rico operations co villalba medtronic singapore operation pte | 2 | medtronic puerto rico operations co villalba medtronic singapore operations pte | 2 |
| 5 | 99.33 | johnson johnson do brasil indústria e comércio de produtos para saúde ltda | 122 | johnson johnson do brasil indústrial e comércio de produtos para saúde ltda | 2 |
| 6 | 99.33 | tturkuaz saglik hizmetleri medikal temizlik kimyasal urunler san ve tic a s | 1 | turkuaz saglik hizmetleri medikal temizlik kimyasal urunler san ve tic a s | 58 |
| 7 | 99.33 | turkuaz saglik hizmetleri medikal temizilik kimyasal urunler san ve tic a s | 1 | turkuaz saglik hizmetleri medikal temizlik kimyasal urunler san ve tic a s | 58 |
| 8 | 99.33 | turkuaz saglik hizmetleri medikal temizlik kimy asal urunler san ve tic a s | 1 | turkuaz saglik hizmetleri medikal temizlik kimyasal urunler san ve tic a s | 58 |
| 9 | 99.33 | kimball electronics poland sp z o o ba lan và siemens healthcare diagnostic | 1 | kimball electronics poland sp zo o ba lan và siemens healthcare diagnostic | 1 |
| 10 | 99.32 | turkuaz saglik hizmetleri medikal temizlik kimyasal urunler san ve tic a s | 58 | turkuaz saglik hizmetleri medikal temizlik kimyasal urunler san vetic a s | 7 |
| 11 | 99.31 | warsaw orthopedic inc also known as medtronic sofamor danek manufacturin | 6 | warsaw orthopedic inc also known as medtronic sofamor danek manufacturing | 377 |
| 12 | 99.3 | cn công ty cổ phần sản xuất kinh doanh sinh phẩm chuẩn đoán y tế việt mỹ | 7 | cn công ty cổ phần sản xuất kinh doanh sinh phẩm chẩn đoán y tế việt mỹ | 29 |
| 13 | 99.26 | plasti med plastik medikal ürünler sanayi ve ticaret limited şirket | 1 | plasti med plastik medikal ürünler sanayi ve ticaret limited şirketi | 228 |
| 14 | 99.26 | norm tibbi urunler ithalat ihracat sanayi ve ticaret limited sirket | 1 | norm tibbi urunler ithalat ihracat sanayi ve ticaret limited sirketi | 82 |
| 15 | 99.26 | altaylar medikal tibbi malz ins eks gida ith ihr san ve tic ltd sti | 8 | altaylar medikal tibbi malz ins teks gida ith ihr san ve tic ltd sti | 15 |
| 16 | 99.26 | altaylar medikal tibbi malz ins teks gida ith ihr san ve tic ltd sti | 15 | altaylar medikal tibbi malz ins teks gida ith ihr san vetic ltd sti | 4 |
| 17 | 99.26 | plexus manufacturing sdn bhd hoya corporation pentax miyagi factory | 7 | plexus manufacturing sdn bhd hoya corportation pentax miyagi factory | 1 |
| 18 | 99.26 | banda medical gmbh đức flex precision plastics solution switzerland | 4 | banda medical gmbh đức flex precision plastics solutions switzerland | 2 |
| 19 | 99.25 | geotek medikal ve saglik hizmetleri ticaret sana yi limited sirketi | 3 | geotek medikal ve saglik hizmetleri ticaret sanayi limited sirketi | 226 |
| 20 | 99.25 | ethicon endo surgery de c v planta ii npa de mexico s de r l de c v | 140 | ethicon endosurgery de c v planta ii npa de mexico s de r l de c v | 4 |
| 21 | 99.25 | npa de mexico s de r l de c v ethicon endo surgery de c v planta ii | 17 | npa de mexico s de r l de c v ethicon endo surgery dec v planta ii | 1 |
| 22 | 99.24 | geotek medikal ve saglik hizmetleri ticaret sanayi limited sirket | 6 | geotek medikal ve saglik hizmetleri ticaret sanayi limited sirketi | 226 |
| 23 | 99.24 | integra lifesciences corporation cho integra lifesciences ireland | 8 | intetgra lifesciences corporation cho integra lifesciences ireland | 1 |
| 24 | 99.22 | anadolu tip teknolojileri üretim pazarlama ith ihr tic ve san a ş | 1 | anadolu tip teknolojileri üretim pazarlama ith ihr tic ve san aş | 8 |
| 25 | 99.21 | hudson respiratory care tecate s de r l de c v teleflex medical | 4 | hundson respiratory care tecate s de r l de c v teleflex medical | 1 |
| 26 | 99.2 | konfort özel sağlik hizmetleri tibbi malzemeler san tic ltd şti | 2 | konfort özel sağlik hizmetleri tibbimalzemeler san tic ltd şti | 4 |
| 27 | 99.2 | tukuaz saglik hizmetleri medikal temizlik kimyasal urunler san | 1 | turkuaz saglik hizmetleri medikal temizlik kimyasal urunler san | 1 |
| 28 | 99.19 | fresenius medial care smad fresenius medical care deutschland | 11 | fresenius medical care smad fresenius medical care deutschland | 1 |
| 29 | 99.17 | egpyptian company for biotechnology s a e spectrum diagnostic | 4 | egyptian company for biotechnology s a e spectrum diagnostic | 1.664 |
| 30 | 99.17 | egryptian company for biotechnology s a e spectrum diagnostic | 4 | egyptian company for biotechnology s a e spectrum diagnostic | 1.664 |
| 31 | 99.17 | egyptian commpany for biotechnology s a e spectrum diagnostic | 4 | egyptian company for biotechnology s a e spectrum diagnostic | 1.664 |
| 32 | 99.17 | egyptian company for biotechnology s a e spectrium diagnostic | 4 | egyptian company for biotechnology s a e spectrum diagnostic | 1.664 |
| 33 | 99.16 | egyptian company for biotechnology s a e spectrum diagnostic | 1.664 | egytian company for biotechnology s a e spectrum diagnostic | 5 |
| 34 | 99.16 | egyptian company for biotechnology s a e spectrum diagnostic | 1.664 | egyptiancompany for biotechnology s a e spectrum diagnostic | 4 |
| 35 | 99.16 | fresenius medical care deutschland gmbh ober erlenbach plan | 2 | fresenius medical care deutschland gmbh ober erlenbach plant | 139 |
| 36 | 99.16 | fresenius medical care deutschland gmbh ober erlenbach plant | 139 | fresenius medical care deutschland gmbh obererlenbach plant | 2 |
| 37 | 99.16 | egyptia company for biotechnology s a e spectrum diagnotics | 4 | egyptian company for biotechnology s a e spectrum diagnotics | 7 |
| 38 | 99.16 | egyptiancompany for biotechnology s a e spectrum diagnostic | 4 | egyptianncompany for biotechnology s a e spectrum diagnostic | 4 |
| 39 | 99.16 | chi nhánh công ty cổ phần thương mại thiết bị y tế vĩnh phúc | 1 | chi nhánhcông ty cổ phần thương mại thiết bị y tế vĩnh phúc | 2 |
| 40 | 99.16 | anatolia tanı ve biyoteknoloji ürünleri ar ge san ve tic a ş | 1 | anatolia tanı ve biyoteknoloji ürünleri ar ge san ve tic aş | 1 |
| 41 | 99.15 | afp antiseptica forschungs und produktions gesellschaft mbh | 1 | afp antiseptica forschungs und produktionsgesellschaft mbh | 6 |
| 42 | 99.15 | fresenius medical care deutschland gmbh ober erlenbach plan | 2 | fresenius medical care deutschland gmbh obererlenbach plan | 4 |
| 43 | 99.15 | fresenius medical care deutschland gmbh obererlenbach plan | 4 | fresenius medical care deutschland gmbh obererlenbach plant | 2 |
| 44 | 99.15 | üzümcü tıbbi cihaz ve medikal gaz sistemleri san ve tic a ş | 4 | üzümcü tıbbi cihaz ve medikalgaz sistemleri san ve tic a ş | 2 |
| 45 | 99.15 | vivachek biotech hangzhou co ltd tiajin huahong technology | 2 | vivachek biotech hangzhou co ltd tianjin huahong technology | 1 |
| 46 | 99.15 | shanghai lange medtech tsunami medical s r l kibo biologics | 1 | shanghai langemedtech tsunami medical s r l kibo biologics | 1 |
| 47 | 99.13 | fujifilm healthcare manufacturing corporation sano office | 252 | fujifilm healthcare manufacturing corporation sano offices | 2 |
| 48 | 99.13 | nihon kohden tomioka corporation tomioka production center | 117 | nihon kohden tomiokacorporation tomioka production center | 1 |
| 49 | 99.13 | fresenius medical care deutschland gmbah schweinfurt plant | 1 | fresenius medical care deutschland gmbh schweinfurt plant | 114 |
| 50 | 99.13 | fresenius medical care deutschland gmbh schwein furt plant | 1 | fresenius medical care deutschland gmbh schweinfurt plant | 114 |

Số hãng nằm trong ít nhất một cặp ratio ≥90: 6.888/21.431 (32.14%); chiếm 390.667 dòng.

### B5. Model

#### B5a. Dòng identified có model dạng danh sách hoặc khoảng (heuristic trên cột `model`, chưa phải phân loại đã soát tay)

| dạng | số dòng identified | % identified |
|---|---|---|
| danh sách bằng dấu phẩy/chấm phẩy | 63.071 | 9.81% |
| có dấu / | 34.899 | 5.43% |
| nối bằng và, &, and, hoặc, or | 1.285 | 0.20% |
| khoảng số (a-b, a~b, số nhỏ ≤4 chữ số mỗi vế) | 42.211 | 6.57% |
| khoảng bằng chữ (từ … đến …) | 573 | 0.09% |
| **hợp nhóm: phẩy/chấm phẩy, và/&/or, khoảng số, khoảng chữ (không tính dấu /)** | 97.320 | 15.14% |

10 mẫu của nhóm hợp (chọn có định thức theo `md5(source_id)`):

| model | manufacturer_raw | equipment_name |
|---|---|---|
| 13-124 | Prime Tech Surgico | kéo phẫu thuật |
| GM-004-015 | Ningbo Great Mountain Medical  | dây nối bơm tiêm điện |
| MC-PP24111ZB;  MC-PP24111ZD;  MC-PP24131ZB;  MC-PP24131ZD; | Ashitaka Factory of Terumo Cor | vi ống thông can thiệp 2.0 - 2.4fr loại đồng trục  |
| 641000030; 641000035; 641000040; 641000045; 641000050; 641000055; 641000060; 641000065; 64 | Medtronic Sofamor Danek Manufa | nẹp dọc uốn sẵn qua da cột sống ngực lưng hợp kim  |
| SPAS1028S; SPAS1035S; SPAS1045S; SPAS1135S; SPAS1145S; SPAS1235S; SPAS1245S | Seplou, Inc. | vỏ đỡ niệu quản 2 kênh dùng cho tán sỏi ống mềm |
| ID-1-5 | Micro Therapeutics Inc dba EV3 | phụ kiện cắt cuộn nút mạch não |
| 34106PRO;  34108PRO;  34110PRO;  34112PRO;  34115PRO;  34118PRO | Endo-Flex GmbH | bóng nong thực quản |
| Ø18mm-180mm-0,8mm | Công ty TNHH SX Dụng cụ thủy t | ống thủy tinh 1,8 x 18 cm |
| 78-1-6 | Orthon Innovations | nẹp xương cẳng tay 6 lỗ |
| SPAS1035; SPAS1135; SPAS1235; SPAS1045; SPAS1145; SPAS1245 | Seplou, Inc. | vỏ đỡ niệu quản dùng cho ống kính soi mềm |

#### B5b. Model gần giống nhau trong cùng một hãng (khác `model_loose`, nên đang là key khác nhau)

Phương pháp: với mỗi `manufacturer_key`, so mọi cặp `model_loose` khác nhau bằng `fuzz.ratio` ≥ 88 (bỏ cặp có model ngắn hơn 4 ký tự). `model_loose` đã bỏ dấu cách, dấu câu nên các biến thể chỉ khác khoảng trắng/dấu gạch **không** còn xuất hiện ở đây. Hãng bỏ qua vì quá 8.000 model: 0.

- Tổng 51.398 cặp; model nằm trong ≥1 cặp: 43.018/184.449 (23.32%), chiếm 186.370 dòng identified (28.99%).
- Theo kiểu khác biệt: chỉ khác chữ số: 29.826; khác cả chữ và số: 7.827; tiền tố/hậu tố: 7.307; chỉ khác chữ cái: 6.438.
- Lưu ý: "chỉ khác chữ số" và hậu tố cỡ có thể là **sản phẩm khác thật** (kích thước, phiên bản), không nhất thiết là cùng sản phẩm viết khác.

20 ví dụ (tối đa 5 mỗi kiểu, chọn các cặp có số dòng của bên nhỏ hơn lớn nhất; 500 cặp ở `B5_model_pairs_top.csv`):

| kiểu | hãng | model_raw A (dòng) | model_raw B (dòng) | model_loose A | model_loose B | ratio |
|---|---|---|---|---|---|---|
| tiền tố/hậu tố | nihon kohden tomioka | T438 (162) | T438D (141) | t438 | t438d | 89 |
| tiền tố/hậu tố | nihon kohden tomioka | T438 (162) | T438H (115) | t438 | t438h | 89 |
| tiền tố/hậu tố | nihon kohden tomioka | T438 (162) | T438R (96) | t438 | t438r | 89 |
| tiền tố/hậu tố | nihon kohden tomioka | T496 (59) | T496D (105) | t496 | t496d | 89 |
| tiền tố/hậu tố | wellmed international industries | 1001 (150) | 1001S (42) | 1001 | 1001s | 89 |
| chỉ khác chữ số | nhựa y tế việt nam | BTK10: ECO (352) | BTK1: ECO (267) | btk10eco | btk1eco | 93 |
| chỉ khác chữ số | nhựa y tế việt nam | BTK10: MPV (314) | BTK1: MPV (246) | btk10mpv | btk1mpv | 93 |
| chỉ khác chữ số | instrumentation laboratory | 0009831700 (234) | 0009832700 (224) | 0009831700 | 0009832700 | 90 |
| chỉ khác chữ số | nhựa y tế việt nam | BTK50: MPV (222) | BTK5: MPV (345) | btk50mpv | btk5mpv | 93 |
| chỉ khác chữ số | nhựa y tế việt nam | BTK50: ECO (194) | BTK5: ECO (408) | btk50eco | btk5eco | 93 |
| chỉ khác chữ cái | nhà máy trang thiết bị y tế usm healthcare | IMA-35COTaaa (69) | IMA-35LOTaaa (86) | ima35cotaaa | ima35lotaaa | 91 |
| chỉ khác chữ cái | orion suture | 10E75DZ26 (60) | 10F75DZ26 (66) | 10e75dz26 | 10f75dz26 | 89 |
| chỉ khác chữ cái | nhà máy wembley medical | FEA-20750102 (54) | FEB-20750102 (67) | fea20750102 | feb20750102 | 91 |
| chỉ khác chữ cái | carestream health | DRYVIEW DVB+ (42) | DRYVIEW DVE (47) | dryviewdvb | dryviewdve | 90 |
| chỉ khác chữ cái | hoya lamphun ltd thái lan thiết kế và phát triển hoya medical | HOYA Vivinex iSert XC1 (68) | HOYA Vivinex iSert XY1 (42) | hoyavivinexisertxc1 | hoyavivinexisertxy1 | 95 |
| khác cả chữ và số | medica | EasyLyte K+ Electrode/2101 (39) | EasyLyte Na+ Electrode/2102 (39) | easylytekelectrode2101 | easylytenaelectrode2102 | 89 |
| khác cả chữ và số | medica | EasyLyte Cl- Electrode/2113 (34) | EasyLyte K+ Electrode/2101 (39) | easylyteclelectrode2113 | easylytekelectrode2101 | 89 |
| khác cả chữ và số | diagon | HEMOSTAT CONTROL PLASMA ABNORMAL/35002 (24) | HEMOSTAT CONTROL PLASMA NORMAL/35001 (23) | hemostatcontrolplasmaabnormal3 | hemostatcontrolplasmanormal350 | 94 |
| khác cả chữ và số | hỗ trợ và phát triển dịch vụ y tế việt nam | SDS - Protect life 2% (22) | SDS - Protect life S 4% (35) | sdsprotectlife2 | sdsprotectlifes4 | 90 |
| khác cả chữ và số | medica | EasyLyte Ca++ Electrode/2150 (19) | EasyLyte K+ Electrode/2101 (39) | easylytecaelectrode2150 | easylytekelectrode2101 | 89 |

#### B5c. Trong 10 hãng của B2: model có model gần giống (ratio ≥ 88) cùng hãng

| manufacturer_key | model_loose | model có hàng xóm gần giống | % |
|---|---|---|---|
| nhựa y tế việt nam | 492 | 174 | 35.37% |
| merufa | 292 | 135 | 46.23% |
| tanaphar | 347 | 142 | 40.92% |
| jiangsu huida medical instrument | 113 | 28 | 24.78% |
| hóa chất và trang thiết bị y tế thuận phát | 147 | 81 | 55.10% |
| đầu tư y tế an phú | 187 | 60 | 32.09% |
| đất việt thành | 314 | 65 | 20.70% |
| thuận phát | 154 | 57 | 37.01% |
| ningbo greetmed medical instrument | 532 | 115 | 21.62% |
| tianjin grand paper industry | 450 | 220 | 48.89% |

### B6. Key chỉ có 1 dòng: phần nào có dấu hiệu bị phân mảnh

Có 144.677 key (hãng, model_loose, unit_compare) chỉ 1 dòng (64.98% số key; 22.51% số dòng identified). Mỗi cột đếm độc lập (một key có thể thuộc nhiều nhóm); dấu hiệu chỉ là gợi ý, chưa chứng minh cùng sản phẩm:

| dấu hiệu của key 1 dòng | số key | % key 1 dòng |
|---|---|---|
| cùng (hãng, model_loose) còn xuất hiện với `unit_compare` khác (K2 sẽ gộp) | 27.942 | 19.31% |
| model dạng danh sách/khoảng (cùng heuristic B5a) | 32.320 | 22.34% |
| có model_loose khác gần giống (ratio ≥88) cùng hãng (B5b) | 31.864 | 22.02% |
| hãng có hãng khác gần giống ratio ≥90 (B4) | 67.444 | 46.62% |
| **không có dấu hiệu nào trong 4 nhóm trên** | 40.427 | 27.94% |

## Nhận xét tổng hợp (viết tay sau khi đọc các bảng trên; chỉ nêu điều số liệu cho thấy, không đề xuất sửa quy tắc)

### A. Phạm vi: có thuốc không?

**Không có thuốc theo nghĩa dược phẩm; chỉ lẫn một ít dòng ở ranh giới.**
- Crawler chỉ lấy `type = HANG_HOA`, `tab = THIET_BI_VAT_TU_Y_TE` (A1). Mã nguồn không chứng minh được tab này loại trừ hoàn toàn thuốc, nên kiểm bằng dữ liệu.
- Từ khóa dạng bào chế (viên nén, siro, thuốc tiêm...) khớp 680 dòng, thêm hàm lượng kèm dạng dùng: tổng 811/1.001.706 dòng (0,08%) (A2). Trong 20 mẫu, 19 là vật tư/hóa chất (viên nén **khử khuẩn**, dung dịch sát khuẩn/ngâm dụng cụ có "hoạt chất", dây nối truyền, dây dẫn phủ tungsten, bơm tiêm chống dính); 1 mẫu ở ranh giới ("kem bôi giảm đau thần kinh ngoại biên", Epitech).
- Chữ "thuốc" xuất hiện 8.487 dòng nhưng ở cụm như "kim lấy thuốc", "stent phủ thuốc", "tủ đựng thuốc" (thiết bị dùng với thuốc, không phải thuốc).
- Mã HS 3003/3004 (thuốc) có 1.372 dòng (0,14%); 12 mẫu là dịch lọc thận, bột NaHCO3 cho lọc máu, gel đắp vết thương, chất làm đầy khớp, dung dịch ngâm dụng cụ: chế phẩm đi kèm thiết bị/thủ thuật. Chương 30 còn lại chủ yếu 3005/3006 (băng gạc, chỉ khâu).
- Tên hoạt chất phổ biến (A3) khớp 5.465 dòng; 15/15 mẫu là bộ xét nghiệm, chất chuẩn, khoanh giấy kháng sinh đồ, bơm tiêm insulin.
- Giới hạn: kiểm bằng từ khóa và 15–20 mẫu mỗi nhóm, **không** phải soát toàn bộ; một thuốc ghi tên khác hẳn các từ khóa trên sẽ không bị bắt.

### B. Vì sao ít trùng — các con số chính

0. **Độ dày theo sản phẩm, toàn kỳ (B0).** Định nghĩa hiện tại: 222.665 sản phẩm; chỉ 10.784 sản phẩm (4,84%) có ≥10 lượt, chiếm 42,07% số dòng identified; ≥50 lượt: 1.023 sản phẩm (13,96% dòng); ≥100: 216 sản phẩm (5,47% dòng); ≥500: 3 sản phẩm (0,29% dòng). Gom theo (hãng, model_loose, base_unit) gần như không đổi (220.770 sản phẩm; ≥10: 10.848; ≥100: 221). Bỏ đơn vị (hãng, model_loose): 184.449 sản phẩm; ≥10: 11.478 (51,57% dòng); ≥50: 1.405 (21,71%); ≥100: 457 (11,78%); ≥500 vẫn 3. Top 50 khóa nhiều dòng nhất (định nghĩa hiện tại) có 184–754 dòng, 75–349 đơn vị mua, 12–34 tỉnh mới, đều xuất hiện suốt 2024–2026; 24/50 thuộc hãng "nhựa y tế việt nam", tổng 16 hãng. Tức là những khóa dày là sản phẩm tiêu hao bán rộng (bơm tiêm, kim, găng, ống thông, test nhanh), còn đa số sản phẩm chỉ có vài lượt.
   **Khoảng thời gian có dữ liệu định danh**: dòng identified chỉ bắt đầu từ 2024-01-17. Năm 2023 có 175.880 dòng (17,56% Silver) nhưng 0 dòng có hãng `accepted` và 0 dòng có model `present`; năm 2024: 52,16% dòng identified; 2025: 91,83%; 2026: 92,73%. Nghĩa là các dòng 2023 không bao giờ vào `comparison_key`, và "toàn kỳ" thực chất cho định danh là 2024-01-17 → 2026-10-17 (vì sao nguồn không có hãng/model năm 2023 chưa được kiểm trong báo cáo này).
1. **Con số "2–3 lần" khớp với trung bình, không phải trung vị.** 642.858 dòng identified / 222.665 key = 2,89 dòng/key. Nhưng phân bố lệch mạnh (B3, định nghĩa hiện tại): 64,98% số key chỉ có 1 dòng (144.677 key; chiếm 22,51% số dòng), trung vị cỡ key = 1, P90 = 5. Tính theo dòng thì khác: 77,49% dòng nằm trong key ≥2 dòng, 42,07% trong key ≥10, 5,47% trong key ≥100; dòng "điển hình" nằm trong key cỡ 6 (P90 theo dòng = 67).
2. **Mặt hàng phổ biến đã trùng khá nhiều** (B1): trong 30 mặt hàng phổ biến nhất, 72–97% dòng identified nằm trong key ≥2 dòng, key lớn nhất 28–754 dòng. Tỷ lệ identified của các mặt hàng này chỉ 47–70% (phần còn lại không có key).
3. **Đơn vị không phải nguyên nhân chính.** Bỏ hẳn đơn vị (K2) chỉ giảm số key từ 222.665 xuống 184.449 (−17,2%); key 1 dòng vẫn chiếm 63,29% số key; % dòng trong key ≥2 tăng từ 77,49% lên 81,84%. Đổi `unit_compare` thành `base_unit` (K1) gần như không đổi (220.770 key). Trong 10 hãng lớn (B2) mỗi model có 1,12–1,59 key; hầu hết model bị tách có `base_unit` **khác nhau** (cái/sợi/ống/bộ/gói; can/lít/kg), chỉ 8 model tách mà cùng `base_unit`.
4. **Key 1 dòng** (B6): 19,31% có cùng (hãng, model_loose) ở đơn vị khác (K2 sẽ gộp); 22,34% có model dạng danh sách/khoảng; 22,02% có model gần giống cùng hãng; 46,62% thuộc hãng có hãng khác tên gần giống (dấu hiệu lỏng); 27,94% không có dấu hiệu nào trong 4 nhóm đó. Các nhóm chồng lấn và chỉ là gợi ý.
5. **Hãng ghi khác** (B4): 21.431 `manufacturer_key` accepted; số cặp tên gần giống chưa gộp: 16.234 (ratio ≥85), 9.671 (≥90), 4.292 (≥95), 901 (≥98). Các cặp đầu bảng phần lớn là lỗi gõ một ký tự của cùng một tên (Turkuaz, Fujifilm Healthcare, Johnson & Johnson do Brasil, Warsaw Orthopedic, Plasti Med...; dòng ít hơn là bản gõ sai của tên có nhiều dòng). Cặp tên chỉ khác một ký tự nhưng là hai công ty khác vẫn có thể lẫn trong danh sách; các cặp có key dài >80 ký tự (chuỗi ghép nhiều công ty) bị loại khỏi bảng.
6. **Model ghi khác** (B5): 15,14% dòng identified có model dạng danh sách hoặc khoảng (heuristic; mẫu gồm dải mã `SPAS1028S; SPAS1035S; ...`, dải cỡ `Ø18mm-180mm-0,8mm`, nhưng cũng có mã thường chứa dấu gạch như `13-124` bị heuristic tính vào khoảng số, nên đây là cận trên). 23,32% model_loose (43.018/184.449; 28,99% số dòng identified) có model_loose khác gần giống cùng hãng; trong đó phần lớn chỉ khác chữ số (29.826 / 51.398 cặp) và ví dụ cho thấy nhiều cặp là **sản phẩm khác thật** (BTK1 / BTK10 / BTK5 / BTK50; T438 / T438D / T438H), không phải cùng sản phẩm viết khác. Số liệu không tách được phần "khác thật" và "cùng sản phẩm"; cần soát tay mẫu nếu muốn biết.

### Lưu ý về số liệu
- Số trong `docs/data_rules.md` ("identified 643.152; 238.761 `comparison_key`; 78.098 key ≥2 dòng") **không khớp** Silver run `20261031_222552_210629` đọc lại hôm nay (identified 642.858; 222.665 key; 35,02% key ≥2 dòng = 77.988 key). 222.665 trùng với số trong `docs/gold_design.md`. Chưa cập nhật `data_rules.md` (ngoài phạm vi nhiệm vụ chỉ đọc).
- B1 gộp theo đúng chuỗi `equipment_name` đã hạ chữ thường, nên "bơm tiêm 5ml" và "bơm tiêm 10ml" là hai mặt hàng; mặt hàng thực tế (ví dụ "bơm tiêm") nằm rải ở nhiều chuỗi.
- Mọi phép so sánh chuỗi dùng `rapidfuzz.fuzz.ratio`; chưa dùng so khớp theo token nên cặp bị đảo từ không được bắt.

