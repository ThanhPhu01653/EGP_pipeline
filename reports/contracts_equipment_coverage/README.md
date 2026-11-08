# Tỷ lệ chủ đầu tư equipments có hợp đồng trong contracts

Chạy tại gốc `EGP_pipeline`, Python 3.10+ với thư viện chuẩn; dùng lại thứ tự chọn phiên bản từ `contracts_progress.py`:

```powershell
python src/contracts_equipment_coverage.py
```

Kiểm tra mẫu riêng và kiểm thử:

```powershell
python src/contracts_equipment_coverage.py --max-rows 250 --output-dir reports/contracts_equipment_coverage/sample
python -m unittest discover -s tests -p test_contracts_equipment_coverage.py -v
```

Script đọc toàn bộ `*.jsonl` dưới Bronze equipments và contracts, bỏ qua `.tmp`, không gọi API hoặc ghi lại dữ liệu nguồn. Có thể đổi nguồn/đích bằng `--equipments-dir`, `--contracts-dir`, `--output-dir`. Kết quả mẫu giới hạn mỗi nguồn riêng và được đánh dấu, không phải ước lượng tỷ lệ toàn bộ.

## Cách tính

Mẫu số = số **mã `maCdt` khác nhau**, là chuỗi không trống, trong equipments. Mỗi mã chỉ được tính một lần dù có nhiều thiết bị/gói thầu. Không lấy danh mục investors làm mẫu số. Dòng thiếu/sai kiểu mã được đếm riêng vì không xác định được đó là bao nhiêu chủ đầu tư.

1. Chỉ tiêu chính: chủ đầu tư equipments có ít nhất một hợp đồng mà `maCdt == investorCode`. Hợp đồng có thể thuộc gói thầu khác trong dữ liệu. Tỷ lệ = số mã chủ đầu tư khớp / mẫu số × 100.
2. Chỉ tiêu chặt hơn: có ít nhất một hợp đồng **cùng chủ đầu tư và thông báo mời thầu**, `(maCdt, maTbmt) == (investorCode, notifyNo)`. Đây là bằng chứng ở mức TBMT, chưa xác định hợp đồng cụ thể của từng dòng thiết bị; nhiều hợp đồng có thể thuộc cùng TBMT.
3. Ghép trực tiếp mã hợp đồng chỉ thực hiện khi equipments có giá trị `contractCode` hoặc `maHopDong`; kết quả cần cùng mã chủ đầu tư. Nếu không có trường/giá trị tương ứng, ghi `available=false`, chỉ tiêu `null`. Không coi `maTbmt`, số quyết định, tên chủ đầu tư là mã hợp đồng.

Mã được trim khoảng trắng ngoài, giữ nguyên chữ hoa/thường, tiền tố và số 0 đầu. Null, chuỗi trống hoặc sai kiểu không bao giờ khớp nhau. Có thêm thống kê độ nhạy khi bỏ phân biệt hoa/thường, tách khỏi tỷ lệ chính; không fuzzy/name matching.

Xuất hai phạm vi: tất cả bản ghi contracts (tồn tại ở bất kỳ phiên bản nào) và phiên bản mới nhất mỗi `contractCode`, fallback theo script trước. Một hợp đồng nhiều phiên bản không làm tăng số chủ đầu tư. Việc chọn phiên bản có thể thay đổi mã chủ đầu tư/TBMT, do đó cần trình bày riêng hai phạm vi. Thống kê số dòng thiết bị chỉ dùng tồn tại của cặp khóa, không cộng số dòng sau phép join nhiều-nhiều.

## File kết quả

| File | Nội dung |
| --- | --- |
| `summary.json` | Mẫu số/tử số/tỷ lệ, số khớp cùng TBMT, độ nhạy hoa/thường, số liệu đầu vào, thống kê toàn bộ schema thực tế và file đã đọc |
| `investor_coverage.csv` | Một dòng mỗi mã chủ đầu tư equipments: tên quan sát ở hai nguồn, số thiết bị/TBMT, số hợp đồng khớp ở hai phạm vi, số khớp cùng TBMT, file/dòng equipments đầu tiên để truy vết |
| `unmatched_investors.csv` | Những mã chủ đầu tư chưa có hợp đồng khớp trong phạm vi phiên bản mới nhất |
| `matched_contracts.csv` | Hợp đồng phiên bản mới nhất của các chủ đầu tư có trong equipments; mã hợp đồng, TBMT, số thiết bị cùng cặp chủ đầu tư/TBMT, file/dòng nguồn |
| `validation.json`, `tests.log` | Bằng chứng kiểm tra nguồn và báo cáo bằng `validate_report.py` |

CSV dùng UTF-8 BOM. Kết quả mô tả phần giao của **hai nguồn hiện có**; việc không tìm thấy mã khớp không chứng minh chủ đầu tư không có hợp đồng ngoài tập dữ liệu.

## Kết quả thực chạy 20/10/2026 (+07)

Đầu vào: 183 file equipments / 1.001.706 bản ghi; 113 file contracts / 77.226 bản ghi. Không có JSON lỗi/non-object. Equipments có 1 dòng thiếu mã chủ đầu tư, không đưa vào mẫu số mã phân biệt; tất cả các dòng có mã TBMT hợp lệ. Contracts có 6.277 mã chủ đầu tư khác nhau và 76.579 nhóm hợp đồng sau chọn phiên bản.

| Chỉ tiêu | Số mã chủ đầu tư | Tỷ lệ trên 1.890 mã equipments |
| --- | ---: | ---: |
| Có ít nhất một hợp đồng, khớp mã chủ đầu tư | **735** | **38,8889%** |
| Không có hợp đồng khớp mã chủ đầu tư | **1.155** | **61,1111%** |
| Có hợp đồng cùng chủ đầu tư và TBMT | **345** | **18,2540%** |

Cả hai phạm vi contracts cho cùng kết quả trên. Bỏ phân biệt hoa/thường không tăng số khớp. Toàn bộ schema equipments đã được đếm trong `summary.json`: không có trường `contractCode`/`maHopDong`, nên không thực hiện được ghép mã hợp đồng trực tiếp từ equipments.

Thống kê phụ (phạm vi phiên bản mới nhất): 564.100 dòng thiết bị thuộc 735 chủ đầu tư có hợp đồng bất kỳ; 44.740 dòng có hợp đồng cùng chủ đầu tư/TBMT. Có 25.460 cặp chủ đầu tư/TBMT khác nhau có đủ khóa; 1.677 cặp có hợp đồng cùng khóa (6,5868%). Có 25.461 mã TBMT trong toàn equipments, bao gồm TBMT ở dòng thiếu chủ đầu tư. Không diễn giải tỷ lệ theo dòng thiết bị thành tỷ lệ chủ đầu tư.

Đã chạy 6 kiểm thử mới, mẫu 250 dòng mỗi nguồn, rồi toàn bộ. Đối soát độc lập đọc lại cả hai nguồn: 17 kiểm tra đều đạt; chạy cả hai bộ kiểm thử contracts (14 tests) đạt. Bằng chứng: `validation.json`, `tests.log`, `sample/summary.json`.

```powershell
python reports/contracts_equipment_coverage/validate_report.py
```

Môi trường thực chạy: Python hệ thống 3.13.5, thư viện chuẩn; `/project` không có trong shell Windows, không dùng/sửa virtual environment Windows. Không chạy crawler, pipeline Silver hoặc chỉnh sửa Bronze.
