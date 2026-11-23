from common import *
import collections, re
con = connect(read_only=True)
rows = con.execute("select p2.ten_hien_thi, a.ma_ho from prod2 p2 join assign2 a using(comparison_key) where a.ma_loai_hang is not null").fetchall()
OPEN = ["hoa chat", "thuoc thu", "bo", "dung dich", "dinh luong", "xet nghiem"]
OPEN.sort(key=lambda s: -len(s.split()))
def toks(t):
    t = re.sub(r'^[^a-z0-9]+', '', t); return [x for x in re.split(r'[^a-z0-9]+', t) if x]
def head(t):
    t = toks(t); ch = True
    while ch and t:
        ch = False
        for o in OPEN:
            ot = o.split()
            if t[:len(ot)] == ot and len(t) > len(ot): t = t[len(ot):]; ch = True; break
    return t[0] if t else ""
fam = collections.defaultdict(list)
for n, h in rows: fam[h].append(n)
def union(X):
    U = set()
    for h, lst in fam.items():
        c = collections.Counter(head(norm(n)) for n in lst); N = len(lst)
        dom = c.most_common(1)[0][1] / N
        if N >= 30 and dom >= 0.5: U |= {x for x, v in c.items() if v / N >= X}
    return U
for X in (0.25, 0.10, 0.02):
    U = union(X); allv = anyv = 0; ex = []
    for n, h in rows:
        if '+' not in n: continue
        parts = [p for p in norm(n).split('+') if p.strip()]
        if len(parts) < 2: continue
        rec = [head(p) in U for p in parts]
        if all(rec): allv += 1; ex.append(n[:70])
        if sum(rec) >= 2: anyv += 1
    print(X, len(U), "tất cả vế:", allv, " >=2 vế:", anyv)
    if X == 0.25: print(ex[:40])
