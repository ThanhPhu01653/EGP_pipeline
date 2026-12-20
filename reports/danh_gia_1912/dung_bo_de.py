"""Dựng bộ đề 50 mặt hàng từ một tệp yêu cầu báo giá cùng định dạng cột với vidu.xlsx (A STT, B tên, C mô tả, D nơi giao, E khối lượng, F đơn vị, G đơn giá, H thành tiền, ... L mã YCBG).
Dùng cho bộ NGOÀI MẪU (docs/references/50Bo_moi.xlsx). Loại hàng gán TỰ ĐỘNG bằng bộ máy hiện hành (src/loai_hang.py; tên trước, không ra thì tên + mô tả, như kiem_thu_20.py).
KHÔNG sửa luật, config hay từ điển dựa trên bộ này; tên hay đơn vị lỗi chỉ được ghi lại (cột ghi_chu_dau_vao), không được làm sạch riêng cho bộ này.
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/danh_gia_1912/dung_bo_de.py --nguon docs/references/50Bo_moi.xlsx --ra reports/danh_gia_1912/bo_de_50_ngoai_mau.xlsx --nhan ngoai_mau"""
import argparse, re, sys
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from equipment_normalization import units as U
from loai_hang import default_catalog

# Nhóm thô: ưu tiên nhóm của loại hàng (bộ máy); không có loại hàng thì quy tắc cố định theo đơn vị và từ khóa trong tên + mô tả (viết trước khi xem kết quả giá).
HOA_CHAT_KW = ("test", "kit", "kít", "thuốc thử", "hóa chất", "control", "calibrator", "chuẩn hóa", "dung dịch", "sinh phẩm", "huyết thanh", "nước sinh học")
THIET_BI_UNIT = ("máy", "hệ thống")
THIET_BI_KW = ("máy", "holter", "hiển vi", "bồn rửa", "huyết áp để bàn")      # thêm sau khi xem tên 50 mặt hàng (chỉ để phân tầng báo cáo, không đụng luật loại hàng)


def nhom_tho(nhom_hang, ma, ten, chi_tiet, dv):
    if ma:
        if nhom_hang == "Hóa chất, sinh phẩm xét nghiệm": return "Hóa chất", "bộ máy loại hàng"
        if nhom_hang in ("Máy, thiết bị y tế", "Linh kiện, phụ kiện máy"): return "Thiết bị", "bộ máy loại hàng"
        return "Vật tư", "bộ máy loại hàng"
    t = (ten + " " + chi_tiet).lower()
    if dv.strip().lower().strip("'’") in THIET_BI_UNIT: return "Thiết bị", "quy tắc đơn vị (máy/hệ thống)"
    if any(k in ten.lower() for k in THIET_BI_KW): return "Thiết bị", "quy tắc từ khóa tên (máy, hiển vi...)"
    if any(k in t for k in HOA_CHAT_KW): return "Hóa chất", "quy tắc từ khóa"
    return "Vật tư", "mặc định Vật tư"


