"""Loại hàng = HỌ HÀNG + TRỤC THUỘC TÍNH (quyết định 23/11, Phú Thanh). Bộ máy dùng chung cho gold_load, công cụ rà danh mục và các script đo.

Cấu hình (sửa ở config/, KHÔNG viết ngoại lệ trong code; thêm biến thể = thêm dòng):
  config/loai_hang_rules.csv    HỌ: ma_ho, ten_ho, tu_bat_buoc, tu_loai_tru, nhom_hang, uu_tien, cho_phep_tu_dau_ten, mau_ten, nguon, ghi_chu, duyet
  config/loai_hang_truc.csv     TRỤC và GIÁ TRỊ của từng họ: ma_ho, ma_truc, ten_truc, ma_gia_tri, ten_gia_tri, mau_nhan_dien, mau_loai_tru, mac_dinh, ghi_chu
                                (một giá trị có thể có nhiều dòng = nhận diện bằng MỘT TRONG các dòng; mac_dinh=1: giá trị dùng khi không nhận ra giá trị nào khác)
  config/loai_hang_phu_kien.csv các từ chỉ bộ phận/phụ kiện/máy; tên BẮT ĐẦU bằng các từ này không khớp họ của sản phẩm chính
                                (trừ họ có cho_phep_tu_dau_ten = 1, vd chính phụ kiện đó là mặt hàng)
  config/loai_hang_tu_mo_dau.csv các từ mở đầu chung (bộ, hóa chất, thuốc thử...) bỏ đi trước khi lấy DANH TỪ ĐẦU của tên (một chỗ, dùng chung mọi họ)
  config/loai_hang_dau_danh_tu.csv DANH TỪ ĐẦU được phép của từng họ (cho_phep = 1) và mọi danh từ đầu đã thấy (dùng nhận ra tên combo);
                                họ không có dòng cho_phep = 1 thì không kiểm danh từ đầu (vd họ theo chất phân tích)
  config/loai_hang_tu_viet.csv   mã ngắn toàn ASCII mà THỰC RA là từ tiếng Việt viết không dấu (con = cồn, gac = gạc...): chỉ các mã này được khớp
                                với từ có dấu; mọi mã ngắn toàn ASCII khác (got, ast, hiv...) chỉ khớp với từ GỐC không có dấu tiếng Việt (gót ≠ GOT)
  v4 (24/11) - cơ chế chung, mỗi cái một dòng config:
  config/loai_hang_nhom_dau_danh_tu.csv  nhóm danh từ đầu DÙNG CHUNG (nhóm, dau_danh_tu); họ khai báo cột nhom_dau_danh_tu trong loai_hang_rules.csv
  config/loai_hang_phu_dinh.csv          từ phủ định (không, non, without, không có): mẫu nằm ngay sau (<= 2 token) bị phủ định, không khớp
  config/loai_hang_linh_vuc.csv          dấu hiệu từng lĩnh vực (vi sinh, sinh học phân tử, chỉnh hình, nha khoa...); họ khai báo cột linh_vuc;
                                         tên mang dấu hiệu của lĩnh vực KHÁC lĩnh vực của họ thì không gán (vat_tu_chung: không kiểm)
  config/loai_hang_nhieu_chat.csv        tên có >= 2 chất phân tích: vai trò hiệu chuẩn/kiểm chuẩn -> họ đa thông số, thuốc thử -> mâu thuẫn trục
  v5 (29/11):
  config/loai_hang_tu_pho_bien.csv        từ CÓ DẤU phổ biến (>= N sản phẩm trong tên hiển thị; reports/loai_hang_v1/gen_tu_pho_bien.py): dung sai lỗi gõ của danh từ đầu chỉ áp cho từ KHÔNG nằm
                                         trong danh sách này (từ phổ biến là từ thật), và so khoảng cách sửa trên dạng CÓ DẤU. Không nạp file này = không dung sai.
  loai_hang_truc.csv: cột khi_nhieu_gia_tri = mac_dinh (đặt ở một dòng của trục): tên nhận ra >= 2 giá trị của trục (vd huyết thanh VÀ nước tiểu) thì dùng giá trị mặc định, không phải mâu thuẫn.
  loai_hang_truc.csv: mac_dinh_khi_khong_ghi (1 = giá trị dùng khi tên không ghi giá trị trục) PHẢI kèm bang_chung_mac_dinh (đo giá theo luật P75/P25).
  v6 (29/11, mỗi cơ chế một file config; công tắc ở FEATURES để đo từng cái):
  config/loai_hang_muc_khong_phai_chat.csv  từ KHÔNG thuộc tên chất (mức, huyết thanh, hộp, chữ đệm...): danh sách >= 2 CHẤT KHÁC NHAU sau dấu ':' hoặc sau từ chỉ vai trò, cách nhau
                                         bởi ',', ';', '/', 'và', là đa thông số (cho vai trò hiệu chuẩn/kiểm chuẩn), kể cả mục chưa có trong từ điển chất
  config/loai_hang_tach_camel.csv         từ vai trò viết liền theo kiểu CamelCase với tên khác (TruCal, CalSet): tách ra trước khi khớp (không tách 'medical', 'decal', 'calcium')
  config/loai_hang_dau_danh_tu_chan.csv   danh từ đầu một họ KHÔNG nhận (họ không có danh sách cho_phep, vd họ theo chất phân tích: tên bắt đầu 'ống ...' là ống, không phải thuốc thử)
  Khớp một mục: bỏ khi (a) nằm sau từ phủ định, (b) nằm trong cụm ghép gạch nối >= 3 đoạn (glucose-6-phosphate); norm() tách khoảng "a-b đv" thành "a đv-b đv".
Mẫu nhận diện (tu_bat_buoc, mau_nhan_dien): các mục cách nhau ';' (TẤT CẢ phải có); mỗi mục có thể có lựa chọn '|' (chỉ cần một). tu_loai_tru,
mau_loai_tru: các mục như vậy, CÓ MỘT là loại. Khớp trên tên đã bỏ dấu/chữ thường (norm), theo ranh giới chữ-số (5ml không khớp 15ml hay 0,5ml).
Mục 're:<biểu thức>' là biểu thức chính quy thô (không được chứa ';').

Quy tắc gán (classify): bỏ họ nếu tên bắt đầu bằng từ phụ kiện hoặc danh từ đầu không nằm trong danh sách của họ; tên có từ 2 vế nối bằng "+"
mà mỗi vế bắt đầu bằng danh từ đầu của một họ nào đó là combo -> không gán; họ khớp khi mọi mục tu_bat_buoc đúng và không có tu_loai_tru;
mỗi trục của họ phải nhận ra ĐÚNG MỘT giá trị (hoặc dùng giá trị mặc định, nhưng giá trị mặc định cũng có thể có mẫu: tên nêu mặc định
cùng một giá trị khác là mâu thuẫn); thiếu hoặc mâu thuẫn -> không gán. Nhiều họ cùng gán được:
họ có uu_tien nhỏ hơn thắng; cùng uu_tien mà khác loại hàng -> mơ hồ -> không gán. Khi không chắc thì không gộp.
Loại hàng = (họ, giá trị từng trục); ĐƠN VỊ GỐC không nằm trong loại hàng: thống kê giá luôn tách theo (loại hàng, đơn vị gốc), không trộn đơn vị.
"""
import csv
import re
import unicodedata
from pathlib import Path
from typing import NamedTuple, Optional

