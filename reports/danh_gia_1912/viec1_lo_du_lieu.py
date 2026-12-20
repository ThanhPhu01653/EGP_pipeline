"""Việc 1 (task 19/12): mặt hàng nào trong 50 dòng vidu.xlsx đã 'lộ' trong quá trình phát triển (trước 05/12/2026). CHỈ ĐỌC.
Nguồn bằng chứng: (1) nội dung mọi tệp git theo dõi ở các commit có ngày < 2026-12-05; (2) thông điệp commit; (3) tệp chưa commit trong docs/, reports/ (ngày = mtime, KHÔNG đáng tin).
Chạy: PYTHONPATH=src .venv-docker/bin/python reports/danh_gia_1912/viec1_lo_du_lieu.py"""
import csv, json, re, subprocess, unicodedata, datetime as dt
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "reports" / "danh_gia_1912"
CUT = "2026-12-05"
SCOPE = ("config", "src", "sql", "docs", "reports", "tests", "powerbi", "scripts", "README.md")
BULK_MIN = 8          # tệp khớp >= 8 mặt hàng khác nhau = tệp liệt kê cả bộ (đầu vào / bảng kết quả), không tính là bằng chứng riêng
MAXB = 3_000_000


def nfc_low(s): return re.sub(r"\s+", " ", unicodedata.normalize("NFC", s or "")).lower().strip()
def git(*a, text=True):
    r = subprocess.run(["git", *a], cwd=ROOT, capture_output=True, check=True)
    return r.stdout.decode("utf-8", "replace") if text else r.stdout


def kind(p):
    top = p.split("/")[0]
    return {"config": "config", "src": "src", "sql": "sql", "tests": "tests", "docs": "docs", "reports": "reports", "powerbi": "powerbi"}.get(top, "khac")


items = list(csv.DictReader(open(ROOT / "reports/loai_hang_v1/vidu_rows.csv", encoding="utf-8-sig")))
test20 = {int(r[1]) for r in __import__("openpyxl").load_workbook(ROOT / "reports/kich_ban_kiem_thu/bo_de_20.xlsx", read_only=True)["Bo_de"].iter_rows(values_only=True) if isinstance(r[1], int)}
pats = {}
for r in items:
    n = nfc_low(r["ten"])
    pats[int(r["stt"])] = re.compile(r"(?<!\w)" + re.escape(n) + r"(?!\w)")

# commit < CUT
commits = [l.split("\t") for l in git("log", f"--before={CUT}T00:00:00+07:00", "--format=%H\t%aI\t%s").splitlines()]
print("commit trước", CUT, ":", len(commits))
blob_first = {}           # blob -> (path, commit, date) lần đầu thấy (duyệt từ cũ đến mới)
for h, d, s in reversed(commits):
    for l in git("ls-tree", "-r", "-z", h, "--", *SCOPE).split("\0"):
        if not l: continue
        meta, p = l.split("\t", 1)
        blob = meta.split()[2]
        if (blob, p) not in blob_first: blob_first[(blob, p)] = (h[:7], d[:10])
print("blob (nội dung, đường dẫn) duy nhất:", len(blob_first))

# đọc blob bằng cat-file --batch
keys = list(blob_first)
p = subprocess.Popen(["git", "cat-file", "--batch"], cwd=ROOT, stdin=subprocess.PIPE, stdout=subprocess.PIPE)
hits = defaultdict(list)       # stt -> [(path, commit, date, count, snippet)]
bulk_files = {}
per_file = []                  # (path, commit, date, {stt: (count, snippet)})
for (blob, path) in keys:
    p.stdin.write((blob + "\n").encode()); p.stdin.flush()
    hd = p.stdout.readline().split()
    size = int(hd[2]); data = p.stdout.read(size); p.stdout.read(1)
    if size > MAXB or b"\0" in data[:4096]: continue
    t = nfc_low(data.decode("utf-8", "ignore"))
    found = {}
    for stt, rg in pats.items():
        m = list(rg.finditer(t))
        if m:
            a = m[0].start(); found[stt] = (len(m), t[max(0, a - 70):a + 90].replace("\n", " "))
    if found: per_file.append((path, *blob_first[(blob, path)], found))
p.stdin.close(); p.wait()

for path, c, d, found in per_file:
    if len(found) >= BULK_MIN:
        bulk_files.setdefault(path, (c, d, len(found)))
        continue
    for stt, (n, snip) in found.items(): hits[stt].append((path, c, d, n, snip))
