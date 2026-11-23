"""Đề xuất trục/họ mới của loại hàng v3 (mục 5 task v3): CHỈ ĐỀ XUẤT, không áp vào config. Với mỗi đề xuất ghi tỷ số P75/P25 TRƯỚC (cả cặp loại hàng-đơn vị) và SAU khi tách theo
mẫu đề xuất (từng giá trị + gộp có trọng số dòng), kèm mẫu nhận diện để chủ dự án duyệt từng dòng. DIEN-CHAM: xuất trung vị theo từng sản phẩm, không kết luận.
Nhãn mẫu là mẫu tên tự soạn từ khảo sát tên (v3_explore_axes.py), chưa duyệt. Ghi de_xuat_truc_v3.csv và dien_cham_trung_vi_theo_san_pham.csv.
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/de_xuat_truc_v3.py"""
import csv
import math
import re

from common import *

con = connect(read_only=True)


def quant(v, p):
    v = sorted(v)
    i = (len(v) - 1) * p
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return v[lo] + (v[hi] - v[lo]) * (i - lo)


def load(like, unit):
    return con.execute("""select f.comparison_key, p3.ten_hien_thi, f.price_per_base_unit::double
                          from fact f join assign3 a using(comparison_key) join prod3 p3 using(comparison_key)
                          where a.ma_loai_hang like ? and f.base_unit = ? and f.price_flag = 'none' and f.price_per_base_unit > 0""", [like, unit]).fetchall()


def vol_group(text):
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*ml", text)
    if not m:
        return "khong_ro_dung_tich"
    v = float(m.group(1).replace(",", "."))
    return f"{v:g}ml"


# (id, họ/loại hàng (LIKE), đơn vị, trục đề xuất, {giá trị: (mẫu nhận diện đề xuất, hàm nhận)}, ghi chú)
def rx(p):
    return lambda t: re.search(p, t) is not None


PROPOSALS = [
    ("DX1", "HH.RUA", "ml", "loai_rua", [
        ("DINH_KY_DAM_DAC", "dinh ky|dam dac|kiem|hypochlorite|probe cleanser|kim hut|ong hut|buong do|protein|rua sau|manh", rx(r"dinh ky|dam dac|kiem|hypochlorite|probe cleanser|kim hut|ong hut|buong do|protein|rua sau|manh")),
        ("THUONG_XUYEN", "thuong xuyen|rinse|rua thuong", rx(r"thuong xuyen|rinse|rua thuong")),
    ], "Họ HH hiện chỉ có trục vai trò (rửa/pha loãng/ly giải): rửa thường xuyên (rinse) khác rửa định kỳ/đậm đặc/kiềm. Tên không nêu loại -> 'khong_ro'."),
    ("DX2", "LAM-KINH", "cái", "loai_lam", [
        ("TICH_DIEN_HOA_MO", "tich dien|hoa mo|mien dich|h&e|nhuom|may keo lam|tu dong|hydrophilic|slides", rx(r"tich dien|hoa mo|mien dich|h&e|nhuom|may keo lam|tu dong|hydrophilic|slides")),
    ], "Lam kính thường (≈ 220-320 đ/cái) khác lam tích điện/hóa mô miễn dịch (≈ 6.000-27.000 đ/cái). Giá trị mặc định = thường."),
    ("DX3", "ONG-LYTAM", "cái", "dung_tich", [
        ("(theo ml trong tên)", "re:(\\d+[.,]?\\d*)\\s*ml", None),
    ], "Ống ly tâm không phân dung tích (1,5/15/50 ml). Đề xuất trục dung_tich theo số ml trong tên; tên không ghi ml -> khong_ro."),
    ("DX4", "KIM-LUON.%", "cái", "an_toan", [
        ("AN_TOAN", "an toan|safety|bao ve kim|cong thuoc|ptfe|cong tiem", rx(r"an toan|safety|bao ve kim|cong thuoc|ptfe|cong tiem")),
    ], "Kim luồn an toàn (có bảo vệ đầu kim/cổng thuốc) đắt hơn loại thường; áp cho mọi khẩu độ (KIM-LUON.*), đo trên 24G + tất cả."),
    ("DX5", "MASK%", "bộ", "khong_xam_nhap", [
        ("KHONG_XAM_NHAP", "khong xam nhap|cpap|bipap|niv|non-invasive|noninvasive", rx(r"khong xam nhap|cpap|bipap|niv|non invasive|noninvasive|non-invasive")),
    ], "Mask thở không xâm nhập (CPAP/BiPAP) là thiết bị khác mask oxy. Mẫu 'niv' là Latin ngắn: chỉ khớp từ không dấu."),
    ("DX6", "HH.PHA_LOANG", "ml", "ho_hang (tách họ, không phải trục)", [
        ("NGAN_HANG_MAU_LISS", "luc ion yeu|liss|dinh nhom|nhom mau|rhesus|benh nhan", rx(r"luc ion yeu|liss|dinh nhom|nhom mau|rhesus|benh nhan")),
        ("HONG_CAU_LUOI", "hong cau luoi|reticulocyte", rx(r"hong cau luoi|reticulocyte")),
    ], "HH.PHA_LOANG đang lẫn dịch pha loãng hồng cầu của ngân hàng máu (LISS, định nhóm máu) và dịch đo hồng cầu lưới (≈ 2.400-20.000 đ/ml) với dịch pha loãng mẫu huyết học (≈ 40-230 đ/ml). Đề xuất loại khỏi HH (họ riêng cho ngân hàng máu) và trục cho hồng cầu lưới."),
]


