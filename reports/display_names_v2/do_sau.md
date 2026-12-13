# Tên hiển thị v2: đo SAU (06/12/2026)

Nguồn: Gold hiện hành (lượt tự động 06/12, Silver run `20261206_022532_261903`, dữ liệu đến 05/12/2026), đọc bằng PostgreSQL chỉ đọc vào `data/work_display_0612.duckdb` (`build_work.py`). Giá trị mới tính bằng `tinh_moi.py` (đúng hàm của `gold_load.py`). Số dòng = số dòng fact (1.037.255 dòng). Kiểu lỗi: `src/display_clean.py::error_kinds`, nhãn ở `config/display_labels.csv`. Mọi nhãn kiểu lỗi là nhận định của máy, chưa ai duyệt.

## Hãng (dim_hang.ten_hien_thi)

20.238 giá trị phân biệt. 699.993 dòng fact.

| Kiểu lỗi | Giá trị trước | Giá trị sau | Dòng trước | Dòng sau |
| --- | --- | --- | --- | --- |
| dau_dong | 364 | 0 | 595 | 0 |
| nhan | 1.794 | 0 | 3.363 | 0 |
| danh_sach | 237 | 17 | 577 | 19 |
| qua_dai | 2.526 | 0 | 7.439 | 0 |
| viet_hoa | 489 | 514 | 4.159 | 4.152 |
| giu_cho | 14 | 14 | 140 | 140 |
| khoang_trang | 0 | 0 | 0 | 0 |
| unicode_nfd | 79 | 0 | 170 | 0 |
| key_bi_cat | 192 | 192 | 11.025 | 11.025 |
| ten_con_cut | 42 | 42 | 1.379 | 1.379 |
| nhieu_hang | 242 | 242 | 714 | 714 |
| **có ít nhất một kiểu** | 3.771 | 955 | 23.866 | 15.964 |

Giá trị đổi tên hiển thị: **3.255** (16.08% giá trị. 9.801 dòng fact); trong đó **không thuộc kiểu lỗi nào ở bước 0**: **109** (0.54% giá trị).

Ví dụ `dau_dong` (10 giá trị nhiều dòng nhất; trước → sau):

- (29 dòng) `+ Hãng/Nước sản xuất: Fujifilm Material Manufacturing Co., LTD./ Nhật Bản. + Hãng/Nước chủ sở hữu: Fujifilm Corporation/ Nhật Bản.` → `Fujifilm Material Manufacturing`
- (18 dòng) `"1. Eppendorf AG, Germany/Eppendorf SE, Germany 2. Vela Operations Singapore Pte Ltd, Singapore"` → `Nhiều hãng: Eppendorf AG, Germany/Eppendorf SE, Germany…`
- (10 dòng) `- Máy chính: St. Jude Medical Cardiac Rhythm Management Division/ Abbott Medical - Dây điện cực: Abbott Medical - Dụng cụ mở đường (kim chọc…` → `St. Jude Medical Cardiac Rhythm Management Division`
- (9 dòng) `"August Reuchlen GmbH"` → `August Reuchlen`
- (9 dòng) `- Hãng sản xuất: Hitec Medical - Nước sản xuất:Trung Quốc - Hãng chủ sở hữu: Hitec Medical - Nước chủ sở hữu: Trung Quốc` → `Hitec Medical`
- (9 dòng) `- Tên nhà sản xuất: Công ty CP Nippon sanso Việt Nam/ Đóng bình tại Công ty CP thiết bị và khí công nghiệp Hà Nội.` → `Nippon sanso Việt Nam`
- (7 dòng) `+ Hãng/Nước sản xuất máy chính: FUJIFILM Healthcare Manufacturing Corporation Kashiwa Factory/Nhật Bản; + Hãng/Nước chủ sở hữu máy chính: FU…` → `FUJIFILM Healthcare Manufacturing Corporation Kashiwa…`
- (7 dòng) `- Hãng sản xuất: InTelos - Nước sản xuất: Hàn Quốc` → `InTelos`
- (6 dòng) `- Hãng sản xuất : Zhejiang Anji Saianfu Biotech - Nước sản xuất: Trung Quốc` → `Zhejiang Anji Saianfu Biotech`
- (6 dòng) `- Hãng sản xuất: SHANGHAI SK TRANSFORMER CO LTD - Hãng chủ sở hữu: GE` → `SHANGHAI SK TRANSFORMER`

Ví dụ `nhan` (10 giá trị nhiều dòng nhất; trước → sau):

- (100 dòng) `Xuất xứ: Việt Nam` → `Không rõ hãng`
- (67 dòng) `Cơ sở sản xuất: ArthroCare Corporation; Hãng sở hữu (Legal Manufacturer): Smith & Nephew, Inc. Endoscopy` → `ArthroCare`
- (58 dòng) `Nhà máy sản xuất theo hợp đồng: Fisher Diagnostics Hãng chủ sở hữu: Siemens` → `Fisher Diagnostics`
- (36 dòng) `Cơ sở sản xuất: ArthroCare Corporation Hãng sản xuất (Legal Manufacturer): Smith & Nephew, Inc. Endoscopy` → `ArthroCare`
- (36 dòng) `máy chính: BTL Industries JSC` → `BTL Industries JSC`
- (29 dòng) `+ Hãng/Nước sản xuất: Fujifilm Material Manufacturing Co., LTD./ Nhật Bản. + Hãng/Nước chủ sở hữu: Fujifilm Corporation/ Nhật Bản.` → `Fujifilm Material Manufacturing`
- (26 dòng) `Hsx: Baxter Healthcare S.A Csh: Baxter Healthcare SA/ Thụy Sỹ` → `Baxter Healthcare`
- (24 dòng) `Hãng cung cấp: Siemens` → `Siemens`
- (22 dòng) `Tên nhà sản xuất/xuất xứ: Dragon Medical Co., Ltd/Trung Quốc; Chủ sở hữu: Suzhou Ireland Medical Equipment Co., Ltd./Trung Quốc` → `Dragon Medical Co., Ltd/Trung Quốc`
- (21 dòng) `B. Braun Medical (Suzhou) Co., Ltd., No. 128 Changyang Street, Suzhou Industry Park, 215024 Suzhou, Trung Quốc Hãng chủ sở hữu: AESCULAP AG,…` → `B. Braun Medical (Suzhou) Co., Ltd., No. 128 Changyang…`

