"""Mục 4 của task v3: (a) bằng chứng cho các mục vai trò mới thêm vào config/loai_hang_truc.csv; (b) bộ sinh ứng viên: token xuất hiện nhiều trong tên thuộc họ SH/SH-DTS/PCR
mà KHÔNG nằm trong mẫu nhận diện của trục nào (vai trò hoặc chất phân tích) -> vai_tro_ung_vien_review.csv để chủ dự án duyệt. Chỉ đọc.
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/gen_vai_tro_ung_vien.py"""
import collections
import csv
import re

from rapidfuzz import fuzz

from common import *
from loai_hang import default_catalog, norm, norm_latin

cat = default_catalog(ROOT)
con = connect(read_only=True)
FAM = [f for f in cat.families if f.code in ("SH", "SH-DTS", "HH") or f.code.startswith("PCR")]
codes = ",".join("'" + f.code + "'" for f in FAM)
# tên được bộ luật HIỆN TẠI gán vào họ IVD (họ SH không có từ bắt buộc nên detect() đúng với mọi tên: không dùng để chọn tên);
# chỉ giữ tên chưa nhận ra vai trò nào (loại hàng kết thúc bằng giá trị mặc định THUOC_THU, hoặc họ không có trục vai trò)
ROLE_SUFFIX = {v for f in FAM for ax in f.axes.values() if ax.code == "vai_tro" for v in ax.values if v != ax.default}
prods = []
for k, n, nr in con.execute("select p2.comparison_key, p2.ten_hien_thi, p.n_rows from prod2 p2 join prod p using(comparison_key) where p2.ten_hien_thi is not null").fetchall():
    r = cat.classify(n)
    if r.ma_ho in {f.code for f in FAM} and r.ma_loai_hang and not (set(r.ma_loai_hang.split(".")) & ROLE_SUFFIX):
        prods.append((k, n, nr))
NEW_TERMS = ["controls", "ctl", "calibrator", "cal", "(chuan)", "hieu chung"]
ev = {t: {"all": 0, "fam": 0, "ex": []} for t in NEW_TERMS}
tok_df = collections.Counter()
fam_pat_words = {}
for fam in FAM:
    words = set()
    for ax in fam.axes.values():
        for v in ax.values.values():
            for p in v["patterns"]:
                pass
    fam_pat_words[fam.code] = words
# từ đã được mẫu của họ nhận ra (lấy từ chính văn bản config: mọi lựa chọn của mau_nhan_dien/mau_loai_tru/tu_bat_buoc)
known = set()
for fn, cols in (("loai_hang_rules.csv", ("tu_bat_buoc", "tu_loai_tru")), ("loai_hang_truc.csv", ("mau_nhan_dien", "mau_loai_tru"))):
    for r in csv.DictReader(open(ROOT / "config" / fn, encoding="utf-8-sig")):
        if r["ma_ho"] in {f.code for f in FAM}:
            for col in cols:
                for item in (r[col] or "").split(";"):
                    for a in item.split("|"):
                        if a.strip() and not a.strip().startswith("re:"):
                            known |= set(re.findall(r"[a-z0-9]+", norm(a)))
role_words = set()
for r in csv.DictReader(open(ROOT / "config" / "loai_hang_truc.csv", encoding="utf-8-sig")):
    if r["ma_truc"] in ("vai_tro", "pham_vi") and r["ma_ho"] in {f.code for f in FAM}:
        for a in (r["mau_nhan_dien"] or "").split("|"):
            if a.strip() and not a.strip().startswith("re:"):
                role_words.add(norm(a))
STOP = set("cho dung va cua cac loai co khong voi de trong theo may phan tich xet nghiem hoa chat bo test kit hop lo chai ml mg dl l nuoc huyet thanh mau nguoi dinh luong".split())
ex_by_tok = {}
n_names = 0
for k, n, nr in prods:
    t, tl = norm(n), norm_latin(n)
    fams = FAM
    for term in NEW_TERMS:
        rx = re.compile(r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])")
        if rx.search(t):
            ev[term]["all"] += 1
            if fams:
                ev[term]["fam"] += 1
                if len(ev[term]["ex"]) < 3:
                    ev[term]["ex"].append(n[:70])
    if not fams:
        continue
    n_names += 1
    toks = [x for x in re.findall(r"[a-z0-9]+", t) if len(x) >= 3 and not x.isdigit() and x not in STOP and x not in known]
    for x in set(toks):
        tok_df[x] += 1
        ex_by_tok.setdefault(x, n[:90])
print("bằng chứng cho mục mới:")
for term, e in ev.items():
    print(f"  {term!r}: {e['all']} sản phẩm có token, {e['fam']} trong họ IVD (SH/SH-DTS/HH/PCR); ví dụ {e['ex']}")
rows = []
for x, df in tok_df.most_common(400):
    if df < 15:
        break
    best = max(((fuzz.ratio(x, w), w) for w in role_words if " " not in w and len(w) >= 3), default=(0, ""))
    rows.append((x, df, ex_by_tok[x], best[1] if best[0] >= 80 else "", round(best[0]) if best[0] >= 80 else "", ""))
with open(OUT / "vai_tro_ung_vien_review.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f, lineterminator="\r\n")
    w.writerow(["token", "so_san_pham_ho_IVD", "vi_du", "giong_tu_vai_tro_da_co", "do_giong", "duyet (gia_tri_vai_tro hoac de_trong)"])
    w.writerows(rows)
print(f"{n_names:,} tên thuộc họ IVD; {len(rows)} token ứng viên (>= 15 sản phẩm, chưa nằm trong mẫu nào của họ) -> vai_tro_ung_vien_review.csv; có từ gần giống từ vai trò: {sum(1 for r in rows if r[3])}")
for r in rows[:25]:
    print("  ", r[:2], r[3:5])
print([r for r in rows if r[3]][:12])
