"""Luật mặc định của trục dựa trên dữ liệu (task v4, mục C): một trục chỉ được có giá trị mặc định cho tên KHÔNG ghi giá trị khi nhóm tên "không ghi" đủ đồng nhất về giá.
Định nghĩa dùng ở đây (ghi trong bang_chung_mac_dinh của config):
  - T = P75 của phân bố tỷ số P75/P25 giá (theo ĐƠN VỊ GỐC, dòng sạch price_flag = none) trên MỌI cặp (loại hàng, đơn vị gốc) có >= 10 dòng sạch.
  - Với mỗi trục X có giá trị mặc định: nhóm "không ghi" = các sản phẩm mà loại hàng dùng giá trị mặc định của X; chia theo (loại hàng, đơn vị gốc);
    chỉ xét các nhóm >= 10 dòng sạch. ĐẠT khi >= 75% số dòng sạch của các nhóm đó nằm ở nhóm có tỷ số <= T (tỷ lệ 75% = tỷ lệ cặp đạt theo cách chọn T: nhóm "không ghi"
    không kém đồng nhất hơn một cặp điển hình).
  - Không có nhóm nào >= 10 dòng sạch: 'chua_du_du_lieu' (giữ mặc định, ghi rõ trong bằng chứng, báo chủ dự án).
Ghi lại config/loai_hang_truc.csv (cột mac_dinh_khi_khong_ghi, bang_chung_mac_dinh), mac_dinh_ngam_v4.csv (mọi mặc định, kể cả không đạt) và mac_dinh_v4.json.
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/default_rule_v4.py [--write]
Cần bảng prod4, fact trong data/work_loai_hang.duckdb (build_work.py, build_display_table.py prod4)."""
import csv
import io
import json
import math
import sys
from collections import defaultdict

import loai_hang as L
from common import ROOT, OUT, connect

WRITE = "--write" in sys.argv
CFG = ROOT / "config"
SHARE = 0.75


def q(v, p):
    v = sorted(v)
    i = (len(v) - 1) * p
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return v[lo] + (v[hi] - v[lo]) * (i - lo)


con = connect(read_only=True)
cat = L.default_catalog(ROOT)
names = dict(con.execute("select comparison_key, ten_hien_thi from prod4").fetchall())
cache, res = {}, {}
for k, n in names.items():
    if n not in cache:
        cache[n] = cat.classify(n)
    res[k] = cache[n]
prices = defaultdict(list)                       # (key) -> [(don vi, gia)]
for k, u, p in con.execute("select comparison_key, base_unit, price_per_base_unit::double from fact where price_flag = 'none' and base_unit is not null and price_per_base_unit > 0 and identity_tier = 'identified'").fetchall():
    if res.get(k) is not None and res[k].ma_loai_hang:
        prices[(res[k].ma_loai_hang, u)].append((k, p))
ratios = []
for (code, u), lst in prices.items():
    if len(lst) >= 10:
        v = [p for _, p in lst]
        p25 = q(v, .25)
        if p25 > 0:
            ratios.append(q(v, .75) / p25)
T = q(ratios, .75)
print(f"T = P75 của tỷ số trên {len(ratios)} cặp (>= 10 dòng sạch) = {T:.3f}", flush=True)