from list_label import strip_list_label

# Công tắc để ĐO TỪNG CƠ CHẾ (reports/loai_hang_v1/evaluate_v4.py): mặc định bật hết; chỉ script đo mới tắt.
FEATURES = {"khoang_gia_tri": True, "cum_ghep": True, "nhan_danh_sach": True, "dung_sai_dau": True, "ranh_gioi_mo_dau": True,
            "nhieu_chat_cau_truc": True, "tach_camel": True, "chan_dau": True,
            "khop_dai_nhat": True}          # v7: cụm dài hơn thắng trong một trục

_DEC = str.maketrans({"đ": "d", "Đ": "d", "µ": "u", "μ": "u"})
_UNITS = r"(ml|ul|l|mm|cm|g|mg|kg|ug|mcl|cc|gauge|inch|in|fr|ch|f)(?![a-z])"


_RANGE = re.compile(r"(?<![0-9a-z.,])(\d+(?:[.,]\d+)?)\s*[-–—]\s*(\d+(?:[.,]\d+)?)" + _UNITS)


def norm(text):
    """Chữ thường, bỏ dấu tiếng Việt, µ/μ -> u, bỏ khoảng trắng giữa số và đơn vị đo (10 ml -> 10ml, 5 µL -> 5ul), gọn khoảng trắng."""
    if text is None:
        return ""
    t = unicodedata.normalize("NFD", str(text).lower().translate(_DEC))
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
    t = re.sub(r"(?<=\d)\s+(?=" + _UNITS + ")", "", t)
    if FEATURES["khoang_gia_tri"]:
        t = _RANGE.sub(lambda m: f"{m.group(1)}{m.group(3)}-{m.group(2)}{m.group(3)}", t)          # "0.1-0.2ml" -> "0.1ml-0.2ml": khoảng giá trị = hai giá trị
    t = re.sub(r"[\t\r\n]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def norm_latin(text):
    """Như norm() nhưng mọi TỪ có dấu tiếng Việt (hoặc chữ đ) bị thay bằng '§' (ký tự ngăn, không phải chữ-số): để mã Latin ngắn (GOT, AST...)
    chỉ khớp với từ gốc không dấu, không khớp với từ tiếng Việt đã bị bỏ dấu (gót -> got)."""
    if text is None:
        return ""

    def repl(m):
        w = m.group(0)
        return "§" if "đ" in w or any(unicodedata.category(c) == "Mn" for c in unicodedata.normalize("NFD", w)) else w
    return norm(re.sub(r"[^\W_]+", repl, unicodedata.normalize("NFC", str(text)).lower()))


_LATIN_ALT = re.compile(r"(?=[a-z0-9]*[a-z])[a-z0-9]{2,4}")       # mã ngắn toàn ASCII có ít nhất một chữ cái
_LEFT = r"(?<![a-z0-9])(?<![0-9][.,])"
_RIGHT = r"(?![a-z0-9])"


def item_regex(item):
    """Một mục: các lựa chọn '|' (mỗi lựa chọn có thể là 're:...'); mục bắt đầu bằng 're:' là biểu thức thô cho cả mục."""
    item = item.strip()
    if item.startswith("re:"):
        alts = [item[3:]]
    else:
        alts = [(a.strip()[3:] if a.strip().startswith("re:") else re.escape(norm(a)).replace("\\ ", r"\s+")) for a in item.split("|") if a.strip()]
    return re.compile(_LEFT + "(?:" + "|".join(alts) + ")" + _RIGHT)


_CHAIN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)+")
CHAIN_MIN_SEGMENTS = 3          # cụm ghép bằng gạch nối từ 3 đoạn trở lên (và >= 2 đoạn có chữ) là MỘT từ: glucose-6-phosphate không phải glucose


def in_long_chain(hay, start, end):
    """Mẫu khớp [start, end) nằm TRONG một cụm ghép gạch nối dài hơn nó (>= CHAIN_MIN_SEGMENTS đoạn, >= 2 đoạn có chữ cái)."""
    if not FEATURES["cum_ghep"]:
        return False
    lo, hi = max(0, start - 60), min(len(hay), end + 60)
    for m in _CHAIN.finditer(hay, lo, hi):
        if m.start() <= start and end <= m.end() and (m.start(), m.end()) != (start, end):
            segs = m.group(0).split("-")
            if len(segs) >= CHAIN_MIN_SEGMENTS and sum(any(c.isalpha() for c in x) for x in segs) >= 2:
                return True
    return False


