# Thuật toán chuẩn hóa đơn vị và xuất xứ

Tài liệu giải thích thuật toán đang chạy trong units.py và origins.py.
Đã bỏ danh sách 169 lỗi chính tả nhập tay. Config xuất xứ giữ tên chuẩn,
alias tên gọi thông thường và một nhóm tham số typo_rules.

## 1. Extract tên nước: từ điển + regex + chọn cụm dài nhất

Đây là nhận diện tên từ từ điển (gazetteer matching), kết hợp quy tắc ngữ cảnh.
Không dùng mô hình học máy để đoán nước và không dùng tìm chuỗi con đơn giản.

Quy trình trong detect_origin_candidates():

1. **Chuẩn hóa để tìm kiếm:** Unicode NFC, chữ thường, gộp khoảng trắng.
   Chuỗi origin gốc được giữ nguyên. Có bảng ánh xạ vị trí ký tự từ chuỗi
   tìm kiếm về chuỗi gốc, để vẫn kiểm tra được bằng chứng sau khi làm sạch.
2. **Tạo từ điển:** accepted + aliases. Ví dụ germany → đức,
   hoa kỳ → mỹ. Đây là các tên gọi khác nhau của cùng một nước,
   không phải danh sách nhập sẵn tất cả lỗi chính tả.
3. **Dò regex:** mỗi tên dùng re.escape(), có (?<!\w) trước và (?!\w) sau.
   Hai ranh giới này ngăn khớp một phần nằm trong một từ khác.
   Regex được compile một lần khi load_rules(), không compile từng bản ghi.
4. **Giải quyết chồng lấn:** thu các khoảng ký tự khớp, xếp theo độ dài giảm
   dần, giữ khoảng dài nhất và loại các khoảng ngắn chồng lên nó.
   Vì vậy vương quốc anh không bị nhận thêm anh; tên đầy đủ của UK không
   bị nhận thêm Ireland ở bên trong.
5. **Kiểm tra ngữ cảnh:** tên dễ nhầm như anh, ý, mỹ, nga chỉ được giữ khi
   đứng riêng trong trường/đoạn có dấu phân cách hoặc sau nhãn xuất xứ.
   Ngoại lệ mới: tên nằm cuối trường và phần trước đáp ứng đầy đủ mẫu tổ chức
   ở mục 1a. Bước sinh ứng viên và bước quyết định dùng chung hàm kiểm tra này.
   Công ty anh minh - việt nam chỉ cho ứng viên việt nam.
   Dấu gạch chỉ được xét làm ranh giới sau khi biết span tên nước,
   nên ai-len không bị chẻ trước khi nhận diện.
6. **Bổ sung ứng viên sai chính tả** bằng thuật toán ở mục 3, tại toàn trường
   hoặc đoạn độc lập sau dấu phân cách/nhãn; không dò fuzzy từng từ trong mô tả.
7. **Gom kết quả:** đổi tên khớp về tên chuẩn và loại trùng nước.
   germany - đức có một ứng viên đức nhưng giữ cả hai bằng chứng khớp.

Mỗi bằng chứng trong origin_matches giữ matched_text, matched_name, matched_to,
origin_standard, start/end và normalized_start/normalized_end. start/end là
chỉ số ký tự Python trong chuỗi gốc, bắt đầu từ 0, end không bao gồm ký tự cuối:

    origin[start:end] == matched_text

matched_to là tên từ điển đã so khớp; similarity có điểm khi khớp sửa chính tả.

Nhận diện ứng viên là bước riêng với quyết định gán chuẩn. normalize_origin()
giữ ưu tiên exact accepted/alias. Với phần còn lại: tên/mã cần review hoặc
phủ định/lựa chọn → needs_review; có phạm vi → scoped_origin; nhiều nước →
multiple_candidates. Một nước chỉ được gán khi đúng cấu trúc đơn giản đã
quy định. Mô tả dài chỉ nhắc đến nước vẫn cần review. Không có ứng viên → unmapped.

### 1a. Các cấu trúc gán một nước và alias TQ

Sau khi loại trùng, phải còn đúng một quốc gia. Tất cả bằng chứng được giữ,
kể cả tên nước xuất hiện trong phần tên công ty và lặp lại ở hậu tố.
Các kiểm tra phủ định/lựa chọn, phạm vi cấu phần, nhiều nước và ngữ cảnh review
vẫn chạy trước khi chấp nhận cấu trúc. Exact toàn trường giữ ưu tiên như cũ.

