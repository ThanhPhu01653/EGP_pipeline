# Lỗi tên gốc: đo TRƯỚC trên dữ liệu đóng băng 11/12/2026 (do_lai_1112_d.py)

Nguồn: Silver `20261213_022504_307584` + Gold đóng băng (`20261213_021701`) đọc bằng PostgreSQL chỉ đọc vào `data/work_display_1112.duckdb`. TRƯỚC = tên theo luật cũ (ten_cu của tinh_moi.py) và model gốc; SAU = tên mới tính bằng đúng hàm của `gold_load.py`, đã đối chiếu với Gold. Số dòng = số dòng fact (1.041.138). Kiểu lỗi: `src/display_clean.py::error_kinds`. Nhãn kiểu lỗi là nhận định của máy, chưa ai duyệt.

## Hãng (dim_hang.ten_hien_thi)

20.318 giá trị phân biệt. 703.764 dòng fact.

| Kiểu lỗi | Số giá trị | % giá trị | Số dòng fact | % dòng |
| --- | --- | --- | --- | --- |
| dau_dong | 365 | 1.80% | 594 | 0.08% |
| nhan | 1.801 | 8.86% | 3.376 | 0.48% |
| danh_sach | 238 | 1.17% | 581 | 0.08% |
| qua_dai | 2.545 | 12.53% | 7.501 | 1.07% |
| viet_hoa | 494 | 2.43% | 4.176 | 0.59% |
| giu_cho | 14 | 0.07% | 140 | 0.02% |
| khoang_trang | 0 | 0.00% | 0 | 0.00% |
| unicode_nfd | 79 | 0.39% | 169 | 0.02% |
| key_bi_cat | 192 | 0.94% | 11.117 | 1.58% |
| ten_con_cut | 42 | 0.21% | 1.412 | 0.20% |
| nhieu_hang | 243 | 1.20% | 718 | 0.10% |
| **có ít nhất một kiểu** | 3.797 | 18.69% | 24.043 | 3.42% |

Ví dụ `dau_dong` (10 giá trị nhiều dòng nhất; trước):

- (29 dòng) `+ Hãng/Nước sản xuất: Fujifilm Material Manufacturing Co., LTD./ Nhật Bản. + Hãng/Nước chủ sở hữu: Fujifilm Corporation/ Nhật Bản.`
- (18 dòng) `"1. Eppendorf AG, Germany/Eppendorf SE, Germany 2. Vela Operations Singapore Pte Ltd, Singapore"`
- (10 dòng) `- Máy chính: St. Jude Medical Cardiac Rhythm Management Division/ Abbott Medical - Dây điện cực: Abbott Medical - Dụng cụ mở đường (kim chọc…`
- (9 dòng) `"August Reuchlen GmbH"`
- (9 dòng) `- Hãng sản xuất: Hitec Medical - Nước sản xuất:Trung Quốc - Hãng chủ sở hữu: Hitec Medical - Nước chủ sở hữu: Trung Quốc`
- (9 dòng) `- Tên nhà sản xuất: Công ty CP Nippon sanso Việt Nam/ Đóng bình tại Công ty CP thiết bị và khí công nghiệp Hà Nội.`
- (7 dòng) `+ Hãng/Nước sản xuất máy chính: FUJIFILM Healthcare Manufacturing Corporation Kashiwa Factory/Nhật Bản; + Hãng/Nước chủ sở hữu máy chính: FU…`
- (7 dòng) `- Hãng sản xuất: InTelos - Nước sản xuất: Hàn Quốc`
- (6 dòng) `- Hãng sản xuất : Zhejiang Anji Saianfu Biotech - Nước sản xuất: Trung Quốc`
- (6 dòng) `- Hãng sản xuất: SHANGHAI SK TRANSFORMER CO LTD - Hãng chủ sở hữu: GE`

Ví dụ `nhan` (10 giá trị nhiều dòng nhất; trước):

