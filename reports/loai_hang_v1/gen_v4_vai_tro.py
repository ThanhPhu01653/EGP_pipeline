"""v4: áp 4 giá trị vai trò mới đã duyệt (vai_tro_ung_vien_review_claude.csv, cột duyet = THUOC_THU): thuốc (cụm 'thuốc thử' đã có), latex, reagent, chính (cụm 'hóa chất chính').
Thêm vào mẫu nhận diện của SH.vai_tro.THUOC_THU. Chạy một lần."""
import csv, io
from pathlib import Path
p = Path(__file__).resolve().parents[2] / "config" / "loai_hang_truc.csv"
rows = list(csv.DictReader(io.StringIO(p.read_bytes().decode("utf-8-sig"), newline="")))
header = list(rows[0].keys())
r = next(x for x in rows if (x["ma_ho"], x["ma_truc"], x["ma_gia_tri"]) == ("SH", "vai_tro", "THUOC_THU"))
assert "latex" not in r["mau_nhan_dien"], "đã áp"
r["mau_nhan_dien"] = r["mau_nhan_dien"].rstrip() + "|latex|reagent|hoa chat chinh"
r["ghi_chu"] = (r["ghi_chu"] + " | v4: chủ dự án duyệt 24/11 (nhãn AI) thêm latex, reagent, hóa chất chính").strip(" |")
buf = io.StringIO(newline="")
w = csv.DictWriter(buf, fieldnames=header, lineterminator="\r\n")
w.writeheader(); w.writerows(rows)
p.write_bytes(b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8"))
print("ok:", r["mau_nhan_dien"][:120])
