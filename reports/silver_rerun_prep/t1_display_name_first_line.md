# Mục 1 — Tên hiển thị hàng hóa (mô phỏng chỉ đọc), phương án nhiều dòng = first_line

Silver run hiện hành, dòng identified 642,858; sản phẩm (comparison_key) 206,205; tên gốc phân biệt (key, tên, model) 477,897.

## Ảnh hưởng

- Dòng identified có tên đổi sau làm sạch (so với tên gốc chỉ gộp khoảng trắng): 3,878 (0.60%).
- Sản phẩm đổi TÊN ĐẠI DIỆN: 19,460 / 206,205 (9.44%); số dòng thuộc các sản phẩm đó: 87,077. Theo nguyên nhân: tên đại diện CŨ bị làm sạch = 1,207; đại diện cũ sạch nhưng đổi vì đếm lại sau làm sạch (các biến thể gộp) hoặc hòa chọn tên ngắn hơn = 18,253.
- Nếu hòa vẫn theo THỨ TỰ CHỮ như hiện tại (không ưu tiên tên ngắn): sản phẩm đổi tên đại diện = 2,043 (chỉ do làm sạch/đếm lại); phần còn lại (17,417) đổi chỉ vì luật 'hòa → tên ngắn hơn'.
- Theo luật (dòng identified | số tên gốc phân biệt):
  - `dong_dau`: 3,235 dòng | 3,138 tên
  - `ma_catalogue_trung_model`: 263 dòng | 259 tên
  - `so_tt_ngoac`: 211 dòng | 211 tên
  - `so_tt_cham`: 120 dòng | 119 tên
  - `gach_dau_dong`: 79 dòng | 79 tên
  - `nhay_dau`: 29 dòng | 29 tên
  - `so_dem_sau_gach`: 6 dòng | 6 tên
- Tên bắt đầu bằng chữ số (identified): 726 dòng; trong đó bị luật đổi: 369 (50.8%). Phần còn lại giữ nguyên (hóa chất, kích cỡ...).

## Trường hợp luật có thể làm hỏng dữ liệu đúng (kiểm tra tất cả tên bắt đầu bằng chữ số bị đổi)

Tên bắt đầu bằng chữ số mà bị đổi: 368 tên phân biệt. 40 tên nhiều dòng nhất:

| dòng | tên gốc | sau làm sạch | luật |
|---|---|---|---|
| 2 | `'3. Xilanh bơm phồng bóng có đồng hồ đo áp lực'` | `Xilanh bơm phồng bóng có đồng hồ đo áp lực` | so_tt_cham |
| 1 | `'3. Băng thun 3 móc'` | `Băng thun 3 móc` | so_tt_cham |
| 1 | `'6. Bơm tiêm 5ml'` | `Bơm tiêm 5ml` | so_tt_cham |
| 1 | `'11. Chỉ Caresilk (Silk) số 3/0, kim tam giác, dài 26 mm, S20E26'` | `Chỉ Caresilk (Silk) số 3/0, kim tam giác, dài 26 mm, S20E26` | so_tt_cham |
| 1 | `'27. Găng tay sản khoa'` | `Găng tay sản khoa` | so_tt_cham |
| 1 | `'29. Giấy In Nhiệt 110mm'` | `Giấy In Nhiệt 110mm` | so_tt_cham |
| 1 | `'34. Gel siêu âm'` | `Gel siêu âm` | so_tt_cham |
| 1 | `'41. Mặt nạ thở oxy ECO có dây các cỡ'` | `Mặt nạ thở oxy ECO có dây các cỡ` | so_tt_cham |
| 1 | `'47. Nẹp đùi bàn chân chống xoay trái, phải 2,4,5,6,8'` | `Nẹp đùi bàn chân chống xoay trái, phải 2,4,5,6,8` | so_tt_cham |
| 1 | `'50. Nhiệt kế thuỷ ngân'` | `Nhiệt kế thuỷ ngân` | so_tt_cham |
| 1 | `'52. Ống nghiệm Heparin'` | `Ống nghiệm Heparin` | so_tt_cham |
| 1 | `'56. Dây garo có khóa'` | `Dây garo có khóa` | so_tt_cham |
| 1 | `'61. Đầu col xanh'` | `Đầu col xanh` | so_tt_cham |
| 1 | `'7. TG 440'` | `TG 440` | so_tt_cham |
| 1 | `'8. UA 440'` | `UA 440` | so_tt_cham |
| 1 | `'15. BCⅡ -Lyse'` | `BCⅡ -Lyse` | so_tt_cham |
| 1 | `'26. MEK-CAL (chất hiệu chuẩn)'` | `MEK-CAL (chất hiệu chuẩn)` | so_tt_cham |
| 1 | `'31. Que thử đường huyết'` | `Que thử đường huyết` | so_tt_cham |
| 1 | `'8. Bông không hút nước'` | `Bông không hút nước` | so_tt_cham |
| 1 | `'9. Bột bó 6 in x 4.5'` | `Bột bó 6 in x 4.5` | so_tt_cham |
| 1 | `'14. Chỉ Carelon (Nylon) số 3/0, kim tam giác, dài 26 mm, M20E26'` | `Chỉ Carelon (Nylon) số 3/0, kim tam giác, dài 26 mm, M20E26` | so_tt_cham |
| 1 | `'15. Đai cột sống'` | `Đai cột sống` | so_tt_cham |
| 1 | `'24. Gạc mét'` | `Gạc mét` | so_tt_cham |
| 1 | `'25. Gạc vaselin đắp bỏng'` | `Gạc vaselin đắp bỏng` | so_tt_cham |
| 1 | `'28. Găng tay trần (cao su chưa tiệt trùng)'` | `Găng tay trần (cao su chưa tiệt trùng)` | so_tt_cham |
| 1 | `'32. Dầu soi kính'` | `Dầu soi kính` | so_tt_cham |
| 1 | `'35. Kẹp rốn tiệt trùng'` | `Kẹp rốn tiệt trùng` | so_tt_cham |
| 1 | `'39. Kim tiêm số 18G'` | `Kim tiêm số 18G` | so_tt_cham |
| 1 | `'43. Nẹp cổ mềm các cỡ'` | `Nẹp cổ mềm các cỡ` | so_tt_cham |
| 1 | `'44. Nẹp vải cánh bàn tay trái, phải các số 6,7,8,9'` | `Nẹp vải cánh bàn tay trái, phải các số 6,7,8,9` | so_tt_cham |
| 1 | `'45. Nẹp cẳng tay dài trái, phải các số 3,5,6,7,8'` | `Nẹp cẳng tay dài trái, phải các số 3,5,6,7,8` | so_tt_cham |
| 1 | `'54. Sonde dạ dày cỡ các cỡ'` | `Sonde dạ dày cỡ các cỡ` | so_tt_cham |
| 1 | `'55. Nước Cất'` | `Nước Cất` | so_tt_cham |
| 1 | `'2. AST/GOT 330'` | `AST/GOT 330` | so_tt_cham |
| 1 | `'9. UREA 275'` | `UREA 275` | so_tt_cham |
| 1 | `'12. XL MULTICAL'` | `XL MULTICAL` | so_tt_cham |
| 1 | `'36. Hóa chất chuẩn máy huyết học TC hemaxa'` | `Hóa chất chuẩn máy huyết học TC hemaxa` | so_tt_cham |
| 1 | `'12.  Chỉ Caresilk (Silk) số 5/0, kim tam giác, dài 16 mm, S10E16'` | `Chỉ Caresilk (Silk) số 5/0, kim tam giác, dài 16 mm, S10E16` | so_tt_cham |
| 1 | `'38. Kim luồn ven số 24'` | `Kim luồn ven số 24` | so_tt_cham |
| 1 | `'48. Đai desault các số 2,4,6,7,8 trái phải'` | `Đai desault các số 2,4,6,7,8 trái phải` | so_tt_cham |

Tên dạng hóa chất/kích cỡ (số + `,` `-` `%` hoặc số thập phân ở đầu): 244 tên phân biệt; bị luật đổi: 2.
Ví dụ GIỮ nguyên: `3.5 mm Vít vỏ tự taro`; `3.5 mm Vít khóa tự taro`; `5.0 mm Vít khóa tự taro`; `4.5 mm Vít vỏ tự taro`; `2.7 mm Vít khóa tự taro`; `7.3 mm Vít rỗng ruột ren một phần. Tự ta`; `2.4 mm Vít vỏ tự taro`; `2.4 mm Vít khóa tự taro`; `7% BSA`; `5-(4-Dimethylaminobenzylidene)-rhodanine`; `4-Aminoantipyrine`; `4 - Aminobenzen sufonamid (Sulfanilamide`