- (100 dòng) `Xuất xứ: Việt Nam`
- (67 dòng) `Cơ sở sản xuất: ArthroCare Corporation; Hãng sở hữu (Legal Manufacturer): Smith & Nephew, Inc. Endoscopy`
- (58 dòng) `Nhà máy sản xuất theo hợp đồng: Fisher Diagnostics Hãng chủ sở hữu: Siemens`
- (36 dòng) `Cơ sở sản xuất: ArthroCare Corporation Hãng sản xuất (Legal Manufacturer): Smith & Nephew, Inc. Endoscopy`
- (36 dòng) `máy chính: BTL Industries JSC`
- (29 dòng) `+ Hãng/Nước sản xuất: Fujifilm Material Manufacturing Co., LTD./ Nhật Bản. + Hãng/Nước chủ sở hữu: Fujifilm Corporation/ Nhật Bản.`
- (28 dòng) `Hãng cung cấp: Siemens`
- (26 dòng) `Hsx: Baxter Healthcare S.A Csh: Baxter Healthcare SA/ Thụy Sỹ`
- (22 dòng) `Tên nhà sản xuất/xuất xứ: Dragon Medical Co., Ltd/Trung Quốc; Chủ sở hữu: Suzhou Ireland Medical Equipment Co., Ltd./Trung Quốc`
- (21 dòng) `B. Braun Medical (Suzhou) Co., Ltd., No. 128 Changyang Street, Suzhou Industry Park, 215024 Suzhou, Trung Quốc Hãng chủ sở hữu: AESCULAP AG,…`

Ví dụ `danh_sach` (10 giá trị nhiều dòng nhất; trước):

- (75 dòng) `1. Warsaw Orthopedic, Inc. (also known as Medtronic Sofamor Danek Manufacturing) 2. Medtronic Medical Costa Rica S.R.L.`
- (42 dòng) `1. Medtronic Sofamor Danek Manufacturing 2. Medtronic Medical Costa Rica S.R.L.`
- (35 dòng) `1. Medtronic Puerto Rico Operations, Co. 2. Medtronic Medical Costa Rica S.R.L.`
- (30 dòng) `1. Becton Dickinson and Company (BD), BD Diagnostic Systems 2. Becton, Dickinson and Company`
- (30 dòng) `1. Microgenics Corporation, Mỹ 2. Microgenics Corporation, Mỹ 3. Microgenics Corporation, Mỹ`
- (23 dòng) `1. Becton Dickinson Caribe, Ltd. 2. Becton, Dickinson and Company (BD) Integrated Diagnostic Solutions BACTEC Tuas`
- (13 dòng) `1. Hart Biologicals Ltd 2. Pentapharm AG`
- (12 dòng) `1. Becton Dickinson Hungary Kft. 2. BD Biosciences-Pharmigen (a unit of Becton, Dickinson and Company, BD Bioscienses)`
- (8 dòng) `1. Bien Air Surgery SA 2. Gebr. Brasseler GmbH & Co. KG`
- (6 dòng) `1. Smith & Nephew Inc., Endoscopy Division; 2. ArthroCare Corporation`

Ví dụ `qua_dai` (10 giá trị nhiều dòng nhất; trước):

- (550 dòng) `Dialab Produktion und Vertrieb von chemisch-technischen Produkten und Laborinstrumenten Gesellschaft m.b.H. (tên viết tắt DIALAB hoặc DIALAB…`
- (528 dòng) `Warsaw Orthopedic, Inc. (also known as Medtronic Sofamor Danek Manufacturing)`
- (286 dòng) `Sanatmetal Orthopaedic & Traumatologic Equipment Manufacturer`
- (170 dòng) `Flex Precision Plastics Solutions (Switzerland) AG, Switzerland`
- (120 dòng) `FEG Textiltechnik Forschungs - und Entwicklungsgesellschaft mbH`
- (107 dòng) `Dược Hậu Giang - Chi nhánh nhà máy dược phẩm DHG tại Hậu Giang`
- (101 dòng) `Warsaw Orthopedic, Inc. (also known as Medtronic Sofamor Danek Manufacturing)`
- (96 dòng) `Gambro Kathetertechnik Hechingen Zweigniederlassung der Gambro Dialysatoren`
- (81 dòng) `Kngmed Medikal Elektronik Saglik Hizmetleri Ve Kimyasal Maddeler Ithalat Ve Ihracat`
- (75 dòng) `1. Warsaw Orthopedic, Inc. (also known as Medtronic Sofamor Danek Manufacturing) 2. Medtronic Medical Costa Rica S.R.L.`

