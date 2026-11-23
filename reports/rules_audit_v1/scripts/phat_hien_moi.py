"""Ghi các phát hiện mới của task loại hàng v3 vào reports/rules_audit_v1/phat_hien_moi.csv (mỗi dòng một phát hiện; nhãn do trợ lý AI chấm, CHƯA duyệt).
Nguồn: 15 ca 'S' của reports/loai_hang_v1/display_name_review_claude.csv (tên hiển thị mới khác nghĩa tên cũ, phần lớn do key Silver gộp nhiều sản phẩm) + 2 ca hãng.
Không sửa Silver/config ở task này. Chạy: PYTHONPATH=src:reports/rules_audit_v1/scripts .venv-docker/bin/python reports/rules_audit_v1/scripts/phat_hien_moi.py"""
import csv

from audit_common import *

con = connect()
rows = []
src = ROOT / "reports" / "loai_hang_v1" / "display_name_review_claude.csv"
n = 0
for r in csv.DictReader(open(src, encoding="utf-8-sig")):
    if r["duyet"] != "S":
        continue
    note = r["ghi_chu"]
    n += 1
    if "model" in note and "tên hãng" in note:
        kind = "key_gop_nhieu_san_pham: model là tên hãng"
    elif "quy cách" in note:
        kind = "key_gop_nhieu_san_pham: model là quy cách"
    elif "câu tham chiếu" in note:
        kind = "key_gop_nhieu_san_pham: model là câu tham chiếu"
    elif "thông số" in note:
        kind = "ten_hien_thi: câu thông số (đã xử lý ở v3 mục 7)"
    elif "tên chung" in note:
        kind = "ten_hien_thi: nhãn chung (đã xử lý ở v3 mục 7)"
    else:
        kind = "key_gop_nhieu_san_pham: hai sản phẩm khác nhau cùng key"
    rows.append((f"PH{n:02d}", "phat_hien_moi", kind, r["comparison_key"], r["so_dong"], f"tên cũ: {r['ten_cu_nhieu_nhat'][:70].strip()} | tên v2: {r['ten_hien_thi_moi'][:70]}", note,
                 "Không sửa ở task này; cần mô phỏng riêng: không coi model là mã khi model là tên hãng/quy cách/câu tham chiếu (cờ model_nhieu_ma/model_mo_ta)"))
t = con.execute("select count(distinct manufacturer_key), count(*) from s where manufacturer_key like '%tkhq%'").fetchone()
ex = con.execute("select manufacturer_key from s where manufacturer_key like '%tkhq%' order by 1 limit 2").fetchall()
rows.append(("PH90", "phat_hien_moi", "hang_key_loi: số tờ khai hải quan trong key hãng", "manufacturer_key chứa 'tkhq số <số>'", t[1],
             f"{t[0]} key / {t[1]} dòng; ví dụ: {ex[0][0]} ; mẫu v2 stt 2: remel inc tkhq số 105499791610", "sample_to_review_v2_claude.csv (stt 2); review_queue_claude.csv",
             "Luật cắt phần 'tkhq số <số>' ở manufacturer_key (hậu tố tham chiếu tờ khai, tổng quát theo cấu trúc, không theo từng số); cần mô phỏng trên Silver rồi chủ dự án duyệt"))
e = con.execute("select count(*), count(distinct comparison_key) from s where manufacturer_key = 'erba lachemma'").fetchone()
e2 = con.execute("select count(*) from s where manufacturer_key = 'erba lachema'").fetchone()[0]
rows.append(("PH91", "phat_hien_moi", "hang_key_loi: lỗi gõ tên hãng", "erba lachemma", e[0],
             f"'erba lachemma' {e[0]} dòng ({e[1]} key sản phẩm) so với 'erba lachema' {e2:,} dòng; còn 'erba lachem' 1 dòng và 'erba lachemaerba lachema' 1 dòng", "reports/rules_audit_v1/M2_confusion.csv (độ giống cao, cùng tên riêng)",
             "Ứng viên alias (một ký tự lệch): đưa vào hàng chờ duyệt alias (M1/M2 của kiểm kê luật), không tự gộp"))
write_csv("phat_hien_moi.csv", ["id", "loai", "nhom", "khoa", "so_dong", "mo_ta", "bang_chung", "de_xuat"], rows)
print(len(rows), "dòng")
