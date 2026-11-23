"""Đọc input/vidu.xlsx bằng thư viện chuẩn (không có openpyxl) -> vidu_rows.csv (50 dòng, các cột cần cho đối chiếu).
Cột gốc: STT | (trống) | Mô tả hàng hóa | Chi tiết | Địa điểm | Khối lượng | Đơn vị | Đơn giá | Thành tiền | ... Một số dòng (18-22) lệch cột vì chi tiết có thêm một ô; dùng ĐƠN VỊ và ĐƠN GIÁ lấy từ phải sang."""
import zipfile, re, csv, xml.etree.ElementTree as ET
from common import *
ns = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
z = zipfile.ZipFile(OUT / "input" / "vidu.xlsx")
sst = [("".join(t.text or "" for t in si.iter("{%s}t" % ns["m"]))) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", ns)]
sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
rows = []
for r in sheet.find("m:sheetData", ns).findall("m:row", ns):
    cells = {}
    for c in r.findall("m:c", ns):
        col = re.match(r"[A-Z]+", c.get("r")).group()
        v = c.find("m:v", ns); t = c.get("t")
        if t == "inlineStr": val = "".join(x.text or "" for x in c.iter("{%s}t" % ns["m"]))
        elif v is None: val = ""
        elif t == "s": val = sst[int(v.text)]
        else: val = v.text
        cells[col] = val
    rows.append(cells)

def num(x):
    x = (x or "").strip()
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", x): return float(x.replace(".", "")), "text_vnd"
    try: return float(x.replace(",", ".")), "numeric"
    except ValueError: return None, "none"
out = []
for r in rows[1:]:
    if not r.get("A", "").strip().isdigit(): continue
    qty, _ = num(r.get("E")); price, pk = num(r.get("G")); total, tk = num(r.get("H"))
    # Đơn giá quy đổi VND = thành tiền / khối lượng. Thành tiền dạng chữ có dấu chấm nghìn ("48.000.000") là VND; số thuần nhỏ (205, 750, 915) là đơn vị nghìn đồng.
    total_vnd = None if total is None else (total if tk == "text_vnd" or total >= 1_000_000 else total * 1000)
    gia = None if not qty or total_vnd is None else total_vnd / qty
    PREFIX = "Hóa chất sinh phẩm sử dụng cho hệ thống tách chiết PCR (gồm 11 danh mục)"
    ten = r.get("B", "").strip(); nhom = ""
    if ten.startswith(PREFIX): nhom, ten = PREFIX, ten[len(PREFIX):].strip()
    out.append({"stt": r["A"], "nhom_goc": nhom, "ten": ten, "chi_tiet": re.sub(r"\s+", " ", r.get("C", ""))[:300], "don_vi": r.get("F", "").strip(),
                "khoi_luong": r.get("E", ""), "don_gia_cell": r.get("G", ""), "thanh_tien_cell": r.get("H", ""),
                "don_gia_quy_doi_vnd": "" if gia is None else round(gia, 2), "ma_ycbg": r.get("L", ""), "ngay_bao_gia": r.get("K", "")})
with open(OUT / "vidu_rows.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
print(len(out), "dòng ->", OUT / "vidu_rows.csv")
for o in out[:50:5]: print(o["stt"], o["ten"][:50], o["don_vi"], o["khoi_luong"], o["don_gia_cell"], o["thanh_tien_cell"], "->", o["don_gia_quy_doi_vnd"])
