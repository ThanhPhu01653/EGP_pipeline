# Mục 3 — Model nhiều mã (đo chính xác; hai phương án, CHƯA chọn)

Dòng Silver 1,001,706; identified 642,858; model_raw phân biệt có giá trị 191,723.

## Đếm

Số mã trong ô model (theo luật tách ở đầu file) — số model_raw phân biệt | số dòng:
- 0-1 mã: 151,081 | 631,935
- 2 mã: 12,045 | 19,494
- 3-5 mã: 11,597 | 18,594
- 6-20 mã: 11,285 | 18,114
- >20 mã: 5,715 | 10,276

- **Model nhiều mã (≥ 2): 40,642 model_raw, 66,478 dòng (6.64% Silver; identified 65,539 = 10.19% identified).** Trong đó đã bị cờ `model_mo_ta` (câu mô tả): 2,149 model_raw.
- Nhập nhằng ' / ' (một mã nhưng dạng 'A / B', hai vế đều là mã): 2,017 model_raw, 3,573 dòng; KHÔNG tính vào số trên.
- So với regex thô của khảo sát 17/11 (`[,;/\n]` giữa hai đoạn chữ): 65,042 model_raw / 109,244 dòng; tức regex thô tính thừa 42,766 dòng (mô tả, '/' trong một mã, xuống dòng cuối, dấu phẩy trong tên).

## Mẫu kiểm tra (để chủ dự án xem luật có đúng không)

