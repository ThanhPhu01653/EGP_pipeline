# Mục 2 — Hãng (mô phỏng chỉ đọc)

## 0. Kiểm tra khung mô phỏng
Tính lại `manufacturer_key` bằng `identity.manufacturer_key` với alias hiện hành: khớp Silver 700,360/700,360 dòng có hãng (100.000%). Phần lệch (nếu có) do Silver áp thêm bước sau khóa (sửa định danh) nên số dưới đây là mô phỏng gần đúng, không phải kết quả Silver.

## (a) Cụm An Phú

### Phương án a1: chỉ bỏ 3 alias (mỗi tên thành key riêng)
- Dòng đổi `manufacturer_key`: 1,356 (0.135% Silver); trong đó identified: 1,234.
- `comparison_key` bị ảnh hưởng (identified): 378 key cũ → 482 key mới; key cũ tách thành ≥ 2 key mới: 80.
- Chuyển key (cũ → mới: dòng), 12 lớn nhất: `đầu tư y tế an phú`→`dược phẩm và thiết bị y tế an phú`: 565; `đầu tư y tế an phú`→`an phú`: 544; `đầu tư y tế an phú`→`dược phẩm và tbyt an phú`: 247
### Phương án a2: bỏ 'an phú'; hai tên dược phẩm gộp vào cụm `cpdp và tbyt an phú` (pháp nhân Cổ phần Dược phẩm và TBYT An Phú đã có 69 dòng ở key này)
- Dòng đổi `manufacturer_key`: 1,356 (0.135% Silver); trong đó identified: 1,234.
- `comparison_key` bị ảnh hưởng (identified): 378 key cũ → 433 key mới; key cũ tách thành ≥ 2 key mới: 55.
- Chuyển key (cũ → mới: dòng), 12 lớn nhất: `đầu tư y tế an phú`→`cpdp và tbyt an phú`: 812; `đầu tư y tế an phú`→`an phú`: 544

50 mẫu ngẫu nhiên (seed 20261123) — comparison_key cũ → mới, phương án a1

