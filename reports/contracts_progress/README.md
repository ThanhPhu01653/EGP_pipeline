# Thống kê tiến độ hợp đồng từ Bronze

Chạy ở thư mục gốc `EGP_pipeline`, dùng Python 3.10+ và thư viện chuẩn, không cần cài package:

```powershell
python src/contracts_progress.py --as-of 2026-10-20
```

Kiểm tra mẫu trước khi chạy toàn bộ:

```powershell
python src/contracts_progress.py --as-of 2026-10-20 --max-rows 250 --output-dir reports/contracts_progress/sample
python -m unittest discover -s tests -p test_contracts_progress.py -v
```

Script chỉ đọc các file `*.jsonl` dưới `data/bronze/contracts`, không phụ thuộc đường dẫn Windows trong checkpoint; bỏ qua `.tmp`. Không gọi API, không chạy pipeline Silver. Có thể đổi nguồn/đích bằng `--input-dir` và `--output-dir`; đường dẫn tương đối tính từ thư mục chạy lệnh. `--as-of` mặc định là ngày hiện tại ở Việt Nam. Mỗi lần chạy ghi lại các file báo cáo cùng tên ở đích.

## Quy tắc và đơn vị thống kê

- `delta_days = ngày(completeRealityDate) - ngày(completePlanDate)`: âm = sớm, 0 = đúng, dương = chậm. So sánh ngày lịch, không so giờ; timestamp có múi giờ được đổi về Việt Nam (+07). Ví dụ người dùng: 02/12/2025 so với 11/12/2025 = **sớm 9 ngày**.
- Ngày trống, sai kiểu hoặc ISO không hợp lệ: không phân loại. Không gộp thiếu ngày thực tế vào nhóm chậm tiến độ.
- Báo cáo có hai phạm vi: `all_bronze_records` đếm toàn bộ bản ghi JSON object đọc được (có thể trùng/khác phiên bản); `latest_per_contract` lấy một bản ghi đại diện cho mỗi `contractCode`. Đây là giả định phân tích về đơn vị hợp đồng, không phải kết luận mỗi dòng nguồn là một hợp đồng.
- Chọn lớn nhất theo thứ tự: `contractVersion` dạng số → `version` dạng số → `updatedDate` → `publicDate` → file/dòng nguồn để phá hòa ổn định. Phiên bản thiếu/sai định dạng được xếp -1 và báo đếm. Thiếu `contractCode`: fallback `idNo`, `id`, cuối cùng file/dòng; số lượng fallback được ghi riêng. Nhóm có nhiều `idNo` được đếm để xem xét grain.
- Tỷ lệ sớm/đúng/chậm và tỷ lệ sớm hoặc đúng dùng **số bản ghi đủ hai ngày hợp lệ** của từng phạm vi làm mẫu số. `percent_of_all` và tỷ lệ bao phủ dùng tổng bản ghi của phạm vi đó. Mẫu số 0 xuất JSON `null`, CSV ô trống.
- `contractStatus`, `contractQualityPer`, `contractEnd`, `contractViolate` được giữ nguyên mã để phân bố/đối chiếu. Chưa có bảng mã nghiệp vụ được xác nhận; không dùng mã để thay thế kết quả tính từ ngày hoặc tự diễn giải mã chất lượng.
- Các trường hợp ngày hoàn thành trước ngày ký, kế hoạch trước ngày ký, hoàn thành sau `--as-of` được gắn cờ, vẫn nằm trong thống kê ngày; cần xem xét riêng trước khi dùng làm KPI đánh giá nhà thầu.
- Thiếu ngày hoàn thành và ngày kế hoạch đã qua chỉ là **chưa có ngày hoàn thành được ghi nhận trong dữ liệu** tại mốc đánh giá. Không khẳng định hợp đồng thực tế đang thực hiện/quá hạn; dữ liệu có thể chưa cập nhật. Ngày thực tế lỗi và ngày thực tế thiếu có cờ riêng.
- JSON lỗi/bản ghi không phải object được đếm, lưu tối đa 20 ví dụ, loại khỏi thống kê và CLI trả mã thoát 2 sau khi xuất báo cáo; lỗi đọc file trả mã 1. Bản ghi thiếu ID vẫn được giữ. `--max-rows` đánh dấu kết quả là mẫu.

