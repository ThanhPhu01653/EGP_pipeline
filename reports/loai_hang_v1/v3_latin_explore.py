from common import *
import collections, re, unicodedata, csv
con = connect(read_only=True)
names = [r[0] for r in con.execute("select ten_hien_thi from prod2 where ten_hien_thi is not null").fetchall()]
alts = set()
def add(spec):
    for item in (spec or '').split(';'):
        for a in item.split('|'):
            a = a.strip()
            if re.fullmatch(r'[a-z0-9]{2,4}', a): alts.add(a)
for r in csv.DictReader(open(ROOT/'config/loai_hang_rules.csv', encoding='utf-8-sig')): add(r['tu_bat_buoc']); add(r['tu_loai_tru'])
for r in csv.DictReader(open(ROOT/'config/loai_hang_truc.csv', encoding='utf-8-sig')): add(r['mau_nhan_dien']); add(r['mau_loai_tru'])
alts = {a for a in alts if re.search('[a-z]', a)}
def has_dia(tok):
    d = unicodedata.normalize('NFD', tok.lower())
    return 'đ' in tok.lower() or any(unicodedata.category(c) == 'Mn' for c in d)
tot = collections.Counter(); acc = collections.Counter(); ex = collections.defaultdict(collections.Counter)
for n in names:
    seen = {}
    for tok in re.findall(r"[^\W_]+", n.lower()):
        nt = norm(tok)
        if nt in alts:
            seen[nt] = seen.get(nt, False) or has_dia(tok)
            if has_dia(tok): ex[nt][tok] += 1
    for a, d in seen.items():
        tot[a] += 1; acc[a] += d
print(f"{len(alts)} mẫu ngắn")
for a in sorted(alts, key=lambda a: -(acc[a] / tot[a] if tot[a] else 0)):
    if tot[a]: print(f"{a:6} tổng {tot[a]:6} có dấu {acc[a]:6} tỷ lệ {acc[a]/tot[a]:.2f}  {ex[a].most_common(3)}")
    else: print(f"{a:6} không xuất hiện")
