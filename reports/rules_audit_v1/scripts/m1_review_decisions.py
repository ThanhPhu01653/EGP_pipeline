"""M1 (chỉ đọc): đổi các quyết định theo VỊ TRÍ (rank) trong union_find_aliases.py (NO_MERGE, FORCE_MERGE, BRIDGE_106, BRIDGE_ROCHE, MANUAL_ALIASES)
sang bảng quyết định theo NỘI DUNG (config/review_decisions.csv: loai, gia_tri_a, gia_tri_b, quyet_dinh, ly_do, bang_chung, nguoi_duyet, ngay),
rồi dựng lại cụm chỉ từ bảng đó (không dùng rank) và so với reports/identity_profile/alias_clusters.csv và alias hiện tại trong config.
Ghi: M1_review_decisions_simulated.csv (bảng quyết định mô phỏng) và M1_result.json. KHÔNG ghi config."""
import csv
import json
from collections import defaultdict

from audit_common import *

IP = ROOT / "reports" / "identity_profile"
reviewed = list(csv.DictReader(open(IP / "alias_candidates_reviewed_v1.csv", encoding="utf-8-sig")))
pairs = {int(r["rank"]): r for r in csv.DictReader(open(IP / "alias_pairs_resolved.csv", encoding="utf-8-sig"))}
clusters_csv = list(csv.DictReader(open(IP / "alias_clusters.csv", encoding="utf-8-sig")))

NO_MERGE = {73, 78, 128, 211, 89}
FORCE_MERGE = {79}
BRIDGE_106 = [107, 126, 136, 151, 162, 213]
BRIDGE_ROCHE = [55, 83, 91]
MANUAL_ALIASES = {"nhựa y tế vn": "nhựa y tế việt nam", "cố phần nhựa y tế việt nam mpv": "nhựa y tế việt nam", "nhựa y tế viêt nam": "nhựa y tế việt nam",
                  "cycp nhựa y tế việt nam": "nhựa y tế việt nam", "nhựa y tế việt nam công ty cổ phần nhựa y tế việt nam": "nhựa y tế việt nam"}

# --- sinh bảng quyết định theo nội dung (một lần, từ rank) ---
dec = []
anchor = pairs[106]["key_a_final"]
roche = next(r["target"] for r in clusters_csv if r["member_key"] == "roche diagnostic")
for rank, p in sorted(pairs.items()):
    a, b = p["key_a_final"], p["key_b_final"]
    if not a or not b:
        dec.append(("alias_cap", p["key_a_old"], p["key_b_old"], "thieu_key", f"không ánh xạ được sang key cuối (rank {rank})", "alias_pairs_resolved.csv", "", ""))
        continue
    label = p["label"]
    if rank in NO_MERGE:
        q, why = "khong_gop", "ghi đè: chủ dự án quyết không gộp (gợi ý fuzzy sai: hai công ty khác nhau)"
    elif rank in FORCE_MERGE:
        q, why = "gop", "ghi đè: chủ dự án quyết gộp"
    else:
        q = "gop" if (label.lower().startswith("t") or label.lower().startswith("check")) else "khong_gop"
        why = f"nhãn duyệt '{label}'"
    dec.append(("alias_cap", a, b, q, why, "alias_candidates_reviewed_v1.csv", "chu_du_an", ""))
for rank in BRIDGE_106:
    for side in ("key_a_final", "key_b_final"):
        k = pairs[rank][side]
        if k and k != anchor:
            dec.append(("alias_cau_noi", anchor, k, "gop", "cầu nối do chủ dự án chỉ định vào cụm của cặp rank 106", "union_find_aliases.py BRIDGE_106", "chu_du_an", ""))
for rank in BRIDGE_ROCHE:
    for side in ("key_a_final", "key_b_final"):
        k = pairs[rank][side]
        if k and k != roche:
            dec.append(("alias_cau_noi", roche, k, "gop", "cầu nối do chủ dự án chỉ định vào hãng roche diagnostic", "union_find_aliases.py BRIDGE_ROCHE", "chu_du_an", ""))
for k, v in MANUAL_ALIASES.items():
    dec.append(("alias_don", k, v, "gop", "biến thể chính tả của Nhựa y tế Việt Nam (quyết định 25/10)", "kr_tnt_keys.csv", "chu_du_an", "2026-10-25"))
write_csv("M1_review_decisions_simulated.csv", ["loai", "gia_tri_a", "gia_tri_b", "quyet_dinh", "ly_do", "bang_chung", "nguoi_duyet", "ngay"], dec)

# --- dựng lại cụm CHỈ từ bảng theo nội dung ---
parent = {}


def find(x):
    parent.setdefault(x, x)
    while parent[x] != x:
        parent[x] = parent[parent[x]]
        x = parent[x]
    return x


for loai, a, b, q, *_ in dec:
    if loai in ("alias_cap", "alias_cau_noi") and q == "gop" and a and b and a != b:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
groups = defaultdict(set)
for k in list(parent):
    groups[find(k)].add(k)
sim = {frozenset(m) for m in groups.values() if len(m) > 1}
cur = defaultdict(set)
for r in clusters_csv:
    cur[r["cluster_id"]].add(r["member_key"])
now = {frozenset(m) for m in cur.values()}
only_sim = sim - now
only_now = now - sim
cfg_alias = read_json(ROOT / "config" / "manufacturer_aliases.json")
manual_in_cfg = {k: cfg_alias.get(k) for k in MANUAL_ALIASES}
res = {
    "so_quyet_dinh_theo_noi_dung": len(dec), "so_cum_hien_tai_alias_clusters_csv": len(now), "so_cum_mo_phong_M1": len(sim),
    "trung_100_phan_tram_cum": not only_sim and not only_now, "cum_chi_co_o_mo_phong": [sorted(c) for c in only_sim][:5], "cum_chi_co_o_hien_tai": [sorted(c) for c in only_now][:5],
    "alias_tay_khop_config": {k: (v == manual_in_cfg[k]) for k, v in MANUAL_ALIASES.items()},
    "so_muc_va_chuyen_duoc": {"NO_MERGE": len(NO_MERGE), "FORCE_MERGE": len(FORCE_MERGE), "BRIDGE_106": len(BRIDGE_106), "BRIDGE_ROCHE": len(BRIDGE_ROCHE), "MANUAL_ALIASES": len(MANUAL_ALIASES)},
    "so_cap_thieu_key": sum(1 for d in dec if d[3] == "thieu_key"),
}
json.dump(res, open(OUT / "M1_result.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(res, ensure_ascii=False, indent=1))
