"""Quyết định duyệt lỗi thời (chỉ đọc): giá trị của quyết định không còn xuất hiện trong Silver run mốc, hoặc key hai phía nay đã khác key lúc duyệt.
Ghi stale_decisions.csv (mỗi dòng một quyết định có vấn đề) và stale_summary.json (đếm theo nhóm).
Nguồn: (a) alias hãng không còn dòng; (b) merge_review_v3.csv (363 cụm, verdict theo tên trong cụm); (c) alias_pairs_resolved.csv (228 cặp);
(d) manufacturer_display_overrides.csv; (e) DUYET_GHI_DE mã 411 (tỉnh); (f) alias_candidates_reviewed_v1.csv (rank)."""
import csv
import json
import re
from collections import Counter

from audit_common import *

con = connect()
keys = {k: n for k, n in con.execute("select manufacturer_key, count(*) from s where manufacturer_key is not null group by 1").fetchall()}
aliases = read_json(ROOT / "config" / "manufacturer_aliases.json")
usage = {r["alias_nguon"]: int(r["so_dong"]) for r in csv.DictReader(open(OUT / "a1_alias_usage.csv", encoding="utf-8-sig"))}
rows, summary = [], {}


def resolve(name):
    """-> (trạng thái, key hiện tại): key_con_dong | alias_con_dong | alias_het_dong | khong_con"""
    if name in keys:
        return "key_con_dong", name
    if name in aliases:
        return ("alias_con_dong" if usage.get(name, 0) > 0 else "alias_het_dong"), aliases[name]
    return "khong_con", None


# (a) alias không còn dòng
a_stale = [(k, v, usage[k]) for k, v in aliases.items() if usage.get(k, 0) == 0]
for k, v, _ in a_stale:
    rows.append(("alias_hang", f"{k} -> {v}", "alias_nguon_khong_con_dong", "alias có trong config nhưng không dòng Silver nào có key trước alias = nguồn"))
summary["a_alias_khong_con_dong"] = {"tong_alias": len(aliases), "khong_con_dong": len(a_stale)}

# (b) merge_review_v3
RX = re.compile(r"^(.*) \(([\d.]+)\)$")
mr = list(csv.DictReader(open(ROOT / "reports/identity_fix_sim/v3/merge_review_v3.csv", encoding="utf-8-sig")))
cnt = Counter()
b_rows = []
for r in mr:
    members = []
    for part in r["ten_hang (so_dong_identified)"].split(" || "):
        m = RX.match(part.strip())
        members.append(m.group(1) if m else part.strip())
    states = [resolve(x) for x in members]
    finals = {f for st, f in states if f}
    n_abs = sum(1 for st, _ in states if st == "khong_con")
    n_dead = sum(1 for st, _ in states if st == "alias_het_dong")
    v = r["verdict"]
    if v == "dong_y":
        status = "nhat_quan" if len(finals) == 1 and n_abs == 0 else ("khong_con_mot_so_ten" if len(finals) <= 1 else "key_hai_phia_da_khac")
    else:                               # tach / loai_ten: cụm KHÔNG được gộp hết thành một key
        status = "nhat_quan" if len(finals) != 1 or len(members) == 1 else "key_hai_phia_da_khac"
        if n_abs and status == "nhat_quan":
            status = "khong_con_mot_so_ten"
    cnt[(v, status)] += 1
    if status != "nhat_quan":
        b_rows.append((r["cluster_id"], v, status, len(members), n_abs, n_dead, len(finals), " || ".join(members)[:150]))
        rows.append(("merge_review_v3", f"cluster {r['cluster_id']} ({v})", status, f"{len(members)} tên; không còn: {n_abs}; alias hết dòng: {n_dead}; số key hiện tại: {len(finals)}"))
summary["b_merge_review_v3"] = {"tong_cum": len(mr), "theo_verdict_va_trang_thai": {f"{k[0]}|{k[1]}": v for k, v in cnt.items()}}
write_csv("stale_merge_review_v3_detail.csv", ["cluster_id", "verdict", "trang_thai", "so_ten", "so_ten_khong_con", "so_alias_het_dong", "so_key_hien_tai", "ten"], b_rows)

# (c) alias_pairs_resolved
pairs = list(csv.DictReader(open(ROOT / "reports/identity_profile/alias_pairs_resolved.csv", encoding="utf-8-sig")))
cc = Counter()
for p in pairs:
    sa, fa = resolve(p["key_a_final"]) if p["key_a_final"] else ("khong_con", None)
    sb, fb = resolve(p["key_b_final"]) if p["key_b_final"] else ("khong_con", None)
    if p["status"] == "cạnh":
        ok = fa is not None and fa == fb
        stt = "nhat_quan" if ok else ("khong_con" if "khong_con" in (sa, sb) else "key_hai_phia_da_khac")
    elif p["status"].startswith("không gộp"):
        ok = not (fa is not None and fa == fb)
        stt = "nhat_quan" if ok else "key_hai_phia_da_gop_nay_lai_ca_khi_quyet_khong_gop"
    else:
        stt = "nhat_quan"
    cc[(p["status"], stt)] += 1
    if stt != "nhat_quan":
        rows.append(("alias_pairs_resolved", f"rank {p['rank']}: {p['key_a_final']} | {p['key_b_final']}", stt, f"trạng thái lúc duyệt: {p['status']}; hiện tại a={sa}->{fa}, b={sb}->{fb}"))
summary["c_alias_pairs_resolved"] = {f"{k[0]}|{k[1]}": v for k, v in cc.items()}

# (d) display overrides
ov = list(csv.DictReader(open(ROOT / "config" / "manufacturer_display_overrides.csv", encoding="utf-8-sig")))
d_gone = [r["manufacturer_key"] for r in ov if r["manufacturer_key"] not in keys]
for k in d_gone:
    rows.append(("manufacturer_display_overrides", k, "key_khong_con_trong_silver", "ghi đè tên hiển thị cho key không còn dòng"))
summary["d_display_overrides"] = {"tong": len(ov), "khong_con_key": len(d_gone), "ds": d_gone[:10]}

# (e) DUYET_GHI_DE mã 411
n411 = con.execute("""select count(distinct source_id) from (select source_id, unnest(from_json(locations_raw, '[{"provCode":"VARCHAR","provName":"VARCHAR"}]')) x
                      from s where locations_raw is not null and json_valid(locations_raw)) where x.provCode = '411'""").fetchone()[0]
summary["e_duyet_ghi_de_411"] = {"so_dong_chua_ma_411": n411, "ghi_chu": "dòng có mã 411 trong locations_raw; ghi đè còn hiệu lực nếu > 0"}
if n411 == 0:
    rows.append(("DUYET_GHI_DE", "411 -> Thành phố Huế", "ma_khong_con_trong_silver", ""))

# (f) cặp rank ngoài alias_pairs: ghi đè rank trong union_find
summary["f_ghi_de_rank"] = {"NO_MERGE": [73, 78, 128, 211, 89], "FORCE_MERGE": [79], "kiem_tra": "xem (c): các cặp 'không gộp (f/ghi đè)' vẫn không bị gộp"}
write_csv("stale_decisions.csv", ["nguon", "quyet_dinh", "trang_thai", "ghi_chu"], rows)
json.dump(summary, open(OUT / "stale_summary.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(json.dumps(summary, ensure_ascii=False, indent=1)[:3500])
