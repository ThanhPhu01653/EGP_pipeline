"""Sinh config/loai_hang_tu_pho_bien.csv (v5, 29/11): từ CÓ DẤU xuất hiện trong >= N sản phẩm (tên hiển thị v4, bảng prod4 của data/work_loai_hang.duckdb).
Dung sai lỗi gõ của danh từ đầu (src/loai_hang.py: Catalog.head_allowed) chỉ áp cho từ KHÔNG có trong danh sách này.
N = 10: các lỗi gõ thật trong v4_dung_sai_claude.csv (nhãn D) có tối đa 5 sản phẩm (canul 5, tess 2, text 2, tesr 1, dđịnh 1, điịnh 1); các từ thật bị cho qua oan
(nhãn S) phổ biến hơn nhiều (nhuộm 1.397, bình 2.093, khẩu 531, khăn 976, chai 532, etest 92). Một số từ thật HIẾM (tert 3, diph 3, phanh 2) không tách được khỏi lỗi gõ
bằng tần suất: thêm cưỡng bức theo nhãn S (cột nguon = nhan_S_claude_29_11, nhãn AI chưa duyệt).
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/loai_hang_v1/gen_tu_pho_bien.py"""
import collections, csv, io, re, unicodedata
from pathlib import Path
import duckdb
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from loai_hang import norm

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
N = 10
con = duckdb.connect(str(ROOT / "data" / "work_loai_hang.duckdb"), read_only=True)
con.execute("set memory_limit='1GB'; set threads=1")
cnt = collections.Counter()
for (name,) in con.execute("select ten_hien_thi from prod4").fetchall():
    for w in set(re.findall(r"[^\W_]+", unicodedata.normalize("NFC", (name or "").lower()))):
        cnt[w] += 1
rows = {w: (c, f"tan_suat>={N}") for w, c in cnt.items() if c >= N and len(w) >= 4}
forced = []
for r in csv.DictReader(open(OUT / "v4_dung_sai_claude.csv", encoding="utf-8-sig", newline="")):
    if r["duyet (D = cho qua đúng, S = cho qua oan)"].strip() == "S":
        cand = r["tu_trong_ten"]
        for w, c in list(cnt.items()):                          # mọi cách viết (có dấu hoặc không) của từ bị cho qua oan
            if w not in rows and len(w) >= 4 and norm(w) == cand:
                rows[w] = (c, "nhan_S_claude_29_11")
                forced.append((w, c))
buf = io.StringIO(newline="")
wr = csv.writer(buf, lineterminator="\r\n")
wr.writerow(["tu", "so_san_pham", "nguon"])
for w, (c, src) in sorted(rows.items(), key=lambda kv: (-kv[1][0], kv[0])):
    wr.writerow([w, c, src])
(ROOT / "config" / "loai_hang_tu_pho_bien.csv").write_bytes(b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8"))
print(len(rows), "từ; cưỡng bức theo nhãn S:", forced)
