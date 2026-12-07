# -*- coding: utf-8 -*-
"""Đo xem ba ô tìm (Tên, Hãng, Model) của báo cáo Power BI hụt bao nhiêu sản phẩm so với SQL ILIKE. CHỈ ĐỌC, không sửa gì.

Mỗi truy vấn (20 từ khóa của bộ đề kiểm thử + 20 hãng nhiều dòng nhất) được chạy trên cả ba ô:
  - SQL: ILIKE '%từ khóa%' trên đúng cột nguồn của ô (dim_san_pham.ten_hien_thi, dim_hang.ten_hien_thi, dim_san_pham.model_goc).
  - Power BI: SEARCH(từ khóa, cột tìm) >= 1 trên Desktop đang mở; đây là phép "chứa" mà ô tìm (text slicer Filter_Contains_Any) áp lên cột.
So theo tập product_key: hụt = SQL có mà Power BI không có; thừa = ngược lại. Ô Hãng tính sản phẩm có lần trúng của hãng khớp.

Dùng:  python powerbi/tools/do_o_tim.py
Cần: Desktop đang mở file .pbip đã Refresh; PostgreSQL gold (như kiem_dap_an.py). Ghi reports/powerbi_check/o_tim_hut.csv và in tóm tắt.
"""
import csv
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import kiem_dap_an as kda

ROOT = kda.ROOT
OUT = ROOT / "reports" / "powerbi_check" / "o_tim_hut.csv"
PS1 = Path(__file__).resolve().parent / "adomd_khoa.ps1"

TU_KHOA = ["cholesterol", "creatinin", "glucose", "ast", "triglycerid", "urea", "hdl", "chất hiệu chuẩn", "găng tay",
           "khẩu trang n95", "falcon", "pha loãng", "dung dịch rửa", "escherichia coli", "giường bệnh nhân",
           "tủ đầu giường", "xe tiêm", "xe đẩy bệnh nhân", "máy điện châm", "bóng đèn halogen"]
# Chữ ghép mà phép so sánh vi-VN coi là một đơn vị chữ cái
CHU_GHEP = ("ch", "gh", "gi", "kh", "ng", "nh", "ph", "qu", "th", "tr")

SQL_HANG_TOP = ("SELECT h.ten_hien_thi AS ten FROM gold.fact_trung_thau f JOIN gold.dim_hang h ON h.manufacturer_id = f.manufacturer_id "
                "WHERE f.manufacturer_id <> -1 GROUP BY h.manufacturer_id, h.ten_hien_thi ORDER BY COUNT(*) DESC, h.manufacturer_id LIMIT 20;")

O_TIM = {
    "Tên": {"sql": "SELECT p.product_key AS k, p.ten_hien_thi AS s FROM gold.dim_san_pham p WHERE p.product_key <> -1 AND p.ten_hien_thi ILIKE {mau};",
            "dax": "EVALUATE SELECTCOLUMNS ( FILTER ( dim_san_pham, dim_san_pham[product_key] <> -1 && SEARCH ( {kim}, dim_san_pham[ten_tim_kiem], 1, 0 ) >= 1 ), \"k\", dim_san_pham[product_key] )"},
    "Hãng": {"sql": "SELECT DISTINCT f.product_key AS k, h.ten_hien_thi AS s FROM gold.fact_trung_thau f JOIN gold.dim_hang h ON h.manufacturer_id = f.manufacturer_id "
                    "WHERE f.product_key <> -1 AND h.ten_hien_thi ILIKE {mau};",
             "dax": "EVALUATE CALCULATETABLE ( VALUES ( fact[product_key] ), FILTER ( VALUES ( dim_hang[ten_tim_hang] ), SEARCH ( {kim}, dim_hang[ten_tim_hang], 1, 0 ) >= 1 ), fact[product_key] <> -1 )"},
    "Model": {"sql": "SELECT p.product_key AS k, p.model_goc AS s FROM gold.dim_san_pham p WHERE p.product_key <> -1 AND p.model_goc ILIKE {mau};",
              "dax": "EVALUATE SELECTCOLUMNS ( FILTER ( dim_san_pham, dim_san_pham[product_key] <> -1 && SEARCH ( {kim}, dim_san_pham[model_tim_kiem], 1, 0 ) >= 1 ), \"k\", dim_san_pham[product_key] )"},
}