### 50 model_raw bị coi là nhiều mã (ngẫu nhiên, seed 20261123): số mã tách được | chuỗi gốc
- 4 | 1 dòng | `'T0604xx\r\nT0405xx\r\nSV110-xxxx\r\nSV130'`
- 2 | 1 dòng | `'OB*T41340N; OB*T41540N'`
- 98 | 1 dòng | `'357458, 357459, 357460, 357461, 357462, 357463, 357464, 366101, 366102, 366103, 357465, 357466, 357467, 357468'`
- 3 | 1 dòng | `'407155; 377177; 377179'`
- 10 | 1 dòng | `'SPD2-030-190; SPD2-030-320; SPD2-040-190; SPD2-040-320;\r\nSPD2-050-190; SPD2-050-320; SPD2-060-190; SPD2-060-32'`
- 21 | 1 dòng | `'13014525; 13014530; 13014535; 13014540; 13015525; 13015530; 13015535; 13015540; 13015545; 13015550; 13016530; '`
- 12 | 1 dòng | `'RSD-230+ RSD-245+; RSD-265+; RSD-285+ RSD-300+; RSD-320+; RSD-340+ RSD-360+; RSD-380+; RSF-255+; RSF-275+ RSF-'`
- 22 | 1 dòng | `'FT710T; FT716T;\r\nFT720T; FT724T;\r\nFT802T; FT804T;\r\nFT750T; FT754T; \r\nFT760T; FT764T;\r\nFT748T; FT758T;\r\nFT759T;'`
- 9 | 1 dòng | `'GS-500-2004; \r\nGS-500-2005;\r\nGS-500-2006; \r\nGS-500-2007;\r\nGS-500-2008; \r\nGS-500-2009;\r\nGS-500-2010; \r\nGS-500-2'`
- 2 | 1 dòng | `'46914, 46419'`
- 6 | 1 dòng | `'01-000272, 01-000273, 01-000282, 01-000283, 01-000292, 01-000293'`
- 3 | 3 dòng | `'111-20-60xx\r\n111-152-0xx\r\n111-21-2xxx'`
- 10 | 1 dòng | `'15306; 15307; 15308; 15309; 15310; 15311; 15312; 15313; 15314; 15316'`
- 21 | 1 dòng | `'IMA-73CLP020; IMA-73CLP025; IMA-73CLP030; IMA-73CLP035; IMA-73CLP040; IMA-73CLP045; IMA-73CLP050; IMA-73CLP055'`
- 8 | 1 dòng | `'A4385065; A4385070; A4385075; A4385080; A4385085; A4385090; A4385095; A4385100.'`
- 2 | 1 dòng | `'19-1-6 ; 19-1-8'`
- 2 | 2 dòng | `'10-55-RH-120; 10-55-RH-150'`
- 13 | 1 dòng | `'AGH143090; AGH143091; AGP140002; \nAPW14R009S; APW14R005S; AHW14R007P; \nAHW14R008P; AHW14R011P; APW14R010S; \nAP'`
- 43 | 3 dòng | `'DC-RR1005HH; DC-RR1205HH; DC-RR1505HH; DC-RR1210HH; DC-RR1510HH; DC-RR2010HHW; DC-RR2210HHW; DC-RR2510HHW;  DC'`
- 2 | 1 dòng | `'MEI-HGW-ST-x-y; MEI-HGW-JT-x-y'`
- 2 | 1 dòng | `'CS 3807-400\r\nCS 3807-500\r\n'`
- 286 | 1 dòng | `'08PVQ020010BPO; 08PVQ020015BPO; 08PVQ020020BPO; 08PVQ020030BPO; 08PVQ020040BPO; 08PVQ020060BPO; 08PVQ020080BPO'`
- 23 | 1 dòng | `'104.S.010; 104.S.012;104.S.014; 104.S.016; 104.S.018; 104.S.020;104.S.022; 104.S.024; 104.S.026; 104.S.028; 10'`
- 12 | 1 dòng | `'A5238105; A5238107; A5238109; A5238111; A5238113; A5238115; A5238205; A5238207; A5238209; A5238211; A5238213; '`
- 130 | 1 dòng | `'1. Đầu xương đùi (chỏm): 71302200; 71302204; 71302208; 71302212; 71302600; 71302604; 71302608; 71302612; 71302'`
- 3 | 1 dòng | `'MS.LPP.S\nMS.LPP.M\nMS.LPP.L'`
- 3 | 1 dòng | `'SS 226-120;\r\nSS 226-220;\r\nSS 226-320;'`
- 3 | 1 dòng | `'800500800 /\r\n800501000 /\r\n800503300'`
- 5 | 2 dòng | `'5133xxxxx\r\n51347xxxx\r\n51335xxxx\r\n41230xxxx\r\n511802xxx'`
- 5 | 1 dòng | `'Model: DS-I; DS-II; DS-III Code: DS-I-02; DS-II-02; DS-III-02'`
- 2 | 2 dòng | `'Từ 11-63012 đến\r\n 11-63026;\r\nTừ 11-63042 đến \r\n11-63056'`
- 4 | 1 dòng | `'20-175\r\n20-176\r\n20-177\r\n20-178'`
- 2 | 1 dòng | `'CGW14200S; CGW14200'`
- 2 | 1 dòng | `'HSPP01; HSPP03'`
- 4 | 1 dòng | `'HBI92527; HBI92532; HBI95527; HBI95532'`
- 67 | 2 dòng | `'PRP35-05-020-080; PRP35-05-020-120; PRP35-05-030-080; PRP35-05-030-120; PRP35-05-040-080; PRP35-05-040-120; PR'`
- 8 | 1 dòng | `'F14FB-PA00564; F14FB-PA00565; F14FB-PA00566; F14FB-PA00567\r\n\r\nF14FB-PA00658; F14FB-PA00659; F14FB-PA00660; F14'`
- 8 | 1 dòng | `'TKF-2-15, TKF-2-30, TKS-2-20, TKS-2-40, TKM-2-30, TKM-2-60, TKL-2-60, TKL-2-120'`
- 3 | 1 dòng | `'Hand/Foot Locking Plate(I)\r\nA90390431-> A90391073\r\nA91192754\r\nA90792753/ A91693753'`
- 6 | 3 dòng | `'GW-A(15J,2J,3J,B,S)35200\r\nGW-A(15J,2J,3J)35220\r\nGW-A(15J,2J,3J,B,S)35260'`
- 3 | 1 dòng | `'1-01003…/ 1-0102…/ 1-01011…/ (các kích cỡ'`
- 4 | 2 dòng | `'RQ9140A\nRQ9140B\nRQ9140C\nRQ9140D\n'`
- 10 | 1 dòng | `'PNM1009-004; PNM1009-005; PNM1009-006; PNM1009-007; PNM1009-008; PNM1009-009; PNM1009-010; PNM1009-011; PNM100'`
- 49 | 1 dòng | `'PRGLHAS1; PRGLHAS2; PRGLHAS3; PRGLHAS4; PRGLHAS5; PRGLHAS6; PRGLHAS7; PRGLHAS8; PRGLHAS9; PRGLHAS10;\r\nGLBP2236'`
- 4 | 1 dòng | `'A022F00000100\r\nA022F00000200\r\nA022F00000300\r\nA022L00000400'`
- 6 | 2 dòng | `'BNKT.18.112; BNKT.18.58; BNKT.23.1; BNKT.23.58; BNKT.23.112; BNKT.23.114'`
- 4 | 2 dòng | `'BC52-150\r\nBC57-150\r\nBC63-150\r\nBC72-150'`
- 2 | 3 dòng | `'22553215; 22553115'`
- 2 | 1 dòng | `'10061, 10062'`
- 2 | 1 dòng | `'CTS 5.5 MIS Set Screw, 50095000; 950095000'`