| Cấu trúc | origin_rule | Ví dụ |
| --- | --- | --- |
| Chỉ tên nước/alias cùng nước hoặc nhãn xuất xứ | origin_simple_structure_v1 | germany / đức |
| Hãng ngắn + dấu phân cách + hậu tố nước | origin_manufacturer_suffix_v2 | roche diagnostics gmbh, germany |
| Nước ở đầu + dấu phân cách rõ ràng + hãng ngắn | origin_country_first_v1 | đức / hãng abc |
| Tổ chức + nước ở cuối không có dấu phân cách | origin_organization_tail_v1 | acon biotech (hangzhou) co., ltd. trung quốc |

Mẫu nước đứng đầu yêu cầu normalized_start=0, theo sau là dấu phân cách
trong clear_separator_pattern và phần hãng không rỗng. Mẫu hãng + hậu tố nước
cho phép tên nước lặp trong phần hãng vì quyết định đã kiểm tra chỉ có một
quốc gia; không còn chặn mọi lần khớp trước dấu phân cách.

Mẫu tổ chức + nước cuối dùng dấu hiệu trong organization_markers, ví dụ
công ty, co., co., ltd., ltd., limited, inc., corporation, corp., gmbh.
Các dấu hiệu được re.escape() và có ranh giới (?<!\w)/(?!\w), compile khi
load_rules(); microcorporation không được xem là corporation.
Nước phải kết thúc chuỗi sau khi bỏ country_tail_trim_characters; phần trước
phải không rỗng và có dấu hiệu tổ chức. Dấu chấm, phẩy và ngoặc cân bằng được
giữ trong tên tổ chức. Hangzhou không có trong từ điển và không được suy luận
thành Trung Quốc. Ngoặc trong tên hãng không phải nguồn suy luận quốc gia.

Tất cả phần hãng đều giữ giới hạn hiện có: tối đa 12 từ, 120 ký tự và bộ lọc
manufacturer_prefix_reject_pattern cho thông số/số lượng/mã. Không mở rộng
chuẩn hóa hãng/model. abc trung quốc vẫn needs_review; công ty aeonmed việt nam
được extracted_single theo giả định cấu trúc trường xuatXu.

Các cấu trúc mới kiểm tra thêm manufacturer_model_pattern để chặn token
chữ + số như g7/x1 (bộ lọc cũ chưa chặn hết token một chữ số). Vì vậy đức, g7
không bị xem là nước + tên hãng. Kiểm tra này cũng áp dụng khi cho phép nước
lặp trong phần hãng; không sửa mẫu hãng + nước đã được chấp nhận trước đó.

TQ/tq là alias chính thức của trung quốc theo xác nhận của người dùng, được
xóa khỏi review_values và thêm vào restricted_names. Regex ranh giới không
nhận tq123/xtq; short_code_names cùng regex gắn mã chặn abc-tq, abc.tq, tq-123.
Ngoại lệ cho tq cuối trường chỉ dùng khi phần tổ chức đạt đầy đủ điều kiện.
Không fuzzy tq: mã này không đạt min_characters=6 và không được đưa vào tập
tên so sửa chính tả. Không thay SequenceMatcher hoặc các ngưỡng typo.

Lưu ý quy tắc có sẵn để review: segment_separator_pattern hiện có cả dấu
chấm và ngoặc; lượt này giữ nguyên. Do đó một số chuỗi có dấu chấm vẫn có thể
được nhận bằng mẫu hãng + dấu phân cách cũ. Mẫu mới nước đứng đầu chỉ dùng
clear_separator_pattern, còn mẫu tổ chức + nước cuối kiểm tra riêng dấu hiệu
tổ chức. Danh sách review_terms hiện khá rộng, gồm cả thiết bị, vật tư, tại;
giữ nguyên nên tên công ty có các từ này vẫn có thể needs_review.

extracted_single là kết quả suy luận theo cấu trúc trường xuatXu, không phải
xuất xứ đã xác minh từ hồ sơ. origin_reason nêu rõ giả định của từng mẫu.

## 2. Sửa chính tả đơn vị: SequenceMatcher

units.auto_correct_unit() dùng difflib.SequenceMatcher với autojunk=False.

SequenceMatcher tìm khối ký tự liên tiếp trùng dài nhất, rồi tìm tiếp ở phần
trước và phần sau khối đó. Gọi M là tổng số ký tự trong các khối khớp:

    score = 2 * M / (len(input) + len(candidate))

Điểm nằm trong [0, 1], càng cao thì chuỗi càng giống. Đây không phải khoảng
cách Levenshtein hoặc xác suất kết quả đúng.

Cách units quyết định:

1. missing → invalid → needs_review → alias → accepted được xử lý trước.
2. Chỉ thử sửa chuỗi một từ gồm toàn chữ cái; không thử chuỗi có số hoặc dấu.
3. So với các accepted_units cũng là một từ gồm chữ cái.
4. Lấy ứng viên có score cao nhất.
5. Chỉ tự sửa khi score **> unit_typo_threshold**, hiện là **0,85**.
6. Hai ứng viên tốt nhất đồng điểm thì không tự chọn.

Ví dụ cuộnn → cuộn: 4 ký tự khớp, độ dài 5 và 4:

    score = 2 * 4 / (5 + 4) = 0,8889 > 0,85

Kết quả là unit_status=auto_corrected, unit_rule=unit_typo_v1,
unit_similarity=score. Nếu không đạt thì giữ unmapped. Quy tắc units không
thay đổi trong lượt này; đầu vào của nó được làm sạch text ở pipeline trước đó.

## 3. Sửa chính tả xuất xứ: cùng SequenceMatcher, có ngưỡng riêng

origins.auto_correct_origin() cũng dùng SequenceMatcher(..., autojunk=False).
Không cần điền từng cặp như viêt nam → việt nam vào config.

Các tham số trong config/origin_rules.json:

| Tham số typo_rules | Giá trị | Ý nghĩa |
| --- | ---: | --- |
| threshold | 0.85 | Điểm tốt nhất phải lớn hơn ngưỡng |
| min_margin | 0.10 | Cách biệt tối thiểu với nước đứng thứ hai |
| min_characters | 6 | Số chữ cái tối thiểu ở đầu vào và tên đem so |
| max_words | 4 | Tối đa 4 từ cho phép so fuzzy |
| rule_id | origin_typo_v1 | Quy tắc tự sửa toàn trường |

Quy trình:

1. Exact accepted/alias và các tên/mã đánh dấu review vẫn được ưu tiên.
2. Chỉ so toàn trường hoặc một đoạn độc lập có ranh giới rõ ràng. Có thể bỏ
   nhãn ở đầu như xuất xứ: hoặc không phải trước khi so đoạn; toàn chuỗi
   vẫn được giữ để quyết định trạng thái phủ định/phạm vi ở bước sau.
3. Chỉ xét chữ cái, khoảng trắng và gạch nối; áp dụng min_characters/max_words.
   Vì vậy không tự đoán tên ngắn hoặc mã như ý, nga, us hay mã model có số.
4. So với accepted và aliases đủ điều kiện bằng công thức ở mục 2.
5. Với mỗi nước, lấy điểm cao nhất trong các tên/alias của nó. Các alias
   cùng nước không cạnh tranh với nhau.
6. Xếp hạng theo nước. Tự sửa khi điểm cao nhất > 0,85, không đồng điểm
   với nước khác và hơn nước đứng thứ hai ít nhất 0,10.

Ví dụ thổ nhỹ kỳ và thổ nhĩ kỳ có 9/10 ký tự khớp:

    score = 2 * 9 / (10 + 10) = 0,90

viêt nam có điểm 0,875 khi so với việt nam/viet nam, rồi được quy về việt nam.
trungquốc có điểm khoảng 0,9474 khi so với trung quốc. Không cần nhập tay các lỗi này.

Sửa cả trường thì origin_status=auto_corrected và origin_rule=origin_typo_v1.
Sửa một đoạn trong hãng + dấu phân cách + nước thì trạng thái có thể là
extracted_single. Bằng chứng được đánh dấu match_kind=auto_corrected, kèm
similarity và matched_to; exact giữ match_kind=accepted hoặc alias.

| Đầu vào | Kết quả |
| --- | --- |
| germany | mapped: đức |
| viêt nam | auto_corrected: việt nam |
| hãng abc, germnay | extracted_single: đức |
| xuất xứ máy chính: thổ nhỹ kỳ | scoped_origin; standard=null |
| không phải viêt nam | needs_review; standard=null |
| viêt nam / trungquốc | multiple_candidates; standard=null |
| agilent, sebia | Không được tự gán thành nước gần giống |
| dominican, cộng hòa dominica | Giữ review theo quy tắc hiện có |

Không chọn ứng viên đạt ngưỡng hoặc không đủ cách biệt thì không tự sửa.
Ngưỡng là tham số điều chỉnh hành vi, không bảo đảm độ chính xác nghiệp vụ.
Một lỗi mới có thể được xử lý mà không cần sửa config; các chuỗi quá ngắn,
sai quá nhiều hoặc ngữ cảnh chưa rõ vẫn có thể giữ unmapped/needs_review.

Kết quả so chuỗi lặp được cache tối đa 50.000 giá trị; load_rules() xóa cache
khi nạp lại config. Cận trên theo độ dài và quick_ratio() giúp bỏ các phép
so không thể đạt, nhưng quyết định cuối vẫn dùng ratio() thực.