# gộp theo đường dẫn: giữ lần đầu thấy
res = {}
for stt in pats:
    best = {}
    for path, c, d, n, snip in hits.get(stt, []):
        if path not in best or d < best[path][1]: best[path] = (c, d, n, snip)
    res[stt] = best

# thông điệp commit (toàn văn)
msgs = git("log", f"--before={CUT}T00:00:00+07:00", "--format=%h\t%aI\t%B\x01").split("\x01")
cm = defaultdict(list)
for blk in msgs:
    blk = blk.strip()
    if not blk: continue
    h, d, body = (blk.split("\t", 2) + [""])[:3]
    tt = nfc_low(body)
    for stt, rg in pats.items():
        if rg.search(tt): cm[stt].append((h, d[:10]))

# tệp chưa commit (untracked, không bị ignore bởi .gitignore nhưng có thể trong exclude): quét docs/ reports/ theo mtime
untracked = {}
tracked = set(git("ls-files", "-z", "--", "docs", "reports").split("\0"))
for top in ("docs", "reports"):
    for f in (ROOT / top).rglob("*"):
        rel = f.relative_to(ROOT).as_posix()
        if not f.is_file() or rel in tracked or f.suffix.lower() not in (".md", ".csv", ".txt", ".py", ".sql", ".json"): continue
        if f.stat().st_size > MAXB or "danh_gia_1912" in rel: continue
        t = nfc_low(f.read_text("utf-8", "ignore"))
        fo = {s: len(rg.findall(t)) for s, rg in pats.items() if rg.search(t)}
        if fo: untracked[rel] = (dt.datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d"), fo)
unt_bulk = {k for k, v in untracked.items() if len(v[1]) >= BULK_MIN}

rows = []
for r in items:
    stt = int(r["stt"]); ten = r["ten"]
    ntok = len(nfc_low(ten).split())
    ev = res[stt]
    strong = {pth: v for pth, v in ev.items() if kind(pth) in ("tests", "docs", "reports", "powerbi", "sql", "src", "config")}
    specific = {pth: v for pth, v in strong.items() if kind(pth) in ("tests", "docs", "reports", "powerbi")}
    ref_un = {k: (d, fo[stt]) for k, (d, fo) in untracked.items() if stt in fo and k not in unt_bulk}
    if specific or cm.get(stt) or (ntok >= 2 and strong):
        st = "cũ"
    elif strong or ref_un:
        st = "không xác định"
    else:
        st = "mới"
    # độ mạnh: một từ chung chung (1 token) khớp trong tài liệu có thể là nhắc chung chứ không phải ví dụ
    gen = "một từ (có thể nhắc chung)" if ntok == 1 else ""
    ev_txt = "; ".join(f"{pth} [{v[0]} {v[1]}] x{v[2]}" for pth, v in sorted(strong.items(), key=lambda kv: kv[1][1])[:6])
    rows.append(dict(stt_vidu=stt, ten_hang=ten, trong_bo_de_20=("co" if stt in test20 else ""), cu_moi=st, ghi_chu_ten=gen,
                     so_tep_theo_doi=len(strong), so_commit_msg=len(cm.get(stt, [])), so_tep_chua_commit=len(ref_un),
                     bang_chung_theo_doi=ev_txt, commit_msg="; ".join(f"{h} {d}" for h, d in cm.get(stt, [])[:5]),
                     bang_chung_chua_commit="; ".join(f"{k} [mtime {v[0]}]" for k, v in list(ref_un.items())[:6])))
fn = list(rows[0])
with open(OUT / "mat_hang_cu_moi.csv", "w", newline="", encoding="utf-8-sig") as f:
    w = csv.DictWriter(f, fn); w.writeheader(); w.writerows(rows)
json.dump(dict(bulk_tracked=bulk_files, bulk_untracked=sorted(unt_bulk), cut=CUT, n_commits=len(commits)), open(OUT / "viec1_tep_liet_ke_ca_bo.json", "w"), ensure_ascii=False, indent=1)
from collections import Counter
print(Counter(r["cu_moi"] for r in rows), "| trong 20:", Counter(r["cu_moi"] for r in rows if r["trong_bo_de_20"]))
print("tệp liệt kê cả bộ (đã loại):", bulk_files, sorted(unt_bulk))
for r in rows: print(r["stt_vidu"], r["ten_hang"][:30], r["cu_moi"], r["so_tep_theo_doi"], r["so_commit_msg"], r["so_tep_chua_commit"], "|", r["bang_chung_theo_doi"][:140])