| dòng | key cũ | key mới |
|---|---|---|
| 4 | `đầu tư y tế an phú|queđèlưỡigỗsterile|hộp` | `dược phẩm và thiết bị y tế an phú|queđèlưỡigỗsterile|hộp` |
| 1 | `đầu tư y tế an phú|gptvt01gptvt02gptvt0310cmx10cm10cmx10cmx6` | `dược phẩm và thiết bị y tế an phú|gptvt01gptvt02gptvt0310cmx` |
| 3 | `đầu tư y tế an phú|trơnplain|cái` | `dược phẩm và tbyt an phú|trơnplain|cái` |
| 7 | `đầu tư y tế an phú|lọđựngnướctiểuchobệnhnhân|cái` | `dược phẩm và thiết bị y tế an phú|lọđựngnướctiểuchobệnhnhân|` |
| 1 | `đầu tư y tế an phú|elasticwoundplastersterile18cmx6cm|cái` | `dược phẩm và thiết bị y tế an phú|elasticwoundplastersterile` |
| 3 | `đầu tư y tế an phú|apmgs1apmgs2|bình` | `an phú|apmgs1apmgs2|bình` |
| 1 | `đầu tư y tế an phú|apmgs1|can` | `dược phẩm và thiết bị y tế an phú|apmgs1|can` |
| 1 | `đầu tư y tế an phú|starsonoggelsiêuâm|can` | `an phú|starsonoggelsiêuâm|can` |
| 2 | `đầu tư y tế an phú|goodgo19cmx6cm|hộp` | `dược phẩm và tbyt an phú|goodgo19cmx6cm|hộp` |
| 1 | `đầu tư y tế an phú|anphusilktape500|cuộn` | `an phú|anphusilktape500|cuộn` |
| 1 | `đầu tư y tế an phú|gelđiệntim250ml|ống` | `dược phẩm và tbyt an phú|gelđiệntim250ml|ống` |
| 2 | `đầu tư y tế an phú|sterilealphamed|cái` | `an phú|sterilealphamed|cái` |
| 1 | `đầu tư y tế an phú|dnbt140dâynốibơmtiêmtruyềndịchanphú|cái` | `dược phẩm và tbyt an phú|dnbt140dâynốibơmtiêmtruyềndịchanphú` |
| 1 | `đầu tư y tế an phú|dungdịchrửatayphẫuthuậtapm4500ml4chlorhex` | `an phú|dungdịchrửatayphẫuthuậtapm4500ml4chlorhexidine|chai` |
| 2 | `đầu tư y tế an phú|queđèlưỡigỗsterilequeđèlưỡigỗalphamed|cái` | `dược phẩm và thiết bị y tế an phú|queđèlưỡigỗsterilequeđèlưỡ` |
| 2 | `đầu tư y tế an phú|apmsl01|lọ` | `an phú|apmsl01|lọ` |
| 1 | `đầu tư y tế an phú|50chiếchộp|cái` | `an phú|50chiếchộp|cái` |
| 5 | `đầu tư y tế an phú|anphusilktape125|cuộn` | `dược phẩm và thiết bị y tế an phú|anphusilktape125|cuộn` |
| 5 | `đầu tư y tế an phú|anphusuctioncatheteralphamedsuctioncathet` | `dược phẩm và thiết bị y tế an phú|anphusuctioncatheteralpham` |
| 1 | `đầu tư y tế an phú|dâyxôngdạdày|sợi` | `dược phẩm và thiết bị y tế an phú|dâyxôngdạdày|sợi` |
| 2 | `đầu tư y tế an phú|lọđựngnướctiểuchobệnhnhân|cái` | `dược phẩm và tbyt an phú|lọđựngnướctiểuchobệnhnhân|cái` |
| 1 | `đầu tư y tế an phú|bt3m|cuộn` | `an phú|bt3m|cuộn` |
| 1 | `đầu tư y tế an phú|queđèlưỡigỗanphú1cáitúi|cái` | `dược phẩm và tbyt an phú|queđèlưỡigỗanphú1cáitúi|cái` |
| 18 | `đầu tư y tế an phú|anphusuctioncatheter|cái` | `dược phẩm và thiết bị y tế an phú|anphusuctioncatheter|cái` |
| 1 | `đầu tư y tế an phú|màuxanhtrắnghồngxám50chiếchộp|cái` | `an phú|màuxanhtrắnghồngxám50chiếchộp|cái` |
| 1 | `đầu tư y tế an phú|starsonogeurogelecggel|lít` | `dược phẩm và thiết bị y tế an phú|starsonogeurogelecggel|lít` |
| 1 | `đầu tư y tế an phú|anphu30|miếng` | `dược phẩm và thiết bị y tế an phú|anphu30|miếng` |
| 1 | `đầu tư y tế an phú|bìnhnhựađựngkimtiêmđãquasửdụng15lítbn15|c` | `dược phẩm và thiết bị y tế an phú|bìnhnhựađựngkimtiêmđãquasử` |
| 1 | `đầu tư y tế an phú|c2015|cái` | `an phú|c2015|cái` |
| 1 | `đầu tư y tế an phú|eeggel|tuýp` | `dược phẩm và thiết bị y tế an phú|eeggel|tuýp` |
| 1 | `đầu tư y tế an phú|màuxanhhộp50chiếc|cái` | `dược phẩm và thiết bị y tế an phú|màuxanhhộp50chiếc|cái` |
| 11 | `đầu tư y tế an phú|bộkhoáchia3códâydài25cm50cm100cm|cái` | `dược phẩm và thiết bị y tế an phú|bộkhoáchia3códâydài25cm50c` |
| 1 | `đầu tư y tế an phú|alcoholpad60x60mm|miếng` | `dược phẩm và thiết bị y tế an phú|alcoholpad60x60mm|miếng` |
| 8 | `đầu tư y tế an phú|anphuoxygencannula|cái` | `dược phẩm và tbyt an phú|anphuoxygencannula|cái` |
| 1 | `đầu tư y tế an phú|queđèlưỡigỗsterile|que` | `dược phẩm và tbyt an phú|queđèlưỡigỗsterile|que` |
| 1 | `đầu tư y tế an phú|alphmed|hộp` | `an phú|alphmed|hộp` |
| 14 | `đầu tư y tế an phú|egggel|chai` | `dược phẩm và thiết bị y tế an phú|egggel|chai` |
| 1 | `đầu tư y tế an phú|starsonog|bình 5 lít` | `dược phẩm và thiết bị y tế an phú|starsonog|bình 5 lít` |
| 1 | `đầu tư y tế an phú|sterile|hộp` | `an phú|sterile|hộp` |
| 1 | `đầu tư y tế an phú|queđèlưỡigỗsterile|que` | `an phú|queđèlưỡigỗsterile|que` |
| 7 | `đầu tư y tế an phú|goodgo19cmx6cm|miếng` | `dược phẩm và thiết bị y tế an phú|goodgo19cmx6cm|miếng` |
| 1 | `đầu tư y tế an phú|bdyr2505|cuộn` | `dược phẩm và thiết bị y tế an phú|bdyr2505|cuộn` |
| 1 | `đầu tư y tế an phú|apnumberone|cái` | `dược phẩm và tbyt an phú|apnumberone|cái` |
| 25 | `đầu tư y tế an phú|starsonog|can` | `dược phẩm và thiết bị y tế an phú|starsonog|can` |
| 1 | `đầu tư y tế an phú|trơnplainapnumberone|cái` | `an phú|trơnplainapnumberone|cái` |
| 1 | `đầu tư y tế an phú|queđèlưỡigỗalphamed|cây` | `dược phẩm và thiết bị y tế an phú|queđèlưỡigỗalphamed|cây` |
| 5 | `đầu tư y tế an phú|egggel|lọ` | `dược phẩm và thiết bị y tế an phú|egggel|lọ` |
| 1 | `đầu tư y tế an phú|heparinlithium|ống` | `an phú|heparinlithium|ống` |
| 1 | `đầu tư y tế an phú|anphuurinebagalphamedurinebag|cái` | `dược phẩm và thiết bị y tế an phú|anphuurinebagalphamedurine` |
| 1 | `đầu tư y tế an phú|queđèlưỡigỗanphú|cái` | `dược phẩm và thiết bị y tế an phú|queđèlưỡigỗanphú|cái` |

