"""Sinh lại alias hãng theo luật chọn tên đại diện mới (chốt 15/11): chỉ đổi NHÃN đại diện, không đổi thành phần cụm.

Đầu vào : reports/identity_fix_sim/v4b/B_clusters_v4b.csv (cụm + số dòng identified từng tên, nguồn: mô phỏng v4b đã áp ở Silver run 20261115_142158_233364),
          config/manufacturer_aliases.json hiện tại (144 alias gốc + 1.675 alias v4b), config/alias_representative_rules.json.
Đầu ra  : reports/identity_fix_sim/v5_rep/*.csv và (với --write) config/manufacturer_aliases.json mới.
Alias chỉ tra một lần: mọi đích là đại diện, đại diện không là khóa nguồn, không dây chuyền.

Chạy: cd /project && PYTHONPATH=src .venv-docker/bin/python reports/identity_fix_sim/v5_rep/regen_aliases.py [--write]
"""
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "src"))
from project_paths import project_root  # noqa: E402

from equipment_normalization import identity_fixes as fx  # noqa: E402

ROOT = project_root()
OUT = ROOT / "reports/identity_fix_sim/v5_rep"
V4B = ROOT / "reports/identity_fix_sim/v4b"
CONFIG = ROOT / "config/manufacturer_aliases.json"
RX = re.compile(r"^(.*) \((\d+)\)$")
fmt = lambda n: f"{int(n):,}".replace(",", ".")


def write_csv(name, headers, rows):
    with open(OUT / name, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(headers)
        w.writerows(rows)


clusters = []          # list of (id_v4b, {key: rows})
with open(V4B / "B_clusters_v4b.csv", encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        names = {}
        for part in r["ten_hang (so_dong)"].split(" || "):
            m = RX.match(part)
            names[m.group(1)] = int(m.group(2))
        assert len(names) == int(r["so_ten"])
        clusters.append((int(r["cum"]), names))
OLD_RULE = {"location_phrases": ()}
changed, new_map, old_map = [], {}, {}
for cid, names in clusters:
    members = frozenset(names)
    old_rep = fx.choose_representative(members, names, OLD_RULE)
    new_rep = fx.choose_representative(members, names)
    for k in members:
        if k != old_rep:
            old_map[k] = old_rep
        if k != new_rep:
            new_map[k] = new_rep
    if old_rep != new_rep:
        why = ("đại diện cũ chứa từ địa điểm" if fx.has_location_word(old_rep) else "?") + (
            "" if any(not fx.has_location_word(k) for k in members) else "; mọi tên đều chứa -> giữ luật cũ")
        changed.append((cid, len(members), sum(names.values()), old_rep, names[old_rep], new_rep, names[new_rep], why))
# đối chiếu: luật cũ tái hiện đúng alias v4b đã áp
v4b_map = {r["manufacturer_key"]: r["dai_dien"] for r in csv.DictReader(open(V4B / "alias_map_v4b.csv", encoding="utf-8-sig", newline=""))}
assert old_map == v4b_map, "luật cũ không tái hiện alias v4b"
assert len(clusters) == 1079
rows_of = {k: n for _, names in clusters for k, n in names.items()}

# bảng 30 cụm lớn nhất (theo tổng dòng) và các cụm đáng ngờ trong rep_names_suspect.csv
cl_sorted = sorted(clusters, key=lambda c: (-sum(c[1].values()), min(c[1])))
new_rep_of = {}
old_rep_of = {}
for cid, names in clusters:
    members = frozenset(names)
    new_rep_of[cid] = fx.choose_representative(members, names)
    old_rep_of[cid] = fx.choose_representative(members, names, OLD_RULE)
write_csv("rep_changes.csv", ["cum_v4b", "so_ten", "tong_dong", "dai_dien_cu", "dong_dai_dien_cu", "dai_dien_moi", "dong_dai_dien_moi", "ghi_chu"], sorted(changed, key=lambda r: -r[2]))
top30 = [(i, cid, len(n), sum(n.values()), old_rep_of[cid], new_rep_of[cid], "ĐỔI" if old_rep_of[cid] != new_rep_of[cid] else "")
         for i, (cid, n) in enumerate(cl_sorted[:30], 1)]
write_csv("rep_top30_old_new.csv", ["hang", "cum_v4b", "so_ten", "tong_dong", "dai_dien_cu", "dai_dien_moi", "doi"], top30)
# rep_names_suspect.csv của v4b được lập theo id cụm v4b ("cum")
suspect = []
with open(V4B / "rep_names_suspect.csv", encoding="utf-8-sig", newline="") as f:
    for r in csv.DictReader(f):
        cid = int(r["cum"])
        suspect.append((cid, int(r["so_ten"]), int(r["tong_dong"]), r["ten_dai_dien"], new_rep_of[cid], "ĐỔI" if r["ten_dai_dien"] != new_rep_of[cid] else "giữ"))
        assert r["ten_dai_dien"] == old_rep_of[cid]
write_csv("rep_suspect_old_new.csv", ["cum_v4b", "so_ten", "tong_dong", "dai_dien_cu", "dai_dien_moi", "ket_qua"], suspect)
write_csv("alias_map_v5.csv", ["manufacturer_key", "dai_dien", "so_dong_identified"], sorted(((k, v, rows_of[k]) for k, v in new_map.items()), key=lambda r: (-r[2], r[0])))

# config mới: alias gốc (khóa không thuộc bản đồ v4b) với đích viết lại theo đại diện mới + bản đồ mới
cur = json.loads(CONFIG.read_bytes().decode("utf-8"))
base = {k: v for k, v in cur.items() if k not in v4b_map}
assert len(base) == 144 and len(cur) == 1819, (len(base), len(cur))
new_cfg, retargeted = {}, []
for k, v in base.items():
    t = new_map.get(v, v)
    if t != v:
        retargeted.append((k, v, t))
    new_cfg[k] = t
for k, v in new_map.items():
    assert k not in new_cfg, f"khóa trùng alias gốc: {k}"
    new_cfg[k] = v
assert all(v not in new_cfg for v in new_cfg.values()), "có dây chuyền"
assert all(k != v for k, v in new_cfg.items())
write_csv("config_retargeted_base_aliases.csv", ["alias_goc_key", "dich_truoc", "dich_moi"], retargeted)
n_target_changed_v4b = sum(1 for k, v in v4b_map.items() if new_map.get(k) != v)
print(f"cụm: {len(clusters)}; đổi đại diện: {len(changed)}; alias v4b {len(v4b_map)} -> v5 {len(new_map)} (đích/khóa đổi: {n_target_changed_v4b}); alias gốc viết lại đích: {len(retargeted)}; config mới: {len(new_cfg)} alias")
if "--write" in sys.argv:
    raw = CONFIG.read_bytes().decode("utf-8")
    text = json.dumps(new_cfg, ensure_ascii=False, indent=2) + ("\n" if raw.endswith("\n") else "")
    CONFIG.write_bytes(text.encode("utf-8"))
    print("đã ghi", CONFIG)
