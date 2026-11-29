# Mục 1 — Tên hiển thị hàng hóa (mô phỏng chỉ đọc), phương án nhiều dòng = join_short

Silver run hiện hành, dòng identified 642,858; sản phẩm (comparison_key) 206,205; tên gốc phân biệt (key, tên, model) 477,897.

## Ảnh hưởng

- Dòng identified có tên đổi sau làm sạch (so với tên gốc chỉ gộp khoảng trắng): 937 (0.15%).
- Sản phẩm đổi TÊN ĐẠI DIỆN: 18,690 / 206,205 (9.06%); số dòng thuộc các sản phẩm đó: 86,020. Theo nguyên nhân: tên đại diện CŨ bị làm sạch = 336; đại diện cũ sạch nhưng đổi vì đếm lại sau làm sạch (các biến thể gộp) hoặc hòa chọn tên ngắn hơn = 18,354.
- Nếu hòa vẫn theo THỨ TỰ CHỮ như hiện tại (không ưu tiên tên ngắn): sản phẩm đổi tên đại diện = 1,247 (chỉ do làm sạch/đếm lại); phần còn lại (17,443) đổi chỉ vì luật 'hòa → tên ngắn hơn'.
- Theo luật (dòng identified | số tên gốc phân biệt):
  - `noi_dong_ngan`: 2,943 dòng | 2,850 tên
  - `dong_dau`: 292 dòng | 288 tên
  - `ma_catalogue_trung_model`: 263 dòng | 259 tên
  - `so_tt_ngoac`: 211 dòng | 211 tên
  - `so_tt_cham`: 120 dòng | 119 tên
  - `gach_dau_dong`: 79 dòng | 79 tên
  - `nhay_dau`: 29 dòng | 29 tên
  - `so_dem_sau_gach`: 6 dòng | 6 tên
- Tên bắt đầu bằng chữ số (identified): 726 dòng; trong đó bị luật đổi: 353 (48.6%). Phần còn lại giữ nguyên (hóa chất, kích cỡ...).

## Trường hợp luật có thể làm hỏng dữ liệu đúng (kiểm tra tất cả tên bắt đầu bằng chữ số bị đổi)

Tên bắt đầu bằng chữ số mà bị đổi: 352 tên phân biệt. 40 tên nhiều dòng nhất:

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