Ví dụ `danh_sach` (10 giá trị nhiều dòng nhất; trước → sau):

- (73 dòng) `1. Warsaw Orthopedic, Inc. (also known as Medtronic Sofamor Danek Manufacturing) 2. Medtronic Medical Costa Rica S.R.L.` → `Nhiều hãng: Warsaw Orthopedic, Inc. (also known as…`
- (42 dòng) `1. Medtronic Sofamor Danek Manufacturing 2. Medtronic Medical Costa Rica S.R.L.` → `Nhiều hãng: Medtronic Sofamor Danek Manufacturing…`
- (35 dòng) `1. Medtronic Puerto Rico Operations, Co. 2. Medtronic Medical Costa Rica S.R.L.` → `Nhiều hãng: Medtronic Puerto Rico Operations, Medtronic…`
- (30 dòng) `1. Becton Dickinson and Company (BD), BD Diagnostic Systems 2. Becton, Dickinson and Company` → `Nhiều hãng: Becton Dickinson and Company (BD), BD…`
- (30 dòng) `1. Microgenics Corporation, Mỹ 2. Microgenics Corporation, Mỹ 3. Microgenics Corporation, Mỹ` → `Nhiều hãng: Microgenics`
- (23 dòng) `1. Becton Dickinson Caribe, Ltd. 2. Becton, Dickinson and Company (BD) Integrated Diagnostic Solutions BACTEC Tuas` → `Nhiều hãng: Becton Dickinson Caribe, Becton, Dickinson and…`
- (13 dòng) `1. Hart Biologicals Ltd 2. Pentapharm AG` → `Nhiều hãng: Hart Biologicals, Pentapharm`
- (12 dòng) `1. Becton Dickinson Hungary Kft. 2. BD Biosciences-Pharmigen (a unit of Becton, Dickinson and Company, BD Bioscienses)` → `Nhiều hãng: Becton Dickinson Hungary, BD…`
- (8 dòng) `1. Bien Air Surgery SA 2. Gebr. Brasseler GmbH & Co. KG` → `Nhiều hãng: Bien Air Surgery, Gebr. Brasseler`
- (6 dòng) `1. Smith & Nephew Inc., Endoscopy Division; 2. ArthroCare Corporation` → `Nhiều hãng: Smith & Nephew Inc., Endoscopy Division…`

Ví dụ `qua_dai` (10 giá trị nhiều dòng nhất; trước → sau):

- (549 dòng) `Dialab Produktion und Vertrieb von chemisch-technischen Produkten und Laborinstrumenten Gesellschaft m.b.H. (tên viết tắt DIALAB hoặc DIALAB…` → `Dialab Produktion und Vertrieb von chemisch-technischen…`
- (526 dòng) `Warsaw Orthopedic, Inc. (also known as Medtronic Sofamor Danek Manufacturing)` → `Warsaw Orthopedic, Inc. (also known as Medtronic Sofamor…`
- (284 dòng) `Sanatmetal Orthopaedic & Traumatologic Equipment Manufacturer` → `Sanatmetal Orthopaedic & Traumatologic Equipment…`
- (170 dòng) `Flex Precision Plastics Solutions (Switzerland) AG, Switzerland` → `Flex Precision Plastics Solutions (Switzerland) AG…`
- (115 dòng) `FEG Textiltechnik Forschungs - und Entwicklungsgesellschaft mbH` → `FEG Textiltechnik Forschungs - und Entwicklungsgesellschaft…`
- (107 dòng) `Dược Hậu Giang - Chi nhánh nhà máy dược phẩm DHG tại Hậu Giang` → `Dược Hậu Giang - Chi nhánh nhà máy dược phẩm DHG tại Hậu…`
- (101 dòng) `Warsaw Orthopedic, Inc. (also known as Medtronic Sofamor Danek Manufacturing)` → `Nhiều hãng: Warsaw Orthopedic, Inc. (also known as…`
- (96 dòng) `Gambro Kathetertechnik Hechingen Zweigniederlassung der Gambro Dialysatoren` → `Gambro Kathetertechnik Hechingen Zweigniederlassung der…`
- (80 dòng) `Kngmed Medikal Elektronik Saglik Hizmetleri Ve Kimyasal Maddeler Ithalat Ve Ihracat` → `Kngmed Medikal Elektronik Saglik Hizmetleri Ve Kimyasal…`
- (73 dòng) `1. Warsaw Orthopedic, Inc. (also known as Medtronic Sofamor Danek Manufacturing) 2. Medtronic Medical Costa Rica S.R.L.` → `Nhiều hãng: Warsaw Orthopedic, Inc. (also known as…`

Ví dụ `viet_hoa` (10 giá trị nhiều dòng nhất; trước → sau):

- (539 dòng) `BILIMSEL TIBBI URUNLER PAZ` → `BILIMSEL TIBBI URUNLER PAZ`
- (433 dòng) `ZEPF MEDICAL INSTRUMENTS` → `ZEPF MEDICAL INSTRUMENTS`
- (233 dòng) `XINHUA SURGICAL INSTRUMENT` → `XINHUA SURGICAL INSTRUMENT`
- (211 dòng) `LABORATOIRE AGUETTANT` → `LABORATOIRE AGUETTANT`
- (145 dòng) `VIVACHEK BIOTECH (HANGZHOU)` → `VIVACHEK BIOTECH (HANGZHOU)`
- (110 dòng) `TIPMED TIBBI MEDIKAL ÜRÜNLER` → `TIPMED TIBBI MEDIKAL ÜRÜNLER`
- (108 dòng) `BEYA MEDİKAL İTH. İHR` → `BEYA MEDİKAL İTH. İHR`
- (88 dòng) `HANGZHOU NANYU MEDICAL INSTRUMENT` → `HANGZHOU NANYU MEDICAL INSTRUMENT`
- (74 dòng) `MỘT THÀNH VIÊN AN PHÚC GIA LAI` → `MỘT THÀNH VIÊN AN PHÚC GIA LAI`
- (70 dòng) `DONGGUAN ZSR BIOMEDICAL TECHNOLOGY` → `DONGGUAN ZSR BIOMEDICAL TECHNOLOGY`