## 4. Báo cáo và chạy lại

Giữ bộ báo cáo xuất xứ hiện có: origin_rule_report.csv, file mẫu _samples.csv
và JSON _summary.json. Mẫu riêng _organization_tail_samples.csv gồm tối đa
10 cách ghi phổ biến nhất và 10 cách ghi ngẫu nhiên còn lại (seed=0) theo mẫu
tổ chức + nước cuối, kèm row_count và mọi bằng chứng JSON.
Không tạo báo cáo sửa chính tả riêng.

Profile chạy trên các cách ghi trong origin_frequency.csv rồi cộng theo
row_count. accepted/mapped, auto_corrected, extracted_single và nhóm có
ứng viên cần kiểm tra được đếm riêng. Chỉ accepted, mapped, auto_corrected và extracted_single được tính vào độ bao phủ
đã gán chuẩn; nhóm review/scoped/multiple không được cộng vào đó.

Tại gốc EGP_pipeline:

    & '..\.venv\Scripts\python.exe' -m unittest discover -s tests -v
    & '..\.venv\Scripts\python.exe' src/equipments_profile.py --origin-only

Đã lưu kết quả trước thay đổi vào origin_rule_report_before.csv và
origin_rule_report_summary_before.json. Đối chiếu lại đúng cùng bảng tần suất:

    & '..\.venv\Scripts\python.exe' src/equipments_profile.py --origin-only --origin-baseline reports/profiling/origin_rule_report_before.csv

JSON tổng hợp có rule_counts, organization_tail_rows và comparison:
số bản ghi/cách ghi đổi trạng thái, chuyển trạng thái, số bản ghi đổi nhãn
chuẩn, độ bao phủ trước/sau và chênh lệch điểm phần trăm. Tất cả số bản ghi
được cộng theo row_count; kiểm tra cùng giá trị và cùng số đếm với baseline
trước khi đánh giá. Không cộng nhóm review vào coverage.

Baseline đã lưu dùng segment_separator_pattern chưa có dấu chấm; config
đang có khi bắt đầu tác vụ đã thêm dấu chấm. Giữ thay đổi đó theo yêu cầu,
nên so sánh với báo cáo cũ bao gồm cả tác động của dấu chấm, không thể quy
toàn bộ mức tăng cho riêng các mẫu mới. Hai snapshot JSON lưu cấu hình của
từng lần chạy để kiểm tra lại.

Code chính: src/equipment_normalization/units.py và origins.py.
Ngưỡng nằm trong config/units_rules.json và config/origin_rules.json.
Xuất xứ đã được tích hợp vào equipments_silver.py theo luồng dưới đây; hãng/model giữ nguyên.

## Kết quả chạy kiểm tra — 18/10/2026

Đánh giá trên **1.001.706 bản ghi** từ bảng tần suất hiện có, không đọc/ghi lại Silver.

| Nhóm | Trước | Sau | Tỷ lệ sau trên tổng |
| --- | ---: | ---: | ---: |
| Exact accepted/alias | 661.935 | 662.008 | 66,0881% |
| Tự sửa toàn trường | 1.062 | 1.062 | 0,1060% |
| Trích xuất đơn nhất | 102.086 | 110.911 | 11,0722% |
| Có ứng viên cần kiểm tra | 201.649 | 194.572 | 19,4241% |

Có 1.693 bản ghi chứa bằng chứng sửa chính tả: 1.062 tự sửa toàn trường, 337 trích xuất đơn nhất có đoạn được sửa; phần còn lại giữ review/scoped/multiple. Thuật toán và ngưỡng không đổi; số đếm khác vì cấu trúc/ranh giới đoạn được chấp nhận khác.

Đã gán chuẩn: **765.083 → 773.981 bản ghi**, tăng **8.898**.
Độ bao phủ **76,3780% → 77,2663%**, tăng **0,8883 điểm phần trăm**;
trên bản ghi không thiếu là **77,2926%**. Độ bao phủ theo quy tắc không phải
độ chính xác đã kiểm chứng từ hồ sơ. Mức tăng bao gồm ảnh hưởng dấu chấm đã
có trong config nhưng chưa được phản ánh trong baseline, như giải thích ở mục 4.

**10.366 bản ghi đổi trạng thái**, tương ứng 3.176 cách ghi:

| Trước → sau | row_count |
| --- | ---: |
| needs_review → extracted_single | 8.394 |
| needs_review → mapped | 73 |
| needs_review → multiple_candidates | 343 |
| needs_review → unmapped | 34 |
| unmapped → extracted_single | 431 |
| unmapped → multiple_candidates | 2 |
| unmapped → needs_review | 1.076 |
| unmapped → scoped_origin | 13 |

