"""Task 12/12: đối chiếu tên 9 nhóm Phụ lục 01 giữa config/reference/bhyt_phu_luc_01.csv (cột ten_nhom) và PDF văn bản hợp nhất 14/VBHN-BYT
(docs/references/), rồi ghi config/nhom_phu_luc_ten.csv (tên chính thức, số trang PDF, dòng trích).
Tên trong PDF xuống dòng giữa câu và có chú thích cuối trang như [24]: nối dòng, bỏ chú thích, rồi so từng chữ với CSV. Lệch dù một chữ thì DỪNG (không ghi config).
Cần thư viện pypdf (chỉ dùng cho bước kiểm này, không thuộc pipeline). Chạy: .venv-docker/bin/python reports/nhom_phu_luc/doi_chieu_pdf.py"""
import csv
import glob
import re
import sys
import unicodedata
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
PDF = [p for p in glob.glob(str(ROOT / "docs" / "references" / "*14_VBHN*"))][0]
CSV_IN = ROOT / "config" / "reference" / "bhyt_phu_luc_01.csv"
CSV_OUT = ROOT / "config" / "nhom_phu_luc_ten.csv"
nfc = lambda s: unicodedata.normalize("NFC", s)


def norm(s):
    return re.sub(r"\s+", " ", re.sub(r"\[\d+\]", "", nfc(s))).strip()


pages = [nfc(p.extract_text() or "") for p in PdfReader(PDF).pages]
csv_names = {}
for r in csv.DictReader(open(CSV_IN, encoding="utf-8-sig", newline="")):
    csv_names[r["nhom"]] = norm(r["ten_nhom"])
rows, bad = [], 0
for n in range(1, 10):
    ma = f"N0{n}"
    hit = None
    for i, t in enumerate(pages, 1):
        # dòng tiêu đề nhóm: mã 'N0n.00.000', rồi 'Nhóm n. <tên, xuống dòng>', kết thúc ở mã mục kế (N0n.01.000 hoặc 'số N0n.00.010')
        m = re.search(rf"{ma}\.00\.000\s*(Nhóm\s+{n}\s*\..*?)(?=\s*(?:\d+\s+)?{ma}\.0[01]\.0[01]0)", t, re.S)
        if m:
            hit = (i, m.group(1))
            break
    if not hit:
        print(f"{ma}: KHÔNG tìm thấy tiêu đề trong PDF"); bad += 1; continue
    page, raw = hit
    full = norm(raw)
    ok = full == csv_names[ma]
    bad += not ok
    print(f"{ma} trang PDF {page}: {'KHỚP' if ok else 'LỆCH'} | PDF: {full} | CSV: {csv_names[ma]}")
    ten = re.sub(rf"^Nhóm\s+{n}\s*\.\s*", "", full)
    rows.append({"ma": ma, "so_nhom": n, "ten_day_du": full, "ten_chinh_thuc": ten, "trang_pdf": page,
                 "dong_trich": raw.replace("\n", " / ").strip(),
                 "nguon": "14/VBHN-BYT Phụ lục 01 (docs/references), dòng tiêu đề nhóm; đối chiếu config/reference/bhyt_phu_luc_01.csv cột ten_nhom"})
if bad:
    sys.exit(f"DỪNG: {bad} nhóm không khớp hoặc không tìm thấy; không ghi config")
with open(CSV_OUT, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\r\n")
    w.writeheader(); w.writerows(rows)
print(f"Đã ghi {CSV_OUT} ({len(rows)} nhóm)")
