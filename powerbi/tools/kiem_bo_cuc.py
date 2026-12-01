# -*- coding: utf-8 -*-
"""Kiểm bố cục báo cáo PBIR: kích thước tính từ cỡ chữ, nằm trong trang, không chồng nhau, khoảng cách 16 px.

Dùng:  python powerbi/tools/kiem_bo_cuc.py [thư mục powerbi] [--md]
In bảng: trang, visual, loại, x, y, rộng, cao, cao tối thiểu, ĐẠT/LỖI; thoát mã 1 nếu còn LỖI. --md in thêm bảng markdown tọa độ.

Quy tắc (yêu cầu bố cục của chủ dự án, mục kích thước): 1 pt = 1,333 px; một dòng chữ cao = cỡ chữ (px) x 1,4; đệm trong visual 12 px mỗi cạnh.
Mỗi visual do bộ dựng ghi chú (annotations): key, kind, parent, rows, n, lines. kind:
  band    dải header (cao >= 80, được phủ nền cho các mục trong header)
  hdr     mục nằm trong header (nút chuyển trang, dòng dữ liệu): cho phép chồng lên band
  search  thanh tìm: input slicer cao >= 96; nút trong thanh >= 40
  filter  dropdown slicer cao >= 88 (yêu cầu ghi 72, nhưng ảnh chụp thật cho thấy chữ "All" bị cắt)
  kpi     thẻ số cao >= 150 (nhãn 11 pt, số 28 pt, đơn vị/ghi chú 10 pt, đệm 12)
  text    ô chữ động: đủ 2 dòng chữ + đệm 12 mỗi cạnh
  table   tiêu đề 36 + hàng tiêu đề cột 40 + 32 x số dòng (rows)
  bar     80 + 28 x số thanh (n); line/scatter >= 320
  foot    một dòng chữ: cỡ chữ x 1,4 + 16
  explain khối gạch đầu dòng: số dòng x (14 pt x 1,4) + 24
  overlay lớp chữ nằm TRONG visual cha (parent) hoặc trong vùng tự do (parent=free): cho phép chồng, kiểm nằm trong cha
Khoảng cách: hai visual kề nhau (không tính band, hdr, overlay) phải cách đúng 16 px; mọi visual cách mép trang >= 16 px.
Cỡ chữ lấy từ visual.json khi có; không có thì lấy mặc định ở bảng DEFAULT_PT (khớp theme)."""
import json
import re
import sys
from pathlib import Path

PX = 1.333
LINE = 1.4
PAD = 12
GAP = 16
DEFAULT_PT = {"card": 11, "textSlicer": 14, "slicer": 11, "actionButton": 12, "textbox": 11, "tableEx": 11}


def px(pt):
    return pt * PX


def literal(expr):
    try:
        return expr["expr"]["Literal"]["Value"]
    except Exception:
        return None


def num(v):
    m = re.match(r"^'?(-?[\d.]+)[DL]?'?$", str(v or ""))
    return float(m.group(1)) if m else None


def font_pt(vc, kind):
    """Cỡ chữ (pt) lớn nhất người dùng nhìn thấy trong ô chữ; ưu tiên giá trị ghi trong visual."""
    v = vc["visual"]
    t = v["visualType"]
    o = v.get("objects", {})
    if t == "textbox":
        sizes = []
        for p in o.get("general", [{}])[0].get("properties", {}).get("paragraphs", []):
            for r in p.get("textRuns", []):
                m = re.match(r"([\d.]+)pt", r.get("textStyle", {}).get("fontSize", ""))
                if m:
                    sizes.append(float(m.group(1)))
        return max(sizes) if sizes else DEFAULT_PT["textbox"]
    if t == "card":
        s = num(literal(o.get("labels", [{}])[0].get("properties", {}).get("fontSize"))) if o.get("labels") else None
        return s or DEFAULT_PT["card"]
    if t == "textSlicer":
        s = num(literal(o.get("inputText", [{}])[0].get("properties", {}).get("fontSize"))) if o.get("inputText") else None
        return s or DEFAULT_PT["textSlicer"]
    if t == "actionButton":
        for e in o.get("text", []):
            if e.get("selector", {}).get("id") == "default":
                s = num(literal(e["properties"].get("fontSize")))
                if s:
                    return s
        return DEFAULT_PT["actionButton"]
    return DEFAULT_PT.get(t, 11)