30 cặp nhiều dòng nhất — phương án a1

| dòng | key cũ | key mới |
|---|---|---|
| 34 | `đầu tư y tế an phú|hl012|ống` | `an phú|hl012|ống` |
| 29 | `đầu tư y tế an phú|e2012|ống` | `an phú|e2012|ống` |
| 29 | `đầu tư y tế an phú|egggel|tuýp` | `dược phẩm và thiết bị y tế an phú|egggel|tuýp` |
| 25 | `đầu tư y tế an phú|starsonog|can` | `dược phẩm và thiết bị y tế an phú|starsonog|can` |
| 24 | `đầu tư y tế an phú|apmgs1|can` | `an phú|apmgs1|can` |
| 20 | `đầu tư y tế an phú|starsonog|lít` | `dược phẩm và thiết bị y tế an phú|starsonog|lít` |
| 19 | `đầu tư y tế an phú|anphusuctioncatheter|cái` | `dược phẩm và tbyt an phú|anphusuctioncatheter|cái` |
| 18 | `đầu tư y tế an phú|anphusuctioncatheter|cái` | `dược phẩm và thiết bị y tế an phú|anphusuctioncatheter|cái` |
| 18 | `đầu tư y tế an phú|bn68|cái` | `dược phẩm và thiết bị y tế an phú|bn68|cái` |
| 17 | `đầu tư y tế an phú|anphuoxygencannula|cái` | `dược phẩm và thiết bị y tế an phú|anphuoxygencannula|cái` |
| 16 | `đầu tư y tế an phú|dâynốibơmtiêmtruyềndịchanphú|cái` | `dược phẩm và thiết bị y tế an phú|dâynốibơmtiêmtruyềndịchanp` |
| 14 | `đầu tư y tế an phú|egggel|chai` | `dược phẩm và thiết bị y tế an phú|egggel|chai` |
| 14 | `đầu tư y tế an phú|starsonog|can` | `an phú|starsonog|can` |
| 14 | `đầu tư y tế an phú|c8012|ống` | `an phú|c8012|ống` |
| 14 | `đầu tư y tế an phú|dâyhútdịchphẫuthuậtnhựaanphú|cái` | `dược phẩm và thiết bị y tế an phú|dâyhútdịchphẫuthuậtnhựaanp` |
| 13 | `đầu tư y tế an phú|anphusilktape250|cuộn` | `an phú|anphusilktape250|cuộn` |
| 12 | `đầu tư y tế an phú|beautifuldream|cái` | `dược phẩm và thiết bị y tế an phú|beautifuldream|cái` |
| 12 | `đầu tư y tế an phú|anphusilktape250|cuộn` | `dược phẩm và thiết bị y tế an phú|anphusilktape250|cuộn` |
| 11 | `đầu tư y tế an phú|apmgs1|lít` | `an phú|apmgs1|lít` |
| 11 | `đầu tư y tế an phú|trơnplain|cái` | `an phú|trơnplain|cái` |
| 11 | `đầu tư y tế an phú|băngthun3in2mócbăngthun4in3móc|cuộn` | `dược phẩm và thiết bị y tế an phú|băngthun3in2mócbăngthun4in` |
| 11 | `đầu tư y tế an phú|bn15|cái` | `dược phẩm và thiết bị y tế an phú|bn15|cái` |
| 11 | `đầu tư y tế an phú|bộkhoáchia3códâydài25cm50cm100cm|cái` | `dược phẩm và thiết bị y tế an phú|bộkhoáchia3códâydài25cm50c` |
| 10 | `đầu tư y tế an phú|psn10|cái` | `an phú|psn10|cái` |
| 10 | `đầu tư y tế an phú|bn68|cái` | `an phú|bn68|cái` |
| 9 | `đầu tư y tế an phú|pp|kg` | `an phú|pp|kg` |
| 9 | `đầu tư y tế an phú|psn5|cái` | `an phú|psn5|cái` |
| 9 | `đầu tư y tế an phú|queđèlưỡigỗsterile|cái` | `dược phẩm và thiết bị y tế an phú|queđèlưỡigỗsterile|cái` |
| 9 | `đầu tư y tế an phú|queđèlưỡigỗsterile|cái` | `dược phẩm và tbyt an phú|queđèlưỡigỗsterile|cái` |
| 9 | `đầu tư y tế an phú|dâyxôngdạdày|cái` | `dược phẩm và thiết bị y tế an phú|dâyxôngdạdày|cái` |
Sau a1, key `đầu tư y tế an phú` còn 1,939 dòng / 121 chuỗi gốc; trong đó 0 dòng (0 chuỗi) có chữ 'dược phẩm / DP / TBYT' và không có 'đầu tư' trong chuỗi gốc — nghi vẫn là pháp nhân dược phẩm:
  
  Chuỗi gốc có chữ 'đầu tư' (đúng pháp nhân Đầu tư Y tế An Phú): 1,930 dòng (118 chuỗi). Chuỗi gốc chỉ là 'An Phú' trần: 0 dòng (không phân biệt được).

