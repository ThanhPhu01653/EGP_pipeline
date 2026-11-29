"""Việc 2 (v1.5): gom cặp alias đã duyệt bằng Union-Find, sinh alias_clusters.csv.

Chạy: cd /project && PYTHONPATH=src ./.venv-docker/bin/python reports/identity_profile/union_find_aliases.py
Chỉ đọc Silver + key_row_counts.parquet; KHÔNG ghi config (xem --write-config).

Key hai phía "sau Phần 1": CSV duyệt được tạo từ key cũ (trước 1a/1b/1c). Ta ánh xạ
key cũ -> key cuối bằng DỮ LIỆU: với mỗi giá trị hãng gốc, key trạng thái "tắt 1a/1b/1c"
(= key cũ) và key theo code hiện tại; key cũ -> key cuối có nhiều dòng nhất.
Không chuẩn hóa lại chuỗi key (làm vậy sẽ cho kết quả khác code thật, vd 'erba lachema sro').
"""
import copy
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, "src")
sys.path.insert(0, "reports/identity_profile")
import measure_v15_steps as m  # noqa: E402
from equipment_normalization import identity  # noqa: E402
from equipment_normalization import review_decisions as rd  # noqa: E402

OUT = Path("reports/identity_profile")
REVIEWED = OUT / "alias_candidates_reviewed_v1.csv"

# Quyết định không gộp / cầu nối / alias tay KHÔNG còn nằm trong file này (trước đây NO_MERGE, FORCE_MERGE, BRIDGE_106, BRIDGE_ROCHE, MANUAL_ALIASES theo rank):
# chúng là các dòng của config/review_decisions.csv, khóa theo NỘI DUNG (key hãng cuối). Chạy lại sinh cùng cụm dù rank đổi.
DECISIONS = rd.load_decisions()
PAIR_DECISION = {frozenset((r["gia_tri_a"], r["gia_tri_b"])): r["quyet_dinh"] for r in rd.rows_of(DECISIONS, "alias_cap")}
BRIDGES = [(r["gia_tri_a"], r["gia_tri_b"]) for r in rd.rows_of(DECISIONS, "alias_cau_noi")]


class UnionFind:
    def __init__(self):
        self.parent = {}

    def find(self, x):
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra


def is_edge(label, key_a, key_b):
    """Cặp có dòng trong bảng quyết định thì theo bảng (gop/khong_gop; da_xoa = coi như không có); chưa có dòng thì theo nhãn duyệt (t/check) và được đếm là 'chưa có trong bảng'."""
    decision = PAIR_DECISION.get(frozenset((key_a, key_b)))
    if decision == "gop":
        return True
    if decision == "khong_gop":
        return False
    label = label.strip().lower()
    return label.startswith("t") or label.startswith("check")


EXISTING_ALIASES_PATH = OUT / "manufacturer_aliases_v14_backup.json"
# Alias tay (viết tắt, biến thể chính tả): dòng alias_don của config/review_decisions.csv.
MANUAL_ALIASES = {r["gia_tri_a"]: r["gia_tri_b"] for r in rd.rows_of(DECISIONS, "alias_don")}


def load_existing():
    return json.loads(EXISTING_ALIASES_PATH.read_text(encoding="utf-8"))


def alnum_tokens(raw):
    return " ".join("".join(c if c.isalnum() else " " for c in raw.casefold()).split())


def build_old_to_final(existing):
    raws, _ = m.raw_counts()
    identity.load_rules()
    # Ghim alias = 2 alias cũ để kết quả không phụ thuộc config đã bị ghi lần trước.
    identity.IDENTITY_RULES["aliases"] = dict(existing)
    base = copy.deepcopy(identity.IDENTITY_RULES)
    m.set_state(base, a=False, b=False, c=False)
    old = m.snapshot(raws)
    m.set_state(base, a=True, b=True, c=True)
    new = m.snapshot(raws)
    votes = defaultdict(Counter)
    for raw, n in raws.items():
        ko, so = old[raw]
        kn, sn = new[raw]
        if so == "accepted" and sn == "accepted":
            votes[ko][kn] += n
    # Dự phòng: key cũ không còn tồn tại ở trạng thái "tắt" (vd 'canterbury … ltd niu
    # di lân' từ trước khi origins có alias nước) -> khớp theo chuỗi chữ/số của giá trị gốc.
    token_votes = defaultdict(Counter)
    for raw, n in raws.items():
        kn, sn = new[raw]
        if isinstance(raw, str) and sn == "accepted":
            token_votes[alnum_tokens(raw)][kn] += n
    fallback = {k: c.most_common(1)[0][0] for k, c in token_votes.items()}
    return {ko: c.most_common(1)[0][0] for ko, c in votes.items()}, votes, fallback


