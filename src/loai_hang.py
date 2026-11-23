"""Loại hàng = HỌ HÀNG + TRỤC THUỘC TÍNH (quyết định 23/11, Phú Thanh). Bộ máy dùng chung cho gold_load, công cụ rà danh mục và các script đo.

Cấu hình (sửa ở config/, KHÔNG viết ngoại lệ trong code; thêm biến thể = thêm dòng):
  config/loai_hang_rules.csv    HỌ: ma_ho, ten_ho, tu_bat_buoc, tu_loai_tru, nhom_hang, uu_tien, cho_phep_tu_dau_ten, mau_ten, nguon, ghi_chu, duyet
  config/loai_hang_truc.csv     TRỤC và GIÁ TRỊ của từng họ: ma_ho, ma_truc, ten_truc, ma_gia_tri, ten_gia_tri, mau_nhan_dien, mau_loai_tru, mac_dinh, ghi_chu
                                (một giá trị có thể có nhiều dòng = nhận diện bằng MỘT TRONG các dòng; mac_dinh=1: giá trị dùng khi không nhận ra giá trị nào khác)
  config/loai_hang_phu_kien.csv các từ chỉ bộ phận/phụ kiện/máy; tên BẮT ĐẦU bằng các từ này không khớp họ của sản phẩm chính
                                (trừ họ có cho_phep_tu_dau_ten = 1, vd chính phụ kiện đó là mặt hàng)
Mẫu nhận diện (tu_bat_buoc, mau_nhan_dien): các mục cách nhau ';' (TẤT CẢ phải có); mỗi mục có thể có lựa chọn '|' (chỉ cần một). tu_loai_tru,
mau_loai_tru: các mục như vậy, CÓ MỘT là loại. Khớp trên tên đã bỏ dấu/chữ thường (norm), theo ranh giới chữ-số (5ml không khớp 15ml hay 0,5ml).
Mục 're:<biểu thức>' là biểu thức chính quy thô (không được chứa ';').

Quy tắc gán (classify): bỏ họ nếu tên bắt đầu bằng từ phụ kiện (danh từ chính); họ khớp khi mọi mục tu_bat_buoc đúng và không có tu_loai_tru;
mỗi trục của họ phải nhận ra ĐÚNG MỘT giá trị (hoặc dùng giá trị mặc định); thiếu hoặc mâu thuẫn -> không gán. Nhiều họ cùng gán được:
họ có uu_tien nhỏ hơn thắng; cùng uu_tien mà khác loại hàng -> mơ hồ -> không gán. Khi không chắc thì không gộp.
Loại hàng = (họ, giá trị từng trục); ĐƠN VỊ GỐC không nằm trong loại hàng: thống kê giá luôn tách theo (loại hàng, đơn vị gốc), không trộn đơn vị.
"""
import csv
import re
import unicodedata
from pathlib import Path
from typing import NamedTuple, Optional

_DEC = str.maketrans({"đ": "d", "Đ": "d", "µ": "u", "μ": "u"})
_UNITS = r"(ml|ul|l|mm|cm|g|mg|kg|ug|mcl|cc|gauge|inch|in|fr|ch|f)(?![a-z])"