## (d) Sterimed

### Bỏ alias chuỗi ghép s.r.o Séc / SAS Pháp
- Dòng đổi `manufacturer_key`: 10 (0.001% Silver); trong đó identified: 10.
- `comparison_key` bị ảnh hưởng (identified): 10 key cũ → 10 key mới; key cũ tách thành ≥ 2 key mới: 0.
- Chuyển key (cũ → mới: dòng), 12 lớn nhất: `sterimed surgicals india`→`sterimed s r o séc eu sterimed sas pháp eu`: 10
Chuỗi gốc chứa 'sterimed' (key hiện tại → key sau sửa: dòng):

  - `'Sterimed Surgicals India Pvt. Ltd.'`: `sterimed surgicals india` → `sterimed surgicals india`: 72
  - `'Sterimed Medical Devices Pvt. Ltd'`: `sterimed medical device` → `sterimed medical device`: 67
  - `'Sterimed'`: `sterimed surgicals india` → `sterimed surgicals india`: 19
  - `'Sterimed s.r.o/ Séc (EU); \r\nSterimed SAS/ Pháp (EU)'`: `sterimed surgicals india` → `sterimed s r o séc eu sterimed sas pháp eu`: 10
  - `'Sterimed Surgicals India Pvt. Ltd'`: `sterimed surgicals india` → `sterimed surgicals india`: 8
  - `'Sterimed Medical Devices Pvt. Ltd.'`: `sterimed medical device` → `sterimed medical device`: 8
  - `'Sterimed Surgicals (India) Pvt. Ltd'`: `sterimed surgicals india` → `sterimed surgicals india`: 4
  - `'Sterimed Medical Devices Pvt. Ltd/'`: `sterimed medical device` → `sterimed medical device`: 3
  - `'Sterimed Medical Devices Pvt. Ltd/ Ấn Độ'`: `sterimed medical device` → `sterimed medical device`: 3
  - `'STERIMED s.r.o'`: `sterimed surgicals india` → `sterimed surgicals india`: 3
  - `'Sterimed Surgicals India Pvt. Ltd.'`: `sterimed surgicals india` → `sterimed surgicals india`: 2
  - `'Sterimed Surgicals (I) Pvt.Ltd'`: `sterimed surgicals i` → `sterimed surgicals i`: 2
  - `'Sterimed Surgicals'`: `sterimed surgicals india` → `sterimed surgicals india`: 2
  - `'Sterimed'`: `sterimed surgicals india` → `sterimed surgicals india`: 1

Hạn chế: chuỗi `STERIMED s.r.o` (3 dòng) và `Sterimed` (19 dòng, xuất xứ Ấn Độ) cùng ra core key `sterimed`, nên bỏ alias không tách được hai chuỗi này; cần luật theo chuỗi gốc (config mới) nếu muốn tách. 13 dòng, ảnh hưởng nhỏ.

## (b) Ô hãng dạng danh sách đánh số

