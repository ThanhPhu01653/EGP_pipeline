"""Liệt kê (CHỈ ĐỌC) manufacturer_key / model_match_key chứa các cụm tham chiếu hồ sơ — trước khi sửa identity.

Chạy: cd /project && .venv-docker/bin/python reports/identity_reference_phrases/list_reference_phrases.py [thư_mục_silver]
Mặc định đọc data/silver/equipments (Silver hiện tại). Ghi vào reports/identity_reference_phrases/<tiền_tố>*.csv.

Khớp: chuẩn hóa chuỗi về dạng chữ/số cách nhau một khoảng trắng (casefold, dấu câu -> khoảng trắng, giữ dấu tiếng Việt),
rồi khớp cụm nguyên từ. Cụm trong danh sách được viết ở dạng đã chuẩn hóa này ("theo e hsdt" khớp cả "theo E-HSDT").
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402
import csv
import re
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path

import duckdb

ROOT = project_root()
OUT = ROOT / "reports" / "identity_reference_phrases"
SILVER = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "data" / "silver" / "equipments"
PREFIX = sys.argv[2] if len(sys.argv) > 2 else "before_"
PHRASES = ["tham chiếu", "bảng chào giá", "hàng thông dụng", "mua tại", "theo e hsdt", "theo hsdt",
           "theo hồ sơ", "chi tiết tại", "phạm vi cung cấp"]
# mảnh để lọc sơ bộ bằng SQL (rộng hơn cụm) — tránh kéo toàn bộ giá trị
FRAGMENTS = ["tham chiếu", "chào giá", "thông dụng", "mua tại", "hsdt", "hồ sơ", "chi tiết tại", "phạm vi cung cấp"]


def alnum_norm(text):
    text = unicodedata.normalize("NFC", text).casefold()
    return " ".join("".join(c if c.isalnum() else " " for c in text).split())


PATS = {p: re.compile(r"(?<!\w)" + re.escape(p) + r"(?!\w)") for p in PHRASES}
con = duckdb.connect()
con.execute(f"create view s as select * from read_parquet('{Path(SILVER).as_posix()}/**/*.parquet')")
total = con.execute("select count(*) from s").fetchone()[0]
frag_sql = " or ".join(f"lower({{col}}) like '%{f}%'" for f in FRAGMENTS)


def collect(col, raw_col):
    rows = con.execute(
        f"select {col}, {raw_col}, count(*) from s where {col} is not null and ({frag_sql.format(col=col)}) group by 1,2").fetchall()
    per_phrase = defaultdict(lambda: {"keys": defaultdict(int), "rows": 0, "raws": defaultdict(int)})
    any_rows = 0
    seen = set()
    for key, raw, n in rows:
        text = alnum_norm(key)
        hit = [p for p, pat in PATS.items() if pat.search(text)]
        if hit:
            seen.add((key, raw))
            any_rows += n
        for p in hit:
            d = per_phrase[p]
            d["keys"][key] += n
            d["rows"] += n
            d["raws"][raw] += n
    return per_phrase, any_rows, rows


def esc(x):
    return (x or "").replace("\r", "\\r").replace("\n", "\\n")


summary = []
for kind, col, raw_col in (("manufacturer", "manufacturer_key", "manufacturer_raw"), ("model", "model_match_key", "model_raw")):
    per_phrase, any_rows, _ = collect(col, raw_col)
    out_rows = []
    for p in PHRASES:
        d = per_phrase.get(p)
        if not d:
            out_rows.append([p, 0, 0, ""])
            continue
        top = sorted(d["raws"].items(), key=lambda x: -x[1])[:3]
        out_rows.append([p, len(d["keys"]), d["rows"], " || ".join(f"{esc(r)[:90]} ({n})" for r, n in top)])
    with (OUT / f"{PREFIX}{kind}_phrases_summary.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(["phrase", f"distinct_{col}", "rows(một dòng có thể khớp nhiều cụm)", "top3_raw_values(rows)"])
        w.writerows(out_rows)
    values = defaultdict(lambda: [0, set(), []])
    for p, d in per_phrase.items():
        for key, n in d["keys"].items():
            values[key][0] = max(values[key][0], n)
            values[key][1].add(p)
    all_keys = sorted(values.items(), key=lambda x: -x[1][0])
    with (OUT / f"{PREFIX}{kind}_values_all.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow([col, "rows", "phrases_matched", "sample_raw"])
        for key, (n, ph, _) in all_keys:
            raw = con.execute(f"select {raw_col}, count(*) c from s where {col} = ? group by 1 order by 2 desc limit 1", [key]).fetchone()
            w.writerow([esc(key), n, "|".join(sorted(ph)), esc(raw[0])[:160] if raw else ""])
    summary.append((kind, any_rows, len(values)))
    print(kind, "rows khớp >= 1 cụm:", any_rows, "| giá trị khác nhau:", len(values))
print("total rows", total)