def button_text(vc):
    for e in vc["visual"].get("objects", {}).get("text", []):
        if e.get("selector", {}).get("id") == "default":
            return (literal(e["properties"].get("text")) or "").strip("'")
    return ""


def min_height(kind, vc, notes):
    t = vc["visual"]["visualType"]
    if kind == "band":
        return 80, "header 80"
    if kind == "hdr":
        if t == "actionButton":
            return 40, "nút chuyển trang 40"
        return px(font_pt(vc, kind)) * LINE + 6, "một dòng chữ"
    if kind == "search":
        return (96, "input slicer 96") if t == "textSlicer" else (40, "nút 40")
    if kind == "filter":
        return 88, "dropdown 88 (72 bị cắt chữ khi đo thực tế)"
    if kind == "kpi":
        return 150, "thẻ số 150"
    if kind == "text":
        pt = font_pt(vc, kind)
        return px(pt) * LINE * 2 + 2 * PAD, f"2 dòng {pt:g} pt + đệm"
    if kind == "table":
        r = int(notes.get("rows", 8))
        return 36 + 40 + 32 * r, f"36+40+32x{r}"
    if kind == "bar":
        n = int(notes.get("n", 10))
        return 80 + 28 * n, f"80+28x{n}"
    if kind in ("line", "scatter"):
        return 320, "đường/điểm 320"
    if kind == "foot":
        pt = font_pt(vc, kind)
        return px(pt) * LINE + 16, f"1 dòng {pt:g} pt + 16"
    if kind == "explain":
        n = int(notes.get("lines", 6))
        return n * px(14) * LINE + 2 * PAD, f"{n} dòng 14 pt + đệm"
    if kind == "overlay":
        if t == "actionButton":
            return 32, "nút nhỏ 32"
        pt = font_pt(vc, kind)
        pad = 4 if pt <= 11 else 2 * PAD
        return px(pt) * LINE * 2 + pad, f"2 dòng {pt:g} pt"
    return 0, "không quy tắc"


def load(root):
    pages = []
    base = Path(root) / "EGP_TraCuuGia.Report" / "definition" / "pages"
    order = json.loads((base / "pages.json").read_text(encoding="utf-8"))["pageOrder"]
    for name in order:
        pj = json.loads((base / name / "page.json").read_text(encoding="utf-8"))
        vis = []
        for f in sorted((base / name / "visuals").glob("*/visual.json")):
            vc = json.loads(f.read_text(encoding="utf-8"))
            notes = {a["name"]: a["value"] for a in vc.get("annotations", [])}
            vis.append((vc["name"], vc, notes))
        pages.append((name, pj, vis))
    return pages


def rect(vc):
    p = vc["position"]
    return p["x"], p["y"], p["x"] + p["width"], p["y"] + p["height"]