def mau_ilike(kw):
    t = kw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_").replace("'", "''")
    return f"'%{t}%'"


def kim_dax(kw):
    t = kw.replace("~", "~~").replace("*", "~*").replace("?", "~?").replace('"', '""')
    return f'"{t}"'


def tach_chu_ghep(chuoi, kw):
    """True nếu MỌI chỗ kw xuất hiện trong chuỗi đều bắt đầu hoặc kết thúc giữa một chữ ghép."""
    s, k = chuoi.lower(), kw.lower()
    i = s.find(k)
    if i < 0:
        return False
    while i >= 0:
        j = i + len(k)
        dau = i > 0 and s[i - 1:i + 1] in CHU_GHEP
        cuoi = j < len(s) and s[j - 1:j + 1] in CHU_GHEP
        if not (dau or cuoi):
            return False
        i = s.find(k, i + 1)
    return True


def main():
    psql = os.environ.get("PSQL_EXE", r"C:\Program Files\PostgreSQL\18\bin\psql.exe")
    env = kda.doc_env()
    sql = lambda q: kda.chay_sql(q, env, psql, "localhost")[1]
    hang = [r["ten"] for r in sql(SQL_HANG_TOP)]
    truy_van = [("từ khóa", k) for k in TU_KHOA] + [("hãng top 20", h) for h in hang]

    with tempfile.TemporaryDirectory() as tmp:
        items, ids = [], {}
        for n, (_, kw) in enumerate(truy_van):
            for m, (o, cau) in enumerate(O_TIM.items()):
                ids[(n, o)] = f"q{n}_{m}"
                items.append({"id": ids[(n, o)], "q": cau["dax"].format(kim=kim_dax(kw))})
        qfile = Path(tmp) / "q.json"
        qfile.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(PS1), "-QFile", str(qfile), "-OutDir", tmp], capture_output=True)
        if r.returncode != 0:
            sys.exit("Không chạy được DAX: " + (r.stderr or r.stdout).decode("utf-8", "replace")[:800])

        dong = []
        for n, (nhom, kw) in enumerate(truy_van):
            for o, cau in O_TIM.items():
                rs = sql(cau["sql"].format(mau=mau_ilike(kw)))
                s_keys = {int(x["k"]) for x in rs}
                d_keys = {int(x) for x in (Path(tmp) / (ids[(n, o)] + ".txt")).read_text(encoding="utf-8-sig").split()}
                hut = s_keys - d_keys
                chuoi_hut = {}
                for x in rs:
                    if int(x["k"]) in hut:
                        chuoi_hut.setdefault(int(x["k"]), []).append(x["s"])
                do_ghep = sum(1 for v in chuoi_hut.values() if all(tach_chu_ghep(c, kw) for c in v))
                vi_du = next((v[0] for v in chuoi_hut.values()), "")
                dong.append({"nhom": nhom, "truy_van": kw, "o_tim": o, "sql_ilike": len(s_keys), "power_bi": len(d_keys),
                             "hut": len(hut), "thua": len(d_keys - s_keys), "hut_do_chu_ghep": do_ghep, "vi_du_hut": vi_du[:100]})

    with open(OUT, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(dong[0].keys()))
        w.writeheader()
        w.writerows(dong)

    sys.stdout.reconfigure(encoding="utf-8")
    for o in O_TIM:
        d = [x for x in dong if x["o_tim"] == o]
        print(f"Ô {o}: {len(d)} truy vấn, SQL {sum(x['sql_ilike'] for x in d)} | Power BI {sum(x['power_bi'] for x in d)} | hụt {sum(x['hut'] for x in d)} "
              f"(do chữ ghép {sum(x['hut_do_chu_ghep'] for x in d)}) | thừa {sum(x['thua'] for x in d)} | truy vấn có hụt {sum(1 for x in d if x['hut'])}")
    print("Truy vấn có hụt hoặc thừa:")
    for x in dong:
        if x["hut"] or x["thua"]:
            print(f"  [{x['o_tim']}] {x['truy_van']!r}: SQL {x['sql_ilike']}, PBI {x['power_bi']}, hụt {x['hut']} (chữ ghép {x['hut_do_chu_ghep']}), thừa {x['thua']} | ví dụ: {x['vi_du_hut']}")
    print("Hãng top 20:", "; ".join(hang))
    print("Đã ghi", OUT.relative_to(ROOT))


if __name__ == "__main__":
    main()