Ví dụ `viet_hoa` (10 giá trị nhiều dòng nhất; trước):

- (539 dòng) `BILIMSEL TIBBI URUNLER PAZ`
- (433 dòng) `ZEPF MEDICAL INSTRUMENTS`
- (233 dòng) `XINHUA SURGICAL INSTRUMENT`
- (211 dòng) `LABORATOIRE AGUETTANT`
- (145 dòng) `VIVACHEK BIOTECH (HANGZHOU)`
- (110 dòng) `TIPMED TIBBI MEDIKAL ÜRÜNLER`
- (109 dòng) `BEYA MEDİKAL İTH. İHR`
- (88 dòng) `HANGZHOU NANYU MEDICAL INSTRUMENT`
- (74 dòng) `MỘT THÀNH VIÊN AN PHÚC GIA LAI`
- (70 dòng) `DONGGUAN ZSR BIOMEDICAL TECHNOLOGY`

Ví dụ `giu_cho` (10 giá trị nhiều dòng nhất; trước):

- (59 dòng) `Không có`
- (29 dòng) `Cung cấp khi giao hàng`
- (14 dòng) `2024`
- (12 dòng) `2026`
- (11 dòng) `2025`
- (5 dòng) `Không`
- (3 dòng) `100`
- (1 dòng) `10`
- (1 dòng) `1500`
- (1 dòng) `200`

Ví dụ `unicode_nfd` (10 giá trị nhiều dòng nhất; trước):

- (20 dòng) `Sản Xuất - Thương Mại – Thun Băng Y Tế Minh Quang`
- (15 dòng) `SX-TM Inox Không Gian Việt`
- (15 dòng) `Sản xuất & Thương Mại Phan Mười- Việt Nam`
- (9 dòng) `Khánh Hội`
- (8 dòng) `Viện điện tử-Viện khoa học và công nghệ quân sự/Bộ Quốc Phòng`
- (7 dòng) `VIS - Việt Nam`
- (4 dòng) `B.Braun Medical Industrié`
- (4 dòng) `Cổ Phần Đầu Tư Phát Triển Công Nghệ Và Xây Lắp K&N`
- (4 dòng) `Cổ phần sản xuất và thương mại xuất nhập khẩu Hoàn Long`
- (3 dòng) `Các nhà sản xuất trong nước`

Ví dụ `key_bi_cat` (10 giá trị nhiều dòng nhất; trước):

- (6455 dòng) `Mindray`
- (2098 dòng) `Ningbo Great Mountain Medical Instruments`
- (817 dòng) `Jiangsu Ideal Medical Science & Technology`
- (197 dòng) `Suzhou Coming Chengye Medical Technology`
- (173 dòng) `Medprin Regenerative Medical Technologies`
- (148 dòng) `Beijing Chunlizhengda Medical Instruments`
- (100 dòng) `Cardinal Health Mexico 244 S de RL de CV`
- (73 dòng) `Yancheng Yaohua Glass Instrument Factory`
- (60 dòng) `Toyobo Co., Ltd. Tsuruga Biochemicals Plant`
- (59 dòng) `Anhui Tianrun Medical Packaging Materials`

Ví dụ `ten_con_cut` (10 giá trị nhiều dòng nhất; trước):

- (817 dòng) `Jiangsu Ideal Medical Science & Technology`
- (197 dòng) `Suzhou Coming Chengye Medical Technology`
- (73 dòng) `Yancheng Yaohua Glass Instrument Factory`
- (60 dòng) `Toyobo Co., Ltd. Tsuruga Biochemicals Plant`
- (48 dòng) `Wujiang City Cloud&Dragon Medical Device`
- (42 dòng) `Suzhou Sunan Zimmered Medical Instrument`
- (27 dòng) `Egyptian Company for Biotechnology (S.A.E)`
- (22 dòng) `Nanyang Dazzle Digital Printing Material`
- (21 dòng) `Tecres S.p.A và Shanghai Kinetic Medical`
- (19 dòng) `Guangzhou Mingyitu Electronic Technology`

Ví dụ `nhieu_hang` (10 giá trị nhiều dòng nhất; trước):