Ví dụ `giu_cho` (10 giá trị nhiều dòng nhất; trước → sau):

- (59 dòng) `Không có` → `Không có`
- (29 dòng) `Cung cấp khi giao hàng` → `Cung cấp khi giao hàng`
- (14 dòng) `2024` → `2024`
- (12 dòng) `2026` → `2026`
- (11 dòng) `2025` → `2025`
- (5 dòng) `Không` → `Không`
- (3 dòng) `100` → `100`
- (1 dòng) `10` → `10`
- (1 dòng) `1500` → `1500`
- (1 dòng) `200` → `200`

Ví dụ `unicode_nfd` (10 giá trị nhiều dòng nhất; trước → sau):

- (21 dòng) `Sản Xuất - Thương Mại – Thun Băng Y Tế Minh Quang` → `Sản Xuất - Thương Mại – Thun Băng Y Tế Minh Quang`
- (15 dòng) `SX-TM Inox Không Gian Việt` → `SX-TM Inox Không Gian Việt`
- (15 dòng) `Sản xuất & Thương Mại Phan Mười- Việt Nam` → `Sản xuất & Thương Mại Phan Mười- Việt Nam`
- (9 dòng) `Khánh Hội` → `Khánh Hội`
- (8 dòng) `Viện điện tử-Viện khoa học và công nghệ quân sự/Bộ Quốc Phòng` → `Viện điện tử-Viện khoa học và công nghệ quân sự/Bộ Quốc…`
- (7 dòng) `VIS - Việt Nam` → `VIS - Việt Nam`
- (4 dòng) `B.Braun Medical Industrié` → `B.Braun Medical Industrié`
- (4 dòng) `Cổ Phần Đầu Tư Phát Triển Công Nghệ Và Xây Lắp K&N` → `Đầu Tư Phát Triển Công Nghệ Và Xây Lắp K&N`
- (4 dòng) `Cổ phần sản xuất và thương mại xuất nhập khẩu Hoàn Long` → `Sản xuất và thương mại xuất nhập khẩu Hoàn Long`
- (3 dòng) `Các nhà sản xuất trong nước` → `Các nhà sản xuất trong nước`

Ví dụ `key_bi_cat` (10 giá trị nhiều dòng nhất; trước → sau):

- (6417 dòng) `Mindray` → `Mindray`
- (2083 dòng) `Ningbo Great Mountain Medical Instruments` → `Ningbo Great Mountain Medical Instruments`
- (785 dòng) `Jiangsu Ideal Medical Science & Technology` → `Jiangsu Ideal Medical Science & Technology`
- (197 dòng) `Suzhou Coming Chengye Medical Technology` → `Suzhou Coming Chengye Medical Technology`
- (173 dòng) `Medprin Regenerative Medical Technologies` → `Medprin Regenerative Medical Technologies`
- (145 dòng) `Beijing Chunlizhengda Medical Instruments` → `Beijing Chunlizhengda Medical Instruments`
- (100 dòng) `Cardinal Health Mexico 244 S de RL de CV` → `Cardinal Health Mexico 244 S de RL de CV`
- (73 dòng) `Yancheng Yaohua Glass Instrument Factory` → `Yancheng Yaohua Glass Instrument Factory`
- (59 dòng) `Anhui Tianrun Medical Packaging Materials` → `Anhui Tianrun Medical Packaging Materials`
- (59 dòng) `Toyobo Co., Ltd. Tsuruga Biochemicals Plant` → `Toyobo Co., Ltd. Tsuruga Biochemicals Plant`

Ví dụ `ten_con_cut` (10 giá trị nhiều dòng nhất; trước → sau):

- (785 dòng) `Jiangsu Ideal Medical Science & Technology` → `Jiangsu Ideal Medical Science & Technology`
- (197 dòng) `Suzhou Coming Chengye Medical Technology` → `Suzhou Coming Chengye Medical Technology`
- (73 dòng) `Yancheng Yaohua Glass Instrument Factory` → `Yancheng Yaohua Glass Instrument Factory`
- (59 dòng) `Toyobo Co., Ltd. Tsuruga Biochemicals Plant` → `Toyobo Co., Ltd. Tsuruga Biochemicals Plant`
- (48 dòng) `Wujiang City Cloud&Dragon Medical Device` → `Wujiang City Cloud&Dragon Medical Device`
- (42 dòng) `Suzhou Sunan Zimmered Medical Instrument` → `Suzhou Sunan Zimmered Medical Instrument`
- (27 dòng) `Egyptian Company for Biotechnology (S.A.E)` → `Egyptian Company for Biotechnology (S.A.E)`
- (22 dòng) `Nanyang Dazzle Digital Printing Material` → `Nanyang Dazzle Digital Printing Material`
- (21 dòng) `Tecres S.p.A và Shanghai Kinetic Medical` → `Tecres S.p.A và Shanghai Kinetic Medical`
- (19 dòng) `Guangzhou Mingyitu Electronic Technology` → `Guangzhou Mingyitu Electronic Technology`

Ví dụ `nhieu_hang` (10 giá trị nhiều dòng nhất; trước → sau):

