"""Giải thích chênh lệch accepted x present giữa v1.4 (655.937) và hiện tại.

Chỉ đọc Silver. Trạng thái v1.4 mô phỏng bằng "tắt 1a/1b/1c" + 2 alias cũ
(đối chiếu: phải tái tạo đúng 655.937). Trạng thái hiện tại = code + config thật.
Đếm số dòng có model_status == present theo giá trị hãng gốc; liệt kê giá trị gốc
đổi manufacturer_status (accepted <-> không accepted).
Chạy: cd /project && PYTHONPATH=src ./.venv-docker/bin/python reports/identity_profile/crosstab_delta_explain.py
"""
import copy
import csv
import json
import sys
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq

sys.path.insert(0, "src")
sys.path.insert(0, "reports/identity_profile")
import measure_v15_steps as m  # noqa: E402
from equipment_normalization import identity  # noqa: E402

OUT = Path("reports/identity_profile")


def main():
    identity.load_rules()
    present = Counter()   # giá trị hãng gốc -> số dòng có model present
    allrows = Counter()
    for path in sorted(Path("data/silver/equipments").glob("**/*.parquet")):
        df = pq.read_table(path, columns=["manufacturer", "model"]).to_pandas()
        for raw, model in zip(df["manufacturer"], df["model"]):
            allrows[raw] += 1
            if identity.model_status(model if isinstance(model, str) else None)["model_status"] == "present":
                present[raw] += 1

    identity.load_rules()
    identity.model_status.cache_clear()
    base = copy.deepcopy(identity.IDENTITY_RULES)
    base_v14 = copy.deepcopy(base)
    base_v14["aliases"] = json.loads(
        (OUT / "manufacturer_aliases_v14_backup.json").read_text(encoding="utf-8"))
    m.set_state(base_v14, a=False, b=False, c=False)
    old = m.snapshot(allrows)
    m.set_state(base, a=True, b=True, c=True)
    new = m.snapshot(allrows)

    def total(snap):
        return sum(n for raw, n in present.items() if snap[raw][1] == "accepted")

    print("accepted x present v1.4 (mô phỏng):", total(old))
    print("accepted x present hiện tại:", total(new))
    rows = []
    for raw in allrows:
        so, sn = old[raw][1], new[raw][1]
        if so != sn:
            rows.append({"manufacturer_raw": raw, "rows": allrows[raw],
                         "rows_model_present": present[raw],
                         "status_v14": so, "status_now": sn,
                         "key_v14": old[raw][0], "key_now": new[raw][0]})
    rows.sort(key=lambda r: -r["rows"])
    print("giá trị gốc đổi status:", len(rows),
          "| dòng:", sum(r["rows"] for r in rows),
          "| dòng present:", sum(r["rows_model_present"] for r in rows))
    print("Đổi theo chiều:", Counter((r["status_v14"], r["status_now"]) for r in rows))
    with open(OUT / "crosstab_delta_status_changes.csv", "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    for r in rows[:40]:
        print(r)


if __name__ == "__main__":
    main()