Tên dạng hóa chất/kích cỡ (số + `,` `-` `%` hoặc số thập phân ở đầu): 244 tên phân biệt; bị luật đổi: 0.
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
| 3 | gộp/hòa | `'Catheter chụp mạch não và mạch ngoại vi ái nước đủ hình dạng'` | `Ống thông dùng trong can thiệp` |
| 2 | gộp/hòa | `'Dung dịch nhuộm mô bệnh học (Harris hematoxylin for histology)'` | `Dung dịch nhuộm mô tế bào Hematoxylin` |
| 3 | gộp/hòa | `'Chỉ khâu không tiêu /Chỉ 2/0 , có kim tam giác'` | `Chỉ không tan cỡ số 2` |
| 3 | gộp/hòa | `'Dung dịch ly giải hồng cầu'` | `Dung dịch tách bạch cầu` |
| 5 | gộp/hòa | `'Vít cho nẹp xương ức 4 lỗ chữ L'` | `Vít xương ức dài 8-16mm` |
| 2 | gộp/hòa | `'Cảm biến lưu lượng cho máy giúp thở hãng GE'` | `Flow sensor máy thở GE R860` |
| 2 | gộp/hòa | `'Ống hút thai cỡ số 5 mm'` | `Ống hút thai số 5` |
| 5 | gộp/hòa | `'Chất tê bôi nướu răng (tê bôi)'` | `Tê Bôi` |
| 2 | gộp/hòa | `'Hóa chất định lượng Creatinin trong máu'` | `Xét nghiệm Creatinin` |
| 3 | gộp/hòa | `'Thòng lọng cắt Polyp trong nội soi tiêu hóa'` | `Thòng lọng nóng` |
| 3 | gộp/hòa | `'Nẹp khóa nén ép đầu dưới xương cánh tay mặt ngoài có móc; chất liệu Titanium.'` | `Nẹp khóa đầu dưới xương cánh tay (mặt ngoài)` |
| 2 | gộp/hòa | `'Dung dịch pha loãng mẫu dùng cho máy huyết học 19 thông số'` | `Hóa chất pha loãng huyết học` |
| 13 | gộp/hòa | `'Hóa chất dùng cho máy xét nghiệm sinh học phân tử  phát hiện đa tác nhân virus g'` | `Hóa chất dùng cho máy xét nghiệm sinh học phân tử phát hiện 5 tác nhân virus gây` |
| 5 | gộp/hòa | `'Dao cắt dưới niêm mạc'` | `Dao cắt hớt niêm mạc` |
| 5 | gộp/hòa | `'KTĐD kháng Mesothelial Cell (HBME-1) (pha sẵn)'` | `Kháng thể đơn dòng kháng Mesothelial Cell` |
| 2 | gộp/hòa | `'Đinh Kirner 1,5mm x 300mm'` | `Đinh kirschner 1,5 mm` |
| 4 | gộp/hòa | `'Que thử nước tiểu 10 thông số'` | `Test thử nước tiểu 10 chỉ số` |
| 2 | gộp/hòa | `'Que khuấy máu thủy tinh'` | `Đũa thủy tinh (10-15cm)` |
| 2 | gộp/hòa | `'Găng tay chưa tiệt trùng'` | `Găng tay khám` |
| 2 | gộp/hòa | `'Kìm sinh thiết một lần/\nKìm sinh thiết nội soi đại tràng-P72.1'` | `Kìm sinh thiết đại tràng 1 lần` |
| 2 | gộp/hòa | `'Bay cóc tách xương hai đầu, cùn/cùn, cong/thẳng, dài 185mm'` | `Dụng cụ nạo róc xương Mac Donald` |
| 2 | gộp/hòa | `'Kẹp phình động mạch chủ DE BAKEY, cong, dài 265mm'` | `Kẹp động mạch chủ không chấn thương, dài 265mm` |
| 2 | gộp/hòa | `'Bộ bơm thuốc cản quang dùng cho máy OptiOne/ hãng Liebel - Flarsheim'` | `Bộ bơm tiêm cản quang 200ml` |
| 7 | gộp/hòa | `'Vít chốt cổ xương đùi dùng với đinh nội tủy rỗng nòng'` | `Vít chốt đầu trên đinh nội tủy` |
| 7 | gộp/hòa | `'Ca-nuyn mở khí quản 1 nòng có bóng các cỡ'` | `Canuyn mở khí quản` |
| 2 | gộp/hòa | `'Cóng nhựa đựng bệnh phẩm có nắp'` | `Lọ đựng bệnh phẩm` |
| 7 | gộp/hòa | `' Que gòn tiệt trùng trong ống nghiệm '` | `Tăm bông vô trùng` |
| 2 | gộp/hòa | `'Cóng xét nghiệm miễn dịch'` | `Cốc chứa mẫu` |
| 2 | gộp/hòa | `'Khóa 3 nhánh không dây'` | `Khóa ba chạc có dây` |
| 2 | gộp/hòa | `'Kim cấy chỉ (kim đẩy chỉ)'` | `Kim đẩy chỉ vô trùng` |
| 3 | gộp/hòa | `'Chỉ tan tổng hợp polyglactin đa sợi 1 dài 100cm kim đầu tù khâu gan 65mm 3/8C'` | `Chỉ tiêu tổng hợp polyglactin khâu gan số 1` |
| 3 | gộp/hòa | `'Chất thử cho xét nghiệm Complement C3'` | `Hoá chất định lượng C3` |
| 9 | gộp/hòa | `'Bộ kit chiết tách huyết tương giàu tiểu cầu'` | `Bộ kit tách huyết tương giàu tiểu cầu` |
| 3 | gộp/hòa | `'Hoá chất xét nghiệm Albumin dùng cho máy Furuno CA'` | `Thuốc thử xét nghiệm định lượng Albumin` |
| 2 | gộp/hòa | `'Nẹp nén ép động lực bản rộng cho vít 4,5 10lỗ, 12lỗ'` | `Nẹp xương đùi 10, 12 lỗ` |
| 2 | gộp/hòa | `'Máy hấp tiệt trùng nhiệt độ cao'` | `Máy tiệt trùng nhiệt độ cao` |
| 2 | gộp/hòa | `'Dung dịch rửa dùng cho máy xét nghiệm huyết học Mythic 22'` | `IVD rửa dùng cho máy huyết học` |
| 6 | gộp/hòa | `'Dây tán laser cỡ 365µm loại dùng nhiều lần với chuẩn chân cắm SMA'` | `Dây tán sỏi Laser cỡ 365µm loại dùng nhiều lần` |
| 2 | gộp/hòa | `'Kháng thể Cytokeratin 20'` | `Trang thiết bị y tế` |
| 2 | gộp/hòa | `'Hóa chất xét nghiệm định lượng PSA II.'` | `Hóa chất định lượng PSA II` |
| 3 | gộp/hòa | `'Thuốc thử xét nghiệm định lượng Triglycerides'` | `Triglycerid` |
| 3 | gộp/hòa | `'Nẹp khóa Tiatanium LCP xương đòn chữ S'` | `Nẹp khóa xương đòn mặt bên` |
| 2 | gộp/hòa | `'Bộ Đinh xương cánh tay kèm vít khóa tương ứng'` | `Đinh xương cánh tay rỗng` |
| 21 | gộp/hòa | `'Dao phẩu thuật mắt phaco 2,8mm'` | `Dao phẫu thuật phaco 2.8mm` |
| 2 | gộp/hòa | `'Chỉ không tan chất liệu tơ tằm tự nhiên (silk), số 4/0 dài tối thiểu 60 cm, khôn'` | `Chỉ phẫu thuật không tan silk 4-0, không kim` |
| 10 | gộp/hòa | `'Chất tắc mạch đông vón nhanh n-Butyl Cyanoarylanter n-BCA'` | `Keo dán sinh học` |
| 4 | gộp/hòa | `'Kìm nhổ chân răng hàm trên'` | `Kềm chân răng hàm trên` |
| 2 | gộp/hòa | `'Bộ dây cáp dùng để kết nối điện cực'` | `Cáp điện não` |
| 2 | gộp/hòa | `'Bộ dụng cụ mở đường vào động mạch đùi có van cầm máu các loại các cỡ'` | `Dụng cụ mở đường vào mạch máu (có chốt khóa catheter)` |
| 3 | gộp/hòa | `'Clip kẹp mạch máu bằng Polymer'` | `Clip polymer` |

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
| 84 | gộp/hòa | `'Vật liệu kiểm soát xét nghiệm Anti-TG, anti-TPO và anti- TSHR'` | `Vật liệu kiểm soát xét nghiệm kháng thể kháng Tg (Thyroglobulin)` |
| 79 | gộp/hòa | `'Túi tiệt trùng dạng dẹt 300mm x 200m'` | `Túi ép dẹt` |
| 75 | gộp/hòa | `'Phim X- quang các loại, các cỡ'` | `Phim XQ 20x25` |
| 74 | gộp/hòa | `'Vi ống thông hút huyết khối mạch não đường kính trong nhỏ'` | `Ống thông hút huyết khối mạch não đường kính trong nhỏ` |
| 73 | gộp/hòa | `'Khóa ba ngã có dây dẫn'` | `Khóa 3 chạc có dây nối` |
| 72 | gộp/hòa | `'Găng tay sử dụng trong thăm khám các loại, các cỡ'` | `Găng tay y tế` |
| 72 | gộp/hòa | `'Băng ghim cắt khâu tiêu hóa có 3 hàng ghim chiều cao thay đổi mỗi bên, dùng cho '` | `Băng ghim khâu cắt thẳng tự động (mổ mở) tương thích với dụng cụ khâu cắt thẳng ` |
| 72 | gộp/hòa | `'Găng sản khoa đã tiệt trùng'` | `Găng tay dài sản khoa` |
| 72 | gộp/hòa | `'Chất hiệu chuẩn xét nghiệm HDL-Cholesterol, LDL-Cholesterol'` | `Chất hiệu chuẩn xét nghiệm định lượng apolipoprotein A-1, apolipoprotein B, HDL-` |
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

## Còn sót sau luật
Tên đại diện còn mở đầu bằng gạch/nháy/số thứ tự: 0 sản phẩm. Ví dụ: 