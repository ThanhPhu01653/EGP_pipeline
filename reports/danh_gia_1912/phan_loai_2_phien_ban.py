"""Phân loại 50 tên hàng bằng bộ máy loại hàng ở HAI phiên bản mã (stdout JSON): python phan_loai_2_phien_ban.py <gốc chứa src/ và config/>"""
import csv, json, sys
from pathlib import Path
root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "src"))
from loai_hang import default_catalog
cat = default_catalog(root)
detail = {r["stt"]: r["chi_tiet"] for r in csv.DictReader(open("/project/reports/loai_hang_v1/vidu_rows.csv", encoding="utf-8-sig"))}
out = {}
for r in csv.DictReader(open("/project/reports/loai_hang_v1/vidu_rows.csv", encoding="utf-8-sig")):
    res, via = cat.classify(r["ten"]), "ten"
    if not res.ma_loai_hang:
        r2 = cat.classify(r["ten"] + " " + (r["chi_tiet"] or "")[:200])
        if r2.ma_loai_hang: res, via = r2, "ten+mo_ta"
    out[r["stt"]] = dict(ma=res.ma_loai_hang, ten_lh=res.ten_loai_hang, via=via if res.ma_loai_hang else "", ly_do=None if res.ma_loai_hang else res.ly_do)
print(json.dumps(out, ensure_ascii=False))