### 30 model_raw nhiều mã có nhiều dòng nhất
- 3 mã | 117 dòng | `'ST002:MPV; ST008:MPV; ST014:MPV'`
- 4 mã | 100 dòng | `'RQ9140A,\r\nRQ9140B,\r\nRQ9140C,\r\nRQ9140D'`
- 4 mã | 80 dòng | `'RQ9140A, RQ9140B, RQ9140C, RQ9140D'`
- 2 mã | 74 dòng | `'610132; 610133'`
- 7 mã | 60 dòng | `'Size 10, 11, 12, 15, 20, 21, 22'`
- 8 mã | 55 dòng | `'RS*A40G07SQ; RS*A40K10SQ; RS*A50G07SQ; RS*A50K10SQ; RS*A60G07SQ; RS*A60K10SQ; RS*A70K10SQ; RS*A80K10SQ'`
- 36 mã | 46 dòng | `'F14CB-PA00222; F14CB-PA00223; F14CB-PA00224; F14CB-PA00225; F14CB-PA00226; F14CB-PA00227; F14CB-PA00228; F14CB'`
- 8 mã | 45 dòng | `'02801015; 02801020; 02801025; 02801030; 02801035; 02801040; 02801045; 02801050'`
- 4 mã | 43 dòng | `'RQ9140A\r\nRQ9140B\r\nRQ9140C\r\nRQ9140D'`
- 54 mã | 40 dòng | `'419101, 419102, 419103, 419104, 419105, 419106, 419107, 419108, 419109, 419110, 419111, 419112, 419113, 419114'`
- 27 mã | 40 dòng | `'750.333812;750.333814;750.333816;750.333818;750.333820;750.333822;750.333824;750.333826;750.333828;750.333830;'`
- 11 mã | 39 dòng | `'6010006, 6010008, 6010010, 6010012, 6010014, 6010016, 6010018, 6010020, 6010022, 6010024, 6010026'`
- 36 mã | 38 dòng | `'750.346012;750.346014;750.346016;750.346018;750.346020;750.346022;750.346024;750.346026;750.346028;750.346030;'`
- 2 mã | 38 dòng | `'822001; 822002'`
- 3 mã | 38 dòng | `'T50022706-> T50022730 \r\nT55903510YN-> T55903570YN\r\nT55904514YN-> T55904570YN'`
- 2 mã | 37 dòng | `'F01A06xxxx;F01A02xxxx'`
- 6 mã | 36 dòng | `'04050102; 04050103; 04050104; 04050105; 04050106; 04050107;'`
- 27 mã | 36 dòng | `'750.333812; 750.333814; 750.333816; 750.333818; 750.333820; 750.333822; 750.333824; 750.333826; 750.333828; 75'`
- 5 mã | 36 dòng | `'KT18.TNP; KT20.TNP; KT23.TNP; KT25.TNP; KT26.TNP'`
- 2 mã | 35 dòng | `'110; 120'`
- 42 mã | 35 dòng | `'F14DB-PA00515; F14DB-PA00525; F14DB-PA00535; F14DB-PA00543; F14DB-PA00545; F14DB-PA00547; F14DB-PA00549; F14DB'`
- 2 mã | 35 dòng | `'RF*GA35263M; RF*GS35263M'`
- 12 mã | 34 dòng | `'10#, 11#, 12#, 15#, 18#, 19#, 20#, 21#, 22#, 23#, 24#, 25#'`
- 24 mã | 34 dòng | `'750.356030;750.356032;750.356034;750.356036;750.356038;750.356040;750.356042;750.356044;750.356045;750.356046;'`
- 3 mã | 34 dòng | `"Locking Bone Screws\r\n'T500920006-> T500920030\r\nT50092706-> T50092760\r\nT500935010-> T500935095"`
- 2 mã | 33 dòng | `'560, 570'`
- 2 mã | 33 dòng | `'72201995; 72201996'`
- 2 mã | 33 dòng | `'NC-F863A; NC-F865A'`
- 2 mã | 33 dòng | `'RQ*5TIG110M; RQ*5TIG112M'`
- 2 mã | 32 dòng | `'110, 120'`