Chuỗi gốc khớp mẫu 'số 1 ... số 2 ...': 268 chuỗi / 713 dòng (0.071%); theo tier: {'identified': 671, 'unidentified': 5, 'pending': 37}.
Mẫu 15 chuỗi (ngẫu nhiên, seed): `1. Hệ thống thăm dò điện sinh lý: Hãng sản xuất (máy chính): CardioTek B.V. 2. M`; `1. Medtronic Sofamor Danek Manufacturing  2. Medtronic Medical Costa Rica S.R.L`; `Hãng sản xuất 1: B-One Ortho Corp.;  Hãng sản xuất 2: b-ONE Medical (Beijing) C`; `1. Becton Dickinson Caribe, Ltd.;  2. Becton, Dickinson and Company (BD) Integr`; `1. Bộ camera nội soi: Richard Wolf GmbH 2. Nguồn sáng LED: Richard Wolf GmbH 3. `; `1. Máy tính Hãng sản xuất: Thương hiệu Thánh Gióng 2. Máy in Xuất xứ: Việt Nam (`; `1. Goodman Co.,Ltd.Goodman Research Center (Số lượng: 5 cái) 2. Goodman Medica`; `1. Becton Dickinson Hungary Kft. 2. BD Biosciences-Pharmigen (a unit of Becton,`; `1. Becton Dickinson Caribe, Ltd./ Puerto Rico, Mỹ; 2. Becton, Dickinson and Comp`; `Hãng sản xuất:  1. Becton Dickinson Caribe, Ltd. 2. Becton, Dickinson and Comp`; `+ Hãng sản xuất/ Tên cơ sở sản xuất máy chính bước 1: Plexus Manufacturing Sdn. `; `1. Macherey-Nagel GmbH & Co. KG, Germany 2. Vela Operations Singapore Pte Ltd, S`; `1. Medtronic Puerto Rico Operations, Co 2. Medtronic Sofamor Danek Deggendorf G`; `1. Techcord Co.,Ltd. 2. Shanghai Forerunner Medical Technology Co., Ltd 3. Vimex`; `1. B35200: Medtronic Puerto Rico Operations Co., Juncos 2. TH91D02: Medtronic Ne`

Trong đó không có ≥ 4 ký tự chữ giữa/sau mỗi số (nghi dương tính giả, vd 'Model 1 2'): 9 chuỗi: `1. 3M Unitek OrthodonticProducts 
2. 3M POLAND`; `1. 3M Unitek Orthodontic Products
2. Viant Upland`; `1. Synnex FPT (thuộc FPT)
2. APC`; `1. 37612: Medtronic Puerto Rico Operations Co., Ju`; `1. B35200: Medtronic Puerto Rico Operations Co., J`; `1. 37612: Medtronic Puerto Rico Operations Co., Ju`

15 chuỗi nhiều dòng nhất:

  - (50) `1. Medtronic Puerto Rico Operations, Co. 2. Medtronic Sofamor Danek Deggendorf GmbH` → key `medtronic sofamor danek deggendorf`
  - (41) `1. Warsaw Orthopedic, Inc. (also known as Medtronic Sofamor Danek Manufacturing)  2. Medtronic Puer` → key `1 warsaw orthopedic inc also known as medtronic sofamor danek manufact`
  - (38) `1. Warsaw Orthopedic, Inc. (also known as Medtronic Sofamor Danek Manufacturing)  2. Medtronic Medi` → key `1 warsaw orthopedic inc also known as medtronic sofamor danek manufact`
  - (33) `1. Bio-Rad Laboratories Inc., Mỹ sản xuất cho Beckman Coulter Ireland Inc., Ai-len 2. Bio-Rad Labora` → key `1 bio rad laboratories inc mỹ beckman coulter ireland inc ai len 2 bio`
  - (30) `1. Microgenics Corporation, Mỹ 2. Microgenics Corporation, Mỹ 3. Microgenics Corporation, Mỹ` → key `1 microgenics corporation mỹ 2 microgenics corporation mỹ 3 microgenic`
  - (19) `1. Medtronic Puerto Rico Operations, Co. 2. Medtronic Sofamor Danek Deggendorf GmbH` → key `medtronic sofamor danek deggendorf`
  - (18) `1. Becton Dickinson and Company (BD), BD Diagnostic Systems 2. Becton, Dickinson and Company` → key `1 becton dickinson and company bd bd diagnostic system 2 becton dickin`
  - (18) `1. Warsaw Orthopedic, Inc. (also known as Medtronic Sofamor Danek Manufacturing) 2. Medtronic Medica` → key `1 warsaw orthopedic inc also known as medtronic sofamor danek manufact`
  - (15) `1. Medtronic Puerto Rico Operations, Co. 2. Medtronic Medical Costa Rica S.R.L.` → key `1 medtronic puerto rico operations co 2 medtronic medical costa rica`
  - (15) `1. Mani Hanoi Co.,Ltd 2. Mani, Inc.,` → key `1 mani hanoi co ltd 2 mani`
  - (14) `1. Medtronic Sofamor Danek Manufacturing 2. Medtronic Medical Costa Rica S.R.L.` → key `1 medtronic sofamor danek manufacturing 2 medtronic medical costa rica`
  - (14) `1. Warsaw Orthopedic, Inc. (also known as Medtronic Sofamor Danek Manufacturing) 2. Medtronic Puerto` → key `1 warsaw orthopedic inc also known as medtronic sofamor danek manufact`
  - (13) `1. Hart Biologicals Ltd 2. Pentapharm AG` → key `1 hart biologicals ltd 2 pentapharm`
  - (13) `1. Medtronic Sofamor Danek Manufacturing 2. Medtronic Medical Costa Rica S.R.L.` → key `1 medtronic sofamor danek manufacturing 2 medtronic medical costa rica`
  - (12) `1. Becton Dickinson Hungary Kft. 2. BD Biosciences-Pharmigen (a unit of Becton, Dickinson and Compa` → key `1 becton dickinson hungary kft 2 bd biosciences pharmigen a unit of be`

