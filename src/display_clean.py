"""Tên hiển thị v2 (06/12): luật CHUNG làm sạch tên hãng, model, tên sản phẩm ở Gold; chỉ để HIỂN THỊ, không đổi khóa, giá, loại hàng, Silver.

Dữ liệu (không viết cứng trong mã): config/display_labels.csv (nhãn theo trường và vai trò), config/display_rules.csv (giới hạn độ dài, ngưỡng viết hoa, ký tự cắt, tiền tố 'Nhiều hãng').
Mỗi trường giữ ba dạng: GỐC (không sửa), HIỂN THỊ (hàm ở đây), TÌM KIẾM (`search_text`: chữ thường, gồm tên hiển thị và các biến thể gốc, thêm bản bỏ dấu, nối ' | ').

Nhãn (vai trò theo trường):
  hang: `lay` (lấy giá trị đứng sau nhãn: 'Hãng sản xuất:', 'HSX:', 'Máy chính:'), `chu_so_huu` (chỉ dùng khi không có nhãn `lay`), `bo` (bỏ cả nhãn và giá trị: 'Xuất xứ:', 'Số GP:').
  model, ten: `nhan` (bỏ nhãn, giữ giá trị). Nhãn tên chỉ xét ở ĐẦU tên (nhãn giữa tên như 'Chất liệu:' là thông số của sản phẩm).
So khớp nhãn không phân biệt hoa thường và dấu; khoảng trắng, '/', ',', '-', '(', ')' giữa các từ của nhãn là linh hoạt.
Cắt (nguyên tắc 5): cắt ở ranh giới từ, thêm '…'; chuỗi không có khoảng trắng thì cắt ở dấu phân cách gần nhất, không có nữa mới cắt cứng.
"""
import csv
import json
import re
import unicodedata
from pathlib import Path

import display_names as DN

ROOT = Path(__file__).resolve().parents[1]
LABELS_CSV = ROOT / "config" / "display_labels.csv"
RULES_CSV = ROOT / "config" / "display_rules.csv"
GROUP_NAMES_CSV = ROOT / "config" / "nhom_phu_luc_ten.csv"
FIELDS = ("hang", "model", "ten")
ROLES = {"hang": {"lay", "chu_so_huu", "bo"}, "model": {"nhan"}, "ten": {"nhan"}}
RULE_KEYS = {"gioi_han_hang": int, "gioi_han_model": int, "gioi_han_ten": int, "gioi_han_nhom": int, "ty_le_viet_hoa": float, "do_dai_viet_hoa": int, "giu_viet_hoa_toi_da": int,
             "tien_to_nhieu_hang": str, "hau_to_nhieu_ma": str, "ten_hang_khong_ro": str, "tu_xuat_xu": str, "toi_da_bien_the_tim_kiem": int, "toi_da_ky_tu_tim_kiem": int}
_STRIP = " \t\r\n-–—•*+·▪●○;,.'\"‘’“”`´"
_LEAD = " \t\r\n-–—•*+·▪●○'\"‘’“”`´"                  # ký tự đầu dòng và nháy ở ĐẦU chuỗi (không gồm dấu chấm)
_STRIP_NODOT = _STRIP.replace(".", "")                 # tên hãng: giữ dấu chấm cuối ('Inc.', 'S.L.U')
# Ký tự đầu dòng ở ĐẦU giá trị: nháy; • * · ▪ ● ○ (không bao giờ là một phần của mã); '-', '–', '—', '+' khi theo sau là khoảng trắng hoặc CHỮ CÁI ('+Lồi cầu', '- Hãng'),
# không tính khi theo sau là chữ số ('-5mm', '+1' là dấu/số). Dùng cho cả làm sạch (_strip_leading_marks) lẫn kiểu lỗi dau_dong để hai bên không lệch.
_LEAD_MARK = re.compile(r"^(?:[\s'\"‘’“”`´•*·▪●○]+|[-–—+]+(?=\s|[^\W\d_]))")


def _leading_mark_is_error(v):
    """Ký tự đầu dòng ở đầu giá trị là LỖI hiển thị. Riêng nháy: chỉ là lỗi khi nháy mở không có nháy đóng (số nháy lẻ) hoặc bao cả giá trị (đóng ở cuối):
    '"Omnisteril" General purpose' (nháy quanh một từ đầu) là chữ thật."""
    m = _LEAD_MARK.match(v)
    if not m:
        return False
    lead = m.group()
    if not any(c in DN.QUOTES for c in lead) or any(c not in DN.QUOTES and not c.isspace() for c in lead):
        return True
    return sum(ch in DN.QUOTES for ch in v) % 2 == 1 or v.rstrip()[-1:] in DN.QUOTES


def _strip_leading_marks(text):
    prev = None
    while prev != text and text:
        prev = text
        text = _LEAD_MARK.sub("", text, count=1)
    return text