- (101 dòng) `Warsaw Orthopedic, Inc. (also known as Medtronic Sofamor Danek Manufacturing)`
- (75 dòng) `1. Warsaw Orthopedic, Inc. (also known as Medtronic Sofamor Danek Manufacturing) 2. Medtronic Medical Costa Rica S.R.L.`
- (42 dòng) `1. Medtronic Sofamor Danek Manufacturing 2. Medtronic Medical Costa Rica S.R.L.`
- (35 dòng) `1. Medtronic Puerto Rico Operations, Co. 2. Medtronic Medical Costa Rica S.R.L.`
- (30 dòng) `1. Becton Dickinson and Company (BD), BD Diagnostic Systems 2. Becton, Dickinson and Company`
- (30 dòng) `1. Microgenics Corporation, Mỹ 2. Microgenics Corporation, Mỹ 3. Microgenics Corporation, Mỹ`
- (23 dòng) `1. Becton Dickinson Caribe, Ltd. 2. Becton, Dickinson and Company (BD) Integrated Diagnostic Solutions BACTEC Tuas`
- (18 dòng) `"1. Eppendorf AG, Germany/Eppendorf SE, Germany 2. Vela Operations Singapore Pte Ltd, Singapore"`
- (16 dòng) `1, Mani Hanoi`
- (13 dòng) `1. Hart Biologicals Ltd 2. Pentapharm AG`

## Model (Power BI hiện model_goc; mới: model_hien_thi)

214.214 giá trị phân biệt. 679.255 dòng fact.

| Kiểu lỗi | Số giá trị | % giá trị | Số dòng fact | % dòng |
| --- | --- | --- | --- | --- |
| dau_dong | 3.940 | 1.84% | 5.648 | 0.83% |
| nhan | 10.282 | 4.80% | 12.892 | 1.90% |
| danh_sach | 40.568 | 18.94% | 82.368 | 12.13% |
| qua_dai | 31.583 | 14.74% | 59.835 | 8.81% |
| viet_hoa | 20.275 | 9.46% | 44.000 | 6.48% |
| giu_cho | 322 | 0.15% | 605 | 0.09% |
| khoang_trang | 22.482 | 10.50% | 37.273 | 5.49% |
| unicode_nfd | 344 | 0.16% | 431 | 0.06% |
| nhieu_ma | 32.917 | 15.37% | 71.246 | 10.49% |
| mo_ta | 21.387 | 9.98% | 31.476 | 4.63% |
| **có ít nhất một kiểu** | 68.028 | 31.76% | 128.810 | 18.96% |

Ví dụ `dau_dong` (10 giá trị nhiều dòng nhất; trước):

- (19 dòng) ` 2586xxxx `
- (16 dòng) `"BNKCB.xx.x⏎BNKCB.xx.xx⏎BNKCB.xx.xxx"⏎`
- (15 dòng) ` 028010xx `
- (15 dòng) `"OH4⏎OH5⏎OH6"⏎`
- (12 dòng) `⏎260835xxx⏎⏎`
- (12 dòng) `"P1004001⏎Disposable Hypodermic Needle"`
- (11 dòng) ` 022006xx `
- (11 dòng) ` 303x3xxx/ 800400xx `
- (11 dòng) `"BNBT.10.xx.x⏎BNBT.10.xx.xx⏎BNBT.10.xx.xxx"⏎`
- (10 dòng) `⏎Chủng loại : GPT⏎`

Ví dụ `nhan` (10 giá trị nhiều dòng nhất; trước):

- (30 dòng) `Bộ gồm 3 mã: 1. Ký mã hiệu: OPRO-101 2. Ký mã hiệu: OPRO-202 3. Ký mã hiệu: OPRO-303`
- (17 dòng) `REF: PV-5201SUTS`
- (16 dòng) `HumaClot Pro - Wash Solution (code: 15800/20)/15800/20`
- (15 dòng) `Model: Locking Bone Screws⏎T500935010, T500935012, T500935014, T500935016, T500935018, T500935020, T500935022, T500935024, T500935026, T5009…`
- (14 dòng) `HumaClot Pro - Cleaner (code: 15800/30)/15800/30`
- (13 dòng) `Chủng loại : DI - HL`
- (13 dòng) `Chủng loại: Dengue NS1 Antigen Rapid⏎test/ Mã sản phẩm: GS110405C25`
- (13 dòng) `Chủng loại: Germisep`
- (12 dòng) `REF: FA XXXX-XXXX`
- (12 dòng) `Vít 3.5: 1322140xx (xx = 10; 12; 14; 16; 18; 20; 22; 24; 26; 28; 30; 32; 34; 35; 36; 38; 40; 42; 44; 45; 46; 48; 50; 55; 60; 65; 70; 75; 80;…`

