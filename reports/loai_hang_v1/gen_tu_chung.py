"""Sinh config/loai_hang_tu_chung.csv (v7, luật 2): TỪ CHUNG của danh mục = từ có dấu xuất hiện trong tên hiển thị của >= MIN_SP sản phẩm VÀ trong tên của sản phẩm thuộc >= MIN_HO họ hàng khác nhau.
Từ chung là từ vựng của cả danh mục (máy, cho, bộ, tay, máu, hóa...), không phải thuộc tính của một nhóm hàng; test luật 2 (tests/test_loai_hang_hua.py) bỏ chúng khi tìm 'thuộc tính tên hứa mà luật không đòi'.
Vì sao không dùng loai_hang_tu_pho_bien.csv: file đó chỉ giữ từ >= 4 ký tự (để dung sai lỗi gõ), nên từ ngắn thật sự chung (máy, tay, cho, bộ) bị coi là thuộc tính, còn 'inox', 'nhựa' (>= 4 ký tự, >= 10 sản phẩm) lại bị coi là chung dù là vật liệu.
Vì sao đếm theo SỐ HỌ chứ không theo số sản phẩm: 'gỗ' có 362 sản phẩm nhưng chỉ ở 1 họ (đè lưỡi) — là thuộc tính; 'máy' 21.927 sản phẩm ở 32 họ — là từ chung. Tần suất theo sản phẩm không tách được hai loại này.
MIN_HO = 5: từ ở >= 5 họ trong 24.135 sản phẩm đã gán. Phân bố số họ liên tục (không có khoảng trống tự nhiên), nên ngưỡng là quy ước; đo 5/8/10/12 trong v7_explore5.py (5: 12 ca vi phạm, 8: 17, 10: 18, 12: 21; ngưỡng cao làm lộ thêm cả từ ngữ pháp như 'tay', 'lấy', 'gan').
Hạn chế: 'inox', 'nhựa' ở 6 và 17 họ nên bị coi là từ chung; loại hàng mới có tên 'X inox' mà luật không đòi 'inox' sẽ không bị test bắt.
Họ hàng: theo luật v6 (commit 38ad878) để danh sách không đổi theo các sửa v7 của chính cấu hình. Silver: run hiện hành trong data/work_loai_hang_0612.duckdb.
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/gen_tu_chung.py"""
import collections
import csv
import io
import re
import unicodedata

from v7_common import *

MIN_SP, MIN_HO = 10, 5
V6_COMMIT = "38ad878"

con = connect()
prods = products(con)
res6 = classify_all(catalog_from(git_config_dir(V6_COMMIT)), prods)
cnt_sp = collections.Counter()
ho_of = collections.defaultdict(set)
for k, (name, *_rest) in prods.items():
    for w in set(re.findall(r"[^\W_]+", unicodedata.normalize("NFC", (name or "").lower()))):
        cnt_sp[w] += 1
        if res6[k].ma_ho:
            ho_of[w].add(res6[k].ma_ho)
rows = sorted(((w, c, len(ho_of[w])) for w, c in cnt_sp.items() if c >= MIN_SP and len(ho_of.get(w, ())) >= MIN_HO), key=lambda r: (-r[2], -r[1], r[0]))
buf = io.StringIO(newline="")
wr_ = csv.writer(buf, lineterminator="\r\n")
wr_.writerow(["tu", "so_san_pham", "so_ho", "nguon"])
for w, c, h in rows:
    wr_.writerow([w, c, h, f"tan_suat>={MIN_SP}_san_pham;>={MIN_HO}_ho"])
(ROOT / "config" / "loai_hang_tu_chung.csv").write_bytes(b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8"))
words_ = {r[0] for r in rows}
print(len(rows), "từ chung; gỗ:", "gỗ" in words_, "| inox:", "inox" in words_, "| máy:", "máy" in words_)
