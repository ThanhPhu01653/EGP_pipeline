"""Mục 0: Bronze mới (sau crawl 22-23/11) so với Silver hiện hành (run 20261115_184419_043679): số dòng theo chunk. Chỉ đọc."""
import glob, os, re, collections, json
import duckdb
b = {}
for f in glob.glob("data/bronze/equipments/**/*.jsonl", recursive=True):
    k = re.search(r"equipments_(\d{4}-\d{2}-\d{2}_\d{4}-\d{2}-\d{2})", f).group(1)
    with open(f, "rb") as fh: b[k] = sum(1 for line in fh if line.strip())
s = {}
con = duckdb.connect()
for f in glob.glob("data/silver/equipments/**/*.parquet", recursive=True):
    k = re.search(r"equipments_(\d{4}-\d{2}-\d{2}_\d{4}-\d{2}-\d{2})", f).group(1)
    s[k] = con.execute(f"select count(*) from read_parquet('{f}')").fetchone()[0]
ck = json.load(open("config/equipments_checkpoint.json", encoding="utf-8"))["completed"]
new = sorted(set(b) - set(s)); diff = {k: (s[k], b[k]) for k in s if k in b and s[k] != b[k]}
print("Bronze dòng", sum(b.values()), "chunk", len(b), "| Silver dòng", sum(s.values()), "chunk", len(s))
print("chunk mới (chưa có trong Silver):", [(k, b[k]) for k in new])
print("chunk cũ có số dòng đổi:", {k: v for k, v in sorted(diff.items())})
print("tổng dòng thêm vào chunk cũ:", sum(v[1] - v[0] for v in diff.values()), "| tổng dòng thêm vào chunk mới:", sum(b[k] for k in new))
print("checkpoint: số chunk", len(ck), "tổng rows", sum(v["rows"] for v in ck.values()), "| chunk chưa đóng:", [k for k, v in ck.items() if not v.get("closed")], "| coverage cuối:", ck[sorted(ck)[-1]]["coverage"])
print("khớp checkpoint vs Bronze:", all(ck[k]["rows"] == b.get(k) for k in ck if k in b), [k for k in ck if ck[k]["rows"] != b.get(k)])