Ví dụ `danh_sach` (10 giá trị nhiều dòng nhất; trước):

- (209 dòng) `DTOSS: ECO⏎DTOTE: ECO⏎DTONL: ECO`
- (183 dòng) `DTOSS: MPV⏎DTOTE: MPV⏎DTONL: MPV`
- (153 dòng) `ST002:MPV; ST008:MPV; ST014:MPV`
- (136 dòng) `RQ9140A,⏎RQ9140B,⏎RQ9140C,⏎RQ9140D`
- (115 dòng) `610132; 610133`
- (88 dòng) `750.333812;750.333814;750.333816;750.333818;750.333820;750.333822;750.333824;750.333826;750.333828;750.333830;750.333832;750.333834;750.3338…`
- (87 dòng) `RQ9140A, RQ9140B, RQ9140C, RQ9140D`
- (86 dòng) `Size 10, 11, 12, 15, 20, 21, 22`
- (77 dòng) `110, 120`
- (74 dòng) `560, 570`

Ví dụ `qua_dai` (10 giá trị nhiều dòng nhất; trước):

- (132 dòng) `17812/ 17814/ 17816/ 17818/ 17820/ 17822/ 17824/ 17826/ 17828/ 17830/ 17832/ 17834/ 17836/ 17838/ 17840/ 17842/ 17844/ 17846/ 17848/ 17850/ …`
- (130 dòng) `18012/ 18014/ 18016/ 18018/ 18020/ 18022/ 18024/ 18026/ 18028/ 18030/ 18032/ 18034/ 18036/ 18038/ 18040/ 18042/ 18044/ 18046/ 18048/ 18050/ …`
- (90 dòng) `18218/ 18220/ 18222/ 18224/ 18226/ 18228/ 18230/ 18232/ 18234/ 18236/ 18238/ 18240/ 18242/ 18244/ 18246/ 18248/ 18250/ 18252/ 18254/ 18256/ …`
- (90 dòng) `18418/ 18420/ 18422/ 18424/ 18426/ 18428/ 18430/ 18432/ 18434/ 18436/ 18438/ 18440/ 18442/ 18444/ 18446/ 18448/ 18450/ 18452/ 18454/ 18456/ …`
- (88 dòng) `750.333812;750.333814;750.333816;750.333818;750.333820;750.333822;750.333824;750.333826;750.333828;750.333830;750.333832;750.333834;750.3338…`
- (79 dòng) `T50022706-> T50022730 T55903510YN-> T55903570YN T55904514YN-> T55904570YN`
- (74 dòng) `RS*A40G07SQ; RS*A40K10SQ; RS*A50G07SQ; RS*A50K10SQ; RS*A60G07SQ; RS*A60K10SQ; RS*A70K10SQ; RS*A80K10SQ`
- (72 dòng) `750.344012; 750.344014; 750.344016; 750.344018; 750.344020; 750.344022; 750.344024; 750.344026; 750.344028; 750.344030; 750.344032; 750.3440…`
- (69 dòng) `750.346012;750.346014;750.346016;750.346018;750.346020;750.346022;750.346024;750.346026;750.346028;750.346030;750.346032;750.346034;750.3460…`
- (66 dòng) `750.356030;750.356032;750.356034;750.356036;750.356038;750.356040;750.356042;750.356044;750.356045;750.356046;750.356048;750.356050;750.3560…`

Ví dụ `viet_hoa` (10 giá trị nhiều dòng nhất; trước):

