"""In mẫu tên sản phẩm được gán cho từng luật (để rà soát nhanh). python rule_samples.py [mã ...] ; không tham số = mọi luật. Seed cố định."""
import sys, random
from common import *
con = connect(True)
codes = sys.argv[1:] or [r[0] for r in con.execute("select distinct ma from assign order by 1").fetchall()]
rnd = random.Random(SEED)
for ma in codes:
    rows = con.execute("select p.ten_thiet_bi, p.n_rows from assign a join prod p using(comparison_key) where a.ma=? order by p.n_rows desc", [ma]).fetchall()
    print(f"== {ma} ({len(rows)} sp)")
    top = rows[:3]; rest = rows[3:]; pick = top + rnd.sample(rest, min(4, len(rest)))
    for n, c in pick: print(f"   {c:>4} {(n or '')[:100]}")
