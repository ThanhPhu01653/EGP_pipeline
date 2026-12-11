# -*- coding: utf-8 -*-
"""Đo hướng B (giữ vi-VN; cột tìm = tên gốc + " | " + bản chèn U+034F giữa các chữ ghép) trên đúng bộ truy vấn của do_o_tim.py. CHỈ ĐỌC.

Cột B được dựng ngay trong truy vấn trên bản vi-VN đang mở, không sửa mô hình. Ghi reports/powerbi_culture/o_tim_huong_b.csv.
Dùng:  python reports/powerbi_culture/do_huong_b.py
"""
import csv
import json
import os
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "powerbi" / "tools"))
sys.path.insert(0, str(HERE))
import do_o_tim as d          # noqa: E402
import kiem_dap_an as k       # noqa: E402
import so_truoc_sau as s      # noqa: E402


def tach(expr):
    for g in d.CHU_GHEP:
        for a, b in ((g[0], g[1]), (g[0].upper(), g[1]), (g[0].upper(), g[1].upper()), (g[0], g[1].upper())):
            expr = f'SUBSTITUTE ( {expr}, "{a}{b}", "{a}" & UNICHAR ( 847 ) & "{b}" )'
    return expr


NGUON = {"Tên": ("dim_san_pham", "product_key", "ten_tim_kiem"), "Hãng": ("dim_hang", "manufacturer_id", "ten_tim_hang"), "Model": ("dim_san_pham", "product_key", "model_tim_kiem")}


def main():
    psql = os.environ.get("PSQL_EXE", r"C:\Program Files\PostgreSQL\18\bin\psql.exe")
    env = k.doc_env()
    sql = lambda x: k.chay_sql(x, env, psql, "localhost")[1]
    truoc = list(csv.DictReader(open(HERE / "o_tim_truoc.csv", encoding="utf-8-sig")))
    truy_van = list(dict.fromkeys((x["nhom"], x["truy_van"]) for x in truoc))
    sp_cua_hang = defaultdict(set)
    for r in sql("SELECT DISTINCT manufacturer_id AS m, product_key AS p FROM gold.fact_trung_thau WHERE product_key <> -1;"):
        sp_cua_hang[int(r["m"])].add(int(r["p"]))
    cong = s.cong_theo_culture()["vi-VN"]

    tim = {}
    with tempfile.TemporaryDirectory() as tmp:
        items = []
        for o, (bang, khoa, cot) in NGUON.items():
            phan = ", ".join(f'SELECTCOLUMNS ( FILTER ( t, SEARCH ( {d.kim_dax(kw)}, [m], 1, 0 ) >= 1 ), "x", "{i}:" & [k] )' for i, (_, kw) in enumerate(truy_van))
            loc = f"FILTER ( {bang}, {bang}[{khoa}] <> -1 )"
            items.append({"id": {"Tên": "ten", "Hãng": "hang", "Model": "model"}[o],
                          "q": f'EVALUATE VAR t0 = SELECTCOLUMNS ( {loc}, "k", {bang}[{khoa}], "s", {bang}[{cot}] ) '
                               f'VAR t = ADDCOLUMNS ( t0, "m", [s] & " | " & {tach("[s]")} ) RETURN UNION ( {phan} )'})
        qf = Path(tmp) / "q.json"
        qf.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(d.PS1), "-QFile", str(qf), "-OutDir", tmp],
                           capture_output=True, env=dict(os.environ, PBI_PORT=cong))
        if r.returncode != 0:
            sys.exit((r.stderr or r.stdout).decode("utf-8", "replace")[:800])
        for o, ten in (("Tên", "ten"), ("Hãng", "hang"), ("Model", "model")):
            for ln in (Path(tmp) / f"{ten}.txt").read_text(encoding="utf-8-sig").split():
                i, key = ln.split(":")
                tim.setdefault((int(i), o), set()).add(int(key))

    dong = []
    for i, (nhom, kw) in enumerate(truy_van):
        for o in NGUON:
            got = tim.get((i, o), set())
            if o == "Hãng":
                got = set().union(*[sp_cua_hang.get(m, set()) for m in got]) if got else set()
            tho = {int(x["k"]) for x in sql(d.O_TIM[o]["sql"].format(mau=d.mau_ilike(kw)))}
            nfc = {int(x["k"]) for x in sql(d.sql_nfc(o, kw))}
            dong.append({"nhom": nhom, "truy_van": kw, "o_tim": o, "sql_ilike": len(tho), "power_bi": len(got), "hut": len(tho - got), "hut_so_nfc": len(nfc - got)})
    with open(HERE / "o_tim_huong_b.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(dong[0].keys()))
        w.writeheader()
        w.writerows(dong)
    for o in NGUON:
        x = [r for r in dong if r["o_tim"] == o]
        print(f"Ô {o}: hụt so với ILIKE sau NFC {sum(r['hut_so_nfc'] for r in x)} (ILIKE thô {sum(r['hut'] for r in x)})")
    for r in dong:
        if r["hut_so_nfc"]:
            print(f"  [{r['o_tim']}] {r['truy_van']}: hụt {r['hut_so_nfc']}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
