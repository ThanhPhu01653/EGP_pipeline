"""Mức ảnh hưởng THẬT của lỗi dung sai (v4 trước khi sửa): trong các sản phẩm mà dung sai lỗi gõ cho qua (v4_dung_sai.csv), bao nhiêu sản phẩm
thực sự được gán loại hàng ở bản v4 hiện tại, và bao nhiêu thuộc ca Claude chấm S. Chạy TRƯỚC khi sửa src/loai_hang.py.
Chạy: PYTHONPATH=src:reports/loai_hang_v1 .venv-docker/bin/python reports/loai_hang_v1/dung_sai_anh_huong.py"""
import collections, csv, json
import loai_hang as L
from common import ROOT, OUT, connect

con = connect(read_only=True)
cat = L.default_catalog(ROOT)
label = {(r["ma_ho"], r["tu_trong_ten"], r["danh_tu_dau_duoc_phep"]): r["duyet (D = cho qua đúng, S = cho qua oan)"].strip()
         for r in csv.DictReader(open(OUT / "v4_dung_sai_claude.csv", encoding="utf-8-sig", newline=""))}
tot = collections.Counter()
for key, name, rows in con.execute("select comparison_key, ten_hien_thi, n_rows from prod4 join prod using(comparison_key)").fetchall():
    name = name or ""
    stripped = L.strip_list_label(name)
    text, latin = L.norm(stripped), L.norm_latin(stripped)
    res = None
    for fam in cat.families:
        if fam.code in cat.heads and fam.detect(text, latin):
            ok, how = cat.head_allowed(fam.code, text)
            if ok and how.startswith("dung_sai:"):
                _, allowed, cand = how.split(":")
                res = res or cat.classify(name)
                lab = label.get((fam.code, cand, allowed), "?")
                tot[(lab, "pass")] += 1
                tot[(lab, "pass_rows")] += rows
                if res.ma_loai_hang:
                    tot[(lab, "gan")] += 1
                    tot[(lab, "gan_rows")] += rows
                break
out = {f"{k[0]}.{k[1]}": v for k, v in sorted(tot.items())}
out["tong_sp_dung_sai"] = sum(v for k, v in tot.items() if k[1] == "pass")
out["tong_sp_duoc_gan"] = sum(v for k, v in tot.items() if k[1] == "gan")
out["tong_dong_duoc_gan"] = sum(v for k, v in tot.items() if k[1] == "gan_rows")
json.dump(out, open(OUT / "dung_sai_anh_huong_v4.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(out, ensure_ascii=False, indent=1))