- (101 dòng) `Warsaw Orthopedic, Inc. (also known as Medtronic Sofamor Danek Manufacturing)` → `Nhiều hãng: Warsaw Orthopedic, Inc. (also known as…`
- (73 dòng) `1. Warsaw Orthopedic, Inc. (also known as Medtronic Sofamor Danek Manufacturing) 2. Medtronic Medical Costa Rica S.R.L.` → `Nhiều hãng: Warsaw Orthopedic, Inc. (also known as…`
- (42 dòng) `1. Medtronic Sofamor Danek Manufacturing 2. Medtronic Medical Costa Rica S.R.L.` → `Nhiều hãng: Medtronic Sofamor Danek Manufacturing…`
- (35 dòng) `1. Medtronic Puerto Rico Operations, Co. 2. Medtronic Medical Costa Rica S.R.L.` → `Nhiều hãng: Medtronic Puerto Rico Operations, Medtronic…`
- (30 dòng) `1. Becton Dickinson and Company (BD), BD Diagnostic Systems 2. Becton, Dickinson and Company` → `Nhiều hãng: Becton Dickinson and Company (BD), BD…`
- (30 dòng) `1. Microgenics Corporation, Mỹ 2. Microgenics Corporation, Mỹ 3. Microgenics Corporation, Mỹ` → `Nhiều hãng: Microgenics`
- (23 dòng) `1. Becton Dickinson Caribe, Ltd. 2. Becton, Dickinson and Company (BD) Integrated Diagnostic Solutions BACTEC Tuas` → `Nhiều hãng: Becton Dickinson Caribe, Becton, Dickinson and…`
- (18 dòng) `"1. Eppendorf AG, Germany/Eppendorf SE, Germany 2. Vela Operations Singapore Pte Ltd, Singapore"` → `Nhiều hãng: Eppendorf AG, Germany/Eppendorf SE, Germany…`
- (16 dòng) `1, Mani Hanoi` → `Nhiều hãng: Mani Hanoi, Mani`
- (13 dòng) `1. Hart Biologicals Ltd 2. Pentapharm AG` → `Nhiều hãng: Hart Biologicals, Pentapharm`

## Model (Power BI hiện model_goc; mới: model_hien_thi)

213.367 giá trị phân biệt. 675.570 dòng fact.

| Kiểu lỗi | Giá trị trước | Giá trị sau | Dòng trước | Dòng sau |
| --- | --- | --- | --- | --- |
| dau_dong | 3.935 | 0 | 5.636 | 0 |
| nhan | 10.195 | 0 | 12.790 | 0 |
| danh_sach | 40.413 | 54 | 82.094 | 61 |
| qua_dai | 31.386 | 0 | 59.516 | 0 |
| viet_hoa | 20.172 | 6.067 | 43.778 | 13.393 |
| giu_cho | 322 | 323 | 605 | 606 |
| khoang_trang | 22.491 | 0 | 37.282 | 0 |
| unicode_nfd | 342 | 0 | 429 | 0 |
| nhieu_ma | 32.765 | 32.761 | 70.965 | 70.958 |
| mo_ta | 21.272 | 21.272 | 31.281 | 31.281 |
| **có ít nhất một kiểu** | 67.720 | 57.085 | 128.248 | 111.477 |

Giá trị đổi tên hiển thị: **55.252** (25.90% giá trị. 104.556 dòng fact); trong đó **không thuộc kiểu lỗi nào ở bước 0**: **132** (0.06% giá trị).

Ví dụ `dau_dong` (10 giá trị nhiều dòng nhất; trước → sau):

- (19 dòng) ` 2586xxxx ` → `2586xxxx`
- (16 dòng) `"BNKCB.xx.x⏎BNKCB.xx.xx⏎BNKCB.xx.xxx"⏎` → `BNKCB.xx.x, BNKCB.xx.xx, BNKCB.xx.xxx`
- (16 dòng) `"OH4⏎OH5⏎OH6"⏎` → `OH4 (+2 mã)`
- (15 dòng) ` 028010xx ` → `028010xx`
- (12 dòng) `⏎260835xxx⏎⏎` → `260835xxx`
- (12 dòng) `"P1004001⏎Disposable Hypodermic Needle"` → `P1004001, Disposable Hypodermic Needle`
- (11 dòng) ` 022006xx ` → `022006xx`
- (11 dòng) ` 303x3xxx/ 800400xx ` → `303x3xxx/ 800400xx`
- (11 dòng) `"BNBT.10.xx.x⏎BNBT.10.xx.xx⏎BNBT.10.xx.xxx"⏎` → `BNBT.10.xx.x (+2 mã)`
- (10 dòng) `⏎Chủng loại : GPT⏎` → `GPT`

Ví dụ `nhan` (10 giá trị nhiều dòng nhất; trước → sau):

- (30 dòng) `Bộ gồm 3 mã: 1. Ký mã hiệu: OPRO-101 2. Ký mã hiệu: OPRO-202 3. Ký mã hiệu: OPRO-303` → `Bộ gồm 3, 1., OPRO-101 2., OPRO-202 3.…`
- (17 dòng) `REF: PV-5201SUTS` → `PV-5201SUTS`
- (16 dòng) `HumaClot Pro - Wash Solution (code: 15800/20)/15800/20` → `HumaClot Pro - Wash Solution…`
- (15 dòng) `Model: Locking Bone Screws⏎T500935010, T500935012, T500935014, T500935016, T500935018, T500935020, T500935022, T500935024, T500935026, T5009…` → `T500935010 (+26 mã)`
- (14 dòng) `HumaClot Pro - Cleaner (code: 15800/30)/15800/30` → `HumaClot Pro - Cleaner…`
- (13 dòng) `Chủng loại : DI - HL` → `DI - HL`
- (13 dòng) `Chủng loại: Dengue NS1 Antigen Rapid⏎test/ Mã sản phẩm: GS110405C25` → `Dengue NS1 Antigen Rapid (+1 mã)`
- (13 dòng) `Chủng loại: Germisep` → `Germisep`
- (12 dòng) `REF: FA XXXX-XXXX` → `FA XXXX-XXXX`
- (12 dòng) `Vít 3.5: 1322140xx (xx = 10; 12; 14; 16; 18; 20; 22; 24; 26; 28; 30; 32; 34; 35; 36; 38; 40; 42; 44; 45; 46; 48; 50; 55; 60; 65; 70; 75; 80;…` → `12 (+36 mã)`

