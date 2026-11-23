"""Tên hiển thị cho Gold (chỉ để HIỂN THỊ; không đổi khóa, không đổi Silver). Quyết định 23/11 (Phú Thanh).

Sản phẩm: `clean_product_name(raw, model_raw)` làm sạch một cách ghi tên hàng hóa:
  bỏ ký tự vô hình/BOM và nháy đầu chuỗi; NỐI các dòng của tiêu đề ngắn (<= 120 ký tự và không dòng nào sau mở đầu bằng gạch/số thứ tự),
  nếu không thì lấy dòng đầu; bỏ gạch đầu dòng, số đếm sau gạch, số thứ tự "(30)", "12." theo sau là khoảng trắng + chữ cái;
  bỏ mã catalogue đứng đầu nếu trùng model. GIỮ tên hóa chất bắt đầu bằng số ("1-butanol", "1,10-phenanthroline", "0,45% ..."):
  số dính liền ký tự khác không bị bỏ. Đại diện của sản phẩm = tên làm sạch xuất hiện nhiều nhất, ĐẾM KHÔNG PHÂN BIỆT HOA THƯỜNG
  (hòa thì theo thứ tự chữ), hiển thị biến thể viết hoa phổ biến nhất: `pick_display_name(counter)`.
Hãng: `manufacturer_display_name(raw_counts, key)`: ghi đè tay (config/manufacturer_display_overrides.csv) nếu có; nếu không, làm sạch tự động
  (dòng đầu, bỏ phần sau ' / ' nước, hậu tố pháp lý, tiền tố 'Công ty cổ phần/TNHH', hậu tố nước), tránh chuỗi gốc là địa danh trần.
`main_words(text)`: các từ chính (bỏ dấu, bỏ từ chung) để so hai tên: hai tên không chung từ chính nào là ca cần soát tay.
"""
import csv
import re
import unicodedata
from pathlib import Path

INVISIBLE = dict.fromkeys(map(ord, "\ufeff\u200b\u200c\u200d\u2060"))
QUOTES = "'\"‘’“”`´"
BULLET = re.compile(r"^[\s\-–—•*+·▪●○]+")
BULLET_COUNT = re.compile(r"^(\d{1,3})\s+(?=[^\W\d_])")
ORD_PAREN = re.compile(r"^\(\d{1,3}\)\s*")
ORD_DOT = re.compile(r"^\d{1,3}[.)]\s+(?=[^\W\d_])")
LIST_MARK = re.compile(r"^\s*([-–—•*+·]|\(?\d{1,3}[.)])\s")
MAX_JOINED_LEN = 120


def _alnum(text):
    return re.sub(r"[\W_]+", "", (text or "").casefold())


def clean_product_name(raw, model_raw=None):
    """Tên hàng hóa gốc -> tên hiển thị đã làm sạch (chuỗi rỗng nếu không còn gì)."""
    if raw is None:
        return ""
    t = raw.translate(INVISIBLE).lstrip(QUOTES + " \t")
    lines = [l.strip() for l in re.split(r"[\r\n]+", t) if l.strip()]
    if not lines:
        return ""
    if len(lines) > 1 and len(" ".join(lines)) <= MAX_JOINED_LEN and not any(LIST_MARK.match(l) for l in lines[1:]):
        t = " ".join(lines)
    else:
        t = lines[0]
    for _ in range(2):                              # "- (3) Tên", "• 02 Tên"
        before = t
        if re.match(r"^[\s\-–—•*+·▪●○]*[\-–—•*+·▪●○]", t):
            t = t[BULLET.match(t).end():]
            mc = BULLET_COUNT.match(t)
            if mc:
                t = t[mc.end():]
        for rx in (ORD_PAREN, ORD_DOT):
            m = rx.match(t)
            if m:
                t = t[m.end():]
        if t == before:
            break
    if model_raw:                                   # mã catalogue đứng đầu trùng model
        parts = t.split(None, 1)
        if len(parts) == 2:
            tok = parts[0].strip(",;:()[]")
            at, am = _alnum(tok), _alnum(model_raw)
            ndig = sum(ch.isdigit() for ch in at)
            model_tokens = {_alnum(x) for x in re.split(r"[\s,;/]+", model_raw) if x}
            code_like = (ndig >= 4 or ndig / max(len(at), 1) >= 0.4) and re.fullmatch(r"[\w\-./_*]+", tok)
            if len(at) >= 4 and code_like and (at == am or at in model_tokens) and re.search(r"[^\W\d_]", parts[1]):
                t = parts[1]
    return re.sub(r"\s+", " ", t).strip()