### 50 model_raw có dấu phân tách nhưng KHÔNG bị coi là nhiều mã (ngẫu nhiên): kiểm tra bỏ sót
- 1 dòng | `'Tianjin/ 210x295-150\n'`
- 1 dòng | `'HBsAg Rapid Test/ IHBsg-301'`
- 1 dòng | `'MIPL/A4/10'`
- 1 dòng | `'Thuốc thử xét nghiệm định lượng 9 thông số điện giải, khí máu và chuyển hóa'`
- 1 dòng | `'Urgosyval /550613'`
- 1 dòng | `'BT 10cm x 4,5m'`
- 5 dòng | `'Chemiluminescence Analyzer Reaction Cuvettes/ EIM4401465'`
- 4 dòng | `'"ITP03004\n-DS50"'`
- 1 dòng | `'JSW11 HAWB06/R HAQ04/ HBQ04'`
- 1 dòng | `'L-Buttress Plate/ TI-SF-L/R-008.225.xx'`
- 2 dòng | `'SOT x/xx-x'`
- 1 dòng | `'Meister 16: \r\nWAMS-135-1645, WAMS-165-1645, WAMS-180-1645, WAMS-135-16WA, WAMS-165-16WA, WAMS-180-16WA, WAMS-1'`
- 1 dòng | `'Máy X quang: Model : DR 100e \nThiết bị kết nối: Máy rửa phim: Model: DRYSTAR 5302'`
- 1 dòng | `"TE561'Lưỡi cắt sọ thay thế: - Kích thước lưỡi cắt 6/9 (Ø/mm) - Dùng xương sọ có độ dày tối thiểu 4mm TE562'Spa"`
- 1 dòng | `'Chủng loại:Automatic Hematology Analyzer LD-5 Lysing Reagent A/ Mã sản phẩm: BL2202005'`
- 1 dòng | `'ZPPBL121531; Lysercell WNR '`
- 1 dòng | `'ASAHI SION black: APW14R010S, APW14R010J, APW14R310S, APW14R310J\r\nASAHI SUOH 03: AHW14R013P, AHW14R313P, AHW14'`
- 2 dòng | `'AU400/ AU480'`
- 1 dòng | `'SINOVIAL HL 3,2% -32mg (H-HA) + 32 mg (LHA)/2ml (Chủng loại trênnhãn: SINOVIAL HL 64 2ml)'`
- 1 dòng | `'Tên thương mại: Toxocara IgG Elisa Kit; Ký mã hiệu: 5001'`
- 1 dòng | `'LGCS\n96%"'`
- 1 dòng | `'Ký mã hiệu/ Nhãn mác sản phẩm (máy chính): EF101-CR'`
- 1 dòng | `'NEP-07/08/10/12/14-30-J'`
- 2 dòng | `'Từ 11-54624 đến 11-54727;\r\nTừ 11-54766 đến 11-54778;\r\nTừ 11-54813 đến 11-54828'`
- 1 dòng | `'TruLight 5000/3000 Mobile'`
- 1 dòng | `'SR5xx/ SR5xxx'`
- 1 dòng | `'AC 910/17'`
- 1 dòng | `'Hemostasis instrument set\r\n(Chi tiết theo phụ lục 03-Bảng kê khai đáp ứng kỹ thuật của hàng hoá dự thầu) '`
- 1 dòng | `'XL MULTICAL/XSYS00034'`
- 1 dòng | `'- Model/Chủng loại: Wash (Alk-CM)\r\n- Mã hàng: MTC-241572'`
- 1 dòng | `'42812/ 42813/ 42814 +95001'`
- 1 dòng | `'CT0107B/Oxoid Limited'`
- 2 dòng | `'Tianjin/150x100-150\n'`
- 1 dòng | `'398xxxxxx 3983xxxxx 922148xxx Đinh nội tủy khối mấu chuyển xương đùi: 398510130; 398510318; 398510320; 3985103'`
- 1 dòng | `'Tấm trải y tế/NM'`
- 5 dòng | `'KNIFE/MDP30'`
- 1 dòng | `'Model/Ký mã hiệu thiết bị chính: ENT-1000'`
- 1 dòng | `'Bạc đạn tay khoan nha khoa. Cartridge for Miniature head, Cartridge for Standard head'`
- 1 dòng | `'E3773-36/ E3773-36C'`
- 3 dòng | `'A-R0100001001, Uric Acid'`
- 1 dòng | `'Vam âm đạo một đầu/model: 61-190'`
- 1 dòng | `'ULTRA V INCH PDO 31G 12mm/10mm'`
- 2 dòng | `'SS 127-xxx/ SS 130-xxx'`
- 1 dòng | `'Chủng loại: K+ Electrode; Mã hàng hóa: EL 0003D'`
- 1 dòng | `'CHLORIDE Reagent /LM464/'`
- 1 dòng | `'Model/ Ký mã hiệu: CTR1735'`
- 1 dòng | `'Dung dịch Carbol Fuchsin 0,3%'`
- 1 dòng | `'HSSV23/ HSSV25'`
- 2 dòng | `'AR-1588TB-x / AR-1588TN'`
- 1 dòng | `'Model: Nova.light 800/600'`

