"""Kiểm mọi giá trị trục / họ mà TÊN loại hàng hứa một thuộc tính nhưng điều kiện khớp không đòi thuộc tính đó (cùng kiểu lỗi ATCC ở mẫu v2, COMBO ở mẫu v4).
Hai phép kiểm, cả hai chỉ LIỆT KÊ (người soát quyết định):
 1. Tên giá trị/họ có dấu hiệu 'nhiều thành phần' (+, kết hợp, và, đa, hai, combo) mà MỘT dòng mẫu nhận diện không có ';' (không đòi đủ các thành phần).
 2. Dòng mẫu nhận diện KHÔNG chứa token có nghĩa nào của tên giá trị (đối chiếu bỏ dấu): điều kiện không nhắc tới thuộc tính mà tên hứa.
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/loai_hang_v1/audit_hua_thuoc_tinh.py"""
import csv, re
from pathlib import Path
from loai_hang import norm
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
truc = list(csv.DictReader(open(ROOT / "config" / "loai_hang_truc.csv", encoding="utf-8-sig", newline="")))
ho = {r["ma_ho"]: r for r in csv.DictReader(open(ROOT / "config" / "loai_hang_rules.csv", encoding="utf-8-sig", newline=""))}
MULTI = re.compile(r"\+|ket hop|\bva\b|\bda \b|\bhai\b|combo|\bvoi\b")
STOP = {"khong", "cho", "dung", "loai", "kieu", "thuong", "mac", "dinh", "cua", "cac", "theo", "tren", "duoi", "co", "nhom", "xet", "nghiem"}
out = []
for r in truc:
    name = norm(r["ten_gia_tri"])
    pat = norm(r["mau_nhan_dien"])
    if not pat:
        continue
    if MULTI.search(name) and ";" not in r["mau_nhan_dien"]:
        out.append((1, r["ma_ho"], r["ma_truc"], r["ma_gia_tri"], r["ten_gia_tri"], r["mau_nhan_dien"], "tên nhiều thành phần, mẫu không có ';'"))
    toks = [t for t in re.findall(r"[a-z0-9]{3,}", name) if t not in STOP]
    if toks and not any(t in pat for t in toks):
        out.append((2, r["ma_ho"], r["ma_truc"], r["ma_gia_tri"], r["ten_gia_tri"], r["mau_nhan_dien"], "mẫu không chứa token nào của tên giá trị"))
for code, r in ho.items():
    name = norm(r["ten_ho"])
    if MULTI.search(name):
        for spec in r["tu_bat_buoc"].split(";"):
            pass
        out.append((1, code, "(họ)", "", r["ten_ho"], r["tu_bat_buoc"], "tên họ nhiều thành phần: kiểm tu_bat_buoc có đòi đủ"))
with open(OUT / "audit_hua_thuoc_tinh.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["phep_kiem", "ma_ho", "ma_truc", "ma_gia_tri", "ten", "mau_nhan_dien", "ly_do"])
    w.writerows(out)
print(len(out), "dòng")
for x in out:
    print(x[0], x[1], x[2], x[3], "|", x[4][:50], "|", x[5][:70], "|", x[6][:30])