Mã >= 6 chữ số đứng đầu tên: 227 tên; luật bỏ vì trùng model: 221; giữ vì không trùng model: 6. Ví dụ giữ: `09315284214 Elecsys proBNP II 300T e8`; `09043284190 Elecsys FT4 IV 300T`; `08445699190 A1CX3 200T C 503`; `07027699190 Progesterone G3 Elec.E2G300`; `07027249190 Estradiol G3 Elecsys E2G300`. Ví dụ bỏ: `292853	 Lumipulse G PSA-N Immunoreaction Cart`; `20766321322 CRP N CTRL 5X0,5ML`; `20753009190 NH3/ETH/CO2 Control A`; `20752401190 NH3/ETH/CO2 CONTROL N`; `20751995190 NH3/ETH/CO2 CALIBRATOR`

Tên nhiều dòng: 3,456 tên (3,553 dòng). Phương án B (nối dòng nếu ngắn <= 120 ký tự và dòng sau không phải gạch/số thứ tự) khác 'chỉ dòng đầu' ở 2,850 tên. Ví dụ tiêu đề bị ngắt dòng mà 'dòng đầu' làm cụt:
  - 'Thuốc thử xét nghiệm định lượng\nurea/urea nitrogen': dòng đầu = `Thuốc thử xét nghiệm định lượng` | nối = `Thuốc thử xét nghiệm định lượng urea/urea nitrogen`
  - 'Thuốc thử xét nghiệm định lượng\nprotein toàn phần': dòng đầu = `Thuốc thử xét nghiệm định lượng` | nối = `Thuốc thử xét nghiệm định lượng protein toàn phần`
  - 'Chất hiệu chuẩn xét nghiệm định lượng apolipoprotein A-1, apolipoprotein B,\nHDL-': dòng đầu = `Chất hiệu chuẩn xét nghiệm định lượng apolipoprotein A-1, apolipoprotein B,` | nối = `Chất hiệu chuẩn xét nghiệm định lượng apolipoprotein A-1, apolipoprotein B, HDL-Cholesterol, LDL-Cholesterol`
  - 'Thuốc thử xét nghiệm định lượng\ngamma-glutamyltransferase': dòng đầu = `Thuốc thử xét nghiệm định lượng` | nối = `Thuốc thử xét nghiệm định lượng gamma-glutamyltransferase`
  - 'Vít xương xốp 6.5mm đầu mũ vít hình lục giác,\r\ncác loại, các cỡ, titan': dòng đầu = `Vít xương xốp 6.5mm đầu mũ vít hình lục giác,` | nối = `Vít xương xốp 6.5mm đầu mũ vít hình lục giác, các loại, các cỡ, titan`
  - 'Ống nghiệm\nHeparin': dòng đầu = `Ống nghiệm` | nối = `Ống nghiệm Heparin`
  - 'Định lượng TSH \n(Thyroid Stimulating hormone)': dòng đầu = `Định lượng TSH` | nối = `Định lượng TSH (Thyroid Stimulating hormone)`
  - 'Định lượng FT4 \n(Free Thyroxine)': dòng đầu = `Định lượng FT4` | nối = `Định lượng FT4 (Free Thyroxine)`

## 50 sản phẩm đổi tên đại diện, ngẫu nhiên (seed 20261123)