### 20 mẫu nhập nhằng 'A / B' (ngẫu nhiên)
- 1 dòng | `'BNKCB.23.34/ BNKCB.25.34'`
- 1 dòng | `'90407219/ 06414810'`
- 1 dòng | `'Hemolysis Washing\nSolution 80H /71264'`
- 1 dòng | `'424320/ 424541'`
- 1 dòng | `'KPABAL10J/ KPABAL15J/ KPABAL20J'`
- 2 dòng | `'GST60B/ GST60W'`
- 1 dòng | `'"Cellclean \n(CL-50) /83401621"\n'`
- 3 dòng | `'BNBT.10.23.1/ BNBT.10.25.1'`
- 2 dòng | `'479888/ 429888'`
- 1 dòng | `'04-269/ 04-277(180mm)'`
- 1 dòng | `'U401-A(21CL)/ U401-A(21CS)'`
- 2 dòng | `'SAMBRUS-V/ AMB-11201100'`
- 1 dòng | `'CW477221/ 780610008'`
- 1 dòng | `'10282218/ 06490092'`
- 1 dòng | `'47707/ 47708/ 47709'`
- 1 dòng | `'112703900S/ 112704000S/ 112704400S'`
- 3 dòng | `'07-139/ 07-143'`
- 2 dòng | `'AG-AS3010/ AG-AS3020/ AG-AS3036'`
- 1 dòng | `'005200/ 001200/ 002200'`
- 14 dòng | `'BGPxxxx_1/ BGPxxxx_2'`

## Phương án 1 — chỉ gắn cờ `model_nhieu_ma` (+ `so_ma_model`); không đổi key, không đổi giá

- Sản phẩm identified: 206,205. Có ít nhất 1 dòng model nhiều mã: 32,089 (15.56%); từ 50% dòng trở lên: 31,522.
- Điều kiện hiện giá tham khảo (quyết định 23/11: ≥ 3 dòng sạch VÀ model không nhiều mã): chỉ ≥ 3 dòng sạch: 44,508 sản phẩm; thêm điều kiện 'dưới 50% dòng nhiều mã': 39,291 (mất 5,217); 'không dòng nào nhiều mã': 38,728 (mất 5,780); đếm ≥ 3 dòng sạch chỉ trong số dòng KHÔNG nhiều mã: 39,402.