Ví dụ `danh_sach` (10 giá trị nhiều dòng nhất; trước → sau):

- (209 dòng) `DTOSS: ECO⏎DTOTE: ECO⏎DTONL: ECO` → `DTOSS: ECO, DTOTE: ECO, DTONL: ECO`
- (183 dòng) `DTOSS: MPV⏎DTOTE: MPV⏎DTONL: MPV` → `DTOSS: MPV, DTOTE: MPV, DTONL: MPV`
- (153 dòng) `ST002:MPV; ST008:MPV; ST014:MPV` → `ST002:MPV (+2 mã)`
- (136 dòng) `RQ9140A,⏎RQ9140B,⏎RQ9140C,⏎RQ9140D` → `RQ9140A (+3 mã)`
- (115 dòng) `610132; 610133` → `610132 (+1 mã)`
- (88 dòng) `750.333812;750.333814;750.333816;750.333818;750.333820;750.333822;750.333824;750.333826;750.333828;750.333830;750.333832;750.333834;750.3338…` → `750.333812 (+26 mã)`
- (87 dòng) `RQ9140A, RQ9140B, RQ9140C, RQ9140D` → `RQ9140A (+3 mã)`
- (85 dòng) `Size 10, 11, 12, 15, 20, 21, 22` → `Size 10 (+6 mã)`
- (77 dòng) `110, 120` → `110 (+1 mã)`
- (74 dòng) `560, 570` → `560 (+1 mã)`

Ví dụ `qua_dai` (10 giá trị nhiều dòng nhất; trước → sau):

- (132 dòng) `17812/ 17814/ 17816/ 17818/ 17820/ 17822/ 17824/ 17826/ 17828/ 17830/ 17832/ 17834/ 17836/ 17838/ 17840/ 17842/ 17844/ 17846/ 17848/ 17850/ …` → `17812/ 17814/ 17816/ 17818/ 17820…`
- (130 dòng) `18012/ 18014/ 18016/ 18018/ 18020/ 18022/ 18024/ 18026/ 18028/ 18030/ 18032/ 18034/ 18036/ 18038/ 18040/ 18042/ 18044/ 18046/ 18048/ 18050/ …` → `18012/ 18014/ 18016/ 18018/ 18020…`
- (90 dòng) `18218/ 18220/ 18222/ 18224/ 18226/ 18228/ 18230/ 18232/ 18234/ 18236/ 18238/ 18240/ 18242/ 18244/ 18246/ 18248/ 18250/ 18252/ 18254/ 18256/ …` → `18218/ 18220/ 18222/ 18224/ 18226…`
- (90 dòng) `18418/ 18420/ 18422/ 18424/ 18426/ 18428/ 18430/ 18432/ 18434/ 18436/ 18438/ 18440/ 18442/ 18444/ 18446/ 18448/ 18450/ 18452/ 18454/ 18456/ …` → `18418/ 18420/ 18422/ 18424/ 18426…`
- (88 dòng) `750.333812;750.333814;750.333816;750.333818;750.333820;750.333822;750.333824;750.333826;750.333828;750.333830;750.333832;750.333834;750.3338…` → `750.333812 (+26 mã)`
- (79 dòng) `T50022706-> T50022730 T55903510YN-> T55903570YN T55904514YN-> T55904570YN` → `T50022706-> T50022730 T55903510YN->…`
- (74 dòng) `RS*A40G07SQ; RS*A40K10SQ; RS*A50G07SQ; RS*A50K10SQ; RS*A60G07SQ; RS*A60K10SQ; RS*A70K10SQ; RS*A80K10SQ` → `RS*A40G07SQ (+7 mã)`
- (72 dòng) `750.344012; 750.344014; 750.344016; 750.344018; 750.344020; 750.344022; 750.344024; 750.344026; 750.344028; 750.344030; 750.344032; 750.3440…` → `750.344012 (+27 mã)`
- (69 dòng) `750.346012;750.346014;750.346016;750.346018;750.346020;750.346022;750.346024;750.346026;750.346028;750.346030;750.346032;750.346034;750.3460…` → `750.346012 (+35 mã)`
- (66 dòng) `750.356030;750.356032;750.356034;750.356036;750.356038;750.356040;750.356042;750.356044;750.356045;750.356046;750.356048;750.356050;750.3560…` → `750.356030 (+23 mã)`

Ví dụ `viet_hoa` (10 giá trị nhiều dòng nhất; trước → sau):

- (209 dòng) `DTOSS: ECO⏎DTOTE: ECO⏎DTONL: ECO` → `DTOSS: ECO, DTOTE: ECO, DTONL: ECO`
- (183 dòng) `DTOSS: MPV⏎DTOTE: MPV⏎DTONL: MPV` → `DTOSS: MPV, DTOTE: MPV, DTONL: MPV`
- (153 dòng) `ST002:MPV; ST008:MPV; ST014:MPV` → `ST002:MPV (+2 mã)`
- (136 dòng) `RQ9140A,⏎RQ9140B,⏎RQ9140C,⏎RQ9140D` → `RQ9140A (+3 mã)`
- (104 dòng) `KT18G: MPV KT20G: MPV KT23G: MPV` → `KT18G: MPV KT20G: MPV KT23G: MPV`
- (87 dòng) `RQ9140A, RQ9140B, RQ9140C, RQ9140D` → `RQ9140A (+3 mã)`
- (84 dòng) `MD-U55 (MOP/COD/HER/THC/AMP)` → `MD-U55 (MOP/COD/HER/THC/AMP)`
- (79 dòng) `T50022706-> T50022730 T55903510YN-> T55903570YN T55904514YN-> T55904570YN` → `T50022706-> T50022730 T55903510YN->…`
- (77 dòng) `KBN01: MPV KBN02: MPV` → `KBN01: MPV KBN02: MPV`
- (75 dòng) `BAIN-A.V.F-002/BAIN-A.V.F-006` → `BAIN-A.V.F-002/BAIN-A.V.F-006`

Ví dụ `giu_cho` (10 giá trị nhiều dòng nhất; trước → sau):