def _nfc(text):
    return unicodedata.normalize("NFC", text or "").translate(DN.INVISIBLE)


def to_nfc(value):
    """MỘT hàm chuẩn Unicode NFC cho mọi cột hiển thị và tìm kiếm của Gold (task 08/12). None giữ None. Chỉ chuẩn hóa, không đổi nội dung nào khác."""
    return None if value is None else unicodedata.normalize("NFC", value)


def fold(text):
    """Chữ thường, bỏ dấu (đ -> d), gộp khoảng trắng. Cùng số ký tự với NFC của đầu vào chỉ khi dùng fold_same_len."""
    return re.sub(r"\s+", " ", fold_same_len(_nfc(text))).strip()


_FOLD_CACHE = {}


def fold_same_len(text):
    """Bỏ dấu từng ký tự (đã NFC) sao cho độ dài không đổi: vị trí khớp trên chuỗi bỏ dấu dùng được trên chuỗi gốc."""
    if text.isascii():
        return text.lower()
    out = []
    for ch in text:
        f = _FOLD_CACHE.get(ch)
        if f is None:
            d = unicodedata.normalize("NFD", ch.lower().replace("đ", "d"))
            f = _FOLD_CACHE[ch] = d[0] if d else ch
        out.append(f)
    return "".join(out)


def fold_plain(text):
    """Bản BỎ DẤU cho cột tìm kiếm: sinh từ chuỗi đã NFC, bỏ cả dấu rời đứng một mình (ví dụ chữ có hai dấu 'ố' + U+0301: dấu thứ hai không ghép được vào chữ nào,
    fold() cũ để nó lại làm bản bỏ dấu không còn là NFC), rồi NFC lần nữa."""
    return to_nfc("".join(c for c in fold(text) if not unicodedata.combining(c)))


def collapse(text):
    return re.sub(r"\s+", " ", _nfc(text)).strip()


