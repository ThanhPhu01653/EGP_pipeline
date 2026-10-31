"""Trích Phụ lục 01 (danh mục VTYT BHYT) từ PDF -> bhyt_phu_luc_01.csv. Chạy bằng interpreter có PyMuPDF (KHÔNG cài vào venv dự án):
  ~/pdfenv/bin/python /project/reports/product_group_sim/extract_bhyt.py
Cách làm: lấy từng dòng chữ kèm tọa độ; cột theo x0: STT <100, mã 100-185, tên 185-350, đơn vị 350-428, ghi chú >=428.
Tên chia thành cụm theo khoảng cách dọc; mỗi mã gắn với cụm tên có tâm gần nhất; đơn vị/ghi chú gắn theo tâm dọc gần nhất."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
import csv, glob, json, re
import pymupdf
OUT = (project_root() / "reports/product_group_sim").as_posix()
PDF = glob.glob((project_root() / "docs/references/*.pdf").as_posix())[0]
CODE = re.compile(r"^N0\d\.\d\d\.\d{3}$")
doc = pymupdf.open(PDF)
entries = []   # theo thứ tự đọc
errors = []
for pn in range(10, len(doc)):
    lines = []
    for b in doc[pn].get_text("dict")["blocks"]:
        for l in b.get("lines", []):
            t = "".join(s["text"] for s in l["spans"]).strip()
            if t: lines.append((l["bbox"], t))
    cut = [b[1] for b, t in lines if t.startswith("PHỤ LỤC 02")]
    if cut: lines = [(b, t) for b, t in lines if b[1] < cut[0]]
    stop = bool(cut)
    codes = [(b, t) for b, t in lines if 100 <= b[0] < 185 and CODE.match(t)]
    stts = [(b, t) for b, t in lines if b[0] < 100 and re.match(r'^\d+(\s*\[\d+\])?$', t)]
    names = sorted([(b, t) for b, t in lines if 185 <= b[0] < 350 and not CODE.match(t)], key=lambda x: x[0][1])
    units = [(b, t) for b, t in lines if 350 <= b[0] < 428]
    notes = [(b, t) for b, t in lines if b[0] >= 428]
    clusters = []
    for b, t in names:
        if clusters and b[1] - clusters[-1]["bot"] < 7:
            c = clusters[-1]; c["lines"].append(t); c["bot"] = max(c["bot"], b[3])
        else:
            clusters.append({"top": b[1], "bot": b[3], "lines": [t]})
    ents = []
    for c in clusters:
        cen = (c["top"] + c["bot"]) / 2
        cand = [(abs((b[1] + b[3]) / 2 - cen), t, b) for b, t in codes if c["top"] - 10 <= (b[1] + b[3]) / 2 <= c["bot"] + 10]
        e = {"page": pn + 1, "cen": cen, "top": c["top"], "name": list(c["lines"]), "code": None, "stt": None, "unit": [], "note": []}
        if cand:
            cand.sort(key=lambda x: x[0]); e["code"] = cand[0][1]; cb = cand[0][2]; e["cen"] = (cb[1] + cb[3]) / 2
            ss = [t for b, t in stts if abs((b[1] + b[3]) / 2 - e["cen"]) < 6]
            e["stt"] = re.sub(r'\s*\[\d+\]', '', ss[0]) if ss else None
        ents.append(e)
    used = {e["code"] for e in ents if e["code"]}
    for b, t in codes:   # mã không có cụm tên gần (hiếm)
        if t not in used:
            errors.append((pn + 1, t, "mã không gắn được với cụm tên"))
    def attach(lst, key):
        # gom thành cụm liên tục theo y; cụm gắn với mã có tâm trong khoảng [top-10, bot+10]; không có -> nếu đầu trang thì tiếp nối entry cuối trang trước
        cl = []
        for b, t in sorted(lst, key=lambda x: x[0][1]):
            if cl and b[1] - cl[-1]["bot"] < 7: cl[-1]["l"].append((b[1], t)); cl[-1]["bot"] = max(cl[-1]["bot"], b[3])
            else: cl.append({"top": b[1], "bot": b[3], "l": [(b[1], t)]})
        coded = [e for e in ents if e["code"]]
        for c in cl:
            inside = [e for e in coded if c["top"] - 10 <= e["cen"] <= c["bot"] + 10]
            if inside:
                e = min(inside, key=lambda e: abs(e["cen"] - (c["top"] + c["bot"]) / 2)); e[key] += c["l"]
            elif c["top"] < 40 and entries:
                entries[-1][key] += c["l"]
            elif coded:
                e = min(coded, key=lambda e: abs(e["cen"] - (c["top"] + c["bot"]) / 2))
                if abs(e["cen"] - (c["top"] + c["bot"]) / 2) > 45: errors.append((pn + 1, c["l"][0][1], f"{key} lệch xa"))
                else: e[key] += c["l"]
    attach(units, "unit"); attach(notes, "note")
    for e in ents:
        if e["code"] is None:   # tiếp nối từ trang trước
            if entries and e["top"] < 40:
                entries[-1]["name"] += e["name"]
            else:
                errors.append((pn + 1, " ".join(e["name"])[:60], "cụm tên không có mã và không ở đầu trang"))
        else:
            entries.append(e)
    if stop: break
rows = []; grp = {}; sub = {}
for e in entries:
    code = e["code"]; name = " ".join(e["name"]); name = re.sub(r"\s*\[\d+\]", "", name).strip()
    unit = re.sub(r"\s*\[\d+\]", "", " ".join(t for _, t in sorted(e["unit"]))).strip(); note = re.sub(r"\s*\[\d+\]", "", " ".join(t for _, t in sorted(e["note"]))).strip()
    n = code[:3]
    if code.endswith(".00.000"):
        grp[n] = name; continue
    if code.endswith(".000"):
        sub[code] = name; continue
    pay = re.search(r"Mức thanh toán\s*([\d.]+)\s*đồng(?:\s*/\s*([^.]*))?", note)
    rows.append({"stt": e["stt"] or "", "ma": code, "ten_muc": name, "nhom": n, "ten_nhom": grp.get(n, ""),
                 "nhom_con": code[:6] + ".000", "ten_nhom_con": sub.get(code[:6] + ".000", ""), "don_vi_tinh": unit,
                 "ghi_chu": note, "muc_thanh_toan_dong": pay.group(1).replace(".", "") if pay else "",
                 "muc_thanh_toan_don_vi": (pay.group(2) or "").strip() if pay else "", "trang_pdf": e["page"]})
with open(f"{OUT}/bhyt_phu_luc_01.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
# kiểm tra
from collections import Counter
codes_ = [r["ma"] for r in rows]
chk = {"so_muc": len(rows), "so_muc_co_stt": sum(1 for r in rows if r["stt"]), "so_muc_khong_stt(con)": sum(1 for r in rows if not r["stt"]),
       "ma_trung": [c for c, n in Counter(codes_).items() if n > 1], "theo_nhom": dict(Counter(r["nhom"] for r in rows)),
       "thieu_don_vi": [r["ma"] for r in rows if not r["don_vi_tinh"]], "ten_ngan_<8": [r["ma"] for r in rows if len(r["ten_muc"]) < 8],
       "co_muc_thanh_toan": sum(1 for r in rows if r["muc_thanh_toan_dong"]), "ghi_chu_khac_khong_phai_muc_thanh_toan": sum(1 for r in rows if r["ghi_chu"] and not r["muc_thanh_toan_dong"]),
       "stt_lien_tuc": [int(r["stt"]) for r in rows if r["stt"]] == list(range(1, sum(1 for r in rows if r["stt"]) + 1)),
       "nhom_ten": grp, "loi_trich": [x for x in errors if x[0] != 11]}
json.dump(chk, open(f"{OUT}/bhyt_extract_check.json", "w"), ensure_ascii=False, indent=1)
print(json.dumps(chk, ensure_ascii=False, indent=1))