- (29 dòng) `Không có code` → `Không có code`
- (21 dòng) `Không có mã` → `Không có mã`
- (20 dòng) `Cung cấp khi giao hàng` → `Cung cấp khi giao hàng`
- (12 dòng) `Không` → `Không`
- (10 dòng) `Không` → `Không`
- (10 dòng) `không có mã` → `không có mã`
- (10 dòng) `không có mã` → `không có mã`
- (10 dòng) `không có mã` → `không có mã`
- (9 dòng) `Theo quy định của NSX` → `Theo quy định của NSX`
- (8 dòng) `Không có code` → `Không có code`

Ví dụ `khoang_trang` (10 giá trị nhiều dòng nhất; trước → sau):

- (209 dòng) `DTOSS: ECO⏎DTOTE: ECO⏎DTONL: ECO` → `DTOSS: ECO, DTOTE: ECO, DTONL: ECO`
- (183 dòng) `DTOSS: MPV⏎DTOTE: MPV⏎DTONL: MPV` → `DTOSS: MPV, DTOTE: MPV, DTONL: MPV`
- (136 dòng) `RQ9140A,⏎RQ9140B,⏎RQ9140C,⏎RQ9140D` → `RQ9140A (+3 mã)`
- (58 dòng) `K-2-1-10, K-2-1-1.2, ⏎K-2-1-1.5, K-2-1-1.8, ⏎K-2-1-2.0, K-2-1-2.5,⏎K-2-1-3.0` → `K-2-1-10 (+6 mã)`
- (57 dòng) `DC2V001⏎DC2V103⏎DC2V305` → `DC2V001 (+2 mã)`
- (53 dòng) `BNBT.1.26.12⏎` → `BNBT.1.26.12`
- (49 dòng) `DR0507-M-01C⏎DR0710-M-01C` → `DR0507-M-01C (+1 mã)`
- (48 dòng) `105-5095-000;⏎105-5096-000` → `105-5095-000 (+1 mã)`
- (47 dòng) `617-104-1, 617-154-1, 617-204-1,⏎620-104-1, 620-154-1, 620-204-1,⏎622-104-1, 622-154-1, 622-204-1,⏎625-104-1, 625-154-1, 625-204-1,⏎627-104-…` → `617-104-1 (+23 mã)`
- (45 dòng) `BNBT.20.xx.xxx/ BNBT.20.xx.xx/ BNBT.20.xx.x⏎` → `BNBT.20.xx.xxx/ BNBT.20.xx.xx…`

Ví dụ `unicode_nfd` (10 giá trị nhiều dòng nhất; trước → sau):

- (6 dòng) `Ethanol 90 - 96 Độ` → `Ethanol 90 - 96 Độ`
- (6 dòng) `TE-SS730⏎Mã sản phẩm: TE*SS730N03` → `TE-SS730 (+1 mã)`
- (5 dòng) `Bông y tế không thấm nước loại 1` → `Bông y tế không thấm nước loại 1`
- (5 dòng) `Chủng loại: EJ-3: Code: J2900C` → `EJ-3:, J2900C`
- (5 dòng) `Model TE-SS730⏎Mã sản phẩm: TE*SS730N03⏎` → `Model TE-SS730 (+1 mã)`
- (5 dòng) `Vật tư y tế tiêu hao` → `Vật tư y tế tiêu hao`
- (4 dòng) `Cồn 90 - 96 Độ` → `Cồn 90 - 96 Độ`
- (3 dòng) `Chủng loại: BD-1; Code: J0200E` → `BD-1 (+1 mã)`
- (3 dòng) `Filter lọc khuẩn 3 chức năng` → `Filter lọc khuẩn 3 chức năng`
- (3 dòng) `Giấy in kết quả siêu âm đen trắng UPP-110S` → `Giấy in kết quả siêu âm đen trắng…`

Ví dụ `nhieu_ma` (10 giá trị nhiều dòng nhất; trước → sau):

- (153 dòng) `ST002:MPV; ST008:MPV; ST014:MPV` → `ST002:MPV (+2 mã)`
- (136 dòng) `RQ9140A,⏎RQ9140B,⏎RQ9140C,⏎RQ9140D` → `RQ9140A (+3 mã)`
- (115 dòng) `610132; 610133` → `610132 (+1 mã)`
- (88 dòng) `750.333812;750.333814;750.333816;750.333818;750.333820;750.333822;750.333824;750.333826;750.333828;750.333830;750.333832;750.333834;750.3338…` → `750.333812 (+26 mã)`
- (87 dòng) `RQ9140A, RQ9140B, RQ9140C, RQ9140D` → `RQ9140A (+3 mã)`
- (85 dòng) `Size 10, 11, 12, 15, 20, 21, 22` → `Size 10 (+6 mã)`
- (77 dòng) `110, 120` → `110 (+1 mã)`
- (74 dòng) `560, 570` → `560 (+1 mã)`
- (74 dòng) `RS*A40G07SQ; RS*A40K10SQ; RS*A50G07SQ; RS*A50K10SQ; RS*A60G07SQ; RS*A60K10SQ; RS*A70K10SQ; RS*A80K10SQ` → `RS*A40G07SQ (+7 mã)`
- (72 dòng) `750.344012; 750.344014; 750.344016; 750.344018; 750.344020; 750.344022; 750.344024; 750.344026; 750.344028; 750.344030; 750.344032; 750.3440…` → `750.344012 (+27 mã)`

Ví dụ `mo_ta` (10 giá trị nhiều dòng nhất; trước → sau):

- (87 dòng) `Cồn 70%` → `Cồn 70%`
- (52 dòng) `Acid Citric` → `Acid Citric`
- (50 dòng) `Ethanol 70° (Cồn 70°)` → `Ethanol 70° (Cồn 70°)`
- (44 dòng) `Nước cất 2 lần` → `Nước cất 2 lần`
- (38 dòng) `Cồn 90%` → `Cồn 90%`
- (37 dòng) `Túi camera` → `Túi camera`
- (36 dòng) `Cồn 70°` → `Cồn 70°`
- (35 dòng) `Băng cuộn y tế 10cm x 5m` → `Băng cuộn y tế 10cm x 5m`
- (35 dòng) `Cồn 70 độ` → `Cồn 70 độ`
- (34 dòng) `Cồn tuyệt đối` → `Cồn tuyệt đối`