# ----------------------------------------------------------------------------------------------------------------------
# Config
# ----------------------------------------------------------------------------------------------------------------------
def load_rules(path=None):
    """config/display_rules.csv (cột khoa, gia_tri, ghi_chu) -> dict có kiểu; thiếu khóa hoặc sai kiểu thì báo lỗi."""
    out = {}
    with open(path or RULES_CSV, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            k = (r.get("khoa") or "").strip()
            if k:
                out[k] = r.get("gia_tri") or ""
    missing = [k for k in RULE_KEYS if k not in out]
    if missing:
        raise ValueError(f"display_rules.csv thiếu khóa: {missing}")
    try:
        return {k: RULE_KEYS[k](out[k]) if RULE_KEYS[k] is not str else out[k] for k in RULE_KEYS}
    except ValueError as exc:
        raise ValueError(f"display_rules.csv: giá trị sai kiểu ({exc})") from exc


class LabelSet:
    """Danh sách nhãn đã biên dịch theo trường. `segments(text, field)` tách text thành (phần đứng trước nhãn đầu tiên, [(vai_tro, giá trị)])."""

    def __init__(self, rows):
        self.by_field = {f: [] for f in FIELDS}
        self.roles = {}
        seen = set()
        for r in rows:
            field, label, role = (r.get("truong") or "").strip(), (r.get("nhan") or "").strip(), (r.get("vai_tro") or "").strip()
            if not label and not field:
                continue
            if field not in FIELDS:
                raise ValueError(f"display_labels.csv: trường không hợp lệ {field!r} (nhan {label!r})")
            if role not in ROLES[field]:
                raise ValueError(f"display_labels.csv: vai trò {role!r} không hợp lệ cho trường {field} (nhan {label!r})")
            toks = re.findall(r"[0-9a-z]+", fold(label))
            if not toks:
                raise ValueError(f"display_labels.csv: nhãn rỗng sau khi bỏ dấu ({label!r})")
            key = (field, tuple(toks))
            if key in seen:
                raise ValueError(f"display_labels.csv: nhãn trùng ({field}, {label!r})")
            seen.add(key)
            self.by_field[field].append((toks, role, label))
        self.rx = {}
        for field, items in self.by_field.items():
            items = sorted(items, key=lambda it: (-len(it[0]), -sum(map(len, it[0]))))
            self.roles[field] = [it[1] for it in items]
            body = [r"[\s/,.\-()]*".join(re.escape(t) for t in it[0]) for it in items]
            parts = [f"(?P<l{i}>(?<![0-9a-z])" + b + r"[\s)\]]*(?:\d{1,2}[\s)\]]*)?:)" for i, b in enumerate(body)]       # số thứ tự tùy chọn trước dấu ':' ("Hãng sản xuất bước 1:")
            self.rx[field] = re.compile("|".join(parts)) if parts else None
            tails = [f"(?<![0-9a-z])(?:{b})[\\s)\\]]*$" for b in body]
            self.rx_tail = getattr(self, "rx_tail", {})
            self.rx_tail[field] = re.compile("|".join(tails)) if tails else None

    @classmethod
    def load(cls, path=None):
        with open(path or LABELS_CSV, encoding="utf-8-sig", newline="") as f:
            return cls(list(csv.DictReader(f)))

    def matches(self, text, field):
        """[(vị trí đầu, vị trí cuối, vai_tro)] của các nhãn trong text (đã NFC)."""
        rx = self.rx[field]
        if rx is None:
            return []
        return [(m.start(), m.end(), self.roles[field][int(m.lastgroup[1:])]) for m in rx.finditer(fold_same_len(text))]

    def segments(self, text, field):
        text = _nfc(text)
        ms = self.matches(text, field)
        if not ms:
            return text, []
        lead = text[:ms[0][0]]
        segs = [(role, text[end:(ms[i + 1][0] if i + 1 < len(ms) else len(text))]) for i, (_s, end, role) in enumerate(ms)]
        return lead, segs

    def strip_trailing_label(self, text, field):
        """Bỏ nhãn đứng treo ở CUỐI một mục sau khi tách danh sách đánh số ('Plexus ... Hãng sản xuất bước' + '2: Siemens'): số thứ tự đã thuộc mục kế tiếp, dấu ':' không còn."""
        text = _nfc(text)
        m = self.rx_tail[field].search(fold_same_len(text).rstrip()) if self.rx_tail.get(field) else None
        return text[:m.start()].rstrip(" \t-–—+,;") if m else text

    def starts_with_label(self, text, field):
        """True nếu text bắt đầu (sau ký tự đầu dòng, dấu nháy) bằng một nhãn của trường."""
        t = _nfc(text).lstrip(_LEAD)
        return any(s == 0 for s, _e, _r in self.matches(t, field))

    def has_label(self, text, field):
        return bool(self.matches(_nfc(text), field))


# ----------------------------------------------------------------------------------------------------------------------
# Cắt, tìm kiếm
# ----------------------------------------------------------------------------------------------------------------------
def cut_words(text, limit, mark="…"):
    """Cắt về <= limit ký tự (kể cả `mark`) ở ranh giới từ. Không cắt khi đã đủ ngắn."""
    text = text or ""
    if len(text) <= limit:
        return text
    head = text[:max(limit - len(mark), 0)]
    if text[len(head)] not in " \t\n" and " " in head:                    # ký tự kế tiếp là chữ: lùi về khoảng trắng gần nhất
        head = head[:head.rfind(" ")]
    elif text[len(head)] not in " \t\n":                                   # không có khoảng trắng nào: dấu phân cách gần nhất
        cut = max(head.rfind(c) for c in "/,;-_|")
        if cut > 0:
            head = head[:cut]
    return head.rstrip(" ,;/-–(|") + mark


def load_group_names(path=None, rules=None):
    """config/nhom_phu_luc_ten.csv (tên chính thức 9 nhóm Phụ lục 01, 14/VBHN-BYT) -> {ma: {'ten_hien_thi', 'ten_day_du'}}.
    ten_hien_thi = 'Nhóm 7: <tên>' cắt ở ranh giới từ theo `gioi_han_nhom` (cùng hàm cut_words với hãng, model, tên); ten_day_du = đúng tiêu đề trong văn bản ('Nhóm 7. <tên>'), không cắt.
    Mã N0x vẫn là khóa (cột ma_nhom_phu_luc), tên chỉ là phần hiển thị."""
    rules = rules or load_rules()
    out = {}
    with open(path or GROUP_NAMES_CSV, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            ma = (r.get("ma") or "").strip()
            ten = collapse(r.get("ten_chinh_thuc") or "")
            if not ma or not ten:
                raise ValueError(f"nhom_phu_luc_ten.csv: dòng thiếu mã hoặc tên: {r}")
            n = int(r["so_nhom"])
            out[ma] = {"ten_hien_thi": to_nfc(cut_words(f"Nhóm {n}: {ten}", rules["gioi_han_nhom"])), "ten_day_du": to_nfc(collapse(r["ten_day_du"]))}
    return out


CUT_LOG = None            # đo lường: gán [] để ghi lại (độ dài gốc, số ký tự còn lại) của mỗi biến thể bị cắt/bỏ vì ngưỡng ký tự (mặc định tắt)
_MIN_CUT = 20             # phần còn lại của ngưỡng ít hơn số ký tự này thì bỏ biến thể (không đủ để tìm được gì)


def _cut_to_budget(text, room):
    """Giữ phần ĐẦU của text trong `room` ký tự, cắt ở ranh giới từ (không giữa chữ). Không thêm '…': đây là cột tìm kiếm, không hiển thị."""
    if len(text) <= room:
        return text
    cut = text[:room]
    if not text[room].isspace():
        sp = cut.rfind(" ")
        if sp >= room // 2:
            cut = cut[:sp]
    return cut.rstrip()


def search_text(parts, rules):
    """Dạng TÌM KIẾM: chữ thường, các phần khác nhau (theo chữ thường) nối ' | ', thêm một bản bỏ dấu của toàn chuỗi nếu khác. Phần đầu (tên hiển thị) luôn có, nguyên vẹn.
    Tối đa `toi_da_bien_the_tim_kiem` phần và `toi_da_ky_tu_tim_kiem` ký tự. Biến thể gốc làm vượt ngưỡng KHÔNG bị bỏ cả: giữ phần đầu vừa số ký tự còn lại, cắt ở ranh giới từ
    (từ 08/12; trước đó bỏ cả biến thể nên model dài mất hết phần gốc). Phần còn lại < 20 ký tự thì bỏ biến thể."""
    seen, out, total = set(), [], 0
    for p in parts:
        t = to_nfc(collapse(p).lower())
        if not t or t in seen:
            continue
        if out and len(out) >= rules["toi_da_bien_the_tim_kiem"]:
            continue
        if out and total + len(t) + 3 > rules["toi_da_ky_tu_tim_kiem"]:
            room = rules["toi_da_ky_tu_tim_kiem"] - total - 3
            if CUT_LOG is not None:
                CUT_LOG.append((len(t), room))
            if room < _MIN_CUT:
                continue
            t = _cut_to_budget(t, room)
            if not t or t in seen:
                continue
        seen.add(t)
        out.append(t)
        total += len(t) + 3
    plain = []
    for t in out:
        f = fold_plain(t)
        if f != t and f not in out and f not in plain:
            plain.append(f)
    return to_nfc(" | ".join(out + plain))


# ----------------------------------------------------------------------------------------------------------------------
# Hãng
# ----------------------------------------------------------------------------------------------------------------------
_ORIGIN_NAMES = []


def _origin_names():
    """Tên nước (đã bỏ dấu) từ config/origin_rules.json: các nước chuẩn và mọi cách viết khác (aliases). Cùng nguồn với chuẩn hóa xuất xứ của Silver."""
    if not _ORIGIN_NAMES:
        with open(ROOT / "config" / "origin_rules.json", encoding="utf-8") as f:
            d = json.load(f)
        names = {fold(x) for x in d["accepted"]} | {fold(k) for k in d["aliases"]}
        _ORIGIN_NAMES.extend(sorted((n for n in names if n), key=len, reverse=True))
    return _ORIGIN_NAMES


def is_origin_only(text, rules=None):
    """True nếu text (đã làm sạch) chỉ gồm tên nước (config/origin_rules.json) và các từ chung về xuất xứ (rules['tu_xuat_xu']), mỗi tên nước đứng riêng giữa các dấu phân cách
    hoặc từ chung: 'Việt Nam', 'Pakistan Mua tại Việt Nam', 'Mỹ/ Anh/ Trung Quốc'. Hai tên nước đứng liền không dấu phân cách ('Nhật Anh', 'Đức Anh') có thể là tên công ty: KHÔNG tính.
    Từ chung so khớp CÓ dấu ('tại' không khớp 'Tài'); tên nước so khớp không phân biệt dấu (có bản viết thiếu dấu trong dữ liệu: 'Tay Ban Nha')."""
    rules = rules or _default_rules()
    s = _nfc(text).casefold()
    words = sorted({_nfc(w).casefold().strip() for w in rules["tu_xuat_xu"].split("|") if w.strip()}, key=len, reverse=True)
    for w in words:
        s = re.sub(rf"(?<!\w){re.escape(w)}(?!\w)", "/", s)
    pieces = [x for x in re.split(r"[/,;+&|()]|\s-\s|\svà\s|\sand\s", s) if x.strip()]
    if not pieces:
        return False
    countries = set(_origin_names())
    return all(re.sub(r"[^0-9a-z]+", " ", fold(x)).strip() in countries for x in pieces)


_DEFAULT_RULES = []


def _default_rules():
    if not _DEFAULT_RULES:
        _DEFAULT_RULES.append(load_rules())
    return _DEFAULT_RULES[0]


def _numbered_items(text):
    """Danh sách đánh số '1. A 2. B' -> [A, B] (đánh số liên tiếp 1, 2, 3...). Không phải danh sách thì []."""
    marks, pos, k = [], 0, 1
    while True:
        m = re.compile(rf"(?:^|(?<=[\s;,(]))\s*{k}\s*[.)\-:]?\s+(?=\S)").search(text, pos)
        if not m:
            break
        marks.append((m.start(), m.end()))
        pos, k = m.end(), k + 1
    if len(marks) < 2:
        return []
    items = []
    for i, (_s, e) in enumerate(marks):
        items.append(text[e:(marks[i + 1][0] if i + 1 < len(marks) else len(text))])
    return items


def _clean_one_manufacturer(value):
    """Một giá trị hãng (đã bỏ nhãn) -> tên gọn, hoặc None. Dùng lại luật hiện có: dòng đầu, bỏ ' / nước', bỏ hậu tố pháp lý."""
    v = _strip_leading_marks(_nfc(value)).strip(_STRIP_NODOT)
    if not v:
        return None
    name = DN.clean_manufacturer_raw(v) if v else None
    return None if name and is_origin_only(name) else name


def parse_manufacturer(raw, labels):
    """Một cách ghi hãng gốc -> ('multi', [tên, ...]) | ('single', tên) | ('none', None)."""
    text = _nfc(raw).replace("\r", "\n")
    if not text.strip():
        return "none", None
    items = _numbered_items(text.replace("\n", " "))
    if len(items) >= 2:
        names = []
        for it in items:
            it = labels.strip_trailing_label(it, "hang")                      # nhãn ở từng mục sau khi tách, không chỉ ở đầu chuỗi
            n = parse_manufacturer(it, labels)[1] if not _numbered_items(it) else None
            if isinstance(n, str) and n.casefold() not in {x.casefold() for x in names}:
                names.append(n)
        if len(names) >= 2:
            return "multi", names
        if names:
            return "single", names[0]
    lead, segs = labels.segments(text, "hang")
    pick = next((v for r, v in segs if r == "lay" and _clean_one_manufacturer(v)), None)
    if pick is None and _clean_one_manufacturer(lead) and segs:
        pick = lead
    if pick is None:
        pick = next((v for r, v in segs if r == "chu_so_huu" and _clean_one_manufacturer(v)), None)
    if pick is None and not segs:
        pick = text
    name = _clean_one_manufacturer(pick) if pick is not None else None
    return ("single", name) if name else ("none", None)


def manufacturer_display_v2(raw_counts, key, overrides, labels, rules, is_bare=None, flag_rows=0):
    """(tên hiển thị, la_nhieu_hang) của một manufacturer_key từ các cách ghi gốc {raw: số dòng}.
    Ghi đè tay > ô nhiều hãng ('Nhiều hãng: A, B') > tên làm sạch nhiều nhất (đếm không phân biệt hoa thường; hòa lấy tên ngắn hơn rồi theo chữ) > cách ghi gốc nhiều nhất.
    la_nhieu_hang = từ 50% số dòng của key trở lên là danh sách nhiều hãng (nhận ra khi tách, hoặc cờ Silver manufacturer_nhieu_hang qua `flag_rows`)."""
    total = sum(raw_counts.values()) or 1
    singles, multis, multi_rows = {}, {}, 0
    for raw, c in raw_counts.items():
        kind, val = parse_manufacturer(raw, labels)
        if kind == "multi":
            multi_rows += c
            multis[tuple(val)] = multis.get(tuple(val), 0) + c
        elif kind == "single" and not (is_bare and is_bare(val)):
            singles[val] = singles.get(val, 0) + c
    la = max(multi_rows, flag_rows) * 2 >= total
    if key in overrides:
        return cut_words(overrides[key], rules["gioi_han_hang"]), la
    if la:
        if multis:
            names = list(max(multis.items(), key=lambda kv: (kv[1], kv[0]))[0])
        elif singles:
            names = [sorted(singles.items(), key=lambda kv: (-kv[1], len(kv[0]), kv[0]))[0][0]]
        else:
            names = []
        short = []
        for n in names:                                                    # sau khi gọn tên, bỏ tên trùng nhau (cùng một hãng ghi hai lần)
            s = DN.shorten_manufacturer_name(n)
            if s.casefold() not in {x.casefold() for x in short}:
                short.append(s)
        if short:
            return cut_words(rules["tien_to_nhieu_hang"] + ", ".join(short), rules["gioi_han_hang"]), True
    if singles:
        best = sorted(singles.items(), key=lambda kv: (-kv[1], len(kv[0]), kv[0]))[0][0]            # cùng cách chọn của luật cũ: chuỗi làm sạch phổ biến nhất, hòa thì ngắn hơn
        return cut_words(DN.shorten_manufacturer_name(best), rules["gioi_han_hang"]), la
    if raw_counts:
        raw = sorted(raw_counts.items(), key=lambda kv: (-kv[1], kv[0]))[0][0]
        lead, segs = labels.segments(raw, "hang")
        text = next((v for r, v in segs if r != "bo"), None) or lead.strip(_STRIP_NODOT) or next((v for _r, v in segs), None) or raw
        t = _strip_leading_marks(collapse(text)).strip(_STRIP_NODOT) or collapse(raw)
        if is_label_only(t, labels, "hang") or not re.search(r"[0-9A-Za-zÀ-ỹ]", t) or is_origin_only(t, rules):       # ô chỉ có nhãn ('Hãng sản xuất:') hoặc chỉ có tên nước ('Xuất xứ: Việt Nam'): không có tên hãng nào
            return rules["ten_hang_khong_ro"], la
        return cut_words(t, rules["gioi_han_hang"]) or key, la
    return key, la


# ----------------------------------------------------------------------------------------------------------------------
# Model
# ----------------------------------------------------------------------------------------------------------------------
_BULLET_SPACE = re.compile(r"^[-–—•*+·▪●○]+\s+")


def _model_piece(text):
    """Một mảnh model: gộp khoảng trắng, bỏ ký tự đầu dòng (theo sau là khoảng trắng), dấu , ; ở hai đầu và nháy bao ngoài. KHÔNG cắt '+', '.', '…' cuối mã (DVB+, 18 S+ là mã thật)."""
    s = collapse(text)
    for _ in range(3):
        s = s.strip(" ,;")
        body = s.strip("".join(DN.QUOTES))
        if s and body != s and not any(ch in DN.QUOTES for ch in body):                  # nháy chỉ ở hai đầu ('"""A"""', "'A"): bỏ hết
            s = body
        elif len(s) >= 2 and s[0] in DN.QUOTES and s[-1] in DN.QUOTES:
            s = s[1:-1]
        elif s and s[0] in DN.QUOTES and sum(ch in DN.QUOTES for ch in s) % 2 == 1:           # nháy mở lẻ ("'04030271": dấu văn bản của Excel)
            s = s[1:]
        elif s and s[-1] in DN.QUOTES and sum(ch in DN.QUOTES for ch in s) == 1 and not s[-2:-1].isdigit():
            s = s[:-1]
        s = _strip_leading_marks(s) if _LEAD_MARK.match(s) and s[0] not in DN.QUOTES else s
    return s.strip(" ,;").rstrip(" ,;/-–")


def _close_brackets(text):
    """Hiển thị không được để ngoặc hở: cắt từ ngoặc mở chưa đóng cuối cùng ('ONYXNG200xxX (xx: 08' -> 'ONYXNG200xxX'). Giữ dấu '…' nếu có."""
    if not text:
        return text
    mark = "…" if text.endswith("…") else ""
    body = text[:-1] if mark else text
    stack = []
    for i, ch in enumerate(body):
        if ch in "([":
            stack.append(i)
        elif ch in ")]" and stack:
            stack.pop()
    if not stack:
        return text
    head = body[:stack[0]].rstrip(" ,;/-–:=(")
    if not head:                                                         # ngoặc mở nằm đầu chuỗi: cắt sẽ làm trống, bỏ riêng ký tự ngoặc mở thừa
        kept = "".join(ch for i, ch in enumerate(body) if i not in stack).strip(" ,;/-–:=")
        return (kept + mark) if kept else text
    return head + mark


def is_label_only(text, labels, field):
    """True nếu text chỉ gồm nhãn (và ký tự phân cách): 'Model:' không có giá trị."""
    t = _nfc(text)
    for s, e, _r in sorted(labels.matches(t, field), reverse=True):
        t = t[:s] + " " + t[e:]
    return not re.search(r"[0-9A-Za-zÀ-ỹ]", t)


def model_display(model_raw, codes, labels, rules, la_mo_ta=False):
    """Model gốc -> tên hiển thị. codes = identity_fixes.split_model_codes(model_raw) (ĐÚNG hàm của cờ model_nhieu_ma).
    >= 2 mã: mã đầu + ' (+n mã)'. Còn lại: bỏ nhãn, ký tự đầu dòng, gộp khoảng trắng, nối dòng bằng ', '. Mô tả hoặc quá dài thì cắt ở ranh giới từ."""
    limit = rules["gioi_han_model"]
    if not model_raw or not model_raw.strip():
        return None
    if len(codes) >= 2:
        suffix = rules["hau_to_nhieu_ma"].format(n=len(codes) - 1)
        return _close_brackets(cut_words(_strip_model_label(codes[0], labels), limit - len(suffix))) + suffix
    lead, segs = labels.segments(model_raw, "model")
    parts = [v for _r, v in segs] if segs else [model_raw]
    if segs and lead.strip(_STRIP):
        parts = [lead] + parts
    raw_text = model_raw.strip()
    if len(raw_text) >= 2 and raw_text[0] in DN.QUOTES and raw_text[-1] in DN.QUOTES and "\n" in raw_text:      # ô nhiều dòng được bao bằng nháy cả ô
        parts = [x.strip(DN.QUOTES + " \t\r\n") for x in parts]
    lines = [_model_piece(l) for p in parts for l in re.split(r"[\r\n]+", p)]
    text = ", ".join(l for l in lines if l)
    if not text:
        return None if segs and is_label_only(model_raw, labels, "model") else (_model_piece(model_raw) or None)
    return _close_brackets(cut_words(text, limit))


def _strip_model_label(code, labels):
    lead, segs = labels.segments(code, "model")
    t = " ".join(v for _r, v in segs) if segs else code
    return _model_piece(t) or collapse(code)


# ----------------------------------------------------------------------------------------------------------------------
# Tên sản phẩm
# ----------------------------------------------------------------------------------------------------------------------
def clean_product_name_v2(raw, model_raw, labels):
    """Luật đã duyệt (display_names.clean_product_name) + bỏ nhãn đầu tên (config) + bỏ nháy đóng lẻ ở cuối. KHÔNG cắt (cắt ở bước chọn đại diện)."""
    t = DN.clean_product_name(raw, model_raw)
    for _ in range(3):
        t0 = _nfc(t.lstrip(_LEAD))                      # nhãn so khớp trên chuỗi NFC (nhãn có dấu)
        ms = labels.matches(t0, "ten")
        if ms and ms[0][0] == 0 and ms[0][1] < len(t0):
            t = collapse(t0[ms[0][1]:])
        else:
            break
    enclosed = bool(raw) and raw.translate(DN.INVISIBLE).lstrip()[:1] in DN.QUOTES
    if enclosed and t and t[-1] in DN.QUOTES and sum(ch in DN.QUOTES for ch in t) == 1:     # '"Tên' + '"': nháy bao ngoài; dấu inch (0.018") không bị bỏ
        t = t[:-1].rstrip()
    return t


def finish_product_name(name, rules):
    """Bước cuối của tên hiển thị: chuẩn NFC (tên dạng tổ hợp NFD khác chuỗi tìm kiếm và phép SEARCH của Power BI) rồi cắt ở ranh giới từ.
    NFC chỉ áp SAU khi chọn đại diện, để cách chọn biến thể (đếm theo chuỗi) giống hệt luật cũ."""
    return cut_words(_nfc(name), rules["gioi_han_ten"]) if name else name


def sentence_case_preview(name, rules):
    """XEM TRƯỚC, không áp dụng: tên viết hoa toàn bộ -> kiểu câu; giữ nguyên token viết hoa có <= giu_viet_hoa_toi_da chữ cái hoặc có chữ số (CRP, HIV, HbA1c, EDTA)."""
    out = []
    for i, tok in enumerate(name.split(" ")):
        letters = [c for c in tok if c.isalpha()]
        if not letters or any(c.isdigit() for c in tok) or len(letters) <= rules["giu_viet_hoa_toi_da"]:
            out.append(tok)
        else:
            out.append(tok.lower())
    s = " ".join(out)
    return (s[:1].upper() + s[1:]) if s else s


# ----------------------------------------------------------------------------------------------------------------------
# Kiểu lỗi (bước 0 và bất biến sau): một hàm cho cả đo trước, đo sau và reconcile
# ----------------------------------------------------------------------------------------------------------------------
KINDS = ("dau_dong", "nhan", "danh_sach", "qua_dai", "viet_hoa", "giu_cho", "khoang_trang", "unicode_nfd")
_PLACEHOLDER = re.compile(r"^[\W_]*$|^(?:theo\s+e-?hsdt|tham chiếu bảng chào giá|không(?:\s+có)?(?:\s+(?:mã|code|model))?|n/?a|đang cập nhật|cung cấp khi giao hàng|theo quy định của nsx)\.?$", re.I)
_PLACEHOLDER_HANG = re.compile(r"^\d+$")             # tên hãng chỉ là số (năm, số lượng); với model và tên, số thuần là mã/tên hợp lệ


def error_kinds(field, value, labels, rules, codes=None):
    """Tập kiểu lỗi của một giá trị hiển thị (bước 0 của task). `codes` (chỉ model): split_model_codes(giá trị gốc)."""
    if value is None:
        return set()
    v = value
    kinds = set()
    if _leading_mark_is_error(v):
        kinds.add("dau_dong")
    if field == "ten":
        if labels.starts_with_label(v, "ten"):
            kinds.add("nhan")
    else:
        body = v[len(rules["tien_to_nhieu_hang"]):] if field == "hang" and v.startswith(rules["tien_to_nhieu_hang"]) else v      # 'Nhiều hãng: A, B' là tiền tố của luật, không phải nhãn
        if labels.has_label(body, field):
            kinds.add("nhan")
    if v != v.strip() or re.search(r"\s{2,}", v):
        kinds.add("khoang_trang")
    if v != unicodedata.normalize("NFC", v):
        kinds.add("unicode_nfd")
    if re.search(r"[\r\n]", v) or len(_numbered_items(re.sub(r"\s+", " ", v))) >= 2 or (codes is not None and len(codes) >= 2 and not v.rstrip().endswith("mã)")):
        kinds.add("danh_sach")
    if len(v) > rules[{"hang": "gioi_han_hang", "model": "gioi_han_model", "ten": "gioi_han_ten"}[field]]:
        kinds.add("qua_dai")
    letters = [c for c in v if c.isalpha()]
    if len(v) > rules["do_dai_viet_hoa"] and letters and sum(c.isupper() for c in letters) / len(letters) >= rules["ty_le_viet_hoa"]:
        kinds.add("viet_hoa")
    if _PLACEHOLDER.match(v.strip()) or (field == "hang" and _PLACEHOLDER_HANG.match(v.strip())):
        kinds.add("giu_cho")
    return kinds


# ----------------------------------------------------------------------------------------------------------------------
# Ghép thành bảng cho Gold (gold_load.py gọi các hàm này)
# ----------------------------------------------------------------------------------------------------------------------
def manufacturer_table(raw_by_key, flag_rows_by_key, overrides, labels, rules, is_bare=None):
    """{manufacturer_key: {'ten_hien_thi', 'la_nhieu_hang', 'hang_tim_kiem', 'ten_cu'}}.
    raw_by_key: {key: {cách ghi gốc: số dòng}}; flag_rows_by_key: {key: số dòng có cờ Silver manufacturer_nhieu_hang}. ten_cu = tên hiển thị của luật cũ (display_names.manufacturer_display_name), có trong cột tìm kiếm."""
    out = {}
    for key, counts in raw_by_key.items():
        ten, la = manufacturer_display_v2(counts, key, overrides, labels, rules, is_bare, flag_rows_by_key.get(key, 0))
        old = DN.manufacturer_display_name(counts, key, overrides, is_bare)
        variants = [r for r, _n in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))]
        out[key] = {"ten_hien_thi": ten, "la_nhieu_hang": la, "ten_cu": old, "hang_tim_kiem": search_text([ten, old] + variants, rules)}
    return out


