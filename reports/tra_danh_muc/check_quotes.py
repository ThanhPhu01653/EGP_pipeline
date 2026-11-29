"""Công cụ rà danh mục báo giá: đối chiếu từng dòng báo giá với giá trúng thầu theo LOẠI HÀNG (trang 3 của tài liệu nhu cầu).

Chạy (thư mục gốc repo):
  PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/tra_danh_muc/check_quotes.py <file.xlsx|file.csv> [-o ket_qua.xlsx]
        [--schema gold]               đọc <schema>.v_tra_cuu_loai_hang trong PostgreSQL (biến PG* trong .env; mặc định schema gold)
        [--stats-csv v_tra_cuu_loai_hang.csv]   hoặc đọc bản xuất của view (cột như view), khi không nối được PostgreSQL
        [--don-vi-tien dong|nghin_dong]         đơn vị tiền của các ô SỐ THUẦN trong cả file (mặc định dong); không đoán theo độ lớn

Đầu vào: dòng tiêu đề + các dòng hàng, nhận cột theo tên: tên hàng / mô tả hàng hóa, đơn vị (tính), khối lượng (số lượng), đơn giá, thành tiền.
  ĐƠN GIÁ = THÀNH TIỀN / KHỐI LƯỢNG khi có thành tiền (quyết định 23/11): file xuất từ muasamcong thường để ô "3.000" (dấu chấm ngăn nghìn)
  và Excel đọc thành 3, nên đơn giá ghi trong ô không đáng tin. Chuỗi có dấu chấm ngăn nghìn ("48.000.000") là đồng. Ô SỐ THUẦN theo tham số --don-vi-tien
  áp cho cả file (mặc định: đồng); KHÔNG đoán đơn vị theo độ lớn của số (v3: bỏ giả định "nhỏ hơn 1.000.000 là nghìn đồng"; ô 350000 gõ số thật là 350.000 đồng).
  Lỗi Excel chỉ biến "150.500" thành 150,5: ô số nhỏ hơn 1.000 có phần thập phân bị gắn "Cần xác nhận đơn vị tiền" và KHÔNG tự nhân 1000.
  Cột 'ghi_chu_gia' ghi cách quy đổi từng dòng để người dùng kiểm.
Khớp loại hàng bằng CHÍNH bộ luật của gold_load (src/loai_hang.py + config/loai_hang_*.csv), thử tên rồi tên + mô tả; không khớp thì gợi ý 3 loại hàng gần nhất
theo từ khóa và đánh dấu 'cần xác nhận'. Đối chiếu theo (loại hàng, đơn vị gốc) với v_tra_cuu_loai_hang (cửa sổ 12/24/36 tháng tính theo ngày mốc dữ liệu).
Nhãn: 'Trong mức phổ biến' (P25-P75) | 'Cao hơn mức phổ biến' / 'Thấp hơn mức phổ biến' (ngoài P25-P75 nhưng trong 0,1-10 lần trung vị) |
      'Nghi sai số hoặc sai đơn vị' (>= 10 lần hoặc <= 0,1 lần trung vị) | 'Chưa đủ dữ liệu' (< 3 dòng sạch). Dòng không có loại hàng hoặc khác đơn vị gốc: chỉ liệt kê.
"""
import argparse
import csv
import re
import sys
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from display_names import main_words  # noqa: E402
from loai_hang import default_catalog, norm  # noqa: E402

NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}
GROUP_PREFIX = re.compile(r"^.*?\(gồm\s*\d+\s*danh mục\)\s*", re.I | re.S)
LABELS = ("Trong mức phổ biến", "Cao hơn mức phổ biến", "Thấp hơn mức phổ biến", "Nghi sai số hoặc sai đơn vị", "Chưa đủ dữ liệu")
OUT_COLUMNS = ["stt", "ten_hang", "don_vi", "khoi_luong", "gia_bao_vnd", "ghi_chu_gia", "ma_loai_hang", "ten_loai_hang", "khop_qua", "don_vi_goc", "cua_so_thang",
               "so_dong_sach", "p25", "trung_vi", "p75", "phan_tram_chenh_so_voi_trung_vi", "nhan", "can_xac_nhan", "goi_y_loai_hang"]


