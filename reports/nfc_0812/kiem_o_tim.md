# Kiểm ô tìm sau NFC (task_0812_chuan_hoa_nfc)

60 truy vấn x 3 ô = 180 phép đo. Phép mô phỏng ILIKE khớp PostgreSQL ở mọi phép đo: có.

| ô | tổng sản phẩm trước | tổng sau | truy vấn ít hơn | truy vấn nhiều hơn | truy vấn bằng nhau |
|---|---:|---:|---:|---:|---:|
| Tên | 46867 | 128117 | 0 | 50 | 10 |
| Hãng | 56620 | 78176 | 1 | 26 | 34 |
| Model | 5296 | 9595 | 2 | 20 | 39 |

Truy vấn có sản phẩm MẤT (có ở trước, không có ở sau):
- [Model] `Abbott`: trước 18, sau 17, mất 1; ví dụ (cũ => cột tìm mới): bộ kit alinity m realtime hpv bao gồm:
- bộ hóa chất khuếch => bộ kit alinity m realtime hpv bao gồm:… | bo kit alinity m realtime hpv bao gom:
- [Hãng] `ho`: trước 16120, sau 34170, mất 6; ví dụ (cũ => cột tìm mới): a. thiết bị 1. trạm làm việc đa năng phòng mổ hãng sản xuất: => nhiều hãng: shd italia, cường thịnh medical, bóng đèn phích… | nhieu hang: shd i || aesculap chifa sp. z o.o.; b. braun medical industries sdn.  => aesculap chifa sp. z o.o.; b. braun medical industries sdn.…
- [Model] `ho`: trước 2639, sau 6556, mất 12; ví dụ (cũ => cột tìm mới): 1. bộ xử lý hình ảnh kèm bộ ghi hình: 71-064-05 uhd usb;
ip => 1. bộ xử lý hình ảnh kèm bộ ghi hình:… | 1. bo xu ly hinh anh kem bo ghi hinh:… || bộ kit alinity m realtime hpv bao gồm:
- bộ hóa chất khuếch => bộ kit alinity m realtime hpv bao gồm:… | bo kit alinity m realtime hpv bao gom:

Truy vấn có số đổi (nhiều hơn, top 40 theo chênh):
- [Tên] `ho`: trước 30774 -> sau 95268 (+64494)
- [Hãng] `ho`: trước 16120 -> sau 34170 (+18056)
- [Model] `ho`: trước 2639 -> sau 6556 (+3929)
- [Tên] `chat hieu chuan`: trước 0 -> sau 3788 (+3788)
- [Tên] `dung dich rua`: trước 0 -> sau 2851 (+2851)
- [Tên] `chi p`: trước 9 -> sau 2151 (+2142)
- [Tên] `pha loang`: trước 0 -> sau 1708 (+1708)
- [Hãng] `chi p`: trước 0 -> sau 1202 (+1202)
- [Tên] `chất hiệu chuẩn`: trước 2816 -> sau 3787 (+971)
- [Tên] `gang tay`: trước 0 -> sau 822 (+822)
- [Tên] `chỉ p`: trước 1345 -> sau 2138 (+793)
- [Tên] `dung dịch rửa`: trước 2178 -> sau 2833 (+655)
- [Hãng] `Abbott`: trước 2342 -> sau 2838 (+496)
- [Hãng] `Roche Diagnostics`: trước 3211 -> sau 3556 (+345)
- [Tên] `nin`: trước 1250 -> sau 1593 (+343)
- [Hãng] `roc`: trước 3745 -> sau 4063 (+318)
- [Tên] `ast`: trước 719 -> sau 1033 (+314)
- [Hãng] `ast`: trước 1970 -> sau 2264 (+294)
- [Tên] `roc`: trước 933 -> sau 1220 (+287)
- [Hãng] `roche`: trước 3475 -> sau 3736 (+261)
- [Tên] `pha loãng`: trước 1478 -> sau 1706 (+228)
- [Tên] `giuong benh nhan`: trước 0 -> sau 219 (+219)
- [Hãng] `falcon`: trước 5 -> sau 219 (+214)
- [Tên] `tu dau giuong`: trước 0 -> sau 167 (+167)
- [Tên] `cholesterol`: trước 1110 -> sau 1260 (+150)
- [Tên] `may dien cham`: trước 0 -> sau 148 (+148)
- [Tên] `xe tiem`: trước 0 -> sau 144 (+144)
- [Tên] `bong den halogen`: trước 0 -> sau 131 (+131)
- [Hãng] `gang tay`: trước 0 -> sau 124 (+124)
- [Tên] `găng tay`: trước 708 -> sau 822 (+114)
- [Model] `chi p`: trước 0 -> sau 114 (+114)
- [Hãng] `nin`: trước 2889 -> sau 3002 (+113)
- [Tên] `tui dung nuoc tieu`: trước 0 -> sau 110 (+110)
- [Model] `gang tay`: trước 0 -> sau 84 (+84)
- [Tên] `glucose`: trước 623 -> sau 705 (+82)
- [Tên] `hdl`: trước 602 -> sau 670 (+68)
- [Tên] `urea`: trước 411 -> sau 477 (+66)
- [Tên] `xe day benh nhan`: trước 0 -> sau 60 (+60)
- [Tên] `creatinin`: trước 471 -> sau 527 (+56)
- [Model] `may dien cham`: trước 0 -> sau 43 (+43)