- (209 dòng) `DTOSS: ECO⏎DTOTE: ECO⏎DTONL: ECO`
- (183 dòng) `DTOSS: MPV⏎DTOTE: MPV⏎DTONL: MPV`
- (153 dòng) `ST002:MPV; ST008:MPV; ST014:MPV`
- (136 dòng) `RQ9140A,⏎RQ9140B,⏎RQ9140C,⏎RQ9140D`
- (107 dòng) `KT18G: MPV KT20G: MPV KT23G: MPV`
- (87 dòng) `RQ9140A, RQ9140B, RQ9140C, RQ9140D`
- (85 dòng) `MD-U55 (MOP/COD/HER/THC/AMP)`
- (79 dòng) `T50022706-> T50022730 T55903510YN-> T55903570YN T55904514YN-> T55904570YN`
- (77 dòng) `KBN01: MPV KBN02: MPV`
- (75 dòng) `BAIN-A.V.F-002/BAIN-A.V.F-006`

Ví dụ `giu_cho` (10 giá trị nhiều dòng nhất; trước):

- (29 dòng) `Không có code`
- (21 dòng) `Không có mã`
- (20 dòng) `Cung cấp khi giao hàng`
- (12 dòng) `Không`
- (10 dòng) `Không`
- (10 dòng) `không có mã`
- (10 dòng) `không có mã`
- (10 dòng) `không có mã`
- (9 dòng) `Theo quy định của NSX`
- (8 dòng) `Không có code`

Ví dụ `khoang_trang` (10 giá trị nhiều dòng nhất; trước):

- (209 dòng) `DTOSS: ECO⏎DTOTE: ECO⏎DTONL: ECO`
- (183 dòng) `DTOSS: MPV⏎DTOTE: MPV⏎DTONL: MPV`
- (136 dòng) `RQ9140A,⏎RQ9140B,⏎RQ9140C,⏎RQ9140D`
- (59 dòng) `K-2-1-10, K-2-1-1.2, ⏎K-2-1-1.5, K-2-1-1.8, ⏎K-2-1-2.0, K-2-1-2.5,⏎K-2-1-3.0`
- (57 dòng) `DC2V001⏎DC2V103⏎DC2V305`
- (53 dòng) `BNBT.1.26.12⏎`
- (49 dòng) `DR0507-M-01C⏎DR0710-M-01C`
- (48 dòng) `105-5095-000;⏎105-5096-000`
- (47 dòng) `617-104-1, 617-154-1, 617-204-1,⏎620-104-1, 620-154-1, 620-204-1,⏎622-104-1, 622-154-1, 622-204-1,⏎625-104-1, 625-154-1, 625-204-1,⏎627-104-…`
- (45 dòng) `BNBT.20.xx.xxx/ BNBT.20.xx.xx/ BNBT.20.xx.x⏎`

Ví dụ `unicode_nfd` (10 giá trị nhiều dòng nhất; trước):

- (6 dòng) `Ethanol 90 - 96 Độ`
- (6 dòng) `TE-SS730⏎Mã sản phẩm: TE*SS730N03`
- (5 dòng) `Bông y tế không thấm nước loại 1`
- (5 dòng) `Chủng loại: EJ-3: Code: J2900C`
- (5 dòng) `Model TE-SS730⏎Mã sản phẩm: TE*SS730N03⏎`
- (5 dòng) `Vật tư y tế tiêu hao`
- (4 dòng) `Cồn 90 - 96 Độ`
- (3 dòng) `Chủng loại: BD-1; Code: J0200E`
- (3 dòng) `Filter lọc khuẩn 3 chức năng`
- (3 dòng) `Giấy in kết quả siêu âm đen trắng UPP-110S`

Ví dụ `nhieu_ma` (10 giá trị nhiều dòng nhất; trước):