def so(x):
    if x is None: return None
    if isinstance(x, (int, float)): return float(x)
    s = str(x).strip()
    if re.fullmatch(r"\d{1,3}(\.\d{3})+", s): return float(s.replace(".", ""))
    try: return float(s.replace(",", "."))
    except ValueError: return None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--nguon", required=True); ap.add_argument("--ra", required=True); ap.add_argument("--nhan", default="ngoai_mau")
    a = ap.parse_args()
    U.load_rules(); cat = default_catalog(ROOT)
    ws = openpyxl.load_workbook(ROOT / a.nguon if not Path(a.nguon).is_absolute() else a.nguon).active
    items = []
    for r in list(ws.iter_rows(values_only=True))[1:]:
        r = list(r) + [None] * 12
        if not str(r[0] or "").strip().isdigit(): continue
        ten, ct, dv = (r[1] or "").strip(), re.sub(r"\s+", " ", str(r[2] or "")).strip(), (r[5] or "").strip()
        kl, g, h = so(r[4]), so(r[6]), so(r[7])
        res, via = cat.classify(ten), "ten"
        if not res.ma_loai_hang:
            r2 = cat.classify(ten + " " + ct[:200])
            if r2.ma_loai_hang: res, via = r2, "ten+mo_ta"
        f = U.normalize_unit_fields(dv.lower()); b = U.base_unit_fields(f["unit_standard"], f["unit_status"], f["package_content_amount"], f["package_content_unit"])
        ghi = []
        if kl and g is not None and h is not None and abs(g * kl - h) > 0.005 * max(1, h): ghi.append(f"đơn giá x khối lượng ({g * kl:,.0f}) khác thành tiền ({h:,.0f})")
        if re.search(r"[^\w\s./µ°%()\-]", dv): ghi.append(f"đơn vị có ký tự lạ: {dv!r}")
        gia = g if g is not None else (h / kl if kl and h else None)
        nh, nguon_nh = nhom_tho(res.nhom_hang, res.ma_loai_hang, ten, ct, dv)
        items.append(dict(stt=len(items) + 1, stt_vidu=int(r[0]), ma_ycbg=r[11] or "", nhom_tho=nh, nguon_nhom=nguon_nh, ten=ten, chi_tiet=ct, don_vi=dv, khoi_luong=kl, gia_bao=gia,
                          cach_tinh_gia="Đơn giá ghi trên yêu cầu báo giá" + ("" if not ghi else " (đối chiếu: " + "; ".join(ghi) + ")"), cu_moi=a.nhan, ma_lh=res.ma_loai_hang or "", ten_lh=res.ten_loai_hang or "", via=via if res.ma_loai_hang else "",
                          ly_do=res.ly_do or "", base_unit=b["base_unit"] or "", ghi_chu="; ".join(ghi), don_vi_mua=r[3] or ""))
    assert len(items) == 50, len(items)
    wb = openpyxl.Workbook(); w = wb.active; w.title = "Bo_de_50"
    hd = ["stt", "stt_vidu", "ma_ycbg", "nhom_hang_tho", "nguon_nhom", "ten_hang", "don_vi", "khoi_luong", "gia_bao_don_gia_vnd", "cach_tinh_gia", "cu_moi", "cu_moi_chi_tiet", "trong_bo_de_20",
          "ma_loai_hang_tu_dong", "ten_loai_hang_tu_dong", "khop_qua", "ly_do_khong_gan", "don_vi_goc", "co_ket_qua_cach_B", "so_dong_mau", "ghi_chu_mau", "mo_ta", "don_vi_mua", "ghi_chu_dau_vao"]
    w.append(hd)
    for c in w[1]: c.font = Font(bold=True); c.fill = PatternFill("solid", fgColor="DDEBF7")
    for it in items:
        w.append([it["stt"], it["stt_vidu"], it["ma_ycbg"], it["nhom_tho"], it["nguon_nhom"], it["ten"], it["don_vi"], it["khoi_luong"], it["gia_bao"], it["cach_tinh_gia"], it["cu_moi"], it["cu_moi"], "",
                  it["ma_lh"], it["ten_lh"], it["via"], it["ly_do"], it["base_unit"], "", 0, "", it["chi_tiet"][:300], it["don_vi_mua"], it["ghi_chu"]])
    w.freeze_panes = "G2"
    w2 = wb.create_sheet("Huong_dan")
    for t in (f"Bộ đề NGOÀI MẪU: {a.nguon} (50 dòng, 5 yêu cầu báo giá đăng 18–19/12/2026, đơn vị khác vidu). Xuất từ mục \"Giá từ yêu cầu báo giá\" trên Hệ thống mạng đấu thầu quốc gia, chủ dự án xuất ngày 18/12/2026.",
              "Loại hàng gán tự động bằng bộ máy hiện hành, không gán tay, không sửa luật theo bộ này. Giá báo = đơn giá ghi trên yêu cầu (đối chiếu với thành tiền / khối lượng ở cột cach_tinh_gia).",
              "nhom_hang_tho: theo nhóm của loại hàng; mặt hàng không có loại hàng: quy tắc cố định theo đơn vị (máy, hệ thống → Thiết bị) và từ khóa (test, kit, hóa chất, control... → Hóa chất), còn lại Vật tư (xem cột nguon_nhom)."): w2.append([t])
    wb.save(ROOT / a.ra if not Path(a.ra).is_absolute() else a.ra)
    from collections import Counter
    print(Counter(i["nhom_tho"] for i in items), "có loại hàng:", sum(1 for i in items if i["ma_lh"]), "| đơn vị gốc rỗng:", sum(1 for i in items if not i["base_unit"]))
    for i in items: print(i["stt"], i["stt_vidu"], i["ten"][:34], "|", i["don_vi"], i["khoi_luong"], i["gia_bao"], "|", i["ma_lh"] or "-", i["base_unit"] or "-", i["nhom_tho"], "|", i["ghi_chu"][:60])


if __name__ == "__main__":
    main()
