"""Phần B: điều tra 301.497 dòng thiếu cả manufacturer và model (chỉ đọc Bronze).

So sánh nhóm thiếu cả hai (missing_both) với nhóm có đủ (complete) theo:
  - Sự vắng hẳn khỏi JSON vs có-mặt-nhưng-rỗng của 7 trường văn bản.
  - Phân bố theo tháng ngayDangTaiKqlcnt, bidForm, type/tab.
  - Tỷ lệ có donGiaDuThau.
  - Tập trung theo maCdt (top 10 và % nhóm thiếu).
Đọc từng dòng JSONL, không nạp hết vào RAM. Output: reports/identity_missing/.
"""
import json
from collections import Counter
from pathlib import Path

ROOT = Path("data/bronze/equipments")
OUT = Path("reports/identity_missing")
OUT.mkdir(parents=True, exist_ok=True)

FIELDS = ["hangSanXuat", "kyMaHieu", "nhanHieu", "cauHinh", "chungLoai", "soLuuHanh", "xuatXu"]
DIM_KEYS = ["hangSanXuat", "kyMaHieu", "nhanHieu", "cauHinh", "chungLoai", "soLuuHanh", "xuatXu"]

state = {
    "total": 0, "both_missing": 0, "complete": 0,
    "missing_manu_has_model": 0, "has_manu_missing_model": 0,
    "field_state": {f: Counter() for f in FIELDS},   # absent / empty / nonempty per group
    "month": {"missing_both": Counter(), "complete": Counter()},
    "bidForm": {"missing_both": Counter(), "complete": Counter()},
    "type_tab": {"missing_both": Counter(), "complete": Counter()},
    "dongia_duthau": {"missing_both": Counter(), "complete": Counter()},
    "maCdt_missing": Counter(), "maCdt_all": Counter(),
    "samples_missing": [], "samples_complete": [],
    "files": set(),
}

def classify(v):
    if v is None:
        return "absent"
    if isinstance(v, str) and v.strip() == "":
        return "empty"
    return "nonempty"

def model_of(rec):
    for k in ("kyMaHieu", "nhanHieu", "model"):
        v = rec.get(k)
        if isinstance(v, str) and v.strip():
            return k, v.strip()
    return None, None

def manu_of(rec):
    v = rec.get("hangSanXuat")
    if isinstance(v, str) and v.strip():
        return v.strip()
    return None

for path in sorted(ROOT.rglob("*.jsonl")):
    rel = str(path)
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            rec = json.loads(line)
            state["total"] += 1
            manu = manu_of(rec)
            mkey, model = model_of(rec)
            missing_manu = manu is None
            missing_model = model is None
            if missing_manu and missing_model:
                grp = "missing_both"
                state["both_missing"] += 1
            elif missing_manu and not missing_model:
                grp = "missing_manu_has_model"
                state["missing_manu_has_model"] += 1
            elif (not missing_manu) and missing_model:
                grp = "has_manu_missing_model"
                state["has_manu_missing_model"] += 1
            else:
                grp = "complete"
                state["complete"] += 1
            comp_group = "missing_both" if grp == "missing_both" else ("complete" if grp == "complete" else None)
            if comp_group:
                for f in FIELDS:
                    state["field_state"][f][f"{comp_group}:{classify(rec.get(f))}"] += 1
                n = rec.get("ngayDangTaiKqlcnt") or ""
                state["month"][comp_group][n[:7] or "unknown"] += 1
                state["bidForm"][comp_group][rec.get("bidForm") or "unknown"] += 1
                state["type_tab"][comp_group][f'{rec.get("type")}/{rec.get("tab")}'] += 1
                state["dongia_duthau"][comp_group]["with_duthau" if rec.get("donGiaDuThau") is not None else "without"] += 1
                cdt = rec.get("maCdt")
                state["maCdt_all"][cdt] += 1
                if comp_group == "missing_both":
                    state["maCdt_missing"][cdt] += 1
                if comp_group == "missing_both" and len(state["samples_missing"]) < 3:
                    state["samples_missing"].append({"source_file": rel, "record": rec})
                if comp_group == "complete" and len(state["samples_complete"]) < 3:
                    state["samples_complete"].append({"source_file": rel, "record": rec})
        state["files"].add(rel)

# Tính % và ghi output
report = {"total_rows": state["total"], "files": len(state["files"]), "groups": {
    "missing_both": state["both_missing"], "complete": state["complete"],
    "missing_manu_has_model": state["missing_manu_has_model"], "has_manu_missing_model": state["has_manu_missing_model"],
}}
report["field_state"] = {
    f: {
        "missing_both_absent": state["field_state"][f].get("missing_both:absent", 0),
        "missing_both_empty": state["field_state"][f].get("missing_both:empty", 0),
        "missing_both_nonempty": state["field_state"][f].get("missing_both:nonempty", 0),
        "complete_absent": state["field_state"][f].get("complete:absent", 0),
        "complete_empty": state["field_state"][f].get("complete:empty", 0),
        "complete_nonempty": state["field_state"][f].get("complete:nonempty", 0),
    } for f in FIELDS
}
mb = state["both_missing"] or 1
report["month_top"] = {
    "missing_both": state["month"]["missing_both"].most_common(12),
    "complete": state["month"]["complete"].most_common(12),
}
report["bidForm"] = {k: v.most_common() for k, v in state["bidForm"].items()}
report["type_tab"] = {k: v.most_common() for k, v in state["type_tab"].items()}
report["dongia_duthau"] = {k: dict(v) for k, v in state["dongia_duthau"].items()}
top_missing = state["maCdt_missing"].most_common(10)
report["maCdt_top10_missing"] = [
    {"maCdt": k, "missing_rows": v, "pct_of_missing_group": round(v / mb * 100, 2),
     "all_rows_for_cdt": state["maCdt_all"].get(k, 0)} for k, v in top_missing
]
report["samples_missing"] = state["samples_missing"]
report["samples_complete"] = [s for s in state["samples_complete"]]
(OUT / "identity_missing_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

print("total", state["total"], "files", len(state["files"]))
print("missing_both", state["both_missing"], "complete", state["complete"],
      "missing_manu_has_model", state["missing_manu_has_model"], "has_manu_missing_model", state["has_manu_missing_model"])
print("field_state:")
for f in FIELDS:
    print(" ", f, dict(state["field_state"][f]))
print("month missing_both top:", state["month"]["missing_both"].most_common(6))
print("month complete top:", state["month"]["complete"].most_common(6))
print("bidForm missing_both:", state["bidForm"]["missing_both"].most_common(6))
print("bidForm complete:", state["bidForm"]["complete"].most_common(6))
print("type_tab:", {k: v.most_common(4) for k, v in state["type_tab"].items()})
print("dongia_duthau:", {k: dict(v) for k, v in state["dongia_duthau"].items()})
print("maCdt top10 missing:", top_missing)
