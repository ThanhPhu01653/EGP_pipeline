"""Chạy SAU gen_v5_config.py. 'Albumin (microalbumin)' là MỘT chất (microalbumin = albumin niệu), không phải hai: ALB loại trừ microalbumin/micro albumin
(sau khi thêm MALB, evaluate_v5.py thấy 12 sản phẩm 'Albumin (microalbumin)' từ SH.ALB chuyển sang mâu thuẫn/đa thông số).
Chạy: .venv-docker/bin/python reports/loai_hang_v1/gen_v5_config_alb.py"""
import csv
import io
from pathlib import Path

p = Path(__file__).resolve().parents[2] / "config" / "loai_hang_truc.csv"
raw = p.read_bytes()
assert raw.startswith(b"\xef\xbb\xbf") and b"\r\n" in raw
rows = list(csv.DictReader(io.StringIO(raw.decode("utf-8-sig"), newline="")))
hdr = list(rows[0].keys())
r = next(x for x in rows if (x["ma_ho"], x["ma_truc"], x["ma_gia_tri"]) == ("SH", "chat", "ALB"))
assert "microalbumin" not in r["mau_loai_tru"], "đã áp"
r["mau_loai_tru"] += "|microalbumin|micro albumin"
r["ghi_chu"] = (r["ghi_chu"] + " | v5 29/11: loại trừ microalbumin (chất riêng MALB; 'Albumin (microalbumin)' là MALB, không phải hai chất)").strip(" |")
buf = io.StringIO(newline="")
w = csv.DictWriter(buf, fieldnames=hdr, lineterminator="\r\n")
w.writeheader()
w.writerows(rows)
p.write_bytes(b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8"))
print("ok", r["mau_loai_tru"])
