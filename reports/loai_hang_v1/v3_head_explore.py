"""Khảo sát danh từ đầu (task v3 mục 1): độ phủ và các ca xấu đã biết bị loại theo X và độ chi tiết. Chỉ đọc."""
from common import *
import collections, re, sys
con = connect(read_only=True)
rows = con.execute("select p2.comparison_key, p2.ten_hien_thi, a.ma_ho, a.ma_loai_hang, p.n_rows from prod2 p2 join assign2 a using(comparison_key) join prod p using(comparison_key) where a.ma_loai_hang is not null").fetchall()
OPEN = ["hoa chat xet nghiem", "hoa chat", "thuoc thu", "bo kit", "bo", "dung dich", "dinh luong", "xet nghiem", "vat tu", "sinh pham", "kit"]
OPEN.sort(key=lambda s: -len(s.split()))
def toks(n):
    t = norm(n); t = re.sub(r'^[^a-z0-9]+', '', t); return [x for x in re.split(r'[^a-z0-9]+', t) if x]
def head(n, k):
    t = toks(n); changed = True
    while changed and t:
        changed = False
        for o in OPEN:
            ot = o.split()
            if t[:len(ot)] == ot and len(t) > len(ot): t = t[len(ot):]; changed = True; break
    return " ".join(t[:k])
fam = collections.defaultdict(list)
for k, n, h, l, nr in rows: fam[h].append((k, n, nr))
bad_like = {"GIUONG-BN": ["Đệm giường", "Nệm giường"], "PHIM-XQ": ["Đèn đọc phim"], "DIEN-CHAM": ["Dây máy điện châm"], "DAY-NOI-BTD": ["Bộ bơm tiêm"], "SH": ["Bộ nẹp khóa", "Calcium hydroxide"]}
for gran in (1, 2):
  for X in (0.05, 0.10, 0.20):
    for C in (0.0, 0.85):
        tot = lost = totr = lostr = 0; constrained = 0; rej = []
        for h, lst in fam.items():
            N = len(lst)
            c = collections.Counter(head(n, gran) for _, n, _ in lst)
            al = {x for x, v in c.items() if v / N >= X}
            conc = sum(1 for _, n, _ in lst if head(n, gran) in al) / N
            apply = N >= 30 and conc >= C and conc < 1.0 or (N >= 30 and C == 0.0)
            for k, n, nr in lst:
                tot += 1; totr += nr
                if apply and head(n, gran) not in al:
                    lost += 1; lostr += nr
                    for key, pats in bad_like.items():
                        if h == key and any(norm(p) in norm(n) for p in pats): rej.append(n[:40])
        print(f"gran={gran} X={X} C={C}: lost {lost}/{tot} sp = {100*lost/tot:.2f}%, rows {lostr}/{totr} = {100*lostr/totr:.2f}% | bad rejected {len(rej)}: {sorted(set(rej))[:6]}")
