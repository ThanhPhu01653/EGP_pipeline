"""Sinh/cập nhật config loại hàng v4 (task_2411_loai_hang_v4.md) từ nhãn đã chốt; chạy MỘT lần (dừng nếu đã áp). Giữ BOM + CRLF của file config.
 - loai_hang_dau_danh_tu.csv: cho_phep = 1 cho 38 danh từ đầu đã duyệt (dau_danh_tu_review_claude.csv, cột duyet = 1)
 - loai_hang_nhom_dau_danh_tu.csv (mới): nhóm danh từ đầu dùng chung (test nhanh, ống thông); loai_hang_rules.csv: cột nhom_dau_danh_tu, linh_vuc
 - loai_hang_phu_dinh.csv, loai_hang_linh_vuc.csv, loai_hang_nhieu_chat.csv (mới)
 - loai_hang_truc.csv: mac_dinh -> mac_dinh_khi_khong_ghi + bang_chung_mac_dinh + an_khi_mac_dinh; trục mới (DX1, DX2, DX5, DX7, loại mẫu SH); bỏ giá trị RUA của HH (nay là họ HH-RUA)
 - họ mới: HH-RUA, HH-HCL, NHM-PHALOANG (DX1, DX6). DX3, DX4 KHÔNG duyệt nên không áp.
Chạy: .venv-docker/bin/python reports/loai_hang_v1/gen_v4_config.py"""
import csv
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CFG = ROOT / "config"
RV = Path(__file__).resolve().parent
PLACEHOLDER = "CHO_DO: chưa đo luật P75/P25; default_rule_v4.py ghi bằng chứng và cờ cuối cùng"


def read(path):
    raw = path.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf") and b"\r\n" in raw, f"{path.name}: mong BOM + CRLF"
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline="")))
    return rows, list(rows[0].keys()) if rows else []