def negation_regex(words):
    """Phủ định đứng ngay trước mẫu: từ phủ định, tối đa MỘT từ xen giữa ('không có filter'), rồi hết phần trước mẫu."""
    alts = "|".join(re.escape(norm(w)).replace("\\ ", r"\s+") for w in sorted({w for w in words if w.strip()}, key=lambda x: -len(x)))
    return re.compile(r"(?<![a-z0-9])(?:" + alts + r")(?:[\s\-]+[a-z0-9]+)?[\s\-]*$") if alts else None


class Hay(str):
    """Tên đã norm() kèm dạng CÓ DẤU (`acc`: NFC, chữ thường) cho các lựa chọn 'acc:' (v7). Dùng như str thường; cắt/nối cho ra str thường (mất `acc`)."""
    acc = None

    def __new__(cls, text, acc=None):
        obj = super().__new__(cls, text)
        obj.acc = acc
        return obj


_ACC_LEFT, _ACC_RIGHT = r"(?<![^\W_])", r"(?![^\W_])"          # ranh giới từ cho chữ có dấu (chữ Unicode)


def acc_regex(alts):
    """Các lựa chọn 'acc:' (đã bỏ tiền tố): khớp NGUYÊN TỪ trên dạng có dấu (máu ≠ mẫu ≠ màu, vốn trùng nhau sau norm())."""
    parts = [re.escape(unicodedata.normalize("NFC", a.strip().lower())).replace("\\ ", r"\s+") for a in alts if a.strip()]
    return re.compile(_ACC_LEFT + "(?:" + "|".join(parts) + ")" + _ACC_RIGHT)


class Item:
    """Một mục mẫu. Các lựa chọn thường tìm trong tên đã bỏ dấu (norm); lựa chọn là mã Latin ngắn toàn ASCII (không thuộc `viet`) tìm trong
    norm_latin (chỉ khớp từ gốc không dấu). `viet` = None: không áp quy tắc mã Latin (bộ cấu hình tự tạo không có config/loai_hang_tu_viet.csv).
    `neg` = biểu thức phủ định (negation_regex) hoặc None: khớp nằm sau từ phủ định bị bỏ. Khớp nằm trong cụm ghép gạch nối dài (in_long_chain) bị bỏ.
    Lựa chọn 'acc:<từ>' (v7): khớp nguyên từ trên dạng CÓ DẤU của tên (text là Hay có `acc`); không có `acc` thì không khớp. Không áp phủ định/cụm ghép.
    `search(text, latin)`: latin = None thì dùng luôn text (không có thông tin dấu)."""
    __slots__ = ("rx", "rx_latin", "rx_acc", "neg")

    def __init__(self, item, viet=None, neg=None):
        item = item.strip()
        self.neg = neg
        self.rx_acc = None
        if item.startswith("re:"):
            self.rx, self.rx_latin = item_regex(item), None
            return
        plain, latin, acc = [], [], []
        for a in (x.strip() for x in item.split("|") if x.strip()):
            if a.startswith("acc:"):
                acc.append(a[4:])
                continue
            na = norm(a)
            (latin if (viet is not None and not a.startswith("re:") and _LATIN_ALT.fullmatch(na) and na not in viet) else plain).append(a)
        self.rx = item_regex("|".join(plain)) if plain else None
        self.rx_latin = item_regex("|".join(latin)) if latin else None
        self.rx_acc = acc_regex(acc) if acc else None

    def _found(self, rx, hay):
        for m in rx.finditer(hay):
            if in_long_chain(hay, m.start(), m.end()):
                continue
            if self.neg is not None and self.neg.search(hay[:m.start()]):
                continue
            return True
        return False

    def search(self, text, latin=None):
        if self.rx is not None and self._found(self.rx, text):
            return True
        if self.rx_acc is not None and getattr(text, "acc", None) is not None and self.rx_acc.search(text.acc):
            return True
        return self.rx_latin is not None and self._found(self.rx_latin, text if latin is None else latin)

    def span(self, text):
        """Vị trí [start, end) của khớp ĐẦU TIÊN hợp lệ trên tên đã norm (chỉ lựa chọn thường; lựa chọn Latin/'acc:' ở không gian chỉ số khác nên không có span). None nếu không có."""
        if self.rx is None:
            return None
        for m in self.rx.finditer(text):
            if in_long_chain(text, m.start(), m.end()):
                continue
            if self.neg is not None and self.neg.search(text[:m.start()]):
                continue
            return m.start(), m.end()
        return None


def compile_spec(spec, viet=None, neg=None):
    return [Item(x, viet, neg) for x in (spec or "").split(";") if x.strip()]


def n_items(spec):
    return len([x for x in (spec or "").split(";") if x.strip()])


class Pattern(NamedTuple):
    req: list
    exc: list

    def match(self, text, latin=None):
        return all(r.search(text, latin) for r in self.req) and not any(r.search(text, latin) for r in self.exc)

    def span(self, text):
        """Đoạn [start, end) nhỏ nhất bao các mục bắt buộc đã khớp (chỉ khi MỌI mục có span); None nếu không tính được."""
        spans = [r.span(text) for r in self.req]
        if not spans or any(s is None for s in spans):
            return None
        return min(s[0] for s in spans), max(s[1] for s in spans)