## Tên sản phẩm (dim_san_pham.ten_hien_thi)

213.367 giá trị phân biệt. 675.570 dòng fact.

| Kiểu lỗi | Giá trị trước | Giá trị sau | Dòng trước | Dòng sau |
| --- | --- | --- | --- | --- |
| dau_dong | 0 | 0 | 0 | 0 |
| nhan | 0 | 0 | 0 | 0 |
| danh_sach | 92 | 68 | 224 | 137 |
| qua_dai | 3.677 | 0 | 10.688 | 0 |
| viet_hoa | 483 | 483 | 1.008 | 1.008 |
| giu_cho | 1 | 1 | 2 | 2 |
| khoang_trang | 0 | 0 | 0 | 0 |
| unicode_nfd | 4.196 | 0 | 11.410 | 0 |
| **có ít nhất một kiểu** | 8.058 | 551 | 21.979 | 1.144 |

Giá trị đổi tên hiển thị: **7.545** (3.54% giá trị. 20.897 dòng fact); trong đó **không thuộc kiểu lỗi nào ở bước 0**: **5** (0.00% giá trị).

Ví dụ `danh_sach` (10 giá trị nhiều dòng nhất; trước → sau):

- (18 dòng) `Vật liệu cầm máu dạng bông nhiều lớp kích thước 5,1 cm x 10,2 cm, chất liệu sợi rayon cellulose hoặc tương đương` → `Vật liệu cầm máu dạng bông nhiều lớp kích thước 5,1 cm x 10,2 cm, chất liệu sợi rayon cellulose…`
- (15 dòng) `Vật liệu sử dụng trong điều trị tổn thương bằng phương pháp hút áp lực âm, bằng Polyurethane dạng tổ ong, dây dẫn có lỗ thông khí, (10 - 15)…` → `Vật liệu sử dụng trong điều trị tổn thương bằng phương pháp hút áp lực âm, bằng Polyurethane dạng…`
- (11 dòng) `Hoá chất chuẩn xét nghiệm miễn dịch vi hạt hoá phát quang để phát hiện định tính đồng thời kháng nguyên HIV p24 và các kháng thể kháng virus…` → `Hoá chất chuẩn xét nghiệm miễn dịch vi hạt hoá phát quang để phát hiện định tính đồng thời kháng…`
- (11 dòng) `Hoá chất chứng xét nghiệm miễn dịch vi hạt hoá phát quang để phát hiện định tính đồng thời kháng nguyên HIV p24 và các kháng thể kháng virus…` → `Hoá chất chứng xét nghiệm miễn dịch vi hạt hoá phát quang để phát hiện định tính đồng thời kháng…`
- (9 dòng) `Hóa chất nội kiểm xét nghiệm miễn dịch cao cấp mức 1 dùng cho Máy phân tích miễn dịch tự động Access 2 Beckman Coulter` → `Hóa chất nội kiểm xét nghiệm miễn dịch cao cấp mức 1 dùng cho Máy phân tích miễn dịch tự động…`
- (7 dòng) `Bộ chất thử đường huyết nhanh tại giường bệnh (que thử mang thuốc phản ứng + kim lấy máu chuyên dụng tách rời, dùng 1 lần). Đo được 2 loại m…` → `Bộ chất thử đường huyết nhanh tại giường bệnh (que thử mang thuốc phản ứng + kim lấy máu chuyên…`
- (7 dòng) `Chỉ phẫu thuật tự tiêu số 1 dùng trong khâu cơ, polyglycolic acid 90%, 2 chất phủ, kháng khuẩn` → `Chỉ phẫu thuật tự tiêu số 1 dùng trong khâu cơ, polyglycolic acid 90%, 2 chất phủ, kháng khuẩn`
- (7 dòng) `Hóa chất xét nghiệm miễn dịch vi hạt hóa phát quang (CMIA) sử dụng để xét nghiệm định tính phát hiện đồng thời kháng nguyên HIV p24 và các k…` → `Hóa chất xét nghiệm miễn dịch vi hạt hóa phát quang (CMIA) sử dụng để xét nghiệm định tính phát…`
- (6 dòng) `Dây thở dùng 1 lần 2 bẫy nước` → `Dây thở dùng 1 lần 2 bẫy nước`
- (5 dòng) `Huyết thanh kiểm tra mức 1 và 2 của HbA1c` → `Huyết thanh kiểm tra mức 1 và 2 của HbA1c`

Ví dụ `qua_dai` (10 giá trị nhiều dòng nhất; trước → sau):

