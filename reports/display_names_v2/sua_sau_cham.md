# Việc 1 của task ngày 07/12: bốn lỗi tên hiển thị (trước/sau sửa, toàn Silver run 20261206_022532_261903)

| Lỗi (giá trị / dòng fact) | Trước | Sau |
|---|---|---|
| 1. tên hãng bắt đầu bằng 'Xuất xứ', 'Việt Nam', 'Pakistan', 'Mua tại' | 12 / 137 | 8 / 27 |
| 1. [số giá trị đổi sang 'Không rõ hãng'] | 16 / 134 | 16 / 134 |
| 2. model hiển thị có ngoặc hở | 1575 / 2571 | 108 / 165 |
| 4. model hiển thị kết thúc bằng / ; , - thừa trước '(+n mã)' hoặc cuối chuỗi | 735 / 1283 | 0 / 0 |
| 3. ô nhiều hãng còn nhãn ('Hãng sản xuất', 'bước', 'Nhà sản xuất', 'Chủ sở hữu') | 11 / 13 | 7 / 7 |

Hãng đổi tên hiển thị so với bản trước sửa: 24 giá trị / 152 dòng fact.
Model đổi hiển thị so với bản trước sửa: 3913 sản phẩm / 5927 dòng fact.
Tên sản phẩm đổi so với bản trước sửa: 0 (kỳ vọng 0).
Cột tìm kiếm tên đổi: 0 (kỳ vọng 0).

## Ví dụ đổi hãng (20 đầu, theo số dòng)
- (100) `Việt Nam` -> `Không rõ hãng`
- (8) `Nhật Bản` -> `Nhật Bản/ Fujirebio Inc. Sagamihara Facility`
- (7) `Pakistan Mua tại Việt Nam` -> `Không rõ hãng`
- (4) `Trung Quốc Mua tại Việt Nam` -> `Không rõ hãng`
- (4) `Sản xuất tại Việt Nam` -> `Không rõ hãng`
- (3) `Nhiều hãng: Plexus Manufacturing Sdn. Bhd. Hãng sản xuất…` -> `Nhiều hãng: Plexus Manufacturing, Siemens Healthcare`
- (3) `Thụy Sĩ` -> `Không rõ hãng`
- (2) `Nhật Bản Mua tại Việt Nam` -> `Không rõ hãng`
- (2) `Nhật Bản` -> `Nhật Bản/ Fujirebio Inc. Ube Facility`
- (2) `Ân Độ` -> `Không rõ hãng`
- (2) `Tay Ban Nha` -> `Không rõ hãng`
- (2) `Pakistan/Trung Quốc/Việt Nam` -> `Không rõ hãng`
- (2) `Mỹ/ Anh/ Trung Quốc` -> `Không rõ hãng`
- (1) `Nhật Bản` -> `Nhật Bản/ Toyobo Co., Ltd. Tsuruga Biochemicals Plant`
- (1) `Việt Nam` -> `Không rõ hãng`
- (1) `Nhiều hãng: Microport Orthopedics Inc; Hãng sản xuất…` -> `Nhiều hãng: Microport Orthopedics, Teknimed`
- (1) `Cộng hòa Sip` -> `Không rõ hãng`
- (1) `Nhiều hãng: Plexus Manufacturing Sdn. Bhd., - Malaysia Hãng…` -> `Nhiều hãng: Plexus Manufacturing Sdn. Bhd., - Malaysia…`
- (1) `Ý; Đức` -> `Không rõ hãng`
- (1) `Nhiều hãng: B-One Ortho Corp.; Hãng sản xuất, B-ONE Medical…` -> `Nhiều hãng: B-One Ortho, B-ONE Medical (Beijing)`