73 bản ghi tq chuyển sang mapped. Mẫu nước đứng đầu nhận 3.441 bản ghi;
mẫu tổ chức + nước cuối nhận 1.208 bản ghi, xuất 20 mẫu riêng để kiểm tra.
Các trạng thái đầy đủ và số đếm theo rule nằm trong _summary.json;
log thành công: logs/profile_equipment_20261018_215818_319155.log.

Các trường hợp đáng kiểm tra, giữ nguyên giả định đã được người dùng yêu cầu:

- `công ty cp sxkd sinh phẩm chẩn đoán y tế việt mỹ` được gán Mỹ theo mẫu
  tổ chức + tên ngắn cuối. Tên doanh nghiệp có thể trùng tên nước; chưa có
  chứng cứ hồ sơ để xác minh. Không thêm ngoại lệ thủ công cho tên này.
- `dmnm-a zibo eastmed healthcare products co., ltd trung quốc` có tiền tố
  giống mã chữ; bộ lọc mã/số không giải quyết hết kiểu mã chỉ gồm chữ và gạch.
- `ch. séc` được nhận theo dấu chấm đang có sẵn trong config. Giữ để review
  quy tắc phân cách, không tự thay tên hay thêm alias suy đoán.

19 nhóm kiểm thử đã qua: các ca yêu cầu, ngưỡng nghiêm ngặt >, đồng điểm/cách
biệt, cache khi đổi config, ngữ cảnh, tên ngắn, chồng lấn, vị trí Unicode,
thống kê có trọng số và Silver. Đã đối chiếu độc lập toàn bộ CSV:
175.041 dòng chi tiết, tổng 1.001.706, điểm SequenceMatcher, vị trí raw,
JSON, chuyển trạng thái, hash config và 120 mẫu đều khớp. Hash units.py,
units_rules.json và origin_frequency.csv giữ nguyên so với trước tác vụ.

## Tích hợp trong equipments_silver.py

- Import origins trực tiếp từ equipment_normalization, tương tự units.
- main() nạp cả hai config và xóa cache đơn vị/xuất xứ trước mỗi lượt chạy.
- cached_origin_fields() cache theo origin_raw, tối đa 50.000 giá trị.
  transform_equipment() gọi chuẩn hóa trên raw để vị trí khớp vẫn đúng chuỗi gốc;
  cột origin đã làm sạch vẫn được giữ riêng. Raw sai kiểu được xử lý trực tiếp,
  không đưa list/dict vào khóa cache và không đổi sai kiểu thành missing.
- Schema bổ sung origin_standard, origin_status, origin_rule, origin_candidates,
  origin_matches, origin_reason. Hai danh sách được lưu dạng chuỗi JSON trong
  Parquet và CSV, nhất quán với cách giữ danh sách hiện có của Silver.
- Báo cáo chunk/lượt chạy có origin_status_counts và kiểm tra tổng số đếm.
  Bổ sung origin_rule_counts và origin_candidate_review_rows. Tổng hợp lượt
  chạy tách origin_exact_rows, origin_auto_corrected_rows,
  origin_extracted_single_rows, origin_candidate_review_rows và tỷ lệ riêng;
  origin_organization_tail_rows đếm riêng giả định tổ chức + nước cuối.
  Báo cáo lượt chạy lưu thêm origin_rules_snapshot, origin_rules_sha256,
  origin_standardized_rows và origin_coverage_percent; báo cáo chunk có hash
  config xuất xứ. Metadata Parquet đánh dấu stage unit_packaging_origin_v1.
- quantity, unit_price, mã và dữ liệu raw giữ quy tắc cũ. Trạng thái xuất xứ
  được thống kê riêng; không tự coi review/scoped/multiple là bản ghi sai để xóa.

Đã kiểm tra 19 test, gồm chạy đầy đủ Bronze → Parquet → CSV trên thư mục tạm,
kiểm tra schema, JSON, số đếm, cấu hình, cache, vị trí raw và giá trị Decimal.
Chưa chạy lại toàn bộ Silver đang lưu. Để tái tạo dữ liệu với các cột mới,
chạy tại gốc EGP_pipeline bằng môi trường ảo của dự án:

    & '..\.venv\Scripts\python.exe' src/equipments_silver.py

Script đang đặt PROCESS_ALL_CHUNKS=True: lệnh này tái tạo tất cả chunk trong
checkpoint và CSV tối đa 10.000 dòng theo cách chọn chunk đang có.