- (125 dòng) `Vật liệu kiểm soát các xét nghiệm định lượng AFP, CA 125, CA 15-3, CA 19-9, CA 72-4, CEA, CYFRA 21-1, Ferritin, PSA, HCG, NSE` → `Vật liệu kiểm soát các xét nghiệm định lượng AFP, CA 125, CA 15-3, CA 19-9, CA 72-4, CEA, CYFRA…`
- (89 dòng) `Hóa chất dùng để xét nghiệm định lượng Fibrinogen, theo phương pháp Clauss trên máy phân tích đông máu` → `Hóa chất dùng để xét nghiệm định lượng Fibrinogen, theo phương pháp Clauss trên máy phân tích đông…`
- (73 dòng) `Chất hiệu chuẩn xét nghiệm định lượng apolipoprotein A-1, apolipoprotein B, HDL-Cholesterol, LDL-Cholesterol` → `Chất hiệu chuẩn xét nghiệm định lượng apolipoprotein A-1, apolipoprotein B, HDL-Cholesterol…`
- (70 dòng) `Vật liệu kiểm soát các xét nghiệm định lượng Vitamin B12, Ferritin, Folate, βCTx, Osteocalcin, PTH, P1NP, Vitamin D, Calcitonin` → `Vật liệu kiểm soát các xét nghiệm định lượng Vitamin B12, Ferritin, Folate, βCTx, Osteocalcin, PTH…`
- (69 dòng) `Hóa chất dùng để xét nghiệm định lượng Fibrinogen, theo phương pháp Clauss trên máy phân tích đông máu` → `Hóa chất dùng để xét nghiệm định lượng Fibrinogen, theo phương pháp Clauss trên máy phân tích đông…`
- (69 dòng) `Vật liệu kiểm soát các xét nghiệm định lượng Vitamin B12, Ferritin, Folate, βCTx, Osteocalcin, PTH, P1NP, Vitamin D, Calcitonin` → `Vật liệu kiểm soát các xét nghiệm định lượng Vitamin B12, Ferritin, Folate, βCTx, Osteocalcin, PTH…`
- (68 dòng) `Thuốc thử xét nghiệm định lượng aspartate aminotransferase (AST) trong huyết thanh và huyết tương người` → `Thuốc thử xét nghiệm định lượng aspartate aminotransferase (AST) trong huyết thanh và huyết tương…`
- (67 dòng) `Thuốc thử xét nghiệm định lượng alanine aminotransferase (ALT) trong huyết thanh và huyết tương người` → `Thuốc thử xét nghiệm định lượng alanine aminotransferase (ALT) trong huyết thanh và huyết tương…`
- (57 dòng) `Chất kiểm chứng cho các xét nghiệm miễn dịch mức 2 (có giá trị cho cả các xét nghiệm chỉ tố khối u và TgAb, TPO Ab)` → `Chất kiểm chứng cho các xét nghiệm miễn dịch mức 2 (có giá trị cho cả các xét nghiệm chỉ tố khối u…`
- (55 dòng) `Chất kiểm chứng cho các xét nghiệm miễn dịch mức 2 (có giá trị cho cả các xét nghiệm chỉ tố khối u và TgAb, TPO Ab)` → `Chất kiểm chứng cho các xét nghiệm miễn dịch mức 2 (có giá trị cho cả các xét nghiệm chỉ tố khối u…`

Ví dụ `viet_hoa` (10 giá trị nhiều dòng nhất; trước → sau):

- (38 dòng) `GĂNG TAY CAO SU Y TẾ 240 mm` → `GĂNG TAY CAO SU Y TẾ 240 mm`
- (26 dòng) `DIRECT HDL CHOLESTEROL` → `DIRECT HDL CHOLESTEROL`
- (23 dòng) `BRAIN HEART INFUSION BROTH` → `BRAIN HEART INFUSION BROTH`
- (20 dòng) `BIOCHEMISTRY CONTROL SERUM (Human) I` → `BIOCHEMISTRY CONTROL SERUM (Human) I`
- (20 dòng) `BIOCHEMISTRY CONTROL SERUM (Human) II` → `BIOCHEMISTRY CONTROL SERUM (Human) II`
- (20 dòng) `CLINICAL CHEMISTRY CALIBRATION SERUM LEVEL 3` → `CLINICAL CHEMISTRY CALIBRATION SERUM LEVEL 3`
- (17 dòng) `PATHOLOGICAL CONTROL AMMONIA / ETHANOL/CO2 1 X 10ML` → `PATHOLOGICAL CONTROL AMMONIA / ETHANOL/CO2 1 X 10ML`
- (13 dòng) `HbA1c DIRECT CALIBRATION SET IMT` → `HbA1c DIRECT CALIBRATION SET IMT`
- (11 dòng) `GENERAL CHEMISTRY CONTROL LEVEL1` → `GENERAL CHEMISTRY CONTROL LEVEL1`
- (11 dòng) `MÁY THEO DÕI BỆNH NHÂN` → `MÁY THEO DÕI BỆNH NHÂN`

Ví dụ `giu_cho` (10 giá trị nhiều dòng nhất; trước → sau):

- (2 dòng) `NA` → `NA`

Ví dụ `unicode_nfd` (10 giá trị nhiều dòng nhất; trước → sau):

- (70 dòng) `Hóa chất xét nghiệm Uric Acid sử dụng cho máy xét nghiệm sinh hoá tự động` → `Hóa chất xét nghiệm Uric Acid sử dụng cho máy xét nghiệm sinh hoá tự động`
- (53 dòng) `Vít khóa 4.0 các cỡ` → `Vít khóa 4.0 các cỡ`
- (49 dòng) `Chỉ không tan tổng hợp Nylon số 2/0, kim tam giác. dài 26mm` → `Chỉ không tan tổng hợp Nylon số 2/0, kim tam giác. dài 26mm`
- (46 dòng) `Thủy tinh thể nhân tạo mềm kéo dài tiêu cự` → `Thủy tinh thể nhân tạo mềm kéo dài tiêu cự`
- (44 dòng) `Chỉ khâu liền kim tiêu tổng hợp đa sợi Polyglatin 910 số 4/0` → `Chỉ khâu liền kim tiêu tổng hợp đa sợi Polyglatin 910 số 4/0`
- (43 dòng) `Dung dịch rửa cho kim hút mẫu mức 1` → `Dung dịch rửa cho kim hút mẫu mức 1`
- (41 dòng) `Chỉ tiêu tổng hợp sợi bện số 1` → `Chỉ tiêu tổng hợp sợi bện số 1`
- (41 dòng) `Chỉ tiêu đa sợi polyglactin 910, số 5/0, dài 75cm, kim tròn đầu tròn, dài 17mm, độ cong của kim 1/2 đường tròn` → `Chỉ tiêu đa sợi polyglactin 910, số 5/0, dài 75cm, kim tròn đầu tròn, dài 17mm, độ cong của kim 1/2…`
- (39 dòng) `Đầu cone 300µL phù hợp cho máy Elisa tự động` → `Đầu cone 300µL phù hợp cho máy Elisa tự động`
- (36 dòng) `Bộ cố định ngoài qua gối` → `Bộ cố định ngoài qua gối`