def model_fields(model_raw, share_mo_ta, labels, rules, split_codes):
    """(model_hien_thi, model_tim_kiem) của một model gốc. split_codes = identity_fixes.split_model_codes (ĐÚNG hàm của cờ model_nhieu_ma)."""
    if model_raw is None or not str(model_raw).strip():
        return None, None
    codes = split_codes(model_raw)
    shown = model_display(model_raw, codes, labels, rules, share_mo_ta >= 0.5)
    return shown, search_text([shown, model_raw] + list(codes), rules)


def product_display_names_v2(rows, labels, rules):
    """rows: như display_names.product_display_names (bộ (comparison_key, tên gốc, model gốc của key, số dòng), SẮP THEO comparison_key).
    Sinh (comparison_key, ten_cu, ten_moi, ten_tim_kiem_gold): ten_cu = đúng đầu ra của luật cũ (DÙNG ĐỂ PHÂN LOẠI, không đổi);
    ten_moi = tên làm sạch mới (bỏ nhãn đầu tên, nháy lẻ, cắt ở ranh giới từ); ten_tim_kiem_gold = tên mới | tên cũ | các cách ghi gốc | bản bỏ dấu."""
    from itertools import groupby
    keyed, seen_old, seen_new = [], set(), set()
    for key, grp in groupby(rows, key=lambda r: r[0]):
        grp = list(grp)
        model = grp[0][2]
        raw, clean_old, clean_new = {}, {}, {}
        for _k, name, _m, n in grp:
            raw[name] = raw.get(name, 0) + n
            c = DN.clean_product_name(name, model)
            if c:
                clean_old[c] = clean_old.get(c, 0) + n
            c2 = clean_product_name_v2(name, model, labels)
            if c2:
                clean_new[c2] = clean_new.get(c2, 0) + n
        old = sorted(raw.items(), key=lambda kv: (-kv[1], kv[0]))[0][0] if raw else None
        seen_old.update(c.casefold() for c in clean_old)
        seen_new.update(c.casefold() for c in clean_new)
        keyed.append((key, clean_old, clean_new, old, model, raw))
    common_old, common_new = DN.common_tokens(seen_old), DN.common_tokens(seen_new)
    for key, clean_old, clean_new, old, model, raw in keyed:
        old_clean = DN.clean_product_name(old, model) if old else None
        fallback = re.sub(r"\s+", " ", old).strip() if old else None
        ten_cu = DN.pick_display_name(clean_old, common_old, old_clean) or fallback
        old_clean_new = clean_product_name_v2(old, model, labels) if old else None
        ten_moi = DN.pick_display_name(clean_new, common_new, old_clean_new) or fallback
        ten_moi = finish_product_name(ten_moi, rules)
        variants = [r for r, _n in sorted(raw.items(), key=lambda kv: (-kv[1], kv[0]))]
        yield key, ten_cu, ten_moi, search_text([ten_moi, ten_cu] + variants, rules)
