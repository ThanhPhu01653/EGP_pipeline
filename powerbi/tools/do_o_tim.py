# -*- coding: utf-8 -*-
"""Đo xem bốn ô tìm (Tên, Hãng, Model, Loại hàng) của báo cáo Power BI hụt bao nhiêu sản phẩm so với SQL ILIKE. CHỈ ĐỌC, không sửa gì.

Mỗi truy vấn (20 từ khóa của bộ đề kiểm thử, 20 hãng nhiều dòng nhất, các kiểu gõ dở và gõ không dấu) được chạy trên cả ba ô:
  - SQL: ILIKE '%từ khóa%' trên đúng cột tìm kiếm Gold của ô (dim_san_pham.ten_tim_kiem_gold, dim_hang.hang_tim_kiem bỏ la_nhieu_hang,
    dim_san_pham.model_tim_kiem; ô Loại hàng: tên loại hàng chữ thường nối ' | ' với bản bỏ dấu (translate), cùng quy tắc cột dim_loai_hang[ten_tim_loai_hang]).
  - Power BI: SEARCH(từ khóa, cột tìm) >= 1 trên Desktop đang mở; đây là phép "chứa" mà ô tìm (text slicer Filter_Contains_Any) áp lên cột.
Truy vấn nhiều thẻ theo kiểu của từng ô: Tên là Contains all (VÀ: ILIKE từng thẻ nối bằng AND, dùng để thu hẹp); Hãng và Model là
Contains any (HOẶC: nối bằng OR, dùng để liệt kê). Một thẻ thì hai kiểu như nhau.

So theo tập product_key: hụt = SQL có mà Power BI không có; thừa = ngược lại. Ô Hãng tính sản phẩm có lần trúng của hãng khớp.

Dùng:  python powerbi/tools/do_o_tim.py [--ra file.csv]     (mở nhiều Desktop: đặt biến môi trường PBI_PORT)
Cần: Desktop đang mở file .pbip đã Refresh; PostgreSQL gold (như kiem_dap_an.py). Ghi reports/powerbi_check/o_tim_hut.csv và in tóm tắt.
"""
import argparse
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
# Kiểu gõ dở tên hãng (từng không hiện hãng) và vài chỗ cắt ngang chữ ghép
GO_DO = ["roc", "nin", "chỉ p", "nam k", "tanap", "ho", "roche"]
# Gõ không dấu: cột tìm kiếm Gold có bản bỏ dấu nên phải ra kết quả
KHONG_DAU = ["chat hieu chuan", "gang tay", "khau trang n95", "pha loang", "dung dich rua", "giuong benh nhan", "tu dau giuong",
             "xe tiem", "xe day benh nhan", "may dien cham", "bong den halogen", "chi p", "tui dung nuoc tieu"]
# Ô Loại hàng (trang Tra giá theo loại hàng): cùng một truy vấn gõ có dấu và không dấu phải ra cùng tập loại hàng
LOAI_HANG = ["ống nghiệm", "ong nghiem", "cholesterol", "găng tay", "gang tay", "đè lưỡi", "de luoi", "kim luồn", "kim luon"]
# Nhiều thẻ trong một ô
NHIEU_THE = [["hiệu chuẩn", "cea"]]
# Bảng bỏ dấu tiếng Việt cho SQL: cùng 67 chữ thường có dấu với bảng trong cột ten_tim_loai_hang của mô hình (đã đối chiếu 173 loại hàng với fold_plain)
DAU_TU = "àáạảãâầấậẩẫăằắặẳẵèéẹẻẽêềếệểễìíịỉĩòóọỏõôồốộổỗơờớợởỡùúụủũưừứựửữỳýỵỷỹđ"
DAU_DEN = "aaaaaaaaaaaaaaaaaeeeeeeeeeeeiiiiiooooooooooooooooouuuuuuuuuuuyyyyyd"
_LH_LOWER = "lower(l.ten_loai_hang)"
COT_LOAI_HANG = f"({_LH_LOWER} || ' | ' || translate({_LH_LOWER}, '{DAU_TU}', '{DAU_DEN}'))"
# Chữ ghép mà phép so sánh vi-VN coi là một đơn vị chữ cái
CHU_GHEP = ("ch", "gh", "gi", "kh", "ng", "nh", "ph", "qu", "th", "tr")