def pick_display_name(counts):
    """counts: {tên làm sạch: số dòng}. Đếm không phân biệt hoa thường (hòa thì theo thứ tự chữ của dạng chữ thường);
    trả về biến thể viết hoa phổ biến nhất của nhóm thắng (hòa thì theo thứ tự chữ). Rỗng -> None."""
    groups = {}
    for name, c in counts.items():
        if not name:
            continue
        g = groups.setdefault(name.casefold(), {"n": 0, "variants": {}})
        g["n"] += c
        g["variants"][name] = g["variants"].get(name, 0) + c
    if not groups:
        return None
    best = sorted(groups.items(), key=lambda kv: (-kv[1]["n"], kv[0]))[0][1]
    return sorted(best["variants"].items(), key=lambda kv: (-kv[1], kv[0]))[0][0]


# ----------------------------------------------------------------------------------------------------------------------
# Từ chính để so hai tên (ca đổi nghĩa cần soát tay)
# ----------------------------------------------------------------------------------------------------------------------
_STOP = frozenset("""
cho dung dich hoa chat xet nghiem dinh luong thuoc thu bo kit test nhanh chan doan trong may phan tich cac loai co khong va voi de cua
hieu chuan kiem chuan control calib calibrator vat tu sinh hoc nguoi mau huyet thanh tuong lan muc cap sinh san pham y te hang gom
""".split())


def _ascii(text):
    t = unicodedata.normalize("NFD", (text or "").lower().replace("đ", "d"))
    return "".join(ch for ch in t if unicodedata.category(ch) != "Mn")


def main_words(text):
    return {w for w in re.split(r"[^a-z0-9]+", _ascii(text)) if len(w) >= 3 and not w.isdigit() and w not in _STOP}


def share_main_word(old, new):
    """True nếu hai tên chung ít nhất một từ chính, hoặc một trong hai không có từ chính (không đủ cơ sở để cảnh báo)."""
    a, b = main_words(old), main_words(new)
    return (not a) or (not b) or bool(a & b)


# ----------------------------------------------------------------------------------------------------------------------
# Hãng
# ----------------------------------------------------------------------------------------------------------------------
_SUF = re.compile(r"(?:[\s,.;&-]+(?:co\.?,?\s*ltd\.?|ltd\.?\s*[sş]ti\.?|[sş]ti\.?|ltd\.?|limited|pvt\.?|private|s\.?a\.?e\.?|s\.?a\.?s?\.?|s\.?r\.?l\.?|s\.?p\.?a\.?|gmbh(?:\s*&?\s*co\.?\s*kg)?|ag|kg|inc\.?|incorporated|llc\.?|corp(?:oration)?\.?|b\.?v\.?|n\.?v\.?|pte\.?|sdn\.?\s*bhd\.?|s\.?r\.?o\.?|oy|co\.?|san\.?|tic\.?|ticaret|sanayi|ve|anonim|[sş]irketi))+\s*$", re.I)
_LABEL = re.compile(r"^(hãng|máy|số|nhà sản xuất|cơ sở|model|xuất xứ|\d+[.)]|\W)", re.I)
_COUNTRY = r"(?:Mỹ|USA|Đức|Nhật Bản|Nhật|Hàn Quốc|Trung Quốc|Ý|Pháp|Tây Ban Nha|Anh|Thụy Sĩ|Ireland|Canada|Ấn Độ|Thái Lan|Đài Loan)"
_VN_PREFIX = re.compile(r"^(?:chi nhánh\s+)?(?:công ty|cty)\s+(?:cổ phần|cp|tnhh\s+mtv|tnhh|trách nhiệm hữu hạn|tm|thương mại)?\s*", re.I)
_TAIL = re.compile(r"(?:[\s,.;&-]+(?:company|corporation|corp\.?|inc\.?|co\.?,?|ltd\.?|pvt\.?|\(pvt\.?\)|\(p\)|s\.?a\.?s?|gmbh|ag|ab|kft|s\.?p\.?a|b\.?v|llc|pty|aps|a\.g))+\s*$", re.I)


