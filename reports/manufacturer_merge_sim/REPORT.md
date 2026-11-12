# Mô phỏng gộp hãng có bằng chứng model chung (chỉ đọc)

Nguồn: Silver run `20261031_222552_210629` (1.001.706 dòng; identified 642.858; 222.665 `comparison_key`). Sinh bởi `reports/manufacturer_merge_sim/simulate.py`. Không sửa `src/`, `config/`, dữ liệu; gộp chỉ ở bộ nhớ. Tiếp `reports/key_fragmentation/` (B0, B4). Đây là mô phỏng, **chưa** là quyết định gộp: mọi cụm cần chủ dự án soát (`merge_review.csv`).

## 1. Lọc cặp hãng

- Xuất phát: 9.671 cặp `manufacturer_key` accepted có `fuzz.ratio` ≥ 90 (cùng cách B4; B4 báo 9.671).
- Có ≥1 `model_loose` chung (dòng identified), chưa lọc: 2.999 cặp.
- `model_loose` is_generic (≥3 `manufacturer_key` khác nhau, đúng định nghĩa `gold_load.is_generic_model`, tính trên dòng identified): 5.747/151.329 model.
- Giữ cặp còn ≥1 model chung sau khi bỏ is_generic và model dài <4 ký tự: **725 cặp** (7,50% số cặp xuất phát).
- Số hãng ở hai phía của các cặp giữ: 1.333; tổng **227.574 dòng Silver** (trong đó 221.963 dòng identified; mỗi hãng tính một lần).

## 2. Cụm Union-Find

- 609 cụm; số tên mỗi cụm: 2 tên: 517, 3 tên: 73, 4 tên: 16, 5 tên: 2, ≥6 tên: 1; lớn nhất 6 tên.
- Tên đại diện = hãng có nhiều dòng identified nhất trong cụm (quy ước của mô phỏng).
- Danh sách đủ: `clusters.csv` (tên + số dòng, số model chung, ví dụ). Cặp giữ: `kept_pairs.csv`.

10 cụm nhiều dòng nhất:

| # | số tên | dòng | model chung | ví dụ model chung | tên đại diện |
|---|---|---|---|---|---|
| 1 | 2 | 29.651 | 5 | 05007232190; 05336180190; 05344620001 | roche diagnostic |
| 2 | 2 | 13.675 | 1 | bti04eco | nhựa y tế việt nam |
| 3 | 3 | 9.335 | 2 | b36868; b52700 | beckman coulter |
| 4 | 2 | 7.980 | 3 | 557b199; 557b940; 557b991 | mti diagnostic |
| 5 | 4 | 5.562 | 10 | 50004025elite5samplingneedle10030271; 50005118elite5pressuremeterpcbv310030241; 50006731erbaxlsamplecup3ml | erba lachema |
| 6 | 2 | 5.386 | 1 | 07p9301 | abbott ireland diagnostic division |
| 7 | 2 | 4.873 | 2 | rx8129; rx8130 | randox laboratories |
| 8 | 2 | 4.668 | 3 | 18063; 18064; 18065 | biosystems |
| 9 | 3 | 4.177 | 2 | gt092100gt029100; qlbpgmgt129100gt207114gt207103 | ningbo greetmed medical instrument |
| 10 | 2 | 4.063 | 1 | nc2tt02 | đầu tư và thương mại an lành |

## 3. Mô phỏng B0 nếu gộp toàn bộ cụm

Gộp đổi `manufacturer_key` của 3.013 dòng identified (0,47%) sang tên đại diện; `comparison_key` mới = đại diện|model_loose|unit_compare.

|  | số key | key 1 dòng | ≥10 lượt (key / % dòng) | ≥100 lượt (key / % dòng) |
|---|---|---|---|---|
| hiện tại | 222.665 | 144.677 | 10.784 / 42,07% | 216 / 5,47% |
| sau gộp | 221.148 | 142.995 | 10.825 / 42,22% | 216 / 5,48% |

Số key giảm 1.517 (0,68%). Top 50 key: tổng dòng 14.343 → 14.356; 50/50 key giống top 50 cũ; 8/50 key tăng dòng. Đủ 50 ở `B0_top50_after_merge.csv`.

10 key đầu sau gộp:

| # | hãng (đại diện) | model_loose | đơn vị | dòng sau | dòng trước | tăng |
|---|---|---|---|---|---|---|
| 1 | dược phẩm cửu long | btvkc01 | cái | 759 | 754 | 5 |
| 2 | fujifilm material manufacturing | dihl | tờ | 565 | 565 | 0 |
| 3 | nhựa y tế việt nam | oddmpv | cái | 560 | 560 | 0 |
| 4 | nhựa y tế việt nam | tnt | cái | 395 | 395 | 0 |
| 5 | nhựa y tế việt nam | btk5eco | cái | 382 | 382 | 0 |
| 6 | merufa | gpt | đôi | 373 | 373 | 0 |
| 7 | nhựa y tế việt nam | dhdeco | cái | 358 | 358 | 0 |
| 8 | nhựa y tế việt nam | bca | cái | 353 | 353 | 0 |
| 9 | nhựa y tế việt nam | kr | cái | 350 | 350 | 0 |
| 10 | nhựa y tế việt nam | btk5mpv | cái | 340 | 340 | 0 |

## 4. File soát tay

`merge_review.csv`: 30 cụm lớn nhất theo số dòng + 30 cụm ngẫu nhiên (`random.Random(20261112)`, lấy từ các cụm còn lại). Cột `verdict` và `ghi_chu` để trống cho chủ dự án; `dau_hieu_may` chỉ là cờ tự động (cụm >5 tên, từ đầu khác nhau, chỉ 1 model chung), không phải kết luận.

## 5. Giới hạn

- Model chung là bằng chứng gợi ý, chưa chứng minh cùng hãng: hai công ty khác nhau có thể dùng mã model giống nhau (đặc biệt model ngắn hoặc kiểu số cỡ); đã bỏ model is_generic và <4 ký tự nhưng chưa soát tay.
- Union-Find bắc cầu: A~B, B~C thì gộp cả ba dù A và C có thể không giống nhau; cụm lớn cần soát đầu tiên.
- `fuzz.ratio` chuẩn theo ký tự; không bắt hãng đảo từ. Chỉ xét hãng `accepted`; không xét dòng pending/unidentified.
- Mô phỏng chỉ đổi key trong bộ nhớ; chưa kiểm tác động lên Gold, độ chính xác (chưa có mẫu soát), hay `unit_compare` sau gộp.
