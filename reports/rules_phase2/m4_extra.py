"""Mục 2 (M4): luật chung 'token cuối cách một token pháp nhân Latin dài >= 6 ký tự không quá 1 sửa' -> kiểm trên 75 key của M4_candidates_claude.csv (bộ kiểm thử)
và liệt kê MỌI key ngoài 75 mà luật bắt được vào M4_extra.csv (để chủ dự án xem; có extra thì DỪNG trước khi chạy Silver).
So key TRƯỚC ALIAS (alias rỗng) khi bật/tắt mục 2 trên mọi giá trị hãng của Silver run mốc."""
from common import *
from equipment_normalization import identity
from variants import variant

con = connect()
mans = {m: (n, ni) for m, n, ni in con.execute("select manufacturer, count(*), count(*) filter (where identity_tier='identified') from s where manufacturer is not null group by 1").fetchall()}
test = {r["key_truoc_alias"]: r for r in read_csv(ROOT / "reports/rules_audit_v1/M4_candidates_claude.csv")}
assert len(test) == 75


def pre_alias_keys(off):
    out = {}
    with variant(off) as rules:
        rules["aliases"] = {}
        identity.manufacturer_key.cache_clear()
        for m in mans:
            d = identity.manufacturer_key(m)
            out[m] = (d["manufacturer_key"], d["manufacturer_status"])
    return out


off_all = ("item3b_token_se_sae", "item3a_alias_viet_tat", "item4_mua_tai", "item6a_cum_tham_chieu", "item6b_alias_erba")
before = pre_alias_keys(off_all + ("item2_typo_phap_nhan",))
after = pre_alias_keys(off_all)
changed = {}
for m in mans:
    if before[m] != after[m]:
        changed.setdefault(before[m][0], []).append((m, after[m]))
caught = set(changed)
missing = [k for k in test if k not in caught]
extra = sorted(k for k in caught if k not in test and k is not None)
print("bộ kiểm thử 75; luật bắt được key cũ:", len(caught), "| trong 75:", len(set(test) & caught), "| thiếu:", len(missing), "| ngoài 75 (extra):", len(extra))
rows = []
for k in extra:
    items = changed[k]
    key_new = items[0][1][0]
    rows.append((k, key_new, ";".join(x[0][:60].replace("\n", " ") for x in items[:3]), sum(mans[x[0]][0] for x in items), sum(mans[x[0]][1] for x in items), "", ""))
write_csv("M4_extra.csv", ["key_truoc_alias", "key_sau_luat", "gia_tri_goc_vi_du", "so_dong", "so_dong_identified", "duyet (D = đúng là lỗi gõ pháp nhân, S = bắt nhầm)", "ghi_chu"], rows)
for k in missing:
    print("THIẾU:", k, "->", before and [after[m] for m in mans if before[m][0] == k][:1])
print({"extra_dong": sum(r[3] for r in rows)})
for r in rows[:40]:
    print("  ", r[0], "->", r[1], "|", r[3])
