"""Thăm dò luật: python probe.py "tu1;tu2|tu3" "loai1|loai2"  -> số sản phẩm/dòng sạch theo đơn vị gốc + tên mẫu."""
import sys, collections
from common import *
from engine import *
con = connect(True)
rows = con.execute("select comparison_key, ten_thiet_bi, base_unit, n_rows, n_clean from prod where ten_thiet_bi is not null").fetchall()
req = [item_regex(x) for x in sys.argv[1].split(";") if x.strip()]
exc = [item_regex(x) for x in re.split(r"[;|]", sys.argv[2]) if x.strip()] if len(sys.argv) > 2 else []
byunit = collections.defaultdict(lambda: [0, 0, 0]); names = collections.Counter()
for k, n, u, nr, nc in rows:
    t = norm(n)
    if all(r.search(t) for r in req) and not any(r.search(t) for r in exc):
        b = byunit[u]; b[0] += 1; b[1] += nr; b[2] += nc; names[(t[:90], u)] += nr
print("tổng sp", sum(v[0] for v in byunit.values()), "dòng", sum(v[1] for v in byunit.values()), "sạch", sum(v[2] for v in byunit.values()))
print({u: v for u, v in sorted(byunit.items(), key=lambda x: -x[1][1])[:6]})
lim = int(sys.argv[3]) if len(sys.argv) > 3 else 14
for (t, u), c in names.most_common(lim): print("  ", c, u, t)
