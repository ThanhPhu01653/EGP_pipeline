from common import *
import collections, re
exec(open('reports/loai_hang_v1/v3_head_explore.py').read().split("bad_like =")[0].split("con = connect")[0]) if False else None
con = connect(read_only=True)
rows = con.execute("select p2.comparison_key, p2.ten_hien_thi, a.ma_ho, a.ma_loai_hang, p.n_rows from prod2 p2 join assign2 a using(comparison_key) join prod p using(comparison_key) where a.ma_loai_hang is not null").fetchall()
OPEN = ["hoa chat xet nghiem", "hoa chat", "thuoc thu", "bo kit", "bo", "dung dich", "dinh luong", "xet nghiem", "vat tu", "sinh pham", "kit"]
OPEN.sort(key=lambda s: -len(s.split()))
def toks(n):
    t = norm(n); t = re.sub(r'^[^a-z0-9]+', '', t); return [x for x in re.split(r'[^a-z0-9]+', t) if x]
def head(n, k=1):
    t = toks(n); changed = True
    while changed and t:
        changed = False
        for o in OPEN:
            ot = o.split()
            if t[:len(ot)] == ot and len(t) > len(ot): t = t[len(ot):]; changed = True; break
    return " ".join(t[:k])
fam = collections.defaultdict(list)
for k, n, h, l, nr in rows: fam[h].append((k, n, nr))
for D in (0.5,):
  print("GRAN1")
  for X in (0.10, 0.15, 0.20, 0.25, 0.30):
    tot = lost = totr = lostr = 0; fams = 0; tail = collections.Counter()
    for h, lst in fam.items():
        N = len(lst); c = collections.Counter(head(n) for _, n, _ in lst)
        dom = c.most_common(1)[0][1] / N
        apply = N >= 30 and dom >= D
        al = {x for x, v in c.items() if v / N >= X}
        fams += apply
        for k, n, nr in lst:
            tot += 1; totr += nr
            if apply and head(n) not in al:
                lost += 1; lostr += nr; tail[(h, head(n))] += 1
    print(f"D={D} X={X}: ap dụng {fams} họ; mất {lost}/{tot} sp = {100*lost/tot:.2f}%, dòng {lostr}/{totr} = {100*lostr/totr:.2f}%")
    if X in (0.10, 0.25):
        print("   top đuôi bị loại:", tail.most_common(25))