## Phương án 2 — tách thành nhiều mã, mỗi mã trọng số 1/n

Mỗi dòng nhiều mã (n mã, đặt giới hạn n ≤ 50 để tránh bảng cỡ) → n dòng ảo `(manufacturer_key, mã_loose, unit_compare)` trọng số 1/n, giá giữ nguyên `don_gia` (GIẢ ĐỊNH: mã trong danh sách cùng mức giá; sai khi các cỡ khác giá).
- Dòng identified nhiều mã tách được (n ≤ 50): 62,240 → 504,166 dòng ảo (+441,926); còn 3,299 dòng n > 50 chưa tách (danh sách cỡ/phụ kiện).
- Trong 127,626 key mới, số key có ≥ 3 dòng ảo: 39,154 (còn lại chỉ 1–2 dòng ảo, chưa đủ để hiện giá tham khảo).
- Key tạo ra: 136,677; trùng key đang có: 9,051; key MỚI: 127,626 (so với 206,205 key hiện tại → khoảng 333,831, trong khi 30,416 key cũ chứa dòng nhiều mã sẽ mất phần dòng đó).
- Key đã có nhận thêm dòng ảo sạch: 1,305; trung vị đổi > 5%: 157 key; > 20%: 30 key. 15 key đổi nhiều nhất:
  - `kenzmedico|no120|bộ`: trung vị 166,900 → 485,730 (dòng thật 4, dòng ảo 11)
  - `đất việt thành|daygr03|cái`: trung vị 16,500 → 2,500 (dòng thật 3, dòng ảo 30)
  - `prime tech surgico|13112|cái`: trung vị 58,600 → 90,000 (dòng thật 4, dòng ảo 3)
  - `mani|21mm10152025303540|cái`: trung vị 29,400 → 13,650 (dòng thật 3, dòng ảo 4)
  - `mti diagnostic|570466li|ml`: trung vị 132,000 → 64,000 (dòng thật 17, dòng ảo 5)
  - `terumo việt nam|rfxg95107m|cái`: trung vị 945,000 → 1,400,000 (dòng thật 4, dòng ảo 48)
  - `đầu tư y tế an phú|alcoholpad60x60mm|miếng`: trung vị 200 → 115 (dòng thật 3, dòng ảo 5)
  - `erba lachema|xsys0099|ml`: trung vị 1,672,500 → 2,275,000 (dòng thật 4, dòng ảo 6)
  - `prime tech surgico|13102|cái`: trung vị 68,000 → 90,000 (dòng thật 4, dòng ảo 3)
  - `prime tech surgico|15124|cái`: trung vị 27,500 → 35,980 (dòng thật 5, dòng ảo 4)
  - `merufa|gktcbm|đôi`: trung vị 1,570 → 1,125 (dòng thật 3, dòng ảo 25)
  - `merufa|gktcbs|đôi`: trung vị 1,570 → 1,135 (dòng thật 3, dòng ảo 25)
  - `shandong chengwu|cy129|cái`: trung vị 1,785 → 1,300 (dòng thật 3, dòng ảo 2)
  - `usm healthcare|uvd41000000|bộ`: trung vị 12,750 → 9,300 (dòng thật 4, dòng ảo 8)
  - `erba lachema|ggt110|hộp`: trung vị 1,275,000 → 955,000 (dòng thật 5, dòng ảo 3)

Nhận xét (để duyệt, không chọn thay): PA1 an toàn, không đổi số key/giá, chỉ ẩn giá tham khảo; PA2 tạo thêm rất nhiều key (xem số key mới ≥ 3 dòng ảo ở trên), tăng số dòng fact khoảng +441 nghìn (đổi hạt của fact: một dòng Silver thành nhiều dòng), dựa vào giả định cùng giá cho mọi mã trong ô và làm đổi trung vị của một phần key; cần quyết định cách tính trọng số khi tính trung vị và có cho key 'ảo' vào Gold hay không.