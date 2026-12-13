"""Sinh danh sách NHÃN ỨNG VIÊN từ dữ liệu (task tên hiển thị v2, bước 0): các cụm đứng trước dấu ':' ở đầu giá trị / đầu dòng / sau dấu phân cách, đếm theo tần suất.
Chỉ liệt kê để DUYỆT (config/display_labels.csv do người/AI duyệt chọn từ danh sách này); không tự quyết vai trò nhãn.
Nguồn: hãng = hang_raw.manufacturer_raw (cách ghi gốc, trọng số số dòng Silver); model = model_raw nhiều nhất của sản phẩm identified (trọng số số dòng fact); tên = name_rows.name_raw (trọng số số dòng).
Ghi reports/display_names_v2/nhan_ung_vien_{hang,model,ten}.csv. Chạy: PYTHONPATH=src .venv-docker/bin/python reports/display_names_v2/gen_nhan.py"""
import collections
import csv
import re
import sys
import unicodedata
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
WORK = ROOT / "data" / "work_display_0612.duckdb"
OUT = Path(__file__).resolve().parent
MIN_VALUES = 5            # nhãn phải có ở >= 5 giá trị gốc khác nhau (nhãn riêng của một sản phẩm như "DTOSS:" không phải nhãn chung)
MAX_WORDS = 6
SEP = re.compile(r"[\n\r;]+|\s[-–•+*]\s|\s{2,}")      # đầu dòng / sau dấu phân cách
SEG = re.compile(r"^[\s\-–•+*'\"]*([^:]{2,45}?)\s*:(?:\s|$)")


def fold(t):
    t = unicodedata.normalize("NFD", t.lower().replace("đ", "d"))
    return re.sub(r"\s+", " ", "".join(c for c in t if unicodedata.category(c) != "Mn")).strip()


def collect(rows):
    vals, nrow, ex = collections.defaultdict(set), collections.Counter(), {}
    for v, n in rows:
        for seg in SEP.split(v[:600]):
            m = SEG.match(seg)
            if not m:
                continue
            lab = re.sub(r"\s+", " ", m.group(1)).strip(" -–•+*'\"").lower()
            if not lab or len(lab.split()) > MAX_WORDS or re.fullmatch(r"[\d\W]+", lab):
                continue
            k = fold(lab)
            vals[k].add(v)
            nrow[k] += n
            ex.setdefault(k, lab)
    return [(ex[k], len(vals[k]), nrow[k]) for k in vals if len(vals[k]) >= MIN_VALUES]


def main():
    con = duckdb.connect(str(WORK), read_only=True)
    con.execute("SET memory_limit='1GB'")
    con.execute("SET threads=1")
    src = {"hang": "select manufacturer_raw, sum(n) from hang_raw where manufacturer_raw like '%:%' group by 1",
           "model": "select f.model_raw_mode, sum(g.n_fact) from model_flags f join g_sp g using (comparison_key) where f.model_raw_mode like '%:%' group by 1",
           "ten": "select name_raw, sum(n) from name_rows where name_raw like '%:%' group by 1"}
    for field, sql in src.items():
        cand = sorted(collect(con.execute(sql).fetchall()), key=lambda x: (-x[2], x[0]))
        with open(OUT / f"nhan_ung_vien_{field}.csv", "w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, lineterminator="\r\n")
            w.writerow(["nhan", "so_gia_tri_goc", "so_dong_fact"])
            w.writerows(cand)
        print(field, len(cand), "ứng viên")
        for c in cand[:45]:
            print("   ", c)


if __name__ == "__main__":
    main()