class Axis:
    def __init__(self, code, name):
        self.code, self.name = code, name
        self.values = {}            # ma_gia_tri -> {"name":..., "patterns":[Pattern]}
        self.hide = None            # giá trị KHÔNG ghi vào mã/tên loại hàng khi là giá trị mặc định (an_khi_mac_dinh = 1): giữ mã cũ, chỉ giá trị lạ mới thêm đoạn
        self.default = None         # giá trị dùng khi tên KHÔNG ghi giá trị trục (mac_dinh_khi_khong_ghi = 1, kèm bang_chung_mac_dinh)
        self.multi_default = False  # khi_nhieu_gia_tri = mac_dinh: tên nhận ra >= 2 giá trị của trục thì dùng giá trị mặc định (thuốc thử dùng chung nhiều loại mẫu)

    def match(self, text, latin=None):
        """Các giá trị của trục mà tên nhận ra. Giá trị mặc định chỉ có mặt nếu tự có mẫu (vd 'thuốc thử' của trục vai trò).
        v7, khớp cụm dài nhất: khi >= 2 giá trị cùng khớp mà cụm của một giá trị NẰM TRỌN trong cụm dài hơn của giá trị khác (Albumin trong Glycated Albumin),
        giá trị có cụm ngắn bị bỏ. Hai cụm trùng nhau hoặc chỉ giao nhau thì giữ cả hai (vẫn là nhiều giá trị)."""
        hits = [c for c, v in self.values.items() if any(p.match(text, latin) for p in v["patterns"])]
        if len(hits) < 2 or not FEATURES["khop_dai_nhat"]:
            return hits
        spans = {}
        for c in hits:
            found = [s for p in self.values[c]["patterns"] if p.match(text, latin) for s in [p.span(text)] if s is not None]
            if found:
                spans[c] = max(found, key=lambda s: s[1] - s[0])
        inside = {a for a, sa in spans.items() if any(b != a and sb[0] <= sa[0] and sa[1] <= sb[1] and sb != sa for b, sb in spans.items())}
        return [c for c in hits if c not in inside]


class Family:
    def __init__(self, row, viet=None, neg=None):
        self.code, self.name = row["ma_ho"], row["ten_ho"]
        self.req, self.exc = compile_spec(row["tu_bat_buoc"], viet, neg), compile_spec(row["tu_loai_tru"], viet, neg)
        self.domain = (row.get("linh_vuc") or "").strip()
        self.head_groups = [g.strip() for g in (row.get("nhom_dau_danh_tu") or "").split(";") if g.strip()]
        self.multi = []             # MultiRule của họ (loai_hang_nhieu_chat.csv)
        self.nreq = n_items(row["tu_bat_buoc"])
        self.group = row.get("nhom_hang", "")
        self.prio = int(row.get("uu_tien") or 20)
        self.allow_leading = (row.get("cho_phep_tu_dau_ten") or "0").strip() == "1"
        self.template = row.get("mau_ten", "")
        self.axes = {}              # ma_truc -> Axis (thứ tự khai báo)

    def detect(self, text, latin=None):
        return all(r.search(text, latin) for r in self.req) and not any(r.search(text, latin) for r in self.exc)

    def sort_key(self):
        return (self.prio, -self.nreq, self.code)


class Result(NamedTuple):
    ma_loai_hang: Optional[str]
    ten_loai_hang: Optional[str]
    nhom_hang: Optional[str]
    ma_ho: Optional[str]
    ly_do: Optional[str]        # lý do không gán: phu_kien | dau_danh_tu | khac_linh_vuc | combo | thieu_truc:<trục> | mau_thuan_truc:<trục> | nhieu_ho | khong_khop_ho
    n_ho: int                   # số họ cùng gán được
    mac_dinh: tuple = ()        # các trục (họ.trục) mà tên KHÔNG ghi giá trị và loại hàng dùng giá trị mặc định (dùng để đo luật mặc định)