SQL_HANG_TOP = ("SELECT h.ten_hien_thi AS ten FROM gold.fact_trung_thau f JOIN gold.dim_hang h ON h.manufacturer_id = f.manufacturer_id "
                "WHERE f.manufacturer_id <> -1 AND NOT h.la_nhieu_hang GROUP BY h.manufacturer_id, h.ten_hien_thi ORDER BY COUNT(*) DESC, h.manufacturer_id LIMIT 20;")

# "noi": cách ô nối nhiều thẻ, phải khớp filterMode của text slicer (AND = Contains all, OR = Contains any)
O_TIM = {
    "Tên": {"noi": "AND", "cot": "p.ten_tim_kiem_gold", "cot_dax": "dim_san_pham[ten_tim_kiem]",
            "sql": "SELECT p.product_key AS k, p.ten_tim_kiem_gold AS s FROM gold.dim_san_pham p WHERE p.product_key <> -1 AND {dk};",
            "dax": "EVALUATE SELECTCOLUMNS ( FILTER ( dim_san_pham, dim_san_pham[product_key] <> -1 && {dk} ), \"k\", dim_san_pham[product_key] )"},
    "Hãng": {"noi": "OR", "cot": "h.hang_tim_kiem", "cot_dax": "dim_hang[ten_tim_hang]",
             "sql": "SELECT DISTINCT f.product_key AS k, h.hang_tim_kiem AS s FROM gold.fact_trung_thau f JOIN gold.dim_hang h ON h.manufacturer_id = f.manufacturer_id "
                    "WHERE f.product_key <> -1 AND NOT h.la_nhieu_hang AND {dk};",
             "dax": "EVALUATE CALCULATETABLE ( VALUES ( fact[product_key] ), FILTER ( VALUES ( dim_hang[ten_tim_hang] ), {dk} ), fact[product_key] <> -1 )"},
    "Loại hàng": {"noi": "OR", "cot": COT_LOAI_HANG, "cot_dax": "dim_loai_hang[ten_tim_loai_hang]",
                  "sql": "SELECT l.loai_hang_key AS k, " + COT_LOAI_HANG + " AS s FROM gold.dim_loai_hang l WHERE l.loai_hang_key <> -1 AND {dk};",
                  "dax": "EVALUATE SELECTCOLUMNS ( FILTER ( dim_loai_hang, dim_loai_hang[loai_hang_key] <> -1 && {dk} ), \"k\", dim_loai_hang[loai_hang_key] )"},
    "Model": {"noi": "OR", "cot": "p.model_tim_kiem", "cot_dax": "dim_san_pham[model_tim_kiem]",
              "sql": "SELECT p.product_key AS k, p.model_tim_kiem AS s FROM gold.dim_san_pham p WHERE p.product_key <> -1 AND {dk};",
              "dax": "EVALUATE SELECTCOLUMNS ( FILTER ( dim_san_pham, dim_san_pham[product_key] <> -1 && {dk} ), \"k\", dim_san_pham[product_key] )"},
}


def cau_sql(o, the):
    c = O_TIM[o]
    dk = f" {c['noi']} ".join(f"{c['cot']} ILIKE {mau_ilike(k)}" for k in the)
    return c["sql"].format(dk=f"({dk})")


def cau_dax(o, the):
    c = O_TIM[o]
    noi = " && " if c["noi"] == "AND" else " || "
    dk = noi.join(f"SEARCH ( {kim_dax(k)}, {c['cot_dax']}, 1, 0 ) >= 1" for k in the)
    return c["dax"].format(dk=f"( {dk} )")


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