def write(path, header, rows):
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=header, lineterminator="\r\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)
    path.write_bytes(b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8"))


def new_file(name, header, rows):
    path = CFG / name
    assert not path.exists(), f"{name} đã có: đã áp v4"
    buf = io.StringIO(newline="")
    w = csv.writer(buf, lineterminator="\r\n")
    w.writerow(header)
    w.writerows(rows)
    path.write_bytes(b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8"))
    print(f"{name}: {len(rows)} dòng")


# ---------- 1. danh từ đầu đã duyệt ----------
heads, hh = read(CFG / "loai_hang_dau_danh_tu.csv")
review = list(csv.DictReader(open(RV / "dau_danh_tu_review_claude.csv", encoding="utf-8-sig", newline="")))
col = next(c for c in review[0] if c.startswith("duyet"))
approved = [(r["ma_ho"], r["dau_danh_tu"]) for r in review if r[col].strip() == "1"]
assert len(approved) == 38, len(approved)
index = {(r["ma_ho"], r["dau_danh_tu"]): r for r in heads}
rev_by = {(r["ma_ho"], r["dau_danh_tu"]): r for r in review}
for a in approved:                                  # danh từ đầu hiếm (dưới ngưỡng liệt kê của v3) chưa có dòng: thêm theo số liệu trong file duyệt
    if a not in index:
        r0 = rev_by[a]
        row = {"ma_ho": a[0], "dau_danh_tu": a[1], "so_san_pham": r0["so_san_pham"], "ty_le": r0["ty_le_trong_ho"], "cho_phep": "", "ghi_chu": "thêm v4 từ dau_danh_tu_review_claude.csv"}
        heads.append(row)
        index[a] = row
assert not any(index[a]["cho_phep"] == "1" and "v4" in index[a]["ghi_chu"] for a in approved), "đã áp danh từ đầu v4"
for a in approved:
    index[a]["cho_phep"] = "1"
    index[a]["ghi_chu"] = (index[a]["ghi_chu"] + " | v4: chủ dự án duyệt 24/11 (nhãn AI)").strip(" |")
write(CFG / "loai_hang_dau_danh_tu.csv", hh, heads)
print("danh từ đầu duyệt:", len(approved))

# ---------- 2. nhóm danh từ đầu + họ ----------
new_file("loai_hang_nhom_dau_danh_tu.csv", ["nhom", "dau_danh_tu", "ghi_chu"],
         [("test_nhanh", h, "nhóm test nhanh (chủ dự án chốt 24/11): họ khai báo nhom_dau_danh_tu = test_nhanh") for h in
          ("test", "khay", "que", "kit", "chat thu", "sinh pham", "rapid", "anti", "xet nghiem nhanh", "chan doan")] +
         [("ong_thong", h, "nhóm ống thông (chủ dự án chốt 24/11): họ khai báo nhom_dau_danh_tu = ong_thong") for h in ("sonde", "thong", "xong", "day")])

rules, rh = read(CFG / "loai_hang_rules.csv")
assert "linh_vuc" not in rh
DOMAIN = {"SH": "sinh_hoa", "SH-DTS": "sinh_hoa", "QT-DUONG": "sinh_hoa", "QT-NT": "sinh_hoa", "HH": "huyet_hoc", "NM": "huyet_hoc",
          "PCR-TC": "sinh_hoc_phan_tu", "PCR-HBV": "sinh_hoc_phan_tu", "PCR-HCV": "sinh_hoc_phan_tu", "PCR-ONG": "sinh_hoc_phan_tu", "ATCC": "vi_sinh"}
GROUPS = {"test_nhanh": ["TN-HIV", "TN-HBSAG", "TN-HCV", "TN-GM", "TN-DENGUE", "TN-COVID", "TN-CUM", "TN-MORP", "NM"],
          "ong_thong": ["FOLEY", "NELATON", "ONG-THONG-DAHAY"]}
fam_group = {f: g for g, fs in GROUPS.items() for f in fs}
for r in rules:
    r["linh_vuc"] = DOMAIN.get(r["ma_ho"], "mien_dich" if r["ma_ho"].startswith("TN-") else "vat_tu_chung")
    r["nhom_dau_danh_tu"] = fam_group.get(r["ma_ho"], "")
assert {g for g in GROUPS} == {r["nhom_dau_danh_tu"] for r in rules if r["nhom_dau_danh_tu"]}
NHOM_HANG = "Hóa chất, sinh phẩm xét nghiệm"
common = {"nhom_hang": NHOM_HANG, "uu_tien": "19", "cho_phep_tu_dau_ten": "0", "nguon": "v4", "duyet": "", "linh_vuc": "huyet_hoc", "nhom_dau_danh_tu": ""}
rules += [
    dict(common, ma_ho="HH-RUA", ten_ho="Dung dịch rửa máy huyết học", tu_bat_buoc="huyet hoc|hong cau|hgb; rua", tu_loai_tru="hieu chuan|calib|ly giai|pha loang",
         mau_ten="Dung dịch rửa máy huyết học {loai_rua}", ghi_chu="DX1 (duyệt 24/11): tách khỏi HH.RUA; rửa định kỳ/đậm đặc khác rửa thường xuyên; tên không ghi loại rửa thì KHÔNG gán (nhóm không rõ P75/P25 = 4,09, không đạt luật mặc định)"),
    dict(common, ma_ho="HH-HCL", ten_ho="Dung dịch hồng cầu lưới (reticulocyte)", tu_bat_buoc="hong cau luoi|reticulocyte", tu_loai_tru="hieu chuan|calib",
         mau_ten="", ghi_chu="DX6 (duyệt 24/11): tách khỏi HH.PHA_LOANG (giá ~ 2.400-20.000 đ/ml so với 40-230 đ/ml của dịch pha loãng mẫu)"),
    dict(common, ma_ho="NHM-PHALOANG", ten_ho="Dung dịch pha loãng hồng cầu ngân hàng máu", tu_bat_buoc="pha loang; luc ion yeu|liss|dinh nhom|nhom mau|rhesus|benh nhan", tu_loai_tru="hieu chuan|calib|hong cau luoi|reticulocyte",
         mau_ten="", ghi_chu="DX6 (duyệt 24/11): họ ngân hàng máu (LISS, định nhóm) tách khỏi HH.PHA_LOANG"),
]
for r in rules:
    r.setdefault("linh_vuc", "huyet_hoc")
write(CFG / "loai_hang_rules.csv", rh + ["linh_vuc", "nhom_dau_danh_tu"], rules)

# ---------- 3. từ phủ định, lĩnh vực, nhiều chất ----------
new_file("loai_hang_phu_dinh.csv", ["tu_phu_dinh", "ghi_chu"],
         [(w, "chủ dự án chốt 24/11: đứng ngay trước (<= 2 token) mẫu của một trục/họ thì mẫu đó bị phủ định") for w in ("khong", "non", "without", "khong co")])
new_file("loai_hang_linh_vuc.csv", ["linh_vuc", "dau_hieu", "ghi_chu"], [
    ("vi_sinh", "khang sinh do|broth|nhuom gram|gram am|gram duong|gram negative|gram positive|vi khuan gram|thach|agar|moi truong", "chủ dự án nêu ví dụ 24/11 (kháng sinh đồ, broth, gram, thạch, môi trường); 'gram' trần bỏ vì là đơn vị khối lượng"),
    ("sinh_hoc_phan_tu", "pcr|nat|realtime|real time|real-time|dna|rna|tach chiet", "chủ dự án nêu ví dụ 24/11 (PCR, NAT, realtime, DNA, RNA, tách chiết)"),
    ("chinh_hinh", "khop|nep|vit|xuong", "chủ dự án nêu ví dụ 24/11 (khớp, nẹp, vít, xương); khop/nep/vit nằm trong loai_hang_tu_viet.csv để khớp cả dạng có dấu"),
    ("nha_khoa", "han rang|han tram|vat lieu han|etching|ong tuy|hydroxide|hydroxit", "chủ dự án nêu ví dụ 24/11 (hàn, etching, ống tủy, hydroxide); 'hàn' trần bỏ vì trùng 'Hàn Quốc' nên dùng cụm hàn răng/hàn trám"),
])
new_file("loai_hang_nhieu_chat.csv", ["ma_ho", "truc_chat", "truc_vai_tro", "vai_tro", "hanh_dong", "ho_dich", "gan_truc_dich", "ghi_chu"], [
    ("SH", "chat", "vai_tro", "HIEU_CHUAN", "da_thong_so", "SH-DTS", "pham_vi=DA_THONG_SO", "tên có >= 2 chất (hoặc danh sách >= 2 mã Latin ngắn sau ':'): chất hiệu chuẩn nhiều chất là đa thông số"),
    ("SH", "chat", "vai_tro", "KIEM_CHUAN", "da_thong_so", "SH-DTS", "pham_vi=DA_THONG_SO", "tên có >= 2 chất: chất kiểm chuẩn nhiều chất là đa thông số"),
    ("SH", "chat", "vai_tro", "THUOC_THU", "mau_thuan", "", "", "tên có >= 2 chất: thuốc thử nhiều chất là mâu thuẫn trục (không gán một chất)"),
])
tv, tvh = read(CFG / "loai_hang_tu_viet.csv")
have = {r["tu"] for r in tv}
for w, why in (("khop", "khớp (xương khớp)"), ("nep", "nẹp (chỉnh hình)"), ("vit", "vít (chỉnh hình)")):
    if w not in have:
        tv.append({"tu": w, "ghi_chu": f"v4: {why}, dấu hiệu lĩnh vực chỉnh hình; thường viết có dấu"})
write(CFG / "loai_hang_tu_viet.csv", tvh, tv)

# ---------- 4. trục ----------
ax, axh = read(CFG / "loai_hang_truc.csv")
assert "mac_dinh" in axh
for r in ax:
    r["mac_dinh_khi_khong_ghi"] = r.pop("mac_dinh")
    r["bang_chung_mac_dinh"] = PLACEHOLDER if r["mac_dinh_khi_khong_ghi"] == "1" else ""
    r["an_khi_mac_dinh"] = "0"
ax = [r for r in ax if not (r["ma_ho"] == "HH" and r["ma_gia_tri"] == "RUA")]            # nay là họ HH-RUA
for r in ax:
    if r["ma_ho"] == "MASK" and r["ma_gia_tri"] == "THO_OXY":
        r["mau_loai_tru"] = (r["mau_loai_tru"] + "|khong xam nhap|cpap|bipap|niv|non invasive|noninvasive|non-invasive").strip("|")


def axis(ho, truc, ten_truc, gia_tri, ten, mau="", loai_tru="", default="0", hide="0", note=""):
    return {"ma_ho": ho, "ma_truc": truc, "ten_truc": ten_truc, "ma_gia_tri": gia_tri, "ten_gia_tri": ten, "mau_nhan_dien": mau, "mau_loai_tru": loai_tru,
            "mac_dinh_khi_khong_ghi": default, "bang_chung_mac_dinh": PLACEHOLDER if default == "1" else "", "an_khi_mac_dinh": hide, "ghi_chu": note}


ax += [
    axis("HH-RUA", "loai_rua", "Loại rửa", "DINH_KY_DAM_DAC", "định kỳ / đậm đặc", "dinh ky|dam dac|kiem|hypochlorite|probe cleanser|kim hut|ong hut|buong do|protein|rua sau|manh", note="DX1 duyệt 24/11 (mẫu nhận diện là đề xuất AI v3)"),
    axis("HH-RUA", "loai_rua", "Loại rửa", "THUONG_XUYEN", "thường xuyên", "thuong xuyen|rinse|rua thuong", note="DX1 duyệt 24/11; không có giá trị mặc định (nhóm không rõ P75/P25 = 4,09)"),
    axis("LAM-KINH", "loai_lam", "Loại lam", "THUONG", "thường", default="1", hide="1", note="DX2 duyệt 24/11: lam thường (~220-320 đ/cái); mặc định thường theo luật P75/P25 (nhóm không ghi 1,27)"),
    axis("LAM-KINH", "loai_lam", "Loại lam", "TICH_DIEN", "tích điện / hóa mô miễn dịch", "tich dien|hoa mo|mien dich|h&e|nhuom|may keo lam|tu dong|hydrophilic|slides", note="DX2 duyệt 24/11 (~6.000-27.000 đ/cái)"),
    axis("MASK", "loai", "Loại", "KHONG_XAM_NHAP", "thở không xâm nhập", "khong xam nhap|cpap|bipap|niv|non invasive|noninvasive|non-invasive", note="DX5 duyệt 24/11; 'niv' là mã Latin ngắn: chỉ khớp từ không dấu"),
    axis("DIEN-CHAM", "kim", "Dùng kim", "THUONG", "dùng kim", default="1", hide="1", note="DX7 duyệt 24/11: máy điện châm thường 0,4-2,5 triệu"),
    axis("DIEN-CHAM", "kim", "Dùng kim", "KHONG_KIM", "không dùng kim", "khong dung kim|khong kim|pointron", note="DX7: Daeyang Pointron 120-185 triệu (dien_cham_trung_vi_theo_san_pham.csv)"),
    axis("SH", "loai_mau", "Loại mẫu", "HUYET_THANH", "huyết thanh/huyết tương", default="1", hide="1", note="B6 (24/11): mặc định khi tên không ghi loại mẫu, kèm luật P75/P25"),
    axis("SH", "loai_mau", "Loại mẫu", "NIEU", "nước tiểu", "nieu|urine|nuoc tieu|urinary", note="B6: tên ghi niệu/nước tiểu/urine là giá trị riêng"),
    axis("SH", "loai_mau", "Loại mẫu", "DNT", "dịch não tủy", "dich nao tuy|csf|nao tuy", note="B6: dịch não tủy/CSF là giá trị riêng"),
]
write(CFG / "loai_hang_truc.csv", ["ma_ho", "ma_truc", "ten_truc", "ma_gia_tri", "ten_gia_tri", "mau_nhan_dien", "mau_loai_tru", "mac_dinh_khi_khong_ghi", "bang_chung_mac_dinh", "an_khi_mac_dinh", "ghi_chu"], ax)
print("trục:", len(ax), "dòng; họ:", len(rules))