## Ví dụ đổi model (20 đầu, theo số dòng)
- (32) `50035xx (xx= 10 (+28 mã)` -> `50035xx (+28 mã)`
- (32) `51035xx (xx = 10 (+28 mã)` -> `51035xx (+28 mã)`
- (25) `AR-2324BCCT/ (+1 mã)` -> `AR-2324BCCT (+1 mã)`
- (25) `10751-xxx (xxx là 112 (+19 mã)` -> `10751-xxx (+19 mã)`
- (24) `1145-00-35…/, (Các kích cỡ)` -> `1145-00-35…, (Các kích cỡ)`
- (24) `1061-00-35…/, (Các kích cỡ)` -> `1061-00-35…, (Các kích cỡ)`
- (23) `10503-xxx (xxx là 010 (+20 mã)` -> `10503-xxx (+20 mã)`
- (21) `XL (Adult Elongated) L (Adult Standard…` -> `XL (Adult Elongated) L…`
- (19) `1145-00-35xxx (xxx = 010 (+20 mã)` -> `1145-00-35xxx (+20 mã)`
- (19) `1061-00-35xxx (xxx = 010 (+30 mã)` -> `1061-00-35xxx (+30 mã)`
- (18) `AR-1204AF-xx/ (+1 mã)` -> `AR-1204AF-xx (+1 mã)`
- (16) `IMA-35LOTaaa (IMA-35LOT012 IMA-35LOT014…` -> `IMA-35LOTaaa…`
- (16) `1059-00-50…/, (Các kích cỡ)` -> `1059-00-50…, (Các kích cỡ)`
- (16) `51050xx (xx = 16 (+51 mã)` -> `51050xx (+51 mã)`
- (16) `331110xx/ (+1 mã)` -> `331110xx (+1 mã)`
- (16) `50045xx (xx = 10 (+32 mã)` -> `50045xx (+32 mã)`
- (14) `Vít 3.5: 1322140xx (xx = 10; 12; 14…` -> `Vít 3.5: 1322140xx…`
- (14) `750.333812/750.333814/ (+12 mã)` -> `750.333812/750.333814 (+12 mã)`
- (14) `KYGZB-32/ (+1 mã)` -> `KYGZB-32 (+1 mã)`
- (14) `1-01001.../ (+2 mã)` -> `1-01001... (+2 mã)`

## mau_soat_cham.csv: hiển thị tính lại so với hiển thị lúc chấm
- nhãn đúng: đổi 0, giữ nguyên hoặc không tra được 59
- nhãn sai: đổi 0, giữ nguyên hoặc không tra được 0
- nhãn chưa rõ: đổi 0, giữ nguyên hoặc không tra được 1

## mau_soat_da_doi_cham.csv: hiển thị tính lại so với hiển thị lúc chấm
- nhãn đúng: đổi 1, giữ nguyên hoặc không tra được 50
  - model: `44401-BA03/
44401-BA13` | lúc chấm `44401-BA03/ (+1 mã)` -> nay `44401-BA03 (+1 mã)`
- nhãn sai: đổi 4, giữ nguyên hoặc không tra được 5
  - hãng: `- Hãng sản xuất bước 1: Plexus Manufacturing Sdn. Bhd. - Hãng sản xuất` | lúc chấm `Nhiều hãng: Plexus Manufacturing Sdn. Bhd. Hãng sản xuất…` -> nay `Nhiều hãng: Plexus Manufacturing, Siemens Healthcare`
  - hãng: `Xuất xứ: Việt Nam` | lúc chấm `Việt Nam` -> nay `Không rõ hãng`
  - model: `ONYXNG200xxX (xx: 08, 12, 15, 18, 22, 26, 30) ONYXNG225xxX (xx: 08, 12` | lúc chấm `ONYXNG200xxX (xx: 08 (+15 mã)` -> nay `ONYXNG200xxX (+15 mã)`
  - model: `50035xx (xx= 10; 12; 14; 16; 18; 20; 22; 24; 26; 28; 30; 32; 34; 36; 3` | lúc chấm `50035xx (xx= 10 (+28 mã)` -> nay `50035xx (+28 mã)`
- nhãn chưa rõ: đổi 0, giữ nguyên hoặc không tra được 0

