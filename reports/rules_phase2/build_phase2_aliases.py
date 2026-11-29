"""Mục 3 (M5) và 6b: sinh các dòng alias_don của pha 2 cho config/review_decisions.csv.
 - 35 dòng duyet = D của M5_candidates_claude.csv: key có viết tắt trong ngoặc -> key khi bỏ ngoặc (tính lại bằng bộ luật MỚI, vì SE/SAE và luật lỗi gõ có thể đổi key).
 - erba lachemma -> erba lachema (phat_hien_moi.csv PH91).
Chỉ in/ghi ra reports/rules_phase2/new_alias_rows.csv; --write thêm vào config/review_decisions.csv (mỗi lần chạy thay các dòng 'pha2-' cũ).
Chạy: PYTHONPATH=src:reports/rules_phase2 .venv-docker/bin/python reports/rules_phase2/build_phase2_aliases.py [--write]"""
import json
import re
import sys

from common import *
from equipment_normalization import identity
from equipment_normalization import review_decisions as rd
from variants import variant

RX = re.compile(r"\(\s*([A-ZĐ]{2,6})\s*\)")
WHO = "Phú Thanh (duyệt 24/11, theo nhãn AI)"
con = connect()
raws = {m: n for m, n in con.execute("select manufacturer_raw, count(*) from s where manufacturer_raw is not null group by 1").fetchall()}
mans = {m: n for m, n in con.execute("select manufacturer, count(*) from s where manufacturer is not null group by 1").fetchall()}
m5 = read_csv(ROOT / "reports/rules_audit_v1/M5_candidates_claude.csv")
good = {(r["key_co_viet_tat"], r["key_khi_bo_ngoac"]): r for r in m5 if r["duyet"] == "D"}
print("M5: D =", len(good), "| S =", sum(r["duyet"] == "S" for r in m5), "| ? =", sum(r["duyet"] == "?" for r in m5))
off = ("item3a_alias_viet_tat", "item6b_alias_erba")

# 1) cặp (k1, k2) CŨ của từng giá trị gốc (bộ luật cũ: tắt mọi mục pha 2)
old_pair = {}
with variant(("item2_typo_phap_nhan", "item3a_alias_viet_tat", "item3b_token_se_sae", "item4_mua_tai", "item6a_cum_tham_chieu", "item6b_alias_erba")):
    for raw in raws:
        if not RX.search(raw):
            continue
        a, b = identity.manufacturer_key(raw), identity.manufacturer_key(RX.sub(" ", raw))
        if a["manufacturer_status"] == b["manufacturer_status"] == "accepted" and b["manufacturer_key"]:
            old_pair[raw] = (a["manufacturer_key"], b["manufacturer_key"])
# 2) key MỚI trước alias (nguồn alias) và sau alias (đích)
src_rows = {}
with variant(off) as rules:
    base_aliases = dict(rules["aliases"])
    rules["aliases"] = {}
    identity.manufacturer_key.cache_clear()
    pre = {raw: identity.manufacturer_key(raw)["manufacturer_key"] for raw in old_pair}
    pre_wo = {raw: identity.manufacturer_key(RX.sub(" ", raw))["manufacturer_key"] for raw in old_pair}
    rules["aliases"] = base_aliases
    identity.manufacturer_key.cache_clear()
    post_wo = {raw: identity.manufacturer_key(RX.sub(" ", raw)) for raw in old_pair}
new_rows, skipped = {}, []
for raw, pair in old_pair.items():
    if pair not in good:
        continue
    source, target = pre[raw], post_wo[raw]["manufacturer_key"]
    if not source or not target or source == target:
        skipped.append((raw[:50], pair, source, target, "nguồn trùng đích sau luật mới (không cần alias)"))
        continue
    if base_aliases.get(source) == target:
        skipped.append((raw[:50], pair, source, target, "đã có alias y hệt"))
        continue
    if source in base_aliases:
        skipped.append((raw[:50], pair, source, target, f"nguồn đã có alias khác -> {base_aliases[source]}: XEM"))
        continue
    rec = new_rows.setdefault((source, target), {"abbr": good[pair]["viet_tat"], "pair": pair, "rows": 0})
    rec["rows"] += raws[raw]
used_pairs = {r["pair"] for r in new_rows.values()}
print("alias M5 mới:", len(new_rows), "| cặp D có alias:", len(used_pairs), "| bỏ qua:", len(skipped))
for s in skipped:
    print("   bỏ qua:", s)
chains = [k for k, v in new_rows if v in {s for s, _ in new_rows} or v in base_aliases]
print("dây chuyền:", chains)
rows = []
for (source, target), rec in sorted(new_rows.items(), key=lambda kv: -kv[1]["rows"]):
    rows.append(["alias_don", source, target, "gop", f"pha2-M5: viết tắt/địa danh trong ngoặc ({rec['abbr']}) của cùng hãng; nhãn D theo AI, đã duyệt", "reports/rules_audit_v1/M5_candidates_claude.csv", WHO, "2026-11-24"])
erba_src = "erba lachemma"
erba_n = mans.get(erba_src, 0)
rows.append(["alias_don", erba_src, "erba lachema", "gop", f"pha2-erba: lỗi gõ một ký tự của tên hãng ({erba_n} dòng so với 'erba lachema'); phát hiện mới PH91", "reports/rules_audit_v1/phat_hien_moi.csv", WHO, "2026-11-24"])
write_csv("new_alias_rows.csv", rd.COLUMNS, rows)
# Alias cũ có ĐÍCH lại là nguồn của alias mới (dây chuyền) thì đổi đích sang đích của alias mới (alias chỉ áp một bước).
new_map = {r[1]: r[2] for r in rows}
decisions_all = [r for r in rd.load_decisions(ROOT / "config" / "review_decisions.csv") if not r["ly_do"].startswith("pha2-")]
json_path = ROOT / "config" / "manufacturer_aliases.json"
json_aliases = json.loads(json_path.read_text(encoding="utf-8"))
redirects = []
for source, target in json_aliases.items():
    if target in new_map:
        redirects.append(("json", source, target, new_map[target]))
for r in decisions_all:
    if r["loai"] in rd.ALIAS_TYPES and r["gia_tri_b"] in new_map:
        redirects.append((r["loai"], r["gia_tri_a"], r["gia_tri_b"], new_map[r["gia_tri_b"]]))
print("alias cũ phải đổi đích (dây chuyền với alias mới):", len(redirects))
for x in redirects:
    print("   ", x)
write_csv("alias_redirects.csv", ["noi", "alias_nguon", "dich_cu", "dich_moi"], redirects)
if "--write" in sys.argv:
    path = ROOT / "config" / "review_decisions.csv"
    keep = decisions_all
    for r in keep:
        for kind, source, old, new in redirects:
            if kind != "json" and r["gia_tri_a"] == source and r["gia_tri_b"] == old and r["loai"] == kind:
                r["gia_tri_b"] = new
                r["ly_do"] += f" [đích đổi 24/11 từ '{old}' sang '{new}' vì alias M5 mới lấy '{old}' làm nguồn]"
    for kind, source, old, new in redirects:
        if kind == "json":
            json_aliases[source] = new
    json_path.write_text(json.dumps(json_aliases, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    with open(path, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, lineterminator="\r\n")
        w.writerow(rd.COLUMNS)
        w.writerows([[r[c] for c in rd.COLUMNS] for r in keep])
        w.writerows(rows)
    print("đã ghi vào config/review_decisions.csv:", len(rows), "dòng pha2")