## Kết quả

| File | Nội dung |
| --- | --- |
| `summary.json` | Tổng hợp cả hai phạm vi; chất lượng đầu vào, số trùng/phiên bản bị bỏ, tỷ lệ, ngày sớm/chậm trung bình, trung vị, P90 chậm (nearest rank), cực trị, nhóm chậm 1–7 / 8–30 / 31–90 / >90 ngày, cờ ngày bất thường, phân bố mã gốc và danh sách file đã đọc |
| `progress_summary.csv` | Số lượng và tỷ lệ của bốn nhóm ở cả hai phạm vi |
| `contracts_detail.csv` | Bản ghi được chọn theo hợp đồng; trường gốc cần thiết, ngày chuẩn, phân loại, số ngày lệch, cờ, file/dòng để truy vết |
| `progress_by_group.csv` | Số liệu trên bản ghi được chọn theo năm/tháng kế hoạch, mã nhà thầu, mã chủ đầu tư, lĩnh vực, mã trạng thái và mã chất lượng |
| `status_quality_vs_dates.csv` | Bảng chéo mã trạng thái × mã chất lượng × kết quả tính từ ngày, ở cả hai phạm vi |

CSV dùng UTF-8 BOM để mở bằng Excel. Đây là thống kê toàn bộ nguồn contracts hiện có; không tự lọc riêng hợp đồng thiết bị y tế. Không có trường giá trị hợp đồng được xác minh, vì vậy không tính chỉ số tài chính.

## Kết quả thực chạy ngày 20/10/2026 (+07)

Đọc 113 file, 77.226 JSON object, không có JSON lỗi/thiếu ID/thiếu mã hợp đồng. Có 76.786 ID khác nhau (440 dòng trùng ID). Chọn 76.579 `contractCode`; loại 647 dòng cũ/trùng. Có 637 nhóm nhiều dòng, trong đó 197 nhóm chứa nhiều `idNo`.

| Phân loại | Toàn bộ bản ghi Bronze | Phiên bản mới nhất theo mã hợp đồng | % trên 76.204 hợp đồng đủ ngày |
| --- | ---: | ---: | ---: |
| Sớm | 34.994 | 34.840 | 45,7194% |
| Đúng | 40.689 | 40.209 | 52,7649% |
| Chậm | 1.165 | 1.155 | 1,5157% |
| Chưa phân loại | 378 | 375 | Không thuộc mẫu số |

Trên bản ghi được chọn: sớm hoặc đúng 98,4843%; bao phủ ngày 99,5103%; sớm trung bình 27,3174 ngày trong nhóm sớm; chậm trung bình 40,4926 ngày, trung vị 23 ngày, P90 99 ngày, chậm tối đa 405 ngày trong nhóm chậm. Có 139 hợp đồng chậm >90 ngày. Có 444 ngày hoàn thành trước ngày ký và 371 ngày kế hoạch trước ngày ký; các cờ có thể giao nhau. Toàn bộ 375 trường hợp chưa phân loại đều thiếu cả ngày kế hoạch và thực tế.

Đã kiểm tra mẫu 250 dòng, sau đó chạy toàn bộ; 8 unit tests đạt. `validate_report.py` đối soát độc lập số dòng/mã hợp đồng với Bronze, tổng chi tiết với summary, tổng các nhóm, bảng chéo; mọi kiểm tra đạt. Chạy lại:

```powershell
python reports/contracts_progress/validate_report.py
```

Bằng chứng: `validation.json`, `tests.log`, `sample/summary.json`. Lần này Docker daemon không khả dụng và `/project` không tồn tại trong shell Windows; chạy bằng Python hệ thống 3.13.5 (`C:\Users\admin\AppData\Local\Programs\Python\Python313\python.exe`), chỉ dùng thư viện chuẩn, không dùng/sửa virtual environment Windows.
