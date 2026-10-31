"""Đo số key accepted theo từng bước 1a/1b/1c của identity v1.5 (chỉ đọc Silver).

Chạy: cd /project && PYTHONPATH=src ./.venv-docker/bin/python reports/identity_profile/measure_v15_steps.py

Bản cũ dùng /tmp/manu_freq.json (có thể cũ) và không tắt được code 1a/1c (chỉ đổi
config nên 1c luôn bật). Bản này:
- đọc trực tiếp giá trị hãng gốc + số dòng từ data/silver/equipments;
- tắt/bật bằng cách vá RULES in-memory (không sửa config thật):
    1a = token Latin mới + hàm _join_separated_latin_tokens
    1b = token Việt mới (mtv, một thành viên, tổng công ty)
    1c = singular_words
- so sánh theo GIÁ TRỊ GỐC (không đưa key vào chuẩn hóa lần hai);
- ghi cache số dòng theo key: reports/identity_profile/key_row_counts.parquet
Không ghi vào data/silver.
"""
import copy
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

sys.path.insert(0, "src")
from equipment_normalization import identity  # noqa: E402

OUT_DIR = Path("reports/identity_profile")
SILVER = Path("data/silver/equipments")

NEW_LATIN = ["private", "sas", "sa", "srl", "spa", "bv", "nv", "sl", "sro",
             "sau", "sarl", "spzoo", "kft", "oy", "sdn bhd"]
NEW_VN = ["mtv", "một thành viên", "tổng công ty"]

_ORIG_JOIN = identity._join_separated_latin_tokens


def raw_counts():
    counter = Counter()
    files = sorted(SILVER.glob("**/*.parquet"))
    for path in files:
        col = pq.read_table(path, columns=["manufacturer"]).column("manufacturer")
        for value, n in Counter(col.to_pylist()).items():
            counter[value] += n
    return counter, len(files)


def set_state(base_rules, *, a, b, c):
    """Dựng IDENTITY_RULES từ bản đã nạp từ config thật, bật/tắt từng bước."""
    rules = copy.deepcopy(base_rules)
    latin = set(rules["latin_tokens"]) - (set() if a else set(NEW_LATIN))
    vn = set(rules["vn_tokens"]) - (set() if b else set(NEW_VN))
    rules["latin_tokens"] = latin
    rules["vn_tokens"] = vn
    rules["vn_token_seqs"] = {tuple(t.split()) for t in vn}
    if not c:
        rules["singular_words"] = set()
    identity.IDENTITY_RULES = rules
    identity._join_separated_latin_tokens = (
        _ORIG_JOIN if a else (lambda tokens, spans: (list(tokens), list(spans)))
    )
    identity.manufacturer_key.cache_clear()


def snapshot(raws):
    """raw -> (key hoặc None, status); chỉ tính một lần mỗi giá trị gốc."""
    out = {}
    for raw in raws:
        r = identity.manufacturer_key(raw if isinstance(raw, str) else None)
        out[raw] = (r["manufacturer_key"], r["manufacturer_status"])
    return out


def accepted_rows(snap, raws):
    keys = Counter()
    for raw, (key, status) in snap.items():
        if status == "accepted" and key:
            keys[key] += raws[raw]
    return keys


def new_merges(prev, cur, raws, label, top=50):
    """Key mới (cur) có >1 key cũ (prev) khác nhau, hoặc key cũ đổi sang key khác."""
    groups = defaultdict(lambda: defaultdict(int))
    for raw, (key_new, st_new) in cur.items():
        key_old, st_old = prev[raw]
        if st_old == "accepted" and st_new == "accepted" and key_old:
            groups[key_new][key_old] += raws[raw]
    rows = []
    for key_new, olds in groups.items():
        if len(olds) > 1 or next(iter(olds)) != key_new:
            rows.append((sum(olds.values()), key_new, dict(olds)))
    rows.sort(key=lambda r: -r[0])
    lost = sum(n for raw, n in raws.items()
               if prev[raw][1] == "accepted" and cur[raw][1] != "accepted")
    print(f"== {label}: {len(rows)} key đích có thay đổi; dòng accepted->không accepted: {lost}")
    for total, key_new, olds in rows[:top]:
        olds_s = "; ".join(f"{k!r}={n}" for k, n in sorted(olds.items(), key=lambda x: -x[1]))
        print(f"  {key_new!r} (tổng {total}) <= {olds_s}")


def main():
    raws, n_files = raw_counts()
    total_rows = sum(raws.values())
    print(f"Silver: {n_files} file, {total_rows} dòng, {len(raws)} giá trị hãng gốc khác nhau")

    identity.load_rules()
    base = copy.deepcopy(identity.IDENTITY_RULES)
    assert set(NEW_LATIN) <= base["latin_tokens"] and set(NEW_VN) <= base["vn_tokens"]
    assert base["singular_words"], "singular_words rỗng trong config thật"

    states = [("trước 1a (tắt 1a/1b/1c)", dict(a=False, b=False, c=False)),
              ("sau 1a", dict(a=True, b=False, c=False)),
              ("sau 1b", dict(a=True, b=True, c=False)),
              ("sau 1c (config thật)", dict(a=True, b=True, c=True))]
    snaps = []
    for label, flags in states:
        set_state(base, **flags)
        snap = snapshot(raws)
        snaps.append(snap)
        acc = accepted_rows(snap, raws)
        print(f"{label}: {len(acc)} key accepted, {sum(acc.values())} dòng accepted")
    for i in range(1, 4):
        new_merges(snaps[i - 1], snaps[i], raws, states[i][0])

    # Kiểm tra trạng thái cuối khớp code thật (không vá).
    set_state(base, a=True, b=True, c=True)
    identity.load_rules()
    identity.manufacturer_key.cache_clear()
    real = snapshot(raws)
    print("Trạng thái cuối khớp load_rules() thật:", real == snaps[-1])

    # Cache số dòng theo key (mọi status), một lần.
    counts = defaultdict(int)
    for raw, (key, status) in real.items():
        counts[(key, status)] += raws[raw]
    table = pa.table({
        "manufacturer_key": [k for (k, _), _ in counts.items()],
        "manufacturer_status": [s for (_, s), _ in counts.items()],
        "rows": list(counts.values()),
    })
    pq.write_table(table, OUT_DIR / "key_row_counts.parquet")
    acc_rows = sum(n for (k, s), n in counts.items() if s == "accepted")
    print(f"key_row_counts.parquet: {len(counts)} dòng (key,status); "
          f"tổng dòng {sum(counts.values())}; dòng accepted {acc_rows}")


if __name__ == "__main__":
    main()
