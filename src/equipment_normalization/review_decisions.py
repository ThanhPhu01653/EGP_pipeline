"""Bảng quyết định duyệt theo NỘI DUNG: config/review_decisions.csv.

Mọi quyết định của chủ dự án mà trước đây nằm trong code hoặc khóa theo vị trí (rank) nay là một dòng của bảng này, khóa bằng GIÁ TRỊ (key hãng, tên nhóm, mã tỉnh...).
Code chỉ ĐỌC bảng; thêm/sửa quyết định = thêm/sửa một dòng, kèm lý do và người duyệt.

Cột: loai, gia_tri_a, gia_tri_b, quyet_dinh, ly_do, bang_chung, nguoi_duyet, ngay.

loai (mỗi loại có quyet_dinh hợp lệ riêng, kiểm khi nạp):
  alias_cap       cặp key hãng ứng viên đã duyệt (a, b): gop | khong_gop | da_xoa. Dùng để SINH cụm (reports/identity_profile/union_find_aliases.py).
  alias_cau_noi   cầu nối do chủ dự án chỉ định (a, b): gop.
  alias_cum       alias a -> b sinh từ cụm của các dòng alias_cap/alias_cau_noi (Silver áp trực tiếp): gop.
  alias_don       alias a -> b duyệt riêng lẻ (viết tắt, lỗi gõ...): gop.
  ten_tran        key hãng là TÊN TRẦN (a), không được làm bí danh/cầu nối: khong_lam_alias.
  hs_ngoai_le_n09 nhóm hàng (a) mà khi tên chứa từ khóa N09 thì đổi sang N09 dù HS cho nhóm khác: ap_dung.
  hs_ngoai_le_n01 nhóm hàng (a) mà khi tên chứa cụm (b) thì đổi sang N01: ap_dung. Dòng có b trống = nhóm; dòng có b = cụm.
  tinh_ghi_de     mã tỉnh nguồn (a) -> tên tỉnh mới (b): ap_dung.
"""
import csv
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

DECISIONS_PATH = Path(__file__).resolve().parents[2] / "config" / "review_decisions.csv"
COLUMNS = ["loai", "gia_tri_a", "gia_tri_b", "quyet_dinh", "ly_do", "bang_chung", "nguoi_duyet", "ngay"]
VALID = {
    "alias_cap": {"gop", "khong_gop", "da_xoa"},
    "alias_cau_noi": {"gop"},
    "alias_cum": {"gop"},
    "alias_don": {"gop"},
    "ten_tran": {"khong_lam_alias"},
    "hs_ngoai_le_n09": {"ap_dung"},
    "hs_ngoai_le_n01": {"ap_dung"},
    "tinh_ghi_de": {"ap_dung"},
}
NEEDS_B = {"alias_cap", "alias_cau_noi", "alias_cum", "alias_don", "tinh_ghi_de"}
ALIAS_TYPES = ("alias_cum", "alias_don")


def load_decisions(path=None):
    """Đọc và kiểm bảng; trả danh sách dict (giữ thứ tự file). Lỗi cấu trúc -> ValueError (dừng sớm, không đoán)."""
    path = Path(path) if path else DECISIONS_PATH
    if not path.exists():
        raise FileNotFoundError(f"Thiếu bảng quyết định: {path}")
    with open(path, encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != COLUMNS:
            raise ValueError(f"{path.name}: cột phải đúng {COLUMNS}, đang là {reader.fieldnames}")
        rows = [{k: (v or "").strip() for k, v in row.items()} for row in reader]
    seen = {}
    for number, row in enumerate(rows, start=2):
        loai = row["loai"]
        if loai not in VALID:
            raise ValueError(f"{path.name} dòng {number}: loai '{loai}' không hợp lệ (cho phép: {sorted(VALID)})")
        if row["quyet_dinh"] not in VALID[loai]:
            raise ValueError(f"{path.name} dòng {number}: quyet_dinh '{row['quyet_dinh']}' không hợp lệ cho {loai} (cho phép: {sorted(VALID[loai])})")
        if not row["gia_tri_a"] or (loai in NEEDS_B and not row["gia_tri_b"]):
            raise ValueError(f"{path.name} dòng {number}: thiếu gia_tri_a/gia_tri_b cho {loai}")
        if not row["ly_do"] or not row["nguoi_duyet"]:
            raise ValueError(f"{path.name} dòng {number}: mọi quyết định phải có ly_do và nguoi_duyet")
        key = (loai, row["gia_tri_a"], row["gia_tri_b"])
        if key in seen:
            raise ValueError(f"{path.name} dòng {number}: trùng quyết định {key} (dòng {seen[key]})")
        seen[key] = number
    return rows


def rows_of(rows, *loai):
    return [row for row in rows if row["loai"] in loai]


def alias_rows(rows):
    """Các dòng alias Silver áp trực tiếp (alias_cum + alias_don)."""
    return rows_of(rows, *ALIAS_TYPES)


def merge_aliases(json_aliases, rows):
    """Alias hãng = alias trong manufacturer_aliases.json + alias trong bảng quyết định. Nguồn trùng khác đích, hoặc dây chuyền (đích lại là nguồn) -> ValueError."""
    merged = dict(json_aliases)
    for row in alias_rows(rows):
        source, target = row["gia_tri_a"], row["gia_tri_b"]
        if source == target:
            raise ValueError(f"alias {source!r} trỏ về chính nó")
        if source in merged and merged[source] != target:
            raise ValueError(f"alias {source!r}: bảng quyết định ghi -> {target!r} nhưng manufacturer_aliases.json ghi -> {merged[source]!r}")
        merged[source] = target
    chains = sorted(source for source, target in merged.items() if target in merged)
    if chains:
        raise ValueError(f"alias dây chuyền (đích lại là nguồn): {chains[:5]}")
    return merged


def fixed_generic_names(rows):
    return frozenset(row["gia_tri_a"] for row in rows_of(rows, "ten_tran"))


def hs_overrides(rows):
    """-> (nhóm áp ngoại lệ N09, nhóm áp ngoại lệ N01, danh sách cụm N01)."""
    n09 = {row["gia_tri_a"] for row in rows_of(rows, "hs_ngoai_le_n09")}
    n01_groups = {row["gia_tri_a"] for row in rows_of(rows, "hs_ngoai_le_n01") if not row["gia_tri_b"]}
    n01_phrases = [row["gia_tri_b"] for row in rows_of(rows, "hs_ngoai_le_n01") if row["gia_tri_b"]]
    return n09, n01_groups, n01_phrases


def province_overrides(rows):
    """-> danh sách (mã nguồn, tên tỉnh mới, căn cứ, ngày duyệt)."""
    return [(row["gia_tri_a"], row["gia_tri_b"], row["bang_chung"] or row["ly_do"], row["ngay"]) for row in rows_of(rows, "tinh_ghi_de")]


def clusters_from_decisions(rows):
    """Dựng cụm bằng Union-Find CHỈ từ alias_cap/alias_cau_noi có quyet_dinh = gop (không dùng rank). -> danh sách frozenset(key)."""
    parent = {}

    def find(x):
        parent.setdefault(x, x)
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for row in rows_of(rows, "alias_cap", "alias_cau_noi"):
        a, b = row["gia_tri_a"], row["gia_tri_b"]
        if row["quyet_dinh"] == "gop" and a != b:
            ra, rb = find(a), find(b)
            if ra != rb:
                parent[rb] = ra
    groups = {}
    for key in list(parent):
        groups.setdefault(find(key), set()).add(key)
    return [frozenset(members) for members in groups.values() if len(members) > 1]