Đề xuất: chỉ GẮN CỜ `manufacturer_nhieu_hang` (không đổi key); tách hãng từng phần là việc khác.

## (c) Tên đại diện

- Đích alias (key đại diện) là địa danh/từ chung trần: 1 / 1133 cụm: `ningbo` (gồm 1 alias)
- Key hãng (toàn Silver, kể cả không alias) là địa danh/từ chung trần: 48 key, 1,248 dòng (vd `tianjin` 245; `prime` 212; `biotech` 142; `jiangsu` 87; `vĩnh phúc` 85; `ningbo` 82; `zibo` 80; `shanghai` 45).
- Cụm có đích là địa danh trần và còn thành viên khác: 0; đại diện thay thế đề xuất: 

- Ứng viên địa danh trần CHƯA nằm trong `PLACE_NAMES` (key một từ và là từ đầu của >= 5 key khác): 174 key, 52,730 dòng. Danh sách 40 key nhiều dòng nhất để chủ dự án duyệt (có cả thương hiệu thật như `abbott`, `mindray`, không tự đưa vào luật): `abbott` (5254); `sysmex` (4318); `biomerieux` (4060); `tanaphar` (3901); `merck` (3459); `covidien` (3436); `merufa` (2761); `mani` (2678); `3m` (2070); `ethicon` (1992); `semind` (1872); `microgenics` (1744); `fujifilm` (1558); `gc` (1054); `nipro` (1002); `xilong` (858); `denka` (760); `citotest` (723); `implantcast` (600); `biotronik` (584); `arthrex` (561); `teknimed` (522); `corning` (507); `integra` (373); `spectrum` (366); `surgtech` (366); `medtronic` (302); `qiagen` (293); `omron` (289); `turkuaz` (275); `dialab` (249); `arthrocare` (248); `eppendorf` (221); `limacorporate` (208); `sony` (199); `cliniqa` (183); `canon` (179); `dentsply` (140); `meditop` (133); `biopsybell` (124)
- Tên hiển thị (mode chuỗi gốc, như `dim_hang.ten_hien_thi`) → đề xuất: dòng đầu, bỏ phần sau ' / ' (nước), bỏ hậu tố pháp lý (Co., Ltd, Sti, S.A.E, GmbH & Co. KG...), bỏ nhãn/danh sách (giữ nguyên nếu không làm sạch được), tránh chuỗi gốc là địa danh trần. Key đổi tên hiển thị: 9,255 / 20,017; dòng: 390,046; bản cũ có hậu tố pháp lý: 6,509 key.

50 key ngẫu nhiên đổi tên hiển thị (seed):