def main():
    root = next((a for a in sys.argv[1:] if not a.startswith("--")), str(Path(__file__).resolve().parents[1]))
    pages = load(root)
    errors = 0
    md = []
    for name, pj, vis in pages:
        W, H = pj["width"], pj["height"]
        print(f"\n=== Trang {name} ({pj['displayName']}) {W}x{H} displayOption={pj.get('displayOption')} {'ẨN' if pj.get('visibility') == 'HiddenInViewMode' else ''}")
        print(f"{'visual':<14}{'loại':<17}{'x':>5}{'y':>6}{'rộng':>6}{'cao':>6}{'tối thiểu':>10}  kiểm")
        md.append(f"\n**{pj['displayName']}** ({W} × {H}{', trang ẩn' if pj.get('visibility') == 'HiddenInViewMode' else ''})\n\n| Visual | Loại | x | y | rộng | cao | cao tối thiểu |\n|---|---|---|---|---|---|---|")
        byid = {n: (vc, notes) for n, vc, notes in vis}
        rects = {n: rect(vc) for n, vc, notes in vis}
        solid = [n for n, vc, notes in vis if notes.get("kind") not in ("band", "hdr", "overlay")]
        for n, vc, notes in sorted(vis, key=lambda t: (t[1]["position"]["y"], t[1]["position"]["x"])):
            kind = notes.get("kind", "?")
            x0, y0, x1, y1 = rects[n]
            mh, why = min_height(kind, vc, notes)
            probs = []
            if kind != "band" and (x0 < 16 or x1 > W - 16 or y1 > H - 16 or y0 < 0):
                if not (kind == "hdr" and y0 >= 0 and x0 >= 0):
                    probs.append("cách mép trang < 16")
            if kind == "hdr" and not (y0 >= 0 and y1 <= 80):
                probs.append("không nằm trong header")
            if (y1 - y0) + 0.01 < mh:
                probs.append(f"cao {y1 - y0:g} < {mh:.0f} ({why})")
            if kind == "hdr" and vc["visual"]["visualType"] == "actionButton":
                need = len(button_text(vc)) * 9 + 32
                if x1 - x0 < need:
                    probs.append(f"rộng {x1 - x0:g} < {need} (ký tự x 9 + 32)")
            if kind == "overlay":
                par = notes.get("parent")
                if par in rects:
                    px0, py0, px1, py1 = rects[par]
                    if not (x0 >= px0 and y0 >= py0 and x1 <= px1 and y1 <= py1):
                        probs.append("không nằm trong visual cha")
                elif par != "free":
                    probs.append("thiếu parent")
            if kind in ("band", "hdr", "overlay") or n not in solid:
                pass
            else:
                for m in solid:
                    if m == n:
                        continue
                    a0, b0, a1, b1 = rects[m]
                    if x0 < a1 and a0 < x1 and y0 < b1 and b0 < y1:
                        probs.append(f"chồng {byid[m][1]['position']['x']:g},{byid[m][1]['position']['y']:g}:{byid[m][1]['name'][:4]}")
                        break
                # khoảng cách tới hàng xóm gần nhất bên phải và bên dưới
                right = [(rects[m][0] - x1, m) for m in solid if m != n and rects[m][0] >= x1 and rects[m][1] < y1 and rects[m][3] > y0]
                below = [(rects[m][1] - y1, m) for m in solid if m != n and rects[m][1] >= y1 and rects[m][0] < x1 and rects[m][2] > x0]
                # nếu giữa hai visual có một hàng khác (ví dụ hàng lọc ngắn hơn thanh tìm) thì không đòi cách 16
                below = [(g, m) for g, m in below if not any(rects[k][1] >= y1 and rects[k][3] <= rects[m][1] for k in solid if k not in (n, m))]
                if right:
                    g = min(right)[0]
                    if abs(g - GAP) > 0.01:
                        probs.append(f"cách bên phải {g:g} (cần 16)")
                if below:
                    g = min(below)[0]
                    if abs(g - GAP) > 0.01:
                        probs.append(f"cách bên dưới {g:g} (cần 16)")
            status = "ĐẠT" if not probs else "LỖI: " + "; ".join(probs)
            errors += bool(probs)
            label = notes.get("key", n[:8])
            print(f"{label:<14}{kind + '/' + vc['visual']['visualType']:<17}{x0:>5g}{y0:>6g}{x1 - x0:>6g}{y1 - y0:>6g}{mh:>10.0f}  {status}")
            md.append(f"| {label} | {vc['visual']['visualType']} | {x0:g} | {y0:g} | {x1 - x0:g} | {y1 - y0:g} | {mh:.0f} |")
    print(f"\nTổng: {errors} LỖI")
    if "--md" in sys.argv:
        print("\n".join(md))
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