axis_rows = list(csv.DictReader(open(CFG / "loai_hang_truc.csv", encoding="utf-8-sig", newline="")))
defaults = [(r["ma_ho"], r["ma_truc"], r["ma_gia_tri"]) for r in axis_rows if r["mac_dinh_khi_khong_ghi"] == "1" or r["bang_chung_mac_dinh"].strip()]
out, verdicts = [], {}
for ho, truc, val in defaults:
    axis_id = f"{ho}.{truc}"
    keys = {k for k, r in res.items() if r.ma_loai_hang and axis_id in r.mac_dinh}
    groups = defaultdict(list)
    for (code, u), lst in prices.items():
        for k, p in lst:
            if k in keys:
                groups[(code, u)].append(p)
    ev = [(g, v) for g, v in groups.items() if len(v) >= 10]
    rows_ev = sum(len(v) for _, v in ev)
    ok_rows = 0
    worst = 0.0
    wmed = []
    for g, v in ev:
        p25 = q(v, .25)
        r = q(v, .75) / p25 if p25 > 0 else float("inf")
        worst = max(worst, r)
        wmed.append((r, len(v)))
        if r <= T:
            ok_rows += len(v)
    if not ev:
        verdict, share, ratio_w = "chua_du_du_lieu", None, None
    else:
        share = ok_rows / rows_ev
        verdict = "dat" if share >= SHARE else "khong_dat"
        wmed.sort()
        half, acc, ratio_w = rows_ev / 2, 0, None
        for r, n in wmed:
            acc += n
            if acc >= half:
                ratio_w = r
                break
    verdicts[(ho, truc, val)] = verdict
    n_clean = sum(len(v) for v in groups.values())
    text = (f"v4 24/11 (Silver 20261123_231420_184449): nhóm không ghi {len(keys)} sản phẩm, {n_clean} dòng sạch, {len(ev)} cặp >= 10 dòng sạch ({rows_ev} dòng); "
            + (f"{share * 100:.0f}% dòng ở cặp có P75/P25 <= T={T:.2f} (T = P75 tỷ số trên {len(ratios)} cặp); tỷ số trung vị theo dòng {ratio_w:.2f}, lớn nhất {worst:.2f}; "
               if ev else f"không cặp nào đủ 10 dòng sạch để đo (T={T:.2f}); ")
            + {"dat": "ĐẠT", "khong_dat": "KHÔNG ĐẠT: tên không ghi giá trị trục thì không gán", "chua_du_du_lieu": "CHƯA ĐỦ DỮ LIỆU: giữ mặc định đã duyệt v2, chưa kiểm được"}[verdict])
    out.append((axis_id, val, len(keys), n_clean, len(ev), rows_ev, "" if share is None else round(share, 3), "" if ratio_w is None else round(ratio_w, 3), round(worst, 3), round(T, 3), verdict, text))
    print(axis_id, val, "|", verdict, "| nhóm:", len(ev), "| dòng:", rows_ev, "| share:", None if share is None else round(share, 2), flush=True)

with open(OUT / "mac_dinh_ngam_v4.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["truc", "gia_tri_mac_dinh", "so_san_pham_khong_ghi", "so_dong_sach_khong_ghi", "so_cap_du_10_dong", "so_dong_trong_cap_du", "ty_le_dong_o_cap_dat", "ty_so_trung_vi_theo_dong", "ty_so_lon_nhat", "T_ngưỡng", "ket_luan", "bang_chung"])
    w.writerows(out)
json.dump({"T": T, "so_cap": len(ratios), "ty_le_dat_toi_thieu": SHARE, "ket_qua": {f"{a}.{b}.{c}": v for (a, b, c), v in verdicts.items()}}, open(OUT / "mac_dinh_v4.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)

if WRITE:
    texts = {(r[0].split(".", 1)[0], r[0].split(".", 1)[1], r[1]): (r[10], r[11]) for r in out}
    for r in axis_rows:
        key = (r["ma_ho"], r["ma_truc"], r["ma_gia_tri"])
        if key in texts:
            verdict, text = texts[key]
            r["mac_dinh_khi_khong_ghi"] = "0" if verdict == "khong_dat" else "1"
            r["bang_chung_mac_dinh"] = text
    header = list(axis_rows[0].keys())
    buf = io.StringIO(newline="")
    wr = csv.DictWriter(buf, fieldnames=header, lineterminator="\r\n")
    wr.writeheader()
    wr.writerows(axis_rows)
    (CFG / "loai_hang_truc.csv").write_bytes(b"\xef\xbb\xbf" + buf.getvalue().encode("utf-8"))
    print("đã ghi config/loai_hang_truc.csv:", sum(1 for v in verdicts.values() if v == "khong_dat"), "mặc định KHÔNG ĐẠT")