def _strip_suffix(name):
    s = name.strip()
    for _ in range(3):
        n = _SUF.sub("", s).strip(" ,.;/&-")
        if n == s or len(n) < 3:
            break
        s = n
    return s


def clean_manufacturer_raw(raw):
    """Một cách ghi hãng -> tên gọn (dòng đầu, bỏ phần sau ' / ' kèm nước, bỏ hậu tố pháp lý). None nếu trông như nhãn/danh sách."""
    if not raw:
        return None
    lines = [l.strip() for l in re.split(r"[\r\n]+", raw) if l.strip()]
    if not lines:
        return None
    t = re.sub(r"^[\s\-–•*+·]+", "", lines[0])
    if ":" in t or _LABEL.match(t) or re.search(r"\b[12]\.\s", t):
        return None
    t = re.split(r"\s+/\s*|/\s+(?=[A-ZĐÀ-Ỹ])", t)[0]
    t = _strip_suffix(t)
    return t if len(t) >= 4 else None


def shorten_manufacturer_name(name):
    """Bỏ hậu tố nước, tiền tố 'Công ty cổ phần/TNHH', hậu tố pháp lý còn sót (tên đã qua clean_manufacturer_raw)."""
    t = re.sub(r"\s+", " ", name).strip()
    t = re.sub(r"\s*,\s*" + _COUNTRY + r"\s*$", "", t)
    if re.search(r"[À-ỹ]", t):
        t = _VN_PREFIX.sub("", t)
    for _ in range(3):
        n = _TAIL.sub("", t).strip(" ,.;&-")
        if n == t or len(n) < 3:
            break
        t = n
    return (t[:1].upper() + t[1:]) if t else name


def load_manufacturer_overrides(path):
    """config/manufacturer_display_overrides.csv: cột manufacturer_key và ten_hien_thi_de_xuat (hoặc ten_hien_thi). Khớp chính xác theo key.
    ~200 hãng nhiều dòng nhất; phần lớn bằng kết quả luật tự động, ~41 dòng là tên ghi đè tay."""
    out = {}
    with open(path, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            name = (r.get("ten_hien_thi_de_xuat") or r.get("ten_hien_thi") or "").strip()
            if r.get("manufacturer_key") and name:
                out[r["manufacturer_key"]] = name
    return out


def manufacturer_display_name(raw_counts, key, overrides, is_bare=None):
    """Tên hiển thị của hãng: ghi đè tay > làm sạch tự động > cách ghi gốc nhiều nhất. `is_bare(tên)` (tùy chọn) True nếu tên là địa danh trần."""
    if key in overrides:
        return overrides[key]
    best = {}
    for raw, c in raw_counts.items():
        t = clean_manufacturer_raw(raw)
        if t and not (is_bare and is_bare(t)):
            best[t] = best.get(t, 0) + c
    if best:
        return shorten_manufacturer_name(sorted(best.items(), key=lambda kv: (-kv[1], len(kv[0]), kv[0]))[0][0])
    if raw_counts:
        raw = sorted(raw_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        return re.sub(r"\s+", " ", raw or "").strip() or key
    return key


def product_display_names(rows):
    """rows: các bộ (comparison_key, tên gốc, model gốc của key, số dòng), SẮP THEO comparison_key. Sinh (comparison_key, ten_hien_thi, ten_cu):
    ten_cu = tên gốc nhiều nhất (hòa theo thứ tự chữ; đúng dim_san_pham.ten_thiet_bi); ten_hien_thi = pick_display_name của các tên đã làm sạch
    (rỗng hết thì dùng ten_cu đã gọn khoảng trắng)."""
    from itertools import groupby
    for key, grp in groupby(rows, key=lambda r: r[0]):
        grp = list(grp)
        model = grp[0][2]
        raw = {}
        clean = {}
        for _k, name, _m, n in grp:
            raw[name] = raw.get(name, 0) + n
            c = clean_product_name(name, model)
            if c:
                clean[c] = clean.get(c, 0) + n
        old = sorted(raw.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] if raw else None
        yield key, (pick_display_name(clean) or (re.sub(r"\s+", " ", old).strip() if old else None)), old
