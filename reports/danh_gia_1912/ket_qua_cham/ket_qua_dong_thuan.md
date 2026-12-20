# Đồng thuận hai người chấm (tính 100/100 dòng có đủ nhãn của cả hai)

- Tỷ lệ đồng ý: 93.0% (93/100).
- Cohen's kappa, 3 nhãn: 0.815 (khoảng 95% bootstrap theo dòng 0.670 đến 0.930; 5000 lần lấy mẫu lại, seed 20261219, 5000 lần tính được).
- Cohen's kappa, gộp "không" với "chưa rõ" (2 nhãn: đúng / không đúng): 0.865 (khoảng 95% 0.728 đến 0.970).
- Cách đọc kappa (Landis và Koch, quy ước tham khảo): < 0,20 yếu; 0,21–0,40 vừa phải thấp; 0,41–0,60 trung bình; 0,61–0,80 khá; > 0,80 rất tốt. Kappa thấp khi một nhãn chiếm gần hết dòng, kể cả khi tỷ lệ đồng ý cao: xem ma trận.

## Ma trận nhầm lẫn (hàng = người 1, cột = người 2)

| | đúng | không | chưa rõ | tổng |
|---|---|---|---|---|
| **đúng** | 73 | 1 | 3 | 77 |
| **không** | 0 | 0 | 2 | 2 |
| **chưa rõ** | 1 | 0 | 20 | 21 |
| tổng | 74 | 1 | 25 | 100 |

Dòng bất đồng: 7 (`bat_dong.csv`; hai người thống nhất, điền cột `nhan_thong_nhat`, lưu `thong_nhat.csv` với hai cột ma_dong,nhan_thong_nhat).

## Độ chính xác của nhãn "hàng tương tự" (nhãn thống nhất)

Chặt = đúng / tất cả dòng (chưa rõ tính không đạt). Lỏng = đúng / (đúng + không): BỎ dòng chưa rõ khỏi mẫu số, cùng định nghĩa với kiểm thử 20 mặt hàng. Wilson 95% coi dòng độc lập (lỏng theo mẫu số mới); cột "bootstrap mặt hàng" lấy mẫu lại cả mặt hàng (mỗi mặt hàng tối đa 3 dòng).

| Nhóm | Số dòng | Đúng | Chưa rõ | Không | Chặt | Wilson 95% chặt | Mẫu số lỏng | Lỏng | Wilson 95% lỏng | Bootstrap mặt hàng chặt | Bootstrap mặt hàng lỏng |
|---|---:|---:|---:|---:|---:|---|---:|---:|---|---|---|
| Tất cả | 100 | 76 | 23 | 1 | 76.0% | 66.8%–83.3% | 77 | 98.7% | 93.0%–99.8% | 65.6%–85.6% | 95.9%–100.0% |
| Nhóm: Hóa chất | 46 | 28 | 17 | 1 | 60.9% | 46.5%–73.6% | 29 | 96.6% | 82.8%–99.4% | 43.2%–77.3% | 89.3%–100.0% |
| Nhóm: Thiết bị | 19 | 17 | 2 | 0 | 89.5% | 68.6%–97.1% | 17 | 100.0% | 81.6%–100.0% | 75.0%–100.0% | 100.0%–100.0% |
| Nhóm: Vật tư | 35 | 31 | 4 | 0 | 88.6% | 74.0%–95.5% | 31 | 100.0% | 89.0%–100.0% | 72.7%–100.0% | 100.0%–100.0% |
| Mặt hàng: cũ | 65 | 53 | 11 | 1 | 81.5% | 70.4%–89.1% | 54 | 98.1% | 90.2%–99.7% | 69.2%–91.9% | 94.1%–100.0% |
| Mặt hàng: mới | 35 | 23 | 12 | 0 | 65.7% | 49.2%–79.2% | 23 | 100.0% | 85.7%–100.0% | 45.7%–83.3% | 100.0%–100.0% |
| Hóa chất × cũ | 21 | 15 | 5 | 1 | 71.4% | 50.0%–86.2% | 16 | 93.8% | 71.7%–98.9% | 44.4%–91.7% | 81.2%–100.0% |
| Hóa chất × mới | 25 | 13 | 12 | 0 | 52.0% | 33.5%–70.0% | 13 | 100.0% | 77.2%–100.0% | 29.2%–73.1% | 100.0%–100.0% |
| Thiết bị × cũ | 19 | 17 | 2 | 0 | 89.5% | 68.6%–97.1% | 17 | 100.0% | 81.6%–100.0% | 75.0%–100.0% | 100.0%–100.0% |
| Vật tư × cũ | 25 | 21 | 4 | 0 | 84.0% | 65.3%–93.6% | 21 | 100.0% | 84.5%–100.0% | 64.0%–100.0% | 100.0%–100.0% |
| Vật tư × mới | 10 | 10 | 0 | 0 | 100.0% | 72.2%–100.0% | 10 | 100.0% | 72.2%–100.0% | 100.0%–100.0% | 100.0%–100.0% |

Nhóm có dưới 30 dòng: khoảng tin cậy rộng, chỉ đọc như dấu hiệu, không so sánh chặt giữa các nhóm.
