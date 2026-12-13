"""Chạy một file .sql CHỈ ĐỌC (có thể có BEGIN/ROLLBACK, \\echo) trên PostgreSQL gold qua pgq.q (ATTACH READ_ONLY); in kết quả như psql -A -F ' | '.
Dùng cho `reports/powerbi_check/kiem_q5_de_luoi.sql` khi chạy trong sandbox (không có psql).
Chạy: PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/loai_hang_v1/v7_chay_sql_gold.py <file.sql> [file_ra.txt]"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "reports" / "powerbi_check"))
from pgq import q   # noqa: E402


def statements(text):
    """Tách file thành các phần: ('echo', chuỗi) hoặc ('sql', câu lệnh). Mỗi câu lệnh kết thúc bằng ';' ở cuối dòng."""
    out, cur = [], []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("--") and not cur:
            continue
        if s.startswith("\\echo"):
            out.append(("echo", s[5:].strip()))
            continue
        if not s and not cur:
            continue
        cur.append(line)
        if s.endswith(";"):
            out.append(("sql", "\n".join(cur).rstrip().rstrip(";")))
            cur = []
    return out


def main():
    src = Path(sys.argv[1])
    dest = Path(sys.argv[2]) if len(sys.argv) > 2 else None
    lines = []
    for kind, body in statements(src.read_text(encoding="utf-8")):
        if kind == "echo":
            lines.append(body)
            continue
        if re.match(r"(?i)^(begin|rollback)\b", body.strip()):
            continue
        cols, rows = q(body)
        lines.append(" | ".join(cols))
        lines.extend(" | ".join("" if x is None else str(x) for x in r) for r in rows)
        lines.append(f"({len(rows)} rows)")
    text = "\n".join(lines) + "\n"
    print(text)
    if dest:
        dest.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