def classify(text, values):
    t = norm(text)
    for code, _pat, fn in values:
        if fn and fn(t):
            return code
    return "KHONG_RO_hoac_THUONG"


out = []
for pid, like, unit, axis, values, note in PROPOSALS:
    rows = load(like, unit)
    if not rows:
        out.append((pid, like, unit, axis, "(không có dòng sạch)", "", 0, 0, "", "", "", "", "", note, ""))
        continue
    allp = [r[2] for r in rows]
    before = quant(allp, .75) / quant(allp, .25)
    groups = {}
    for k, name, p in rows:
        code = vol_group(norm(name)) if pid == "DX3" else classify(name, values)
        groups.setdefault(code, []).append((k, p))
    wsum = sum(len(v) for v in groups.values())
    after_w = sum(len(v) * (quant([p for _, p in v], .75) / quant([p for _, p in v], .25)) for v in groups.values() if len(v) >= 3 and quant([p for _, p in v], .25) > 0)
    wn = sum(len(v) for v in groups.values() if len(v) >= 3 and quant([p for _, p in v], .25) > 0)
    after = after_w / wn if wn else float("nan")
    pats = {c: pat for c, pat, _ in values}
    for code, lst in sorted(groups.items(), key=lambda kv: -len(kv[1])):
        v = [p for _, p in lst]
        p25, med, p75 = quant(v, .25), quant(v, .5), quant(v, .75)
        out.append((pid, like, unit, axis, code, pats.get(code, ""), len({k for k, _ in lst}), len(lst), round(p25, 2), round(med, 2), round(p75, 2), round(p75 / p25, 2) if p25 > 0 else "",
                    round(before, 2), note, ""))
    verdict = ("số đo không tách được: tên không ghi giá trị trục (cần model/mô tả)" if all(c == "khong_ro_dung_tich" for c in groups) else
               "giảm mạnh (>= 2 lần)" if after <= before / 2 else "giảm nhẹ" if after < before * 0.9 else "KHÔNG giảm: bằng chứng giá chưa ủng hộ đề xuất")
    out.append((pid, like, unit, axis, "TỔNG (trung bình tỷ số có trọng số dòng, nhóm >= 3 dòng)", "", len({r[0] for r in rows}), wsum, "", "", "", round(after, 2), round(before, 2), verdict, ""))
    print(f"{pid} {like} [{unit}]: P75/P25 trước {before:.2f} -> sau (trung bình có trọng số) {after:.2f}; " + ", ".join(f"{c}:{len(l)}" for c, l in sorted(groups.items(), key=lambda kv: -len(kv[1]))[:8]))
with open(OUT / "de_xuat_truc_v3.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["id", "loai_hang_hien_tai", "don_vi_goc", "truc_de_xuat", "gia_tri_de_xuat", "mau_nhan_dien_de_xuat", "so_san_pham", "so_dong_sach", "p25", "trung_vi", "p75",
                "ty_so_p75_p25_sau_khi_tach", "ty_so_p75_p25_truoc_khi_tach", "ghi_chu", "duyet (D = duyệt, S = không, ? = cần xem)"])
    w.writerows(out)

# DIEN-CHAM: trung vị theo từng sản phẩm, không kết luận
rows = con.execute("""select a.ma_loai_hang, f.base_unit, f.comparison_key, p3.ten_hien_thi, any_value(p.manufacturer_key), count(*) n, quantile_cont(f.price_per_base_unit::double, 0.5) med,
                             min(f.price_per_base_unit::double) mn, max(f.price_per_base_unit::double) mx
                      from fact f join assign3 a using(comparison_key) join prod3 p3 using(comparison_key) join prod p using(comparison_key)
                      where a.ma_loai_hang = 'DIEN-CHAM' and f.price_flag = 'none' and f.price_per_base_unit > 0 group by 1, 2, 3, 4 order by 2, med""").fetchall()
with open(OUT / "dien_cham_trung_vi_theo_san_pham.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["ma_loai_hang", "don_vi_goc", "comparison_key", "ten_hien_thi", "hang", "so_dong_sach", "trung_vi", "gia_nho_nhat", "gia_lon_nhat", "ghi_chu_chu_du_an"])
    for r in rows:
        w.writerow([r[0], r[1], r[2], (r[3] or "")[:150], r[4], r[5], round(r[6], 2), round(r[7], 2), round(r[8], 2), ""])
print(f"DIEN-CHAM: {len(rows)} sản phẩm -> dien_cham_trung_vi_theo_san_pham.csv")
for r in rows[:12]:
    print("  ", r[1], r[5], round(r[6]), (r[3] or "")[:70])
