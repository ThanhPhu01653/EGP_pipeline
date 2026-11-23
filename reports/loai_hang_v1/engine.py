"""Luật loại hàng: đọc config/loai_hang_rules_draft.csv, khớp tên sản phẩm (ten_thiet_bi đã chuẩn hóa) và đơn vị gốc.
Định nghĩa cột:
  tu_bat_buoc  các mục cách nhau ';' - TẤT CẢ phải có trong tên; một mục có thể có lựa chọn cách nhau '|' (chỉ cần một). Khớp không phân biệt hoa thường/dấu,
               theo ranh giới chữ-số (5ml không khớp 15ml hoặc 0.5ml).
  tu_loai_tru  các mục cách nhau ';' hoặc '|' - CÓ MỘT mục là loại.
  don_vi_goc   một hoặc nhiều base_unit (cách nhau '|'); sản phẩm khớp tên nhưng khác đơn vị chỉ được liệt kê, không gộp giá.
  uu_tien      số nhỏ thắng; hòa thì luật có nhiều mục bắt buộc hơn, rồi theo mã.
"""
import csv, re
from common import *

class Rule:
    def __init__(self, row):
        self.row = row
        self.code = row["ma_loai_hang"]; self.name = row["ten_loai_hang"]
        self.req = [item_regex(x) for x in row["tu_bat_buoc"].split(";") if x.strip()]
        self.exc = [item_regex(x) for x in re.split(r"[;|]", row["tu_loai_tru"]) if x.strip()]
        self.units = {u.strip().lower() for u in row["don_vi_goc"].split("|") if u.strip()}
        self.prio = int(row["uu_tien"] or 50)
        self.nreq = len([x for x in row["tu_bat_buoc"].split(";") if x.strip()])
    def match_name(self, text):
        return all(r.search(text) for r in self.req) and not any(r.search(text) for r in self.exc)
    def key(self): return (self.prio, -self.nreq, self.code)

def load_rules(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return [Rule(r) for r in csv.DictReader(f)]

def classify(text, unit, rules):
    """-> (rule thắng khớp tên và đơn vị | None, [các rule khớp tên+đơn vị], [rule khớp tên nhưng khác đơn vị])"""
    ok, wrong = [], []
    for r in rules:
        if r.match_name(text):
            (ok if (not r.units or (unit or "").lower() in r.units) else wrong).append(r)
    ok.sort(key=Rule.key); wrong.sort(key=Rule.key)
    return (ok[0] if ok else None), ok, wrong