def edit_within_one(a, b):
    """Levenshtein(a, b) <= 1 (một phép thêm, bớt hoặc thay ký tự)."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i + 1:] == b[i + 1:] if len(a) == len(b) else a[i:] == b[i + 1:]


class MultiRule(NamedTuple):
    ma_ho: str
    truc_chat: str              # trục chứa các chất phân tích của họ
    truc_vai_tro: str
    vai_tro: str
    hanh_dong: str              # da_thong_so | mau_thuan
    ho_dich: str
    gan: dict                   # {trục: giá trị} gán thêm cho họ đích (vd pham_vi = DA_THONG_SO)


_CODE_TOKEN = re.compile(r"^[A-Za-z][A-Za-z0-9\-]{1,6}$")


def code_list_size(name):
    """Số mã Latin ngắn trong danh sách sau dấu ':' cuối cùng ('...: ALB, Fe, TBIL, TP' -> 4); 0 nếu không phải danh sách >= 2 mã ngắn."""
    if ":" not in name:
        return 0
    tokens = [t.strip() for t in re.split(r"[,;/]", name.rsplit(":", 1)[1]) if t.strip()]
    return len(tokens) if len(tokens) >= 2 and all(_CODE_TOKEN.match(t) for t in tokens) else 0


class Catalog:
    def __init__(self, families, accessory_words, openers=(), heads=None, all_heads=frozenset(), head_groups=None, domains=None, multi_rules=(), common_words=None,
                 not_substance=None, camel_cues=(), blocked_heads=None):
        """openers: các từ/cụm mở đầu chung; heads: {ma_ho: {danh từ đầu được phép (chuỗi, nhiều từ cách nhau bằng khoảng trắng)}} (họ không có khóa thì không kiểm);
        all_heads: mọi danh từ đầu của mọi họ (nhận combo); head_groups: {nhóm: {danh từ đầu}} dùng chung (họ khai báo nhóm); domains: {lĩnh vực: [Pattern]} dấu hiệu lĩnh vực;
        common_words: tập từ CÓ DẤU phổ biến (chữ thường, NFC); None = không dung sai lỗi gõ."""
        self.not_substance = frozenset(norm(w) for w in (not_substance or ()))          # v6: từ đầu của mục KHÔNG phải tên chất; rỗng = mọi mục đều tính
        self.camel_cues = [c.strip() for c in camel_cues if c.strip()]
        self.camel_rx = [(re.compile(r"(?<=[a-z])" + re.escape(c.capitalize()) + r"(?![a-z])"), re.compile(r"(?<![A-Za-z])" + re.escape(c.capitalize()) + r"(?=[A-Z])")) for c in self.camel_cues]
        self.blocked_heads = {code: {tuple(norm(h).split()) for h in hs} for code, hs in (blocked_heads or {}).items()}
        self.common_words = frozenset(common_words) if common_words is not None else None
        self.common_by_norm = {}            # norm(từ) -> các dạng có dấu phổ biến: dạng có dấu của danh từ đầu (config chỉ ghi dạng bỏ dấu)
        for w in self.common_words or ():
            self.common_by_norm.setdefault(norm(w), set()).add(w)
        self.openers = sorted((tuple(norm(o).split()) for o in openers if o.strip()), key=lambda t: -len(t))
        self.head_groups = {g: {tuple(norm(h).split()) for h in hs} for g, hs in (head_groups or {}).items()}
        self.families = sorted(families.values(), key=Family.sort_key)
        self.heads = {}
        for fam in self.families:
            own = {tuple(norm(h).split()) for h in (heads or {}).get(fam.code, ())}
            for g in fam.head_groups:
                if g not in self.head_groups:
                    raise ValueError(f"họ {fam.code} khai báo nhóm danh từ đầu không tồn tại: {g}")
            if own or fam.head_groups:
                self.heads[fam.code] = own.union(*(self.head_groups[g] for g in fam.head_groups)) if fam.head_groups else own
        self.all_heads = frozenset(all_heads) | {h[0] for hs in self.head_groups.values() for h in hs}
        self.domains = {d: list(ps) for d, ps in (domains or {}).items()}
        words = [norm(w) for w in accessory_words if w.strip()]
        self.accessory_rx = re.compile(r"^(?:" + "|".join(re.escape(w).replace("\\ ", r"\s+") for w in words) + r")(?![a-z0-9])") if words else None
        self._by_code = {f.code: f for f in self.families}
        for rule in multi_rules:
            fam = self._by_code.get(rule.ma_ho)
            if fam is None or rule.ho_dich not in self._by_code and rule.hanh_dong == "da_thong_so":
                raise ValueError(f"luật nhiều chất khai báo cho họ không tồn tại: {rule.ma_ho} -> {rule.ho_dich}")
            fam.multi.append(rule)

    def family(self, code):
        return self._by_code[code]

    def head_positions(self, toks):
        """Mọi vị trí có thể bắt đầu DANH TỪ ĐẦU: 0 và sau mỗi từ/cụm mở đầu chung liên tiếp (mở đầu có thể lồng nhau: 'dung dịch' + 'xét nghiệm' + ...)."""
        pos, i = [0], 0
        while i < len(toks):
            for o in self.openers:
                if o and tuple(toks[i:i + len(o)]) == o and i + len(o) < len(toks):
                    i += len(o)
                    pos.append(i)
                    break
            else:
                break
        return pos

    def head_noun(self, text):
        """DANH TỪ ĐẦU của tên đã norm: từ đầu tiên sau khi bỏ các từ mở đầu chung (lặp lại, miễn còn từ phía sau). '' nếu rỗng."""
        toks = re.findall(r"[a-z0-9]+", text)
        return toks[self.head_positions(toks)[-1]] if toks else ""

    def head_allowed(self, fam_code, text, raw=None):
        """(được phép?, cách) với danh từ đầu của tên so với danh sách của họ: 'dung' (đúng một danh từ đầu, tại BẤT KỲ ranh giới mở đầu nào, kể cả cụm nhiều từ),
        'dung_sai:<từ cho phép>:<từ trong tên>' hoặc ('', '').
        Dung sai lỗi gõ (v5): chỉ khi có `raw` (tên còn dấu) VÀ danh sách từ phổ biến; từ trong tên >= 4 ký tự, KHÔNG phổ biến (từ phổ biến là từ thật), và cách một dạng CÓ DẤU
        của danh từ đầu cho phép (dạng phổ biến có cùng norm, hoặc chính danh từ đầu) không quá 1 phép sửa, so trên dạng có dấu (nhuộm ≠ nhóm, bình ≠ định)."""
        allowed = self.heads.get(fam_code)
        if not allowed:
            return True, "khong_kiem"
        toks = re.findall(r"[a-z0-9]+", text)
        positions = self.head_positions(toks) if FEATURES["ranh_gioi_mo_dau"] else [self.head_positions(toks)[-1]]
        for p in positions:
            for h in allowed:
                if tuple(toks[p:p + len(h)]) == h:
                    return True, "dung"
        if not (FEATURES["dung_sai_dau"] and raw is not None and self.common_words is not None):
            return False, ""
        acc = re.findall(r"[^\W_]+", unicodedata.normalize("NFC", str(raw)).lower())
        for p in positions:
            if p >= len(toks) or len(toks[p]) < 4 or p >= len(acc) or any(norm(acc[i]) != toks[i] for i in range(p + 1)):
                continue                       # tách từ có dấu lệch với tách từ bỏ dấu (gộp số-đơn vị...): không dung sai
            cand = acc[p]
            if len(cand) < 4 or cand in self.common_words:
                continue
            for h in sorted(allowed):
                if len(h) != 1 or len(h[0]) < 4:
                    continue
                forms = self.common_by_norm.get(h[0], set()) | {h[0]}
                if any(len(f) >= 4 and f != cand and edit_within_one(cand, f) for f in forms):
                    return True, f"dung_sai:{h[0]}:{toks[p]}"
        return False, ""

    def split_camel(self, name):
        """v6: 'TruCal' -> 'Tru Cal', 'CalSet' -> 'Cal Set' (chỉ khi từ vai trò viết hoa chữ đầu và dính CamelCase; 'Medical', 'decal', 'Calcium' giữ nguyên)."""
        if not FEATURES["tach_camel"] or not self.camel_rx:
            return name
        for after, before in self.camel_rx:
            name = after.sub(lambda m: " " + m.group(0), name)
            name = before.sub(lambda m: m.group(0) + " ", name)
        return name

    def head_blocked(self, fam_code, text):
        """v6: danh từ đầu của tên (tại bất kỳ ranh giới mở đầu nào) nằm trong danh sách họ KHÔNG nhận."""
        blocked = self.blocked_heads.get(fam_code)
        if not blocked or not FEATURES["chan_dau"]:
            return False
        toks = re.findall(r"[a-z0-9]+", text)
        return any(tuple(toks[p:p + len(h)]) == h for p in self.head_positions(toks) for h in blocked)

    _LIST_SPLIT = re.compile(r"\s*[,;/]\s*|\s+va\s+")
    _ITEM_TOKEN = re.compile(r"[a-z][a-z0-9.\-]*")

    def list_size(self, fam, rule, text):
        """v6: số chất KHÁC NHAU trong danh sách của tên vai trò hiệu chuẩn/kiểm chuẩn, theo CẤU TRÚC (không cần chất có trong từ điển).
        Danh sách = phần sau dấu ':' cuối cùng, hoặc (không có ':') phần sau từ chỉ vai trò (mẫu chữ thường của giá trị vai trò); các mục cách nhau bởi ',', ';', '/', 'và'.
        Một mục tính khi: (a) mục đầu (không có ':') chỉ lấy TỪ CUỐI (phần trước là chữ đệm: 'xét nghiệm Cholinesterase'); các mục khác có 1-3 từ; (b) không từ nào thuộc
        loai_hang_muc_khong_phai_chat.csv (mức, huyết thanh, hộp, ...: mức nồng độ, loại mẫu, bao bì không phải chất); nội dung trong ngoặc bỏ.
        Mỗi mục quy về một danh tính: giá trị của trục chất mà mục khớp (Urea và BUN cùng một chất; CRP và CRP-hs cùng một chất), không khớp thì từ gốc của mục (trước '-'). 0 nếu không có danh sách."""
        if not FEATURES["nhieu_chat_cau_truc"]:
            return 0
        colon = ":" in text
        if colon:
            seg = text.rsplit(":", 1)[1]
        else:
            seg, end = "", None
            axis = fam.axes.get(rule.truc_vai_tro)
            value = axis.values.get(rule.vai_tro) if axis else None
            for pat in (value["patterns"] if value else ()):
                for item in pat.req:
                    m = item.rx.search(text) if item.rx is not None else None
                    if m and (end is None or m.end() > end):
                        end = m.end()
            if end is not None:
                seg = text[end:]
        seg = re.sub(r"\([^)]*\)", " ", seg)
        chat_axis = fam.axes.get(rule.truc_chat)
        identities = set()
        for k, part in enumerate(self._LIST_SPLIT.split(seg)):
            toks = self._ITEM_TOKEN.findall(part)
            if not colon and k == 0:
                toks = toks[-1:]
            if not toks or len(toks) > 3 or any(t in self.not_substance for t in toks) or len(toks[-1]) < 2:
                continue
            ident = None
            if chat_axis is not None:
                hit = chat_axis.match(" ".join(toks))
                if hit:
                    ident = hit[0]
            identities.add(ident or re.split(r"[-.]", toks[-1] if (not colon and k == 0) else toks[0])[0])
        return len(identities)

    @staticmethod
    def _split_plus(text):
        """Tách tên theo dấu '+' nằm NGOÀI ngoặc (trong ngoặc: ghi chú, công thức hoặc thành phần của một sản phẩm, vd 'D(+)-glucose', '(que + kim)')."""
        parts, depth, cur = [], 0, []
        for ch in text:
            if ch in "([":
                depth += 1
            elif ch in ")]":
                depth = max(0, depth - 1)
            if ch == "+" and depth == 0:
                parts.append("".join(cur))
                cur = []
            else:
                cur.append(ch)
        parts.append("".join(cur))
        return [p for p in parts if re.search(r"[a-z0-9]", p)]

    def is_combo(self, text):
        """Tên gồm từ 2 vế trở lên nối bằng '+' (ngoài ngoặc), mỗi vế bắt đầu bằng danh từ đầu (>= 2 chữ cái) của một họ nào đó: nhiều sản phẩm trong một dòng."""
        parts = self._split_plus(text)
        return len(parts) >= 2 and all(len(re.findall(r"[a-z]", h)) >= 2 and h in self.all_heads for h in (self.head_noun(p) for p in parts))

    def detected_domains(self, text, latin):
        return {d for d, pats in self.domains.items() if any(p.match(text, latin) for p in pats)}

    def classify(self, name):
        """Gán loại hàng cho một tên sản phẩm (nên là tên hiển thị đã làm sạch)."""
        name = strip_list_label(name or "") if FEATURES["nhan_danh_sach"] else (name or "")
        name = self.split_camel(name)
        text, latin = Hay(norm(name), unicodedata.normalize("NFC", name).lower()), norm_latin(name)
        lead = re.sub(r"^[^a-z0-9]+", "", text)
        accessory = bool(self.accessory_rx and self.accessory_rx.match(lead))
        resolved, axis_reason, acc_reason, detected = [], None, None, False
        signals = self.detected_domains(text, latin) if self.domains else set()
        for fam in self.families:
            if not fam.detect(text, latin):
                continue
            detected = True
            if accessory and not fam.allow_leading:
                acc_reason = acc_reason or "phu_kien"
                continue
            if fam.code in self.heads and not self.head_allowed(fam.code, text, name)[0]:
                acc_reason = acc_reason or "dau_danh_tu"
                continue
            if self.head_blocked(fam.code, text):
                acc_reason = acc_reason or "dau_danh_tu"
                continue
            if fam.domain and fam.domain != "vat_tu_chung" and (signals - {fam.domain}):
                acc_reason = acc_reason or "khac_linh_vuc"
                continue
            matches = [(axis, axis.match(text, latin)) for axis in fam.axes.values()]
            signal = bool(fam.req) or any(m for _, m in matches)      # họ không có tu_bat_buoc chỉ "có tín hiệu" khi một trục nhận ra giá trị
            by_axis = {axis.code: m for axis, m in matches}
            multi = self._multi(fam, by_axis, name, text)
            if multi is not None:
                kind, payload = multi
                if kind == "mau_thuan":
                    if signal:
                        axis_reason = axis_reason or payload
                    continue
                target, vals = payload
                if target.domain and target.domain != "vat_tu_chung" and (signals - {target.domain}):
                    acc_reason = acc_reason or "khac_linh_vuc"
                    continue
                resolved.append((target, vals, ()))
                continue
            vals, why, used_default = [], None, []
            for axis, m in matches:
                if len(m) > 1:
                    if axis.multi_default and axis.default:                    # nhiều loại mẫu trong một tên = thuốc thử dùng chung: giá trị mặc định
                        vals.append((axis, axis.default))
                        used_default.append(f"{fam.code}.{axis.code}")
                        continue
                    why = f"mau_thuan_truc:{fam.code}.{axis.code}"
                    break
                if m:
                    vals.append((axis, m[0]))
                elif axis.default:
                    vals.append((axis, axis.default))
                    used_default.append(f"{fam.code}.{axis.code}")
                else:
                    why = f"thieu_truc:{fam.code}.{axis.code}"
                    break
            if why:
                if signal:
                    axis_reason = axis_reason or why
                continue
            resolved.append((fam, vals, tuple(used_default)))
        resolved.sort(key=lambda r: r[0].sort_key())
        if detected and self.is_combo(text):                    # combo được nhận ra trước các lý do khác (kể cả khi danh từ đầu của vế đầu đã bị họ loại)
            return Result(None, None, None, None, "combo", len(resolved))
        if not resolved:
            return Result(None, None, None, None, axis_reason or acc_reason or "khong_khop_ho", 0)
        best = resolved[0][0].prio
        top = [(f, v, d) for f, v, d in resolved if f.prio == best]
        codes = {self.code_of(f, v) for f, v, _ in top}
        if len(codes) > 1:
            return Result(None, None, None, None, "nhieu_ho", len(resolved))
        fam, vals, used_default = top[0]
        return Result(self.code_of(fam, vals), self.name_of(fam, vals), fam.group, fam.code, None, len(resolved), used_default)

    def _multi(self, fam, by_axis, name, text=None):
        """Tên có >= 2 chất phân tích (>= 2 giá trị của trục chất, hoặc danh sách >= 2 mã Latin ngắn sau dấu ':'): theo vai trò -> chuyển họ đa thông số hoặc mâu thuẫn trục.
        Trả (loai, dữ liệu) hoặc None khi không áp dụng."""
        for rule in fam.multi:
            n = max(len(by_axis.get(rule.truc_chat, ())), code_list_size(name))
            if n < 2 and rule.hanh_dong == "da_thong_so" and text is not None:
                n = self.list_size(fam, rule, text)                       # v6: danh sách theo CẤU TRÚC (chỉ để chuyển sang họ đa thông số)
            if n < 2:
                continue
            role_axis = fam.axes[rule.truc_vai_tro]
            roles = by_axis.get(rule.truc_vai_tro, ())
            role = roles[0] if len(roles) == 1 else (role_axis.default if not roles else None)
            if role != rule.vai_tro:
                continue
            if rule.hanh_dong == "mau_thuan":
                return "mau_thuan", f"mau_thuan_truc:{fam.code}.{rule.truc_chat}"
            target = self._by_code[rule.ho_dich]
            vals = []
            for axis in target.axes.values():
                if axis.code == rule.truc_vai_tro and role in axis.values:
                    vals.append((axis, role))
                elif axis.code in rule.gan:
                    vals.append((axis, rule.gan[axis.code]))
                else:
                    return None
            return "chuyen", (target, vals)
        return None

    @staticmethod
    def code_of(fam, vals):
        return ".".join([fam.code] + [v for a, v in vals if v != a.hide])

    @staticmethod
    def name_of(fam, vals):
        names = {a.code: ("" if v == a.hide else a.values[v]["name"]) for a, v in vals}
        if fam.template:
            try:
                return re.sub(r"\s+", " ", fam.template.format(**names)).strip()
            except KeyError:
                pass
        return " ".join([fam.name] + [n for n in names.values() if n]).strip()


def _read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def load_catalog(rules_path, axes_path, accessory_path, openers_path=None, heads_path=None, viet_path=None,
                 neg_path=None, groups_path=None, domain_path=None, multi_path=None, common_path=None,
                 not_substance_path=None, camel_path=None, blocked_heads_path=None):
    viet = frozenset(norm(r["tu"]) for r in _read_csv(viet_path)) if viet_path else None          # None = không áp quy tắc mã Latin
    neg = negation_regex([r["tu_phu_dinh"] for r in _read_csv(neg_path)]) if neg_path else None    # None = không áp phủ định
    openers = [r["tu_mo_dau"] for r in _read_csv(openers_path)] if openers_path else []
    heads, all_heads = {}, set()
    for r in (_read_csv(heads_path) if heads_path else []):
        h = norm(r["dau_danh_tu"])
        if (r.get("cho_phep") or "").strip() == "1":
            heads.setdefault(r["ma_ho"], set()).add(h)
        if int(r.get("so_san_pham") or 0) >= COMBO_MIN_PRODUCTS:
            all_heads.add(h)
    head_groups = {}
    for r in (_read_csv(groups_path) if groups_path else []):
        head_groups.setdefault(r["nhom"], set()).add(norm(r["dau_danh_tu"]))
    domains = {}
    for r in (_read_csv(domain_path) if domain_path else []):
        domains.setdefault(r["linh_vuc"], []).append(Pattern(compile_spec(r["dau_hieu"], viet, neg), []))
    families = {}
    for row in _read_csv(rules_path):
        if row["ma_ho"] in families:
            raise ValueError(f"họ trùng mã: {row['ma_ho']}")
        families[row["ma_ho"]] = Family(row, viet, neg)
    for row in _read_csv(axes_path):
        fam = families.get(row["ma_ho"])
        if fam is None:
            raise ValueError(f"trục khai báo cho họ không tồn tại: {row['ma_ho']}")
        axis = fam.axes.setdefault(row["ma_truc"], Axis(row["ma_truc"], row["ten_truc"]))
        val = axis.values.setdefault(row["ma_gia_tri"], {"name": row["ten_gia_tri"], "patterns": [], "former_default": False})
        flag = (row.get("mac_dinh_khi_khong_ghi") if "mac_dinh_khi_khong_ghi" in row else row.get("mac_dinh") or "0")
        evidence = (row.get("bang_chung_mac_dinh") or "").strip()
        if (row.get("an_khi_mac_dinh") or "0").strip() == "1":
            axis.hide = row["ma_gia_tri"]
        if (row.get("khi_nhieu_gia_tri") or "").strip():
            if row["khi_nhieu_gia_tri"].strip() != "mac_dinh":
                raise ValueError(f"{row['ma_ho']}.{row['ma_truc']}: khi_nhieu_gia_tri chỉ nhận 'mac_dinh'")
            axis.multi_default = True
        if (flag or "0").strip() == "1":
            if not evidence and "mac_dinh_khi_khong_ghi" in row:
                raise ValueError(f"giá trị mặc định {row['ma_ho']}.{row['ma_truc']}.{row['ma_gia_tri']} thiếu bang_chung_mac_dinh")
            if axis.default not in (None, row["ma_gia_tri"]):
                raise ValueError(f"trục {row['ma_ho']}.{row['ma_truc']} có hai giá trị mặc định")
            axis.default = row["ma_gia_tri"]
        elif evidence:
            val["former_default"] = True            # từng là mặc định nhưng không đạt luật P75/P25: tên không ghi giá trị thì KHÔNG gán
        if (row["mau_nhan_dien"] or "").strip():
            val["patterns"].append(Pattern(compile_spec(row["mau_nhan_dien"], viet, neg), compile_spec(row["mau_loai_tru"], viet, neg)))
    words = [r["tu_dau_ten"] for r in _read_csv(accessory_path)]
    if groups_path is None:                    # không nạp nhóm danh từ đầu dùng chung (script đo): bỏ khai báo nhóm của họ
        for fam in families.values():
            fam.head_groups = []
    for code in heads:
        if code not in families:
            raise ValueError(f"danh từ đầu khai báo cho họ không tồn tại: {code}")
    for fam in families.values():
        for axis in fam.axes.values():
            for code, v in axis.values.items():
                if code != axis.default and not v["patterns"] and not v["former_default"]:
                    raise ValueError(f"giá trị {fam.code}.{axis.code}.{code} không có mẫu nhận diện")
    multi_rules = []
    for r in (_read_csv(multi_path) if multi_path else []):
        gan = dict(x.split("=", 1) for x in (r.get("gan_truc_dich") or "").split(";") if x.strip())
        multi_rules.append(MultiRule(r["ma_ho"], r["truc_chat"], r["truc_vai_tro"], r["vai_tro"], r["hanh_dong"], r.get("ho_dich", ""), gan))
    for fam in families.values():
        for axis in fam.axes.values():
            if axis.multi_default and not axis.default:
                raise ValueError(f"trục {fam.code}.{axis.code} có khi_nhieu_gia_tri = mac_dinh nhưng không có giá trị mặc định")
    common = {unicodedata.normalize("NFC", r["tu"]).lower() for r in _read_csv(common_path)} if common_path else None
    not_substance = [r["tu"] for r in _read_csv(not_substance_path)] if not_substance_path and Path(not_substance_path).exists() else None
    camel = [r["tu_vai_tro"] for r in _read_csv(camel_path)] if camel_path and Path(camel_path).exists() else ()
    blocked = {}
    for r in (_read_csv(blocked_heads_path) if blocked_heads_path and Path(blocked_heads_path).exists() else []):
        if r["ma_ho"] not in families:
            raise ValueError(f"danh từ đầu bị chặn khai báo cho họ không tồn tại: {r['ma_ho']}")
        blocked.setdefault(r["ma_ho"], set()).add(r["dau_danh_tu"])
    return Catalog(families, words, openers, heads, all_heads, head_groups, domains, multi_rules, common, not_substance, camel, blocked)


COMBO_MIN_PRODUCTS = 3          # danh từ đầu phải có >= 3 sản phẩm trong dữ liệu mới được dùng để nhận ra vế của combo


def default_catalog(root):
    cfg = Path(root) / "config"
    return load_catalog(cfg / "loai_hang_rules.csv", cfg / "loai_hang_truc.csv", cfg / "loai_hang_phu_kien.csv",
                        cfg / "loai_hang_tu_mo_dau.csv", cfg / "loai_hang_dau_danh_tu.csv", cfg / "loai_hang_tu_viet.csv",
                        cfg / "loai_hang_phu_dinh.csv", cfg / "loai_hang_nhom_dau_danh_tu.csv", cfg / "loai_hang_linh_vuc.csv", cfg / "loai_hang_nhieu_chat.csv",
                        cfg / "loai_hang_tu_pho_bien.csv", cfg / "loai_hang_muc_khong_phai_chat.csv", cfg / "loai_hang_tach_camel.csv",
                        cfg / "loai_hang_dau_danh_tu_chan.csv")