| dòng | nguyên nhân | trước | sau |
|---|---|---|---|
| 2 | gộp/hòa | `'Phim X quang nha khoa 30 x 40mm và nước rửa'` | `Phim rửa liền xray` |
| 2 | gộp/hòa | `'Dây máy điện châm'` | `Máy điện châm` |
| 3 | gộp/hòa | `'Dung dịch rửa có tính kiềm rửa cuvet phản ứng máy xét nghiệm sinh hóa'` | `Dung dịch rửa kiềm dùng để rửa cuvet máy xét nghiệm sinh hóa` |
| 2 | gộp/hòa | `'Bàn thủ thuật (Bàn tiểu phẫu)'` | `Bàn tít dụng cụ` |
| 2 | gộp/hòa | `'Chất nhầy, dung dịch hỗ trợ dùng trong phẫu thuật đặt thủy tinh thể nhân tạo Pha'` | `Dịch nhày Hydroxypropyl Methylcellulose` |
| 3 | gộp/hòa | `'Cuvet+bi từ'` | `Cuvette` |
| 3 | gộp/hòa | `'Hóa chất xét nghiệm Định lượng Acid uric'` | `Mesure UA (Uric acid)` |
| 2 | gộp/hòa | `'Dây bơm cho máy xét nghiệm khí máu'` | `PrimePump Harness` |
| 2 | gộp/hòa | `'Nẹp DCP Large 10 lỗ(nẹp xương đùi bản rộng)'` | `Nẹp LC–DCP plate 4.5 mm 10 lỗ` |
| 2 | gộp/hòa | `'Kelly thẳng không mấu 16 cm'` | `Kelly thẳng không mấu 16cm` |
| 5 | gộp/hòa | `'Blood Agar'` | `Thạch máu` |
| 2 | gộp/hòa | `'Ống nghiệm chân không glucose 2ml vô trùng, phụ gia NaF 5.0 mg và potasium oxala'` | `Ống nghiệm lấy máu chân không glucose` |
| 2 | gộp/hòa | `'Bộ Stent graft cho động mạch chủ ngực 20-46 mm, kèm phụ kiện'` | `Stent graft bổ sung cho động mạch chủ ngực (20-46 mm)` |
| 16 | gộp/hòa | `'Dung dịch hóa chất xét nghiệm dùng trên máy khí máu loại S1'` | `Hóa chất khí máu 1` |
| 3 | gộp/hòa | `'Kéo vi phẫu thanh quản (thẳng)'` | `Kéo vi phẫu thanh quản thẳng` |
| 2 | gộp/hòa | `'Dung dịch Hematoxylin'` | `Hematoxylin` |
| 3 | gộp/hòa | `'Thuốc thử xét nghiệm kháng thể kháng HCV'` | `Thuốc thử định tính anti-HCV` |
| 1 | làm sạch | `'Dụng cụ khâu cắt\ndùng trong cắt trĩ'` | `Dụng cụ khâu cắt` |
| 3 | gộp/hòa | `'Chủng Clostridium pefringens (ATCC 13124)'` | `Chủng Clostridium perfingens` |
| 8 | gộp/hòa | `'Cáp Spo2 cho máy theo dõi bệnh nhân Phillips MX450'` | `Đầu đo bão hòa oxy cho máy GH 40i` |
| 2 | gộp/hòa | `'Cannuyn động mạch đùi trẻ em cỡ 10Fr'` | `Canuyn động mạch đùi cỡ 10Fr ECMO` |
| 2 | gộp/hòa | `'Nẹp khóa Titanium mõm khuỷu có móc'` | `Nẹp khóa mõm khuỷu có móc` |
| 2 | gộp/hòa | `'Kẹp phẫu tích vi phẫu có mấu Adson, thẳng, mảnh, răng 1x2, hàm rộng 0.8mm, dài 1'` | `Nhíp Adson Micro có mấu, dài 120-130mm` |
| 3 | gộp/hòa | `'Pince tam giác nghẹo (P) (Pince cá sấu)'` | `Pince vi phẫu nghẹo (T)` |
| 26 | gộp/hòa | `'MET Dipstick (Methamphetamines)'` | `Test Methamphetamin` |
| 2 | gộp/hòa | `'Thuốc thử xét nghiệm định lượng Valproic Acid'` | `Thuốc thử định lượng Vaproate` |
| 5 | gộp/hòa | `'Lọ nhựa đựng mẫu PS tiệt trùng 50ml'` | `Lọ đựng nước tiểu` |
| 2 | gộp/hòa | `'Găng phẫu thuật chưa tiệt trùng số 7, chiều dày 1 lớp ≥ 0,13 mm hoặc tương đương'` | `Găng tay phẫu thuật chưa tiệt trùng` |
| 3 | gộp/hòa | `'Chỉ khâu liền kim tổng hợp không tiêu đơn sợi'` | `Chỉ không tiêu 4/0 (P.T mạch máu)` |
| 1 | làm sạch | `'Ống cook-đặt nội khí\n quản khó'` | `Ống cook-đặt nội khí` |
| 5 | gộp/hòa | `'Bộ khăn phẫu thuật sanh mổ'` | `Bộ khăn sanh mổ` |
| 8 | gộp/hòa | `'Bộ tưới hút dùng một lần cho hệ thống phẫu thuật phaco'` | `Cassete máy Phaco` |
| 2 | gộp/hòa | `'Chỉ thị hóa học đa thông số (Hấp ướt), sử dụng bên trong gói dụng cụ kích thước '` | `Chỉ thị hóa học đa thông số vạch dịch chuyển cho hấp ướt` |
| 3 | gộp/hòa | `'Hóa chất định lượng Triglyceride'` | `Triglyceride` |
| 2 | gộp/hòa | `'Chất bôi trơn trong điều trị tủy EDTA'` | `Glyde ( bôi trơn ống tủy)` |
| 2 | gộp/hòa | `'Phin lọc khuẩn dùng cho máy đo chức năng hô hấp'` | `Phin lọc khuẩn dùng đo chức năng hô hấp` |
| 6 | gộp/hòa | `'Bộ dụng cụ hút đàm kín 72h'` | `Hút đàm kín` |
| 2 | gộp/hòa | `'Dây oxy có Mask trẻ em (không túi)'` | `Mask Oxy size S` |
| 3 | gộp/hòa | `'Hóa chất để định lượng nồng độ γ-GT trong huyết tương và huyết thanh'` | `Đo hoạt độ GGT (Gama Glutamyl Transferase)` |
| 3 | gộp/hòa | `'Dây dẫn nước nội soi loại thường'` | `Dây dẫn nước thường` |
| 3 | gộp/hòa | `'Dây dẫn trong can thiệp động mạch vành (guide wire) loại mềm, độ linh hoạt cao ('` | `Vi dây dẫn can thiệp tim mạch` |
| 2 | gộp/hòa | `'Bảng thông tin, truyền thông'` | `Bảng viết di động` |
| 2 | gộp/hòa | `'Túi máu 350ml'` | `Túi máu đơn` |
| 4 | gộp/hòa | `'Bộ hóa chất khử nhiễm'` | `Hóa chất` |
| 2 | gộp/hòa | `'Giường Bệnh nhân inox'` | `Giường bệnh Inox` |
| 3 | gộp/hòa | `'Vật liệu kiểm soát chất lượng các thông số xét nghiệm huyết học mức thấp'` | `Vật liệu kiểm soát chất lượng máy huyết học mức 1` |
| 2 | gộp/hòa | `'Băng phim trong cố định kim luồn cỡ 6 x 7cm loại xẻ rãnh'` | `Miếng dán trong suốt cố định kim luồn` |
| 2 | gộp/hòa | `'Bộ nong nhựa kèm amplatzer dùng trong tán sỏi thận qua da'` | `Bộ nong thận` |
| 2 | gộp/hòa | `'Vít mắt cá chân đường kính 4.5mm các cỡ'` | `Vít xương xốp 4.5mm` |
| 2 | gộp/hòa | `'Khung giá đỡ (stent) động mạch chậu tự nở tương thích dây dẫn 0.035"'` | `Stent động mạch chi các loại, các cỡ` |

