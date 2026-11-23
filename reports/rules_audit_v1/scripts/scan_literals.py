"""Quét literal trong code (chỉ đọc): hằng số cấp module là tập/danh sách/từ điển chuỗi, so sánh trực tiếp với chuỗi, `in {...}`.
Ghi reports/rules_audit_v1/literals_scan.csv. Chạy: .venv-docker/bin/python reports/rules_audit_v1/scripts/scan_literals.py"""
import ast
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FILES = [*sorted((ROOT / "src" / "equipment_normalization").glob("*.py")), ROOT / "src" / "equipments_silver.py", ROOT / "src" / "gold_load.py",
         ROOT / "src" / "display_names.py", ROOT / "src" / "loai_hang.py", ROOT / "reports" / "identity_profile" / "union_find_aliases.py",
         ROOT / "reports" / "gold_prep" / "build_tinh_cu_moi.py", ROOT / "reports" / "loai_hang_v1" / "rules_def.py",
         ROOT / "reports" / "loai_hang_v1" / "convert_draft_to_families.py", ROOT / "reports" / "identity_fix_sim" / "v5_rep" / "regen_aliases.py",
         ROOT / "reports" / "silver_final" / "build_product_group_rules.py"]


def strs(node):
    out = []
    for n in ast.walk(node):
        if isinstance(n, ast.Constant) and isinstance(n.value, str):
            out.append(n.value)
    return out


rows = []
for path in FILES:
    if not path.exists():
        continue
    src = path.read_text(encoding="utf-8")
    tree = ast.parse(src)
    rel = path.relative_to(ROOT).as_posix()
    for node in tree.body:
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            value = node.value
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            name = ",".join(t.id for t in targets if isinstance(t, ast.Name))
            if value is None:
                continue
            kind = None
            if isinstance(value, (ast.Set, ast.List, ast.Tuple, ast.Dict)):
                kind = type(value).__name__
            elif isinstance(value, ast.Call) and getattr(value.func, "id", "") in ("frozenset", "set", "tuple", "dict", "list"):
                kind = getattr(value.func, "id", "") + "()"
            if kind:
                s = strs(value)
                if len(s) >= 3:
                    rows.append((rel, node.lineno, "const_module", name, kind, len(s), " | ".join(s[:6])[:160]))
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            consts = [c for c in [node.left, *node.comparators] if isinstance(c, ast.Constant) and isinstance(c.value, str)]
            sets = [c for c in node.comparators if isinstance(c, (ast.Set, ast.Tuple, ast.List)) and len(strs(c)) >= 2]
            if consts and any(isinstance(o, (ast.Eq, ast.NotEq, ast.In, ast.NotIn)) for o in node.ops) and any(len(c.value) > 1 for c in consts):
                rows.append((rel, node.lineno, "compare_literal", "", "", len(consts), " | ".join(c.value for c in consts)[:160]))
            for c in sets:
                rows.append((rel, node.lineno, "in_collection", "", type(c).__name__, len(strs(c)), " | ".join(strs(c))[:160]))
out = Path(ROOT / "reports" / "rules_audit_v1" / "literals_scan.csv")
with open(out, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(["file", "line", "kind", "name", "type", "n_strings", "sample"])
    w.writerows(rows)
print(len(rows), "dòng ->", out)
from collections import Counter
print(Counter((r[0], r[2]) for r in rows).most_common(60))