- (153 dòng) `ST002:MPV; ST008:MPV; ST014:MPV`
- (136 dòng) `RQ9140A,⏎RQ9140B,⏎RQ9140C,⏎RQ9140D`
- (115 dòng) `610132; 610133`
- (88 dòng) `750.333812;750.333814;750.333816;750.333818;750.333820;750.333822;750.333824;750.333826;750.333828;750.333830;750.333832;750.333834;750.3338…`
- (87 dòng) `RQ9140A, RQ9140B, RQ9140C, RQ9140D`
- (86 dòng) `Size 10, 11, 12, 15, 20, 21, 22`
- (77 dòng) `110, 120`
- (74 dòng) `560, 570`
- (74 dòng) `RS*A40G07SQ; RS*A40K10SQ; RS*A50G07SQ; RS*A50K10SQ; RS*A60G07SQ; RS*A60K10SQ; RS*A70K10SQ; RS*A80K10SQ`
- (72 dòng) `750.344012; 750.344014; 750.344016; 750.344018; 750.344020; 750.344022; 750.344024; 750.344026; 750.344028; 750.344030; 750.344032; 750.3440…`

Ví dụ `mo_ta` (10 giá trị nhiều dòng nhất; trước):

- (86 dòng) `Cồn 70%`
- (52 dòng) `Acid Citric`
- (50 dòng) `Ethanol 70° (Cồn 70°)`
- (44 dòng) `Nước cất 2 lần`
- (38 dòng) `Cồn 90%`
- (37 dòng) `Túi camera`
- (36 dòng) `Cồn 70°`
- (35 dòng) `Băng cuộn y tế 10cm x 5m`
- (35 dòng) `Cồn 70 độ`
- (34 dòng) `Cồn tuyệt đối`

## Tên sản phẩm (dim_san_pham.ten_hien_thi)

214.214 giá trị phân biệt. 679.255 dòng fact.

| Kiểu lỗi | Số giá trị | % giá trị | Số dòng fact | % dòng |
| --- | --- | --- | --- | --- |
| dau_dong | 0 | 0.00% | 0 | 0.00% |
| nhan | 0 | 0.00% | 0 | 0.00% |
| danh_sach | 92 | 0.04% | 224 | 0.03% |
| qua_dai | 3.681 | 1.72% | 10.663 | 1.57% |
| viet_hoa | 482 | 0.23% | 1.007 | 0.15% |
| giu_cho | 1 | 0.00% | 2 | 0.00% |
| khoang_trang | 0 | 0.00% | 0 | 0.00% |
| unicode_nfd | 4.215 | 1.97% | 11.463 | 1.69% |
| **có ít nhất một kiểu** | 8.075 | 3.77% | 21.986 | 3.24% |

Ví dụ `danh_sach` (10 giá trị nhiều dòng nhất; trước):

- (18 dòng) `Vật liệu cầm máu dạng bông nhiều lớp kích thước 5,1 cm x 10,2 cm, chất liệu sợi rayon cellulose hoặc tương đương`
- (15 dòng) `Vật liệu sử dụng trong điều trị tổn thương bằng phương pháp hút áp lực âm, bằng Polyurethane dạng tổ ong, dây dẫn có lỗ thông khí, (10 - 15)…`
- (11 dòng) `Hoá chất chuẩn xét nghiệm miễn dịch vi hạt hoá phát quang để phát hiện định tính đồng thời kháng nguyên HIV p24 và các kháng thể kháng virus…`
- (11 dòng) `Hoá chất chứng xét nghiệm miễn dịch vi hạt hoá phát quang để phát hiện định tính đồng thời kháng nguyên HIV p24 và các kháng thể kháng virus…`
- (9 dòng) `Hóa chất nội kiểm xét nghiệm miễn dịch cao cấp mức 1 dùng cho Máy phân tích miễn dịch tự động Access 2 Beckman Coulter`
- (7 dòng) `Bộ chất thử đường huyết nhanh tại giường bệnh (que thử mang thuốc phản ứng + kim lấy máu chuyên dụng tách rời, dùng 1 lần). Đo được 2 loại m…`
- (7 dòng) `Chỉ phẫu thuật tự tiêu số 1 dùng trong khâu cơ, polyglycolic acid 90%, 2 chất phủ, kháng khuẩn`
- (7 dòng) `Hóa chất xét nghiệm miễn dịch vi hạt hóa phát quang (CMIA) sử dụng để xét nghiệm định tính phát hiện đồng thời kháng nguyên HIV p24 và các k…`
- (6 dòng) `Dây thở dùng 1 lần 2 bẫy nước`
- (5 dòng) `Huyết thanh kiểm tra mức 1 và 2 của HbA1c`