def sql_nfc(o, the):
    """Câu ILIKE trên cột đã chuẩn hóa NFC (bắt được cả tên lưu dấu rời)."""
    cot = O_TIM[o]["cot"]
    return cau_sql(o, the).replace(f"{cot} ILIKE", f"normalize({cot}, NFC) ILIKE")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ra", default=str(OUT), help="file CSV kết quả")
    out = Path(ap.parse_args().ra).resolve()
    psql = os.environ.get("PSQL_EXE", r"C:\Program Files\PostgreSQL\18\bin\psql.exe")
    env = kda.doc_env()
    sql = lambda q: kda.chay_sql(q, env, psql, "localhost")[1]
    hang = [r["ten"] for r in sql(SQL_HANG_TOP)]
    # mỗi truy vấn là một danh sách thẻ
    truy_van = ([("từ khóa", [k]) for k in TU_KHOA] + [("hãng top 20", [h]) for h in hang]
                + [("gõ dở", [k]) for k in GO_DO] + [("không dấu", [k]) for k in KHONG_DAU] + [("loại hàng", [k]) for k in LOAI_HANG]
                + [("nhiều thẻ", the) for the in NHIEU_THE])

    with tempfile.TemporaryDirectory() as tmp:
        items, ids = [], {}
        for n, (_, the) in enumerate(truy_van):
            for m, o in enumerate(O_TIM):
                ids[(n, o)] = f"q{n}_{m}"
                items.append({"id": ids[(n, o)], "q": cau_dax(o, the)})
        qfile = Path(tmp) / "q.json"
        qfile.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(PS1), "-QFile", str(qfile), "-OutDir", tmp], capture_output=True)
        if r.returncode != 0:
            sys.exit("Không chạy được DAX: " + (r.stderr or r.stdout).decode("utf-8", "replace")[:800])

        dong = []
        for n, (nhom, the) in enumerate(truy_van):
            kw = " + ".join(the)
            for o in O_TIM:
                rs = sql(cau_sql(o, the))
                s_keys = {int(x["k"]) for x in rs}
                d_keys = {int(x) for x in (Path(tmp) / (ids[(n, o)] + ".txt")).read_text(encoding="utf-8-sig").split()}
                hut = s_keys - d_keys
                hut_nfc = {int(x["k"]) for x in sql(sql_nfc(o, the))} - d_keys
                chuoi_hut = {}
                for x in rs:
                    if int(x["k"]) in hut:
                        chuoi_hut.setdefault(int(x["k"]), []).append(x["s"])
                do_ghep = sum(1 for v in chuoi_hut.values() if all(any(tach_chu_ghep(c, k) for k in the) for c in v))
                vi_du = next((v[0] for v in chuoi_hut.values()), "")
                dong.append({"nhom": nhom, "truy_van": kw, "o_tim": o, "sql_ilike": len(s_keys), "power_bi": len(d_keys),
                             "hut": len(hut), "hut_so_nfc": len(hut_nfc), "thua": len(d_keys - s_keys), "hut_do_chu_ghep": do_ghep, "vi_du_hut": vi_du[:100]})

    with open(out, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(dong[0].keys()))
        w.writeheader()
        w.writerows(dong)

    sys.stdout.reconfigure(encoding="utf-8")
    for o in O_TIM:
        d = [x for x in dong if x["o_tim"] == o]
        print(f"Ô {o}: {len(d)} truy vấn, SQL {sum(x['sql_ilike'] for x in d)} | Power BI {sum(x['power_bi'] for x in d)} | hụt {sum(x['hut'] for x in d)} "
              f"(do chữ ghép {sum(x['hut_do_chu_ghep'] for x in d)}; so với ILIKE sau NFC {sum(x['hut_so_nfc'] for x in d)}) | thừa {sum(x['thua'] for x in d)} | truy vấn có hụt {sum(1 for x in d if x['hut'])}")
    print("Truy vấn có hụt:")
    for x in dong:
        if x["hut"] or x["hut_so_nfc"]:
            print(f"  [{x['o_tim']}] {x['truy_van']!r}: SQL {x['sql_ilike']}, PBI {x['power_bi']}, hụt {x['hut']} (chữ ghép {x['hut_do_chu_ghep']}), thừa {x['thua']} | ví dụ: {x['vi_du_hut']}")
    print("Hãng top 20:", "; ".join(hang))
    print("Đã ghi", out)


if __name__ == "__main__":
    main()
