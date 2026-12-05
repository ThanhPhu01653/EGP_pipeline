"""Đếm lại cách A bằng đường độc lập: đọc thẳng Parquet Silver (không qua bộ nhớ đệm, không qua Gold), lọc chuỗi con bằng Python.
So với kiem_thu_20_ketqua.csv: số dòng A, số dòng A bỏ dấu, P25/trung vị/P75 của đơn giá gốc. In KHỚP/LỆCH từng mặt hàng.
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/kich_ban_kiem_thu/kt20_kiem_A.py"""
import csv
import sys
import unicodedata
from datetime import date
from pathlib import Path

import duckdb
import numpy as np
from dateutil.relativedelta import relativedelta

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "kich_ban_kiem_thu"


def nfc_lower(s):
    return unicodedata.normalize("NFC", s or "").lower()


def no_accent(s):
    s = unicodedata.normalize("NFD", nfc_lower(s)).replace("đ", "d")
    return "".join(ch for ch in s if unicodedata.category(ch) != "Mn")


def main():
    con = duckdb.connect()
    con.execute("SET memory_limit='1GB'")
    con.execute("SET threads=1")
    glob = (ROOT / "data/silver/equipments").as_posix() + "/**/*.parquet"
    df = con.execute(f"select equipment_name_raw n, published_date d, unit_price::double p from read_parquet('{glob}')").df()
    moc = df["d"].max()
    lo = moc - relativedelta(months=12)
    print("ngày mốc (từ Parquet)", moc, "cửa sổ từ", lo)
    df = df[df["d"] >= lo]
    names = df["n"].fillna("").map(nfc_lower).to_numpy()
    names2 = df["n"].fillna("").map(no_accent).to_numpy()
    price = df["p"].to_numpy()
    rows = list(csv.DictReader(open(OUT / "kiem_thu_20_ketqua.csv", encoding="utf-8-sig")))
    bad = 0
    for r in rows:
        kw, kw2 = nfc_lower(r["Tên hàng (bộ đề)"]), no_accent(r["Tên hàng (bộ đề)"])
        m1 = np.fromiter((kw in s for s in names), dtype=bool, count=len(names))
        m2 = np.fromiter((kw2 in s for s in names2), dtype=bool, count=len(names2))
        g = price[m1]
        g = g[~np.isnan(g) & (g > 0)]
        q = [round(float(np.percentile(g, p)), 2) for p in (25, 50, 75)] if len(g) else ["", "", ""]
        exp = (str(int(m1.sum())), str(int(m2.sum())), *[str(x) for x in q])
        got = (r["A: số dòng"], r["A bỏ dấu: số dòng"], *[r[k] for k in ("A: P25", "A: trung vị", "A: P75")])
        norm = lambda t: tuple((str(float(x)).rstrip("0").rstrip(".") if x not in ("",) and "." in str(x) else str(x)) for x in t)
        ok = norm(exp) == norm(got)
        bad += not ok
        print(r["STT"], "KHỚP" if ok else f"LỆCH {exp} != {got}")
    print("tổng lệch:", bad)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