# ----------------------------------------------------------------------------------------------------------------------
# Đọc đầu vào
# ----------------------------------------------------------------------------------------------------------------------
def read_xlsx_rows(path):
    """Sheet đầu tiên của .xlsx -> danh sách dòng, mỗi dòng là {cột chữ: giá trị chuỗi}. Chỉ dùng thư viện chuẩn."""
    z = zipfile.ZipFile(path)
    sst = []
    if "xl/sharedStrings.xml" in z.namelist():
        sst = ["".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])) for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS)]
    sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    rows = []
    for r in sheet.find("m:sheetData", NS).findall("m:row", NS):
        cells = {}
        for c in r.findall("m:c", NS):
            col = re.match(r"[A-Z]+", c.get("r")).group()
            v, t = c.find("m:v", NS), c.get("t")
            if t == "inlineStr":
                val = "".join(x.text or "" for x in c.iter("{%s}t" % NS["m"]))
            elif v is None:
                val = ""
            elif t == "s":
                val = sst[int(v.text)]
            else:
                val = v.text
            cells[col] = val
        rows.append(cells)
    return rows


def read_csv_rows(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.reader(f))
    letters = lambda i: chr(65 + i) if i < 26 else chr(64 + i // 26) + chr(65 + i % 26)   # noqa: E731
    return [{letters(i): v for i, v in enumerate(r)} for r in rows]


def find_columns(rows):
    """Tìm dòng tiêu đề (dòng đầu có >= 3 ô khớp tên cột) và ánh xạ cột. Trả về (chỉ số dòng tiêu đề, {vai trò: cột})."""
    patterns = {"stt": r"^(stt|tt)$", "name": r"(ten hang|ten hang hoa|ten thiet bi|danh muc|^ten$|ten vat tu|ten thuoc)", "desc": r"(mo ta|chi tiet|thong so)",
                "qty": r"(khoi luong|so luong|^sl$)", "unit": r"(don vi|^dvt$)", "price": r"^don gia", "total": r"(thanh tien|tong tien)"}
    for i, row in enumerate(rows[:15]):
        found = {}
        for col, text in row.items():
            t = norm(text)
            for role, rx in patterns.items():
                if role not in found and re.search(rx, t):
                    found[role] = col
        if len(found) >= 3 and ("unit" in found) and ("name" in found or "desc" in found):
            return i, found
    raise SystemExit("DỪNG: không nhận ra dòng tiêu đề (cần tối thiểu: tên hàng/mô tả, đơn vị và một trong khối lượng/đơn giá/thành tiền)")


def parse_number(text):
    """-> (giá trị, loại): 'text_vnd' = chuỗi có dấu chấm ngăn nghìn (đồng); 'numeric' = số thuần; None nếu không đọc được."""
    t = (text or "").strip()
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", t):
        return float(t.replace(".", "")), "text_vnd"
    try:
        return float(t.replace(",", ".")), "numeric"
    except ValueError:
        return None, None


UNIT_MODES = {"dong": 1, "nghin_dong": 1000}


def to_vnd(value, kind, unit="dong"):
    """Số tiền trong ô -> (đồng, ghi chú đơn vị, nghi bị Excel đọc sai). Chuỗi có dấu chấm nghìn: đồng. Số thuần: theo `unit` của cả file (dong | nghin_dong),
    không đoán theo độ lớn. Số thuần < 1.000 có phần thập phân (vd 150,5 từ ô "150.500") -> nghi sai, chỉ báo, không tự nhân."""
    if value is None:
        return None, "", False
    if kind == "text_vnd":
        return value, "đồng", False
    suspicious = value < 1000 and value != int(value)
    label = "đồng" if unit == "dong" else "nghìn đồng"
    return value * UNIT_MODES[unit], f"{label}, theo --don-vi-tien", suspicious


def read_quotes(path, unit="dong"):
    rows = read_xlsx_rows(path) if str(path).lower().endswith((".xlsx", ".xlsm")) else read_csv_rows(path)
    head, cols = find_columns(rows)
    name_col, desc_col = cols.get("name"), cols.get("desc")
    if name_col is None:                                    # muasamcong: cột tên có tiêu đề trống, đứng ngay trước cột mô tả
        left = chr(ord(desc_col) - 1) if len(desc_col) == 1 and desc_col > "A" else None
        if left and not norm(rows[head].get(left, "")) and any((r.get(left) or "").strip() for r in rows[head + 1:]):
            name_col = left
        else:
            name_col, desc_col = desc_col, None
    quotes = []
    for r in rows[head + 1:]:
        name = GROUP_PREFIX.sub("", (r.get(name_col) or "").strip()).strip()
        if not name:
            continue
        if "stt" in cols and not (r.get(cols["stt"]) or "").strip().isdigit():
            continue
        qty, _ = parse_number(r.get(cols.get("qty"), ""))
        price, pk = parse_number(r.get(cols.get("price"), ""))
        total, tk = parse_number(r.get(cols.get("total"), ""))
        price_vnd, note, money_doubt = None, "", False
        if total is not None and qty:
            total_vnd, unit_note, money_doubt = to_vnd(total, tk, unit)
            price_vnd, note = total_vnd / qty, f"thành tiền ({unit_note}) / khối lượng"
        elif price is not None:
            price_vnd, unit_note, money_doubt = to_vnd(price, pk, unit)
            note = f"đơn giá trong ô ({unit_note}); không có thành tiền để đối chiếu"
        quotes.append({"stt": (r.get(cols.get("stt"), "") or "").strip(), "ten": re.sub(r"\s+", " ", name), "mo_ta": re.sub(r"\s+", " ", (r.get(desc_col) or "")) if desc_col else "",
                       "don_vi": (r.get(cols["unit"]) or "").strip(), "khoi_luong": qty, "gia_vnd": price_vnd, "ghi_chu_gia": note, "nghi_don_vi_tien": money_doubt})
    return quotes


# ----------------------------------------------------------------------------------------------------------------------
# Giá tham khảo từ Gold
# ----------------------------------------------------------------------------------------------------------------------
STATS_SQL = """select ma_loai_hang, ten_loai_hang, don_vi_goc, cua_so_thang, so_dong_sach, p25, trung_vi, p75, du_lieu_du, ngay_moc_du_lieu
               from {schema}.v_tra_cuu_loai_hang"""


def stats_from_postgres(schema, env_file):
    import duckdb
    import gold_load as g
    cfg = g.read_env_file(Path(env_file))
    import os
    host = os.environ.get("PGHOST") or cfg.get("PGHOST") or "localhost"
    port = os.environ.get("PGPORT") or cfg.get("PGPORT") or "5432"
    conninfo = " ".join([f"host={g.libpq_quote(host)}", f"port={g.libpq_quote(port)}", f"dbname={g.libpq_quote(cfg['PGDATABASE'])}",
                         f"user={g.libpq_quote(cfg['PGUSER'])}", f"password={g.libpq_quote(cfg['PGPASSWORD'])}", "connect_timeout=10"])
    con = duckdb.connect()
    con.execute("LOAD postgres")
    con.execute("ATTACH " + g.sql_literal(conninfo) + " AS pg (TYPE postgres, READ_ONLY)")
    cur = con.execute(STATS_SQL.format(schema="pg." + schema))
    names = [d[0] for d in cur.description]
    return [dict(zip(names, r)) for r in cur.fetchall()]


def stats_from_csv(path):
    out = []
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            for k in ("p25", "trung_vi", "p75"):
                r[k] = float(r[k]) if r.get(k) not in (None, "") else None
            r["so_dong_sach"] = int(r["so_dong_sach"])
            r["cua_so_thang"] = int(r["cua_so_thang"])
            out.append(r)
    return out


# ----------------------------------------------------------------------------------------------------------------------
# Khớp và gắn nhãn
# ----------------------------------------------------------------------------------------------------------------------
def suggest(catalog, text, k=3):
    """Gợi ý k họ hàng gần nhất theo từ khóa chung (từ chính của tên) giữa dòng báo giá với tên họ và tên các giá trị trục."""
    q = main_words(text)
    scored = []
    for fam in catalog.families:
        words = main_words(fam.name)
        for axis in fam.axes.values():
            for v in axis.values.values():
                words |= main_words(v["name"])
        inter = q & words
        if inter:
            scored.append((len(inter) / len(q | words), fam.code, fam.name))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [f"{code} - {name}" for _, code, name in scored[:k]]


def label(price, st):
    """-> (nhãn, % chênh so với trung vị)."""
    if st is None or not st["du_lieu_du"] or price is None or not st["trung_vi"]:
        return "Chưa đủ dữ liệu", None
    ratio = price / st["trung_vi"]
    pct = round((ratio - 1) * 100, 1)
    if ratio >= 10 or ratio <= 0.1:
        return "Nghi sai số hoặc sai đơn vị", pct
    if st["p25"] <= price <= st["p75"]:
        return "Trong mức phổ biến", pct
    return ("Cao hơn mức phổ biến" if price > st["p75"] else "Thấp hơn mức phổ biến"), pct


def add_doubt(row, doubt):
    """Gắn 'Cần xác nhận đơn vị tiền' (không đổi nhãn giá, không nhân 1000); nối với 'Cần xác nhận' có sẵn."""
    if doubt:
        row["can_xac_nhan"] = (row["can_xac_nhan"] + "; " if row["can_xac_nhan"] else "") + doubt
    return row


def check(quotes, catalog, stats):
    by_pair = {(s["ma_loai_hang"], (s["don_vi_goc"] or "").lower()): s for s in stats}
    units_of = {}
    for s in stats:
        units_of.setdefault(s["ma_loai_hang"], []).append(s["don_vi_goc"])
    out = []
    for q in quotes:
        row = {c: "" for c in OUT_COLUMNS}
        doubt = "Cần xác nhận đơn vị tiền" if q.get("nghi_don_vi_tien") else ""
        row.update(stt=q["stt"], ten_hang=q["ten"], don_vi=q["don_vi"], khoi_luong=q["khoi_luong"] if q["khoi_luong"] is not None else "",
                   gia_bao_vnd=round(q["gia_vnd"], 2) if q["gia_vnd"] is not None else "", ghi_chu_gia=q["ghi_chu_gia"])
        res, via = catalog.classify(q["ten"]), "tên"
        if not res.ma_loai_hang and q["mo_ta"]:
            res2 = catalog.classify(q["ten"] + " " + q["mo_ta"][:200])
            if res2.ma_loai_hang:
                res, via = res2, "tên + mô tả"
        if not res.ma_loai_hang:
            row.update(nhan="Chưa có loại hàng", can_xac_nhan="Cần xác nhận", goi_y_loai_hang=" | ".join(suggest(catalog, q["ten"] + " " + q["mo_ta"][:120])))
            if res.ly_do:
                row["ghi_chu_gia"] = (row["ghi_chu_gia"] + "; " if row["ghi_chu_gia"] else "") + f"không gán vì: {res.ly_do}"
            out.append(add_doubt(row, doubt))
            continue
        row.update(ma_loai_hang=res.ma_loai_hang, ten_loai_hang=res.ten_loai_hang, khop_qua=via)
        unit = q["don_vi"].strip().lower()
        st = by_pair.get((res.ma_loai_hang, unit))
        if st is None:
            have = units_of.get(res.ma_loai_hang)
            row.update(nhan="Khác đơn vị gốc: chỉ liệt kê" if have else "Chưa đủ dữ liệu", don_vi_goc=", ".join(sorted(set(have or []))),
                       can_xac_nhan="Cần xác nhận" if have else "")
            out.append(add_doubt(row, doubt))
            continue
        nhan, pct = label(q["gia_vnd"], st)
        row.update(don_vi_goc=st["don_vi_goc"], cua_so_thang=st["cua_so_thang"], so_dong_sach=st["so_dong_sach"], nhan=nhan,
                   p25=round(st["p25"], 2) if st["p25"] is not None else "", trung_vi=round(st["trung_vi"], 2) if st["trung_vi"] is not None else "",
                   p75=round(st["p75"], 2) if st["p75"] is not None else "", phan_tram_chenh_so_voi_trung_vi="" if pct is None else pct)
        out.append(add_doubt(row, doubt))
    return out


# ----------------------------------------------------------------------------------------------------------------------
# Ghi Excel (xlsx tối giản, thư viện chuẩn: chuỗi inline, số là số)
# ----------------------------------------------------------------------------------------------------------------------
def col_letter(i):
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def write_xlsx(path, columns, rows):
    def cell(ci, ri, v):
        ref = f"{col_letter(ci)}{ri}"
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            return f'<c r="{ref}"><v>{v}</v></c>'
        return f'<c r="{ref}" t="inlineStr"><is><t xml:space="preserve">{escape(str(v))}</t></is></c>'
    body = ['<row r="1">' + "".join(cell(i, 1, c) for i, c in enumerate(columns)) + "</row>"]
    for n, r in enumerate(rows, start=2):
        body.append(f'<row r="{n}">' + "".join(cell(i, n, r.get(c, "")) for i, c in enumerate(columns)) + "</row>")
    sheet = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
             '<sheetViews><sheetView workbookViewId="0"><pane ySplit="1" topLeftCell="A2" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>'
             "<sheetData>" + "".join(body) + "</sheetData></worksheet>")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                   '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/>'
                   '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
                   '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml", '<?xml version="1.0" encoding="UTF-8"?><workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
                   'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><sheets><sheet name="Kết quả" sheetId="1" r:id="rId1"/></sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
                   '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/></Relationships>')
        z.writestr("xl/worksheets/sheet1.xml", sheet)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("input")
    ap.add_argument("-o", "--output")
    ap.add_argument("--schema", default="gold")
    ap.add_argument("--stats-csv")
    ap.add_argument("--env-file", default=str(ROOT / ".env"))
    ap.add_argument("--don-vi-tien", choices=sorted(UNIT_MODES), default="dong", help="đơn vị tiền của các ô số thuần trong cả file (mặc định dong)")
    args = ap.parse_args(argv)
    quotes = read_quotes(args.input, args.don_vi_tien)
    stats = stats_from_csv(args.stats_csv) if args.stats_csv else stats_from_postgres(args.schema, args.env_file)
    rows = check(quotes, default_catalog(ROOT), stats)
    out = Path(args.output) if args.output else Path(args.input).with_name(Path(args.input).stem + "_ket_qua.xlsx")
    write_xlsx(out, OUT_COLUMNS, rows)
    from collections import Counter
    cnt = Counter(r["nhan"] for r in rows)
    moc = next((str(s.get("ngay_moc_du_lieu")) for s in stats if s.get("ngay_moc_du_lieu")), "?")
    print(f"{len(rows)} dòng -> {out} (giá trúng thầu đến ngày mốc dữ liệu {moc})")
    for k, v in cnt.most_common():
        print(f"  {k}: {v}")
    return rows


if __name__ == "__main__":
    main()
