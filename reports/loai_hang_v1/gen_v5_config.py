"""Cập nhật config loại hàng v5 (task_2911_loai_hang_v4_hoan_tat.md, mục 1-2). Chạy MỘT lần (dừng nếu đã áp). Giữ BOM + CRLF.
 - loai_hang_phu_dinh.csv: thêm 'chua' (lỗi mẫu 21: găng phẫu thuật CHƯA tiệt trùng); loai_hang_truc.csv GT: 'chua tiet trung' cùng chỗ với 'khong tiet trung'
 - loai_hang_truc.csv: cột mới khi_nhieu_gia_tri; SH.loai_mau.HUYET_THANH có mẫu nhận diện riêng + khi_nhieu_gia_tri = mac_dinh (lỗi mẫu 2: nhiều loại mẫu = dùng chung)
 - loai_hang_truc.csv: bỏ mẫu 'combo' trần của COMBO ở TN-DENGUE, TN-COVID, TN-CUM (lỗi mẫu 29: COMBO phải có CẢ kháng nguyên và kháng thể)
 - loai_hang_truc.csv: chất MALB (Microalbumin) cho SH (lỗi mẫu 14: danh sách 2 chất thiếu một chất trong từ điển; nguồn = chính tên ở mẫu 14)
 - loai_hang_truc.csv: bang_chung_mac_dinh của 4 dòng còn ghi CHO_DO thay bằng số đo thật (mac_dinh_ngam_v4.csv); cờ mac_dinh KHÔNG đổi (xem REPORT_v4.md: tắt 2 mặc định không đạt làm độ phủ giảm 5,26 điểm)
 - loai_hang_dau_danh_tu.csv: KIM-LUON 'catheter'; loai_hang_nhom_dau_danh_tu.csv: test_nhanh 'thanh' (2 từ THẬT, không phải lỗi gõ: dung sai không còn cho qua)
Chạy: .venv-docker/bin/python reports/loai_hang_v1/gen_v5_config.py"""
import csv
import io
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CFG = ROOT / "config"
RV = Path(__file__).resolve().parent


def read(path):
    raw = path.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf") and b"\r\n" in raw, f"{path.name}: mong BOM + CRLF"
    rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline="")))
    return rows, list(rows[0].keys())