def main(write_config=False):
    existing = load_existing()
    old_to_final, votes, fallback = build_old_to_final(existing)
    used_fallback = []
    ambiguous = {ko: dict(c) for ko, c in votes.items() if len(c) > 1}
    counts = {r["manufacturer_key"]: r["rows"]
              for r in pq.read_table(OUT / "key_row_counts.parquet").to_pylist()
              if r["manufacturer_status"] == "accepted"}

    rows = list(csv.DictReader(open(REVIEWED, encoding="utf-8-sig")))
    uf = UnionFind()
    pair_rows, missing = [], []
    node_rank = {}   # key cuối -> các rank liên quan

    def final(old_key):
        if old_key in old_to_final:
            return old_to_final[old_key]
        # key cũ không còn giá trị gốc tương ứng: nếu đã là key cuối thì giữ
        if old_key in counts:
            return old_key
        if old_key in fallback:
            used_fallback.append((old_key, fallback[old_key]))
            return fallback[old_key]
        missing.append(old_key)
        return None

    for r in rows:
        rank = int(r["rank"])
        ka, kb = final(r["key_a"]), final(r["key_b"])
        edge = is_edge(r["accepted"], ka, kb) if ka and kb else False
        if ka is None or kb is None:
            status = "thiếu key"
        elif not edge:
            status = "không gộp (theo bảng quyết định)" if PAIR_DECISION.get(frozenset((ka, kb))) == "khong_gop" else "không gộp"
        elif ka == kb:
            status = "đã gộp bởi quy tắc"
        else:
            status = "cạnh"
            uf.union(ka, kb)
        if ka:
            node_rank.setdefault(ka, set()).add(rank)
        if kb:
            node_rank.setdefault(kb, set()).add(rank)
        pair_rows.append({"rank": rank, "key_a_old": r["key_a"], "key_b_old": r["key_b"],
                          "key_a_final": ka, "key_b_final": kb,
                          "label": r["accepted"].strip(), "status": status})

    # Cầu nối do chủ dự án chỉ định: dòng alias_cau_noi (khóa theo key cuối, không theo rank).
    bridge_log = []
    for ka_, kb_ in BRIDGES:
        if ka_ != kb_:
            uf.union(ka_, kb_)
            bridge_log.append((ka_, kb_))

    clusters = defaultdict(set)
    for k in list(uf.parent):
        clusters[uf.find(k)].add(k)
    clusters = [c for c in clusters.values() if len(c) > 1]

    alias_map, out_rows, flagged = {}, [], 0
    clusters.sort(key=lambda c: -sum(counts.get(k, 0) for k in c))
    for cid, members in enumerate(clusters, 1):
        target = max(members, key=lambda k: (counts.get(k, 0), k))
        first = target.split()[0]
        flag_size = len(members) > 5
        flag_first = any(k.split()[0] != first for k in members)
        flag = flag_size or flag_first
        flagged += flag
        for k in sorted(members, key=lambda k: -counts.get(k, 0)):
            if k != target:
                alias_map[k] = target
            out_rows.append({
                "cluster_id": cid, "cluster_size": len(members), "member_key": k,
                "rows": counts.get(k, 0), "is_target": k == target, "target": target,
                "flag_size_gt5": flag_size,
                "flag_first_word_differs": k.split()[0] != first,
                "ranks": ",".join(str(x) for x in sorted(node_rank.get(k, ()))),
            })

    # Kiểm tra: không dây chuyền, không xung đột với alias cũ.
    chains = [k for k, v in alias_map.items() if v in alias_map]
    conflicts = [k for k, v in existing.items() if k in alias_map and alias_map[k] != v]
    existing_targets_as_source = [v for v in existing.values() if v in alias_map]
    manual_conflicts = [k for k, v in MANUAL_ALIASES.items()
                        if (k in alias_map and alias_map[k] != v) or v in alias_map
                        or (k in existing and existing[k] != v)]
    manual_rows = {k: counts.get(k, 0) for k in MANUAL_ALIASES}
    final_alias = dict(alias_map)
    final_alias.update(existing)
    final_alias.update(MANUAL_ALIASES)
    chains_final = [k for k, v in final_alias.items() if v in final_alias]

    with open(OUT / "alias_clusters.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(out_rows[0]))
        w.writeheader()
        w.writerows(out_rows)
    with open(OUT / "alias_pairs_resolved.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(pair_rows[0]))
        w.writeheader()
        w.writerows(pair_rows)

    st = Counter(p["status"] for p in pair_rows)
    print("Số cặp:", len(pair_rows), dict(st))
    print("Key cũ không tìm được key cuối:", len(set(missing)), sorted(set(missing))[:10])
    print("Key cũ ứng với >1 key cuối (lấy nhiều dòng nhất):", len(ambiguous))
    print("Số cụm:", len(clusters), "| cụm gắn cờ:", flagged,
          "| tổng member:", sum(len(c) for c in clusters))
    print("Số alias mới:", len(alias_map), "| alias cũ giữ:", len(existing))
    print("Dây chuyền (mới):", chains, "| dây chuyền (sau gộp cũ):", chains_final)
    print("Xung đột với alias cũ:", conflicts, "| đích alias cũ bị coi là nguồn:",
          existing_targets_as_source)
    print("Cầu nối:", len(bridge_log))
    print("Dùng khớp dự phòng:", used_fallback)
    for p in pair_rows:
        if p["rank"] == 188:
            print("rank 188:", p)
    print("Alias tay: số dòng key nguồn:", manual_rows, "| xung đột:", manual_conflicts)
    print("Tổng alias ghi config:", len(final_alias))
    for cid in sorted({r["cluster_id"] for r in out_rows}):
        mem = [r for r in out_rows if r["cluster_id"] == cid]
        if mem[0]["cluster_size"] > 5 or any(r["flag_first_word_differs"] for r in mem):
            print(f"  CỜ cụm {cid} (đích {mem[0]['target']!r}, {len(mem)} member):",
                  [(r["member_key"], r["rows"]) for r in mem])
    if write_config:
        Path("config/manufacturer_aliases.json").write_text(
            json.dumps(final_alias, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("Đã ghi config/manufacturer_aliases.json:", len(final_alias), "alias")


if __name__ == "__main__":
    main(write_config="--write-config" in sys.argv)
