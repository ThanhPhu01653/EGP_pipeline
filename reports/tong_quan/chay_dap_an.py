"""Chạy dap_an_tong_quan.sql CHỈ ĐỌC trên PostgreSQL gold (qua DuckDB ATTACH READ_ONLY, cùng cách reports/powerbi_check/pgq.py) và ghi dap_an_tong_quan_ketqua.txt.
PGHOST=host.docker.internal PYTHONPATH=src .venv-docker/bin/python reports/tong_quan/chay_dap_an.py [T3 T4 ...]   (không truyền: chạy hết)"""
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "reports" / "powerbi_check"))
import pgq  # noqa: E402


def statements(text):
    out, label = [], None
    for chunk in re.split(r";[ \t]*\n", text):
        lines = [l for l in chunk.splitlines()]
        body = []
        for l in lines:
            m = re.match(r"--\s*#(T\d+\.\d+)\s*(.*)", l)
            if m:
                label = (m.group(1), m.group(2))
            if not l.strip().startswith("--"):
                body.append(l)
        sql = "\n".join(body).strip()
        if sql and label is not None:        # khối không có nhãn #T là khối `@khoi` của powerbi/tools/kiem_dap_an.py (có chỗ giữ /*MOC*/), không chạy ở đây
            out.append((label, sql))
        if sql:
            label = None
    return out


def main():
    only = set(sys.argv[1:])
    res = []
    for (tag, desc), sql in statements((HERE / "dap_an_tong_quan.sql").read_text(encoding="utf-8")):
        if only and tag.split(".")[0] not in only:
            continue
        t0 = time.time()
        cols, rows = pgq.q(sql)
        res.append(f"## {tag} {desc}   ({len(rows)} dòng, {time.time() - t0:.1f}s)\n" + " | ".join(cols) + "\n" + "\n".join(" | ".join("" if x is None else str(x) for x in r) for r in rows) + "\n")
        print(res[-1], flush=True)
    if not only:
        (HERE / "dap_an_tong_quan_ketqua.txt").write_text("\n".join(res), encoding="utf-8")


if __name__ == "__main__":
    main()