def norm(text):
    """Chữ thường, bỏ dấu tiếng Việt, µ/μ -> u, bỏ khoảng trắng giữa số và đơn vị đo (10 ml -> 10ml, 5 µL -> 5ul), gọn khoảng trắng."""
    if text is None:
        return ""
    t = unicodedata.normalize("NFD", str(text).lower().translate(_DEC))
    t = "".join(ch for ch in t if unicodedata.category(ch) != "Mn")
    t = re.sub(r"(?<=\d)\s+(?=" + _UNITS + ")", "", t)
    t = re.sub(r"[\t\r\n]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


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


def compile_spec(spec):
    return [item_regex(x) for x in (spec or "").split(";") if x.strip()]


def n_items(spec):
    return len([x for x in (spec or "").split(";") if x.strip()])


class Pattern(NamedTuple):
    req: list
    exc: list

    def match(self, text):
        return all(r.search(text) for r in self.req) and not any(r.search(text) for r in self.exc)


class Axis:
    def __init__(self, code, name):
        self.code, self.name = code, name
        self.values = {}            # ma_gia_tri -> {"name":..., "patterns":[Pattern]}
        self.default = None

    def match(self, text):
        return [c for c, v in self.values.items() if c != self.default and any(p.match(text) for p in v["patterns"])]


class Family:
    def __init__(self, row):
        self.code, self.name = row["ma_ho"], row["ten_ho"]
        self.req, self.exc = compile_spec(row["tu_bat_buoc"]), compile_spec(row["tu_loai_tru"])
        self.nreq = n_items(row["tu_bat_buoc"])
        self.group = row.get("nhom_hang", "")
        self.prio = int(row.get("uu_tien") or 20)
        self.allow_leading = (row.get("cho_phep_tu_dau_ten") or "0").strip() == "1"
        self.template = row.get("mau_ten", "")
        self.axes = {}              # ma_truc -> Axis (thứ tự khai báo)

    def detect(self, text):
        return all(r.search(text) for r in self.req) and not any(r.search(text) for r in self.exc)

    def sort_key(self):
        return (self.prio, -self.nreq, self.code)


class Result(NamedTuple):
    ma_loai_hang: Optional[str]
    ten_loai_hang: Optional[str]
    nhom_hang: Optional[str]
    ma_ho: Optional[str]
    ly_do: Optional[str]        # lý do không gán: phu_kien | thieu_truc:<trục> | mau_thuan_truc:<trục> | nhieu_ho | khong_khop_ho
    n_ho: int                   # số họ cùng gán được


class Catalog:
    def __init__(self, families, accessory_words):
        self.families = sorted(families.values(), key=Family.sort_key)
        words = [norm(w) for w in accessory_words if w.strip()]
        self.accessory_rx = re.compile(r"^(?:" + "|".join(re.escape(w).replace("\\ ", r"\s+") for w in words) + r")(?![a-z0-9])") if words else None
        self._by_code = {f.code: f for f in self.families}

    def family(self, code):
        return self._by_code[code]

    def classify(self, name):
        """Gán loại hàng cho một tên sản phẩm (nên là tên hiển thị đã làm sạch)."""
        text = norm(name)
        lead = re.sub(r"^[^a-z0-9]+", "", text)
        accessory = bool(self.accessory_rx and self.accessory_rx.match(lead))
        resolved, axis_reason, acc_reason = [], None, None
        for fam in self.families:
            if not fam.detect(text):
                continue
            if accessory and not fam.allow_leading:
                acc_reason = acc_reason or "phu_kien"
                continue
            matches = [(axis, axis.match(text)) for axis in fam.axes.values()]
            signal = bool(fam.req) or any(m for _, m in matches)      # họ không có tu_bat_buoc chỉ "có tín hiệu" khi một trục nhận ra giá trị
            vals, why = [], None
            for axis, m in matches:
                if len(m) > 1:
                    why = f"mau_thuan_truc:{fam.code}.{axis.code}"
                    break
                if m:
                    vals.append((axis, m[0]))
                elif axis.default:
                    vals.append((axis, axis.default))
                else:
                    why = f"thieu_truc:{fam.code}.{axis.code}"
                    break
            if why:
                if signal:
                    axis_reason = axis_reason or why
                continue
            resolved.append((fam, vals))
        if not resolved:
            return Result(None, None, None, None, axis_reason or acc_reason or "khong_khop_ho", 0)
        best = resolved[0][0].prio
        top = [(f, v) for f, v in resolved if f.prio == best]
        codes = {self.code_of(f, v) for f, v in top}
        if len(codes) > 1:
            return Result(None, None, None, None, "nhieu_ho", len(resolved))
        fam, vals = top[0]
        return Result(self.code_of(fam, vals), self.name_of(fam, vals), fam.group, fam.code, None, len(resolved))

    @staticmethod
    def code_of(fam, vals):
        return ".".join([fam.code] + [v for _, v in vals])

    @staticmethod
    def name_of(fam, vals):
        names = {a.code: a.values[v]["name"] for a, v in vals}
        if fam.template:
            try:
                return fam.template.format(**names).strip()
            except KeyError:
                pass
        return " ".join([fam.name] + list(names.values())).strip()


def load_catalog(rules_path, axes_path, accessory_path):
    families = {}
    with open(rules_path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row["ma_ho"] in families:
                raise ValueError(f"họ trùng mã: {row['ma_ho']}")
            families[row["ma_ho"]] = Family(row)
    with open(axes_path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            fam = families.get(row["ma_ho"])
            if fam is None:
                raise ValueError(f"trục khai báo cho họ không tồn tại: {row['ma_ho']}")
            axis = fam.axes.setdefault(row["ma_truc"], Axis(row["ma_truc"], row["ten_truc"]))
            val = axis.values.setdefault(row["ma_gia_tri"], {"name": row["ten_gia_tri"], "patterns": []})
            if (row.get("mac_dinh") or "0").strip() == "1":
                if axis.default not in (None, row["ma_gia_tri"]):
                    raise ValueError(f"trục {row['ma_ho']}.{row['ma_truc']} có hai giá trị mặc định")
                axis.default = row["ma_gia_tri"]
            elif (row["mau_nhan_dien"] or "").strip():
                val["patterns"].append(Pattern(compile_spec(row["mau_nhan_dien"]), compile_spec(row["mau_loai_tru"])))
    with open(accessory_path, encoding="utf-8-sig", newline="") as f:
        words = [r["tu_dau_ten"] for r in csv.DictReader(f)]
    for fam in families.values():
        for axis in fam.axes.values():
            for code, v in axis.values.items():
                if code != axis.default and not v["patterns"]:
                    raise ValueError(f"giá trị {fam.code}.{axis.code}.{code} không có mẫu nhận diện")
    return Catalog(families, words)


def default_catalog(root):
    cfg = Path(root) / "config"
    return load_catalog(cfg / "loai_hang_rules.csv", cfg / "loai_hang_truc.csv", cfg / "loai_hang_phu_kien.csv")