def write(path, header, rows):
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=header, lineterminator="\r\n", extrasaction="ignore")
    w.writeheader()
    w.writerows(rows)
    path.write_bytes(b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8"))


NOTE = "v5 29/11"
# ---- phủ định
rows, hdr = read(CFG / "loai_hang_phu_dinh.csv")
assert "chua" not in {r["tu_phu_dinh"] for r in rows}, "đã áp v5"
rows.append({"tu_phu_dinh": "chua", "ghi_chu": "chủ dự án 29/11: 'chưa' (chưa tiệt trùng) là phủ định như 'không'; mẫu soát v4 số 21"})
write(CFG / "loai_hang_phu_dinh.csv", hdr, rows)

# ---- trục
rows, hdr = read(CFG / "loai_hang_truc.csv")
assert "khi_nhieu_gia_tri" not in hdr
hdr = hdr + ["khi_nhieu_gia_tri"]
for r in rows:
    r["khi_nhieu_gia_tri"] = ""
key = lambda r: (r["ma_ho"], r["ma_truc"], r["ma_gia_tri"])
# GT: chưa tiệt trùng
for r in rows:
    if key(r) in (("GT", "loai", "PHAU_THUAT"), ("GT", "loai", "KHAM")):
        col = "mau_loai_tru" if r["ma_gia_tri"] == "PHAU_THUAT" else "mau_nhan_dien"
        assert "khong tiet trung" in r[col]
        r[col] = r[col].replace("khong tiet trung", "khong tiet trung|chua tiet trung")
        r["ghi_chu"] = (r["ghi_chu"] + f" | {NOTE}: 'chua tiet trung' như 'khong tiet trung'").strip(" |")
# nhiều loại mẫu
hs = next(r for r in rows if key(r) == ("SH", "loai_mau", "HUYET_THANH"))
assert hs["mau_nhan_dien"] == ""
hs["mau_nhan_dien"] = "huyet thanh|huyet tuong|serum|plasma"
hs["khi_nhieu_gia_tri"] = "mac_dinh"
hs["ghi_chu"] += f" | {NOTE}: có mẫu riêng để nhận ra tên nêu huyết thanh/huyết tương; khi_nhieu_gia_tri = mac_dinh: tên nêu >= 2 loại mẫu (huyết thanh VÀ nước tiểu...) là thuốc thử dùng chung, dùng giá trị này (mẫu soát v4 số 2)"
# COMBO phải có cả hai
before = len(rows)
rows = [r for r in rows if not (r["ma_ho"] in ("TN-DENGUE", "TN-COVID", "TN-CUM") and r["ma_gia_tri"] == "COMBO" and r["mau_nhan_dien"] == "combo")]
assert before - len(rows) == 3, before - len(rows)
for r in rows:
    if r["ma_ho"] in ("TN-DENGUE", "TN-COVID", "TN-CUM") and r["ma_gia_tri"] == "COMBO" and not r["ghi_chu"]:
        r["ghi_chu"] = f"{NOTE}: COMBO = tên nêu CẢ kháng nguyên và kháng thể; chữ 'combo' trần không đủ (mẫu soát v4 số 29)"
# Microalbumin
i = max(k for k, r in enumerate(rows) if key(r) == ("SH", "chat", "ALB"))
tpl = dict(rows[i])
tpl.update(ma_gia_tri="MALB", ten_gia_tri="Microalbumin", mau_nhan_dien="microalbumin|micro albumin|malb", mau_loai_tru="", mac_dinh_khi_khong_ghi="0", bang_chung_mac_dinh="", an_khi_mac_dinh="0",
           ghi_chu=f"{NOTE}: thêm chất Microalbumin; nguồn: tên 'Creatinine niệu và Microalbumin niệu' ở mẫu soát v4 số 14 (thiếu chất làm danh sách 2 chất không thành đa thông số). ALB đã loại trừ 'micro'.")
rows.insert(i + 1, tpl)
# bằng chứng mặc định
ev = {r["truc"]: r for r in csv.DictReader(open(RV / "mac_dinh_ngam_v4.csv", encoding="utf-8-sig", newline=""))}
n = 0
for r in rows:
    if r["bang_chung_mac_dinh"].startswith("CHO_DO"):
        e = ev[f"{r['ma_ho']}.{r['ma_truc']}"]
        assert e["gia_tri_mac_dinh"] == r["ma_gia_tri"]
        note = "" if e["ket_luan"] == "dat" else f" KHÔNG ĐẠT luật P75/P25: cờ mac_dinh vẫn = 1 chờ chủ dự án quyết định (tắt làm độ phủ giảm quá 3 điểm, REPORT_v4.md mục 5)."
        r["bang_chung_mac_dinh"] = e["bang_chung"] + note
        n += 1
assert n == 4, n
write(CFG / "loai_hang_truc.csv", hdr, rows)

# ---- danh từ đầu
rows, hdr = read(CFG / "loai_hang_dau_danh_tu.csv")
assert not any(r["ma_ho"] == "KIM-LUON" and r["dau_danh_tu"] == "catheter" for r in rows)
rows.append({"ma_ho": "KIM-LUON", "dau_danh_tu": "catheter", "so_san_pham": "", "ty_le": "", "cho_phep": "1",
             "ghi_chu": f"{NOTE}: 'catheter' là từ thật (1.918 sản phẩm), không phải lỗi gõ của 'cartheter'; ca nhãn D của v4_dung_sai_claude.csv, dung sai không còn cho qua nên khai báo trực tiếp"})
write(CFG / "loai_hang_dau_danh_tu.csv", hdr, rows)
rows, hdr = read(CFG / "loai_hang_nhom_dau_danh_tu.csv")
rows.append({"nhom": "test_nhanh", "dau_danh_tu": "thanh", "ghi_chu": f"{NOTE}: 'thanh thử nhanh' = que thử; từ thật, không phải lỗi gõ của 'nhanh' (ca nhãn D của v4_dung_sai_claude.csv)"})
write(CFG / "loai_hang_nhom_dau_danh_tu.csv", hdr, rows)
print("ok")