## 30 sản phẩm đổi tên đại diện có nhiều dòng nhất

| dòng | nguyên nhân | trước | sau |
|---|---|---|---|
| 334 | gộp/hòa | `'Băng dính lụa 5cm x 5m'` | `Băng keo lụa` |
| 145 | gộp/hòa | `'Ống nghiệm nhựa PS 5ml nắp trắng, không nhãn'` | `Ống nghiệm nhựa có nắp` |
| 133 | gộp/hòa | `'Chương trình ngoại kiểm huyết học'` | `Chương trình Ngoại kiểm Huyết Học` |
| 121 | gộp/hòa | `'Biên bản cam kết thực hiện phẫu thuật, thủ thuật'` | `Tờ điều trị` |
| 99 | gộp/hòa | `'Mask thở oxy có túi dự trữ/Mask oxy nồng độ cao người lớn/trẻ em'` | `Mask thở oxy có túi` |
| 98 | gộp/hòa | `'Ống nghiệm nhựa có nắp'` | `Ống nghiệm nước tiểu` |
| 95 | gộp/hòa | `'Giấy in siêu âm'` | `Giấy siêu âm` |
| 93 | gộp/hòa | `'Test Dengue IgG/IgM'` | `Test nhanh Dengue IgG/IgM` |
| 90 | gộp/hòa | `'Chỉ khâu phẫu thuật liền kim Catgut Chromic số 2-0'` | `Chỉ tan tự nhiên 2/0, 75cm+Kim tròn 1/2C,25mm` |
| 79 | gộp/hòa | `'Túi tiệt trùng dạng dẹt 300mm x 200m'` | `Túi ép dẹt` |
| 75 | gộp/hòa | `'Phim X- quang các loại, các cỡ'` | `Phim XQ 20x25` |
| 74 | gộp/hòa | `'Vi ống thông hút huyết khối mạch não đường kính trong nhỏ'` | `Ống thông hút huyết khối mạch não đường kính trong nhỏ` |
| 73 | gộp/hòa | `'Khóa ba ngã có dây dẫn'` | `Khóa 3 chạc có dây nối` |
| 72 | gộp/hòa | `'Găng tay sử dụng trong thăm khám các loại, các cỡ'` | `Găng tay y tế` |
| 72 | gộp/hòa | `'Băng ghim cắt khâu tiêu hóa có 3 hàng ghim chiều cao thay đổi mỗi bên, dùng cho '` | `Băng ghim khâu cắt thẳng tự động (mổ mở) tương thích với dụng cụ khâu cắt thẳng ` |
| 72 | gộp/hòa | `'Găng sản khoa đã tiệt trùng'` | `Găng tay dài sản khoa` |
| 72 | gộp/hòa | `'Chất hiệu chuẩn xét nghiệm HDL-Cholesterol, LDL-Cholesterol'` | `Chất hiệu chuẩn xét nghiệm định lượng apolipoprotein A-1, apolipoprotein B,` |
| 71 | gộp/hòa | `'Test nhanh chẩn đoán viêm gan B'` | `Test HbsAg` |
| 71 | gộp/hòa | `'Bộ dây truyền dịch sử dụng một lần kim cánh bướm'` | `Dây truyền dịch` |
| 69 | gộp/hòa | `'Khay thử xét nghiệm định tính kháng nguyên NS1 của vi rút Dengue'` | `Test nhanh chẩn đoán sốt xuất huyết NS1` |
| 68 | gộp/hòa | `'Băng dính lụa 2,5cm x 5m'` | `Băng keo lụa` |
| 65 | gộp/hòa | `'Que thử xét nghiệm định tính kháng thể IgM, IgG kháng Mycobacterium tuberculosis'` | `Test lao` |
| 64 | gộp/hòa | `'Dụng cụ mở đường vào động mạch có van cầm máu'` | `Dụng cụ mở đường vào động mạch` |
| 64 | gộp/hòa | `'Thủy tinh thể nhân tạo mềm kéo dài tiêu cự.'` | `Thủy tinh thể đơn tiêu kéo dài tiêu cự` |
| 64 | gộp/hòa | `'Que lấy mẫu bệnh phẩm'` | `Tăm bông vô trùng` |
| 63 | gộp/hòa | `'Huyết áp kế người lớn (Cơ)'` | `Máy đo huyết áp cơ` |
| 62 | gộp/hòa | `'Kim chọc dò gây tê tuỷ sống các cỡ'` | `Kim chọc dò tủy sống` |
| 61 | gộp/hòa | `'Chương trình ngoại kiểm HbA1c'` | `Chương trình Ngoại kiểm HbA1c` |
| 61 | gộp/hòa | `'Kim chọc dò bơm xi măng vào thân đốt sống'` | `Kim chọc dò cuống sống` |
| 58 | gộp/hòa | `'Chương trình ngoại kiểm Đông máu'` | `Chương trình Ngoại kiểm Đông Máu` |

## Còn sót sau luật
Tên đại diện còn mở đầu bằng gạch/nháy/số thứ tự: 0 sản phẩm. Ví dụ: 