Ví dụ `qua_dai` (10 giá trị nhiều dòng nhất; trước):

- (126 dòng) `Vật liệu kiểm soát các xét nghiệm định lượng AFP, CA 125, CA 15-3, CA 19-9, CA 72-4, CEA, CYFRA 21-1, Ferritin, PSA, HCG, NSE`
- (89 dòng) `Hóa chất dùng để xét nghiệm định lượng Fibrinogen, theo phương pháp Clauss trên máy phân tích đông máu`
- (74 dòng) `Chất hiệu chuẩn xét nghiệm định lượng apolipoprotein A-1, apolipoprotein B, HDL-Cholesterol, LDL-Cholesterol`
- (70 dòng) `Hóa chất dùng để xét nghiệm định lượng Fibrinogen, theo phương pháp Clauss trên máy phân tích đông máu`
- (70 dòng) `Vật liệu kiểm soát các xét nghiệm định lượng Vitamin B12, Ferritin, Folate, βCTx, Osteocalcin, PTH, P1NP, Vitamin D, Calcitonin`
- (70 dòng) `Vật liệu kiểm soát các xét nghiệm định lượng Vitamin B12, Ferritin, Folate, βCTx, Osteocalcin, PTH, P1NP, Vitamin D, Calcitonin`
- (69 dòng) `Thuốc thử xét nghiệm định lượng aspartate aminotransferase (AST) trong huyết thanh và huyết tương người`
- (68 dòng) `Thuốc thử xét nghiệm định lượng alanine aminotransferase (ALT) trong huyết thanh và huyết tương người`
- (58 dòng) `Chất kiểm chứng cho các xét nghiệm miễn dịch mức 2 (có giá trị cho cả các xét nghiệm chỉ tố khối u và TgAb, TPO Ab)`
- (56 dòng) `Chất kiểm chứng cho các xét nghiệm miễn dịch mức 2 (có giá trị cho cả các xét nghiệm chỉ tố khối u và TgAb, TPO Ab)`

Ví dụ `viet_hoa` (10 giá trị nhiều dòng nhất; trước):

- (38 dòng) `GĂNG TAY CAO SU Y TẾ 240 mm`
- (26 dòng) `DIRECT HDL CHOLESTEROL`
- (23 dòng) `BRAIN HEART INFUSION BROTH`
- (20 dòng) `BIOCHEMISTRY CONTROL SERUM (Human) I`
- (20 dòng) `BIOCHEMISTRY CONTROL SERUM (Human) II`
- (20 dòng) `CLINICAL CHEMISTRY CALIBRATION SERUM LEVEL 3`
- (17 dòng) `PATHOLOGICAL CONTROL AMMONIA / ETHANOL/CO2 1 X 10ML`
- (13 dòng) `HbA1c DIRECT CALIBRATION SET IMT`
- (11 dòng) `GENERAL CHEMISTRY CONTROL LEVEL1`
- (11 dòng) `MÁY THEO DÕI BỆNH NHÂN`

Ví dụ `giu_cho` (10 giá trị nhiều dòng nhất; trước):

- (2 dòng) `NA`

Ví dụ `unicode_nfd` (10 giá trị nhiều dòng nhất; trước):

- (70 dòng) `Hóa chất xét nghiệm Uric Acid sử dụng cho máy xét nghiệm sinh hoá tự động`
- (53 dòng) `Vít khóa 4.0 các cỡ`
- (46 dòng) `Thủy tinh thể nhân tạo mềm kéo dài tiêu cự`
- (45 dòng) `Chỉ khâu liền kim tiêu tổng hợp đa sợi Polyglatin 910 số 4/0`
- (43 dòng) `Dung dịch rửa cho kim hút mẫu mức 1`
- (42 dòng) `Chỉ tiêu tổng hợp sợi bện số 1`
- (41 dòng) `Chỉ tiêu đa sợi polyglactin 910, số 5/0, dài 75cm, kim tròn đầu tròn, dài 17mm, độ cong của kim 1/2 đường tròn`
- (39 dòng) `Đầu cone 300µL phù hợp cho máy Elisa tự động`
- (36 dòng) `Bộ cố định ngoài qua gối`
- (36 dòng) `Khóa ba chạc không dây`