| dòng | trước | sau |
|---|---|---|
| 5 | `'IMPROGEN DIAGNOSTIK KIMYA SAN. & TIC.LTD.ŞTI.'` | `IMPROGEN DIAGNOSTIK KIMYA` |
| 2 | `'Xilong Sicientific Co.,Ltd'` | `Xilong Sicientific` |
| 1 | `'Macropharm Srl'` | `Macropharm` |
| 1 | `'NINGBO ΚΑΙΡΟ ELECTRON INSTRUMENT AND METER CO., LTD'` | `NINGBO ΚΑΙΡΟ ELECTRON INSTRUMENT AND METER` |
| 104 | `'Shouguang Nuomeng Chemical Co., Ltd'` | `Shouguang Nuomeng Chemical` |
| 1 | `'Guangzhou Biotron Technology Co., Ltd./ Trung Quốc'` | `Guangzhou Biotron Technology` |
| 2 | `'United Orthopedic Corporation; Synimed (Synergie Ingénierie '` | `United Orthopedic Corporation; Synimed (Synergie Ingénierie ` |
| 3 | `'A & T Corporation, Nhật Bản sản xuất cho Beckman Coulter, In'` | `A & T Corporation, Nhật Bản sản xuất cho Beckman Coulter, In` |
| 4 | `'DLR Medikal San. Ve Dis Tic. Ltd. Sti'` | `DLR Medikal San.Ve Dis` |
| 236 | `'Hangzhou Biotest Biotech Co., Ltd'` | `Hangzhou Biotest Biotech` |
| 38 | `'Coricama SRL'` | `Coricama` |
| 377 | `'Hong Phat tech co., Ltd'` | `Hong Phat tech` |
| 1 | `'Changshu Taida Plastic Industry Co., Ltd'` | `Changshu Taida Plastic Industry` |
| 1 | `'Hãng sản xuất: B. Braun Medical Industries Snd. Bhd.,\r\n(Hãng'` | `Hãng sản xuất: B. Braun Medical Industries Snd. Bhd.,
(Hãng` |
| 34 | `'Lotus Surgicals Pvt Ltd.'` | `Lotus Surgicals` |
| 13 | `'- Abbott Medical Costa Rica Ltda.;\r\n- Irvine Biomedical, Inc'` | `Abbott Medical Costa Rica Ltda` |
| 3 | `'DA TECH Co., Ltd./ Hàn Quốc'` | `DA TECH` |
| 6 | `'Sinapi Biomedical (Pty) Ltd'` | `Sinapi Biomedical (Pty)` |
| 5 | `'Adler Ortho S.p.A, Tecres S.p.A.'` | `Adler Ortho` |
| 3 | `'Hãng sản xuất (máy chính): JPI Healthcare Co., Ltd'` | `JPI Healthcare` |
| 66 | `'BETATECH MEDİKAL CİHAZLAR İÇ VE DIŞ TİC.LTD.ŞTİ'` | `BETATECH MEDİKAL CİHAZLAR İÇ VE DIŞ` |
| 7 | `'St. Jude Medical Operations (M) Sdn. Bhd.'` | `St. Jude Medical Operations (M)` |
| 7 | `'Towa Medical Instruments Co., Ltd.'` | `Towa Medical Instruments` |
| 3157 | `'Fujirebio Inc.'` | `Fujirebio` |
| 1 | `'Mũ phẫu thuật/ Công ty TNHH thiết bị y tế Damedco/ Việt Nam'` | `Mũ phẫu thuật` |
| 9 | `'DIXION VERTRIEB MEDIZINISCHER GERÄTE GMBH'` | `DIXION VERTRIEB MEDIZINISCHER GERÄTE` |
| 23 | `'S&G Biotech Inc'` | `S&G Biotech` |
| 1 | `'Hega-Medical GmbH'` | `Hega-Medical` |
| 42 | `'KUBOTA Manufacturing Corporation'` | `KUBOTA Manufacturing` |
| 1 | `'Merete GmbH'` | `Merete` |
| 2 | `'Casper Electric Vietnam Co.,Ltd'` | `Casper Electric Vietnam` |
| 5 | `'Biomerieux Espana S.A'` | `Biomerieux Espana` |
| 1 | `'KAII Medical (Guangzhou) Co. Ltd'` | `KAII Medical (Guangzhou)` |
| 5 | `'ERBAGIL S.R.L'` | `ERBAGIL` |
| 2 | `'Guangzhou Sunwin Technology  Co.Limited'` | `Guangzhou Sunwin Technology` |
| 7 | `'LeadSurgical Medical Technology Co.,'` | `LeadSurgical Medical Technology` |
| 8 | `'AMOS SCIENTIFIC PTY. LTD'` | `AMOS SCIENTIFIC PTY` |
| 1 | `'Nihon Seimitsu Sokki Co.,Ltd + ONBO Electronic (Shenzhen) Co'` | `Nihon Seimitsu Sokki Co.,Ltd + ONBO Electronic (Shenzhen)` |
| 2 | `'NORMMED MEDIKAL SANAYI VE TICARET ANONIM SIRKETI Norm Tibbi '` | `NORMMED MEDIKAL SANAYI VE TICARET ANONIM SIRKETI Norm Tibbi ` |
| 1 | `'Rovers Medical Devices B.V./ Thermo Fisher Scientific, Inc.'` | `Rovers Medical Devices` |
| 13 | `'GE Medical Systems Information\r\nTechnologies Critikon de Mex'` | `GE Medical Systems Information` |
| 1 | `'2401130ĐKLH/BYT-HTTB;Siemens Healthcare Diagnostics Products'` | `2401130ĐKLH/BYT-HTTB;Siemens Healthcare Diagnostics Products` |
| 1 | `'Flex Precision Plastics Solutions (Switzerland) AG/\r\nNolato '` | `Flex Precision Plastics Solutions (Switzerland)` |
| 5 | `'Hãng sản xuất hệ thống máy chính:  Siemens Shenzhen Magnetic'` | `Hãng sản xuất hệ thống máy chính:  Siemens Shenzhen Magnetic` |
| 49 | `'LG Electronics Inc'` | `LG Electronics` |
| 2 | `'T-Biyoteknoloji \nLaboratuvar Estetik Medikal Kozmetik San. T'` | `T-Biyoteknoloji` |
| 2 | `'Agappe Diagnosstics Ltd'` | `Agappe Diagnosstics` |
| 2 | `'CMGBASE Co., Ltd.'` | `CMGBASE` |
| 3 | `'Jabil Healthcare, Nypro Healthcare GmbH, Germany / Balda Med'` | `Jabil Healthcare, Nypro Healthcare GmbH, Germany` |
| 1 | `'Diasource ImmunoAssays S.A.,'` | `Diasource ImmunoAssays` |

30 key nhiều dòng nhất đổi tên hiển thị:

| dòng | trước | sau |
|---|---|---|
| 33836 | `'Roche Diagnostics GmbH'` | `Roche Diagnostics` |
| 8021 | `'MTI Diagnostics GmbH'` | `MTI Diagnostics` |
| 7344 | `'Aesculap AG'` | `Aesculap` |
| 6664 | `'Randox Laboratories Ltd'` | `Randox Laboratories` |
| 6501 | `'Siemens Healthcare Diagnostics Inc.'` | `Siemens Healthcare Diagnostics` |
| 6243 | `'Erba Lachema S.R.O'` | `Erba Lachema` |
| 6180 | `'Ningbo Greetmed Medical Instruments Co., Ltd'` | `Ningbo Greetmed Medical Instruments` |
| 5276 | `'CPT'` | `Công ty TNHH Chỉ Phẫu Thuật CPT` |
| 5254 | `'Abbott GmbH, Đức'` | `Abbott Diagnostics Korea` |
| 4060 | `'BioMerieux Inc'` | `BioMerieux` |
| 4057 | `'Tosoh Corporation'` | `Tosoh` |
| 3662 | `'Medicon Hellas S.A'` | `Medicon Hellas` |
| 3157 | `'Fujirebio Inc.'` | `Fujirebio` |
| 3025 | `'Ashitaka Factory of Terumo Corporation'` | `Ashitaka Factory of Terumo` |
| 2734 | `'Oxoid Limited'` | `Oxoid` |
| 2714 | `'Ventana Medical Systems, Inc.'` | `Ventana Medical Systems` |
| 2653 | `'Nihon Kohden Tomioka Corporation'` | `Nihon Kohden Tomioka` |
| 2477 | `'SFRI SAS'` | `SFRI` |
| 2381 | `'Biolabo S.A.S.'` | `Biolabo` |
| 2324 | `'Bio-Rad Laboratories Inc.'` | `Bio-Rad Laboratories` |
| 2255 | `'Tianjin Grand Paper Industry Co., Ltd'` | `Tianjin Grand Paper Industry` |
| 2223 | `'KARL STORZ SE & Co. KG'` | `KARL STORZ SE` |
| 2195 | `'Himedia'` | `Himedia Laboratories` |
| 2187 | `'Boston Scientific Corporation'` | `Boston Scientific` |
| 2167 | `'SMI AG'` | `SMI A.G` |
| 2141 | `'Medica Corporation'` | `Medica` |
| 2048 | `'DIAGNOSTICA STAGO S.A.S'` | `DIAGNOSTICA STAGO` |
| 1993 | `'Ningbo Great Mountain Medical Instruments Co.,Ltd'` | `Ningbo Great Mountain Medical Instruments` |
| 1992 | `'Ethicon, Inc.'` | `Ethicon` |
| 1904 | `'InTec Products, Inc'` | `InTec Products` |
- Ca đã biết `đầu tư y tế an phú` (3295 dòng): `An Phú` → `An Phú`
- Ca đã biết `wujiang` (110 dòng): `Wujiang Jiachen Acupuncture Devices Co., Ltd` → `Wujiang`
- Ca đã biết `tianjin` (245 dòng): `Tianjin` → `Tianjin`
- Ca đã biết `aysam ortopedi ve tibbi aletler san tic ltd sti` (1223 dòng): `Aysam Ortopedi ve Tibbi Aletler San. Tic. Ltd. Sti` → `Aysam Ortopedi ve Tibbi Aletler`
- Ca đã biết `pharmaplast s a e` (156 dòng): `Pharmaplast S.A.E` → `Pharmaplast`

Độ phủ nếu làm danh sách tên hiển thị THỦ CÔNG theo key nhiều dòng nhất: top 100: 46.8% dòng có hãng; top 300: 65.4% dòng có hãng; top 500: 73.5% dòng có hãng; top 1000: 83.3% dòng có hãng; top 3000: 93.5% dòng có hãng

Ca thất bại của regex (nhìn thấy ở các ca đã biết ở trên): key `wujiang` ra tên hiển thị `Wujiang` (chuỗi gốc trần 'Wujiang' thắng vì không nằm trong PLACE_NAMES); `Aysam ... San. Tic. Ltd. Sti` còn sót 'San. Tic' nếu danh sách hậu tố thiếu từ Thổ Nhĩ Kỳ; cụm An Phú vẫn hiện 'An Phú' (chuỗi gốc phổ biến nhất). Kết luận: regex một mình chưa đủ; cần danh sách ghi đè cho key lớn hoặc chủ dự án chọn phương án.

Hạn chế: bỏ hậu tố bằng regex có thể cắt nhầm; kiểm 50 mẫu trước khi áp. Chỉ áp cho TÊN HIỂN THỊ, không đổi key. Chuỗi gốc là danh sách/nhãn không được làm sạch (giữ nguyên) — xem mục (b).