# Kiểm độc lập (SQL / pandas) các số của Việc 3 và 5

- KHỚP: [trong_mau] cách A: 50/50 mặt hàng khớp về số dòng (có giá > 0, tất cả) và trung vị (pandas str.contains so với DuckDB contains)
- KHỚP: [trong_mau] cách B: 45/45 cặp khớp gold.v_tra_cuu_loai_hang (số dòng, cửa sổ, trung vị); 45/45 khớp tầng sản phẩm (SQL max dòng sạch/sản phẩm >= 3)
- KHỚP: [trong_mau] độ phủ ch1a=0.900, ch1b=0.880, ch2a=0.900, ch2b=0.986 đếm lại từ CSV bằng pandas
- KHỚP: [ngoai_mau] cách A: 50/50 mặt hàng khớp về số dòng (có giá > 0, tất cả) và trung vị (pandas str.contains so với DuckDB contains)
- KHỚP: [ngoai_mau] cách B: 11/11 cặp khớp gold.v_tra_cuu_loai_hang (số dòng, cửa sổ, trung vị); 11/11 khớp tầng sản phẩm (SQL max dòng sạch/sản phẩm >= 3)
- KHỚP: [ngoai_mau] độ phủ ch1a=0.220, ch1b=0.220, ch2a=0.400, ch2b=0.319 đếm lại từ CSV bằng pandas
- KHỚP: backtest T=2025-07-01: 12 cặp ngẫu nhiên (seed 7), pandas tính lại cờ giá + cửa sổ + P25–P75: 127 dòng kiểm trong P25–P75 trên 280 dòng; đường chính: 127 trên 280
- KHỚP: backtest T=2026-07-01: 12 cặp ngẫu nhiên (seed 7), pandas tính lại cờ giá + cửa sổ + P25–P75: 86 dòng kiểm trong P25–P75 trên 193 dòng; đường chính: 86 trên 193

Tổng: TẤT CẢ KHỚP.
