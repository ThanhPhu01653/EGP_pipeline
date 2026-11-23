"""M3 (chỉ đọc): nhận tên trần theo CẤU TRÚC thay cho tập cố định của luật a. Token chung = token có mặt trong >= N manufacturer_key phân biệt (Silver run mốc).
Phương án A: key chỉ gồm token địa danh (token của PLACE_NAMES) + token chung, có >= 1 token địa danh. Phương án B: key chỉ gồm token địa danh hoặc token chung (không bắt buộc có địa danh).
So với: 48 key hiện là tên trần (PLACE_NAMES + FIXED_GENERIC_NAMES có mặt trong Silver), 174 ứng viên trong reports/silver_rerun_prep/dia_danh_ung_vien.csv (CHƯA có nhãn người: cột duyet trống),
và tập cố định {prime, biotech, demo, suture, sản xuất thương mại}. Ghi: M3_agreement.csv, M3_result.json. Không có nhãn người nên KHÔNG tính độ chính xác, chỉ đồng thuận với luật hiện tại."""
import csv
import json
from collections import Counter

from audit_common import *
from equipment_normalization import identity_fixes as fx

con = connect()
kd = {k: n for k, n in con.execute("select manufacturer_key, count(*) from s where manufacturer_key is not null group by 1").fetchall()}
freq = Counter()
for k in kd:
    for t in set(k.split()):
        freq[t] += 1
place_tokens = {t for p in fx.PLACE_NAMES for t in p.split()}
cur = {k for k in kd if fx.is_bare_name(k)}
cand = [r for r in csv.DictReader(open(ROOT / "reports/silver_rerun_prep/dia_danh_ung_vien.csv", encoding="utf-8-sig"))]
cand_keys = {r["manufacturer_key"] for r in cand if r["manufacturer_key"] in kd}
fixed = set(fx.FIXED_GENERIC_NAMES)
NS = (20, 50, 100, 200, 500)


def bare(key, n, need_place):
    toks = key.split()
    if not toks:
        return False
    if not all(t in place_tokens or freq[t] >= n for t in toks):
        return False
    return (not need_place) or any(t in place_tokens for t in toks)


rows, table = [], []
universe = sorted(cur | cand_keys | {k for k in kd if any(bare(k, n, True) or bare(k, n, False) for n in NS)})
for k in universe:
    flags = {f"{m}_N{n}": bare(k, n, m == "A") for n in NS for m in ("A", "B")}
    rows.append((k, kd[k], k in cur, k in fixed, k in cand_keys, " ".join(f"{t}:{freq[t]}" for t in k.split())[:80], "", *[int(v) for v in flags.values()]))
write_csv("M3_agreement.csv", ["manufacturer_key", "so_dong", "la_ten_tran_hien_tai", "trong_tap_co_dinh", "la_ung_vien_dia_danh", "tan_suat_token(so_key)", "nhan_nguoi",
                              *[f"{m}_N{n}" for n in NS for m in ("A", "B")]], rows)
for n in NS:
    for m in ("A", "B"):
        need = m == "A"
        flagged = {k for k in kd if bare(k, n, need)}
        both = flagged & cur
        table.append({"phuong_an": m, "N": n, "so_key_gan_nhan_tran": len(flagged), "dong_gan_nhan_tran": sum(kd[k] for k in flagged),
                      "trong_48_hien_tai_bat_duoc": len(both), "tap_co_dinh_bat_duoc": len(flagged & fixed), "ung_vien_174_bi_gan_tran": len(flagged & cand_keys),
                      "key_ngoai_48_bi_gan_tran": len(flagged - cur), "dong_ngoai_48_bi_gan_tran": sum(kd[k] for k in flagged - cur),
                      "vi_du_ngoai_48": sorted(flagged - cur, key=lambda k: -kd[k])[:6]})
res = {"so_key_tran_hien_tai_trong_silver": len(cur), "dong_tran_hien_tai": sum(kd[k] for k in cur), "so_ung_vien": len(cand), "ung_vien_co_trong_silver_moc": len(cand_keys),
       "ung_vien_co_nhan_nguoi": sum(1 for r in cand if r["duyet"].strip()), "tan_suat_tap_co_dinh": {k: freq.get(k, 0) for k in fixed}, "bang": table}
json.dump(res, open(OUT / "M3_result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for t in table:
    print({k: v for k, v in t.items() if k != "vi_du_ngoai_48"}, t["vi_du_ngoai_48"][:3])
print(res["tan_suat_tap_co_dinh"], res["ung_vien_co_nhan_nguoi"])
