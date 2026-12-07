# -*- coding: utf-8 -*-
"""Kiểm số của báo cáo Power BI bằng đáp án tự sinh lúc chạy (không có số kỳ vọng chép tay).

Một lệnh làm ba việc:
  1. Chạy các câu SQL đáp án (khối `-- @khoi <mã>` trong reports/powerbi_check/*.sql và reports/tong_quan/*.sql) trên PostgreSQL `gold` bằng psql.exe.
  2. Chạy khối DAX cùng mã (`// @khoi <mã>` trong DAXQueries/kiem_tra_dap_an.dax) trên Power BI Desktop đang mở (ADOMD, qua adomd_chay.ps1).
  3. So từng giá trị, ghi reports/powerbi_check/ket_qua_kiem_<thời điểm>.md; thoát mã 1 nếu có LỆCH, lỗi hoặc thiếu khối.

Quy ước hai bên trả bảng cùng tên cột: cột bắt đầu bằng `k_` là khóa ghép dòng; các cột còn lại là giá trị.
Một dòng chỉ có ở một bên được coi là khớp nếu mọi giá trị của nó rỗng (SQL trả NULL, DAX không trả dòng rỗng).
Ngày mốc: SQL dùng chung một định nghĩa (MOC_SQL bên dưới, thay cho chú thích /*MOC*/) khớp measure [Ngày mốc dữ liệu]: ngày dữ liệu mới nhất của lượt chạy thành công
gần nhất trong etl.etl_run_log; nếu trống thì ngày lớn nhất trong fact.
Dung sai: số nguyên bằng tuyệt đối; số thực so theo sai số tương đối REL_TOL (cùng công thức hai bên, chênh chỉ do thứ tự cộng số thực).
Khối chỉ có DAX (chưa có đáp án SQL độc lập) chỉ được chạy để xem có lỗi không và được liệt kê riêng; khối hành vi (câu chữ) so với khoi_hanh_vi.json.

Dùng:  python powerbi/tools/kiem_dap_an.py [--chi 12a,12b] [--luu-json file.json]
Cần: Power BI Desktop đang mở file .pbip đã Refresh; PostgreSQL `gold` (thông tin kết nối đọc từ .env, không in ra); psql.exe (biến PSQL_EXE nếu không ở thư mục mặc định).
"""
import argparse
import csv
import datetime as dt
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TOOLS = Path(__file__).resolve().parent
DAX_FILE = ROOT / "powerbi" / "EGP_TraCuuGia.SemanticModel" / "DAXQueries" / "kiem_tra_dap_an.dax"
SQL_DIRS = [ROOT / "reports" / "powerbi_check", ROOT / "reports" / "tong_quan"]
OUT_DIR = ROOT / "reports" / "powerbi_check"
HANH_VI = TOOLS / "khoi_hanh_vi.json"

REL_TOL = 1e-9          # sai số tương đối cho số thực
ABS_TOL = 1e-9          # sai số tuyệt đối khi giá trị gần 0
BANG_TINH_SAN = ("12g", "12h")   # dùng bảng tính sẵn lúc Refresh (tq_*), không đổi theo ngày mốc giả lập
CHAM = 3.0              # giây: ngưỡng báo visual chậm

# Ngày mốc: MỘT định nghĩa dùng cho mọi câu SQL (chú thích /*MOC*/ được thay bằng đoạn này).
MOC_SQL = ("moc AS (SELECT COALESCE((SELECT latest_data_date FROM etl.etl_run_log WHERE status = 'success' ORDER BY finished_at DESC LIMIT 1), "
           "(SELECT MAX(t.ngay) FROM gold.fact_trung_thau f JOIN gold.dim_thoi_gian t ON t.date_key = f.date_key)) AS ngay_moc),")

META_SQL = ("SELECT run_id AS run_id, to_char(finished_at, 'YYYY-MM-DD HH24:MI') AS xong_luc, latest_data_date::text AS ngay_du_lieu, "
            "silver_rows AS silver_rows, gold_fact_rows AS gold_fact_rows FROM etl.etl_run_log WHERE status = 'success' ORDER BY finished_at DESC LIMIT 1;")


def doc_env():
    env = {}
    p = ROOT / ".env"
    if p.exists():
        for ln in p.read_text(encoding="utf-8-sig").splitlines():
            m = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$", ln)
            if m and not ln.lstrip().startswith("#"):
                env[m.group(1)] = m.group(2).strip("'\"")
    return env


def chay_sql(sql, env, psql, host):
    """Chạy một câu SQL chỉ đọc, trả (cột, [dòng dict]). Mật khẩu chỉ nằm trong biến môi trường của tiến trình con."""
    e = dict(os.environ)
    e["PGPASSWORD"] = env.get("PGPASSWORD", "")
    e["PGCLIENTENCODING"] = "UTF8"
    e["PGOPTIONS"] = "-c default_transaction_read_only=on"
    with tempfile.NamedTemporaryFile("w", suffix=".sql", delete=False, encoding="utf-8") as fh:
        fh.write(sql)
        tmp = fh.name
    try:
        r = subprocess.run([psql, "-X", "-q", "--csv", "-v", "ON_ERROR_STOP=1", "-h", host, "-p", env.get("PGPORT", "5432"),
                            "-U", env.get("PGUSER", ""), "-d", env.get("PGDATABASE", ""), "-f", tmp],
                           capture_output=True, env=e, timeout=900)
    finally:
        os.unlink(tmp)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode("utf-8", "replace").strip()[:600])
    rd = csv.DictReader(io.StringIO(r.stdout.decode("utf-8-sig")))
    return list(rd.fieldnames or []), [dict(x) for x in rd]


def doc_khoi_sql():
    """{mã khối: (tệp, câu SQL)}; câu chạy từ dòng `-- @khoi` đến dòng đầu tiên kết thúc bằng dấu chấm phẩy."""
    out = {}
    for d in SQL_DIRS:
        for f in sorted(d.glob("*.sql")):
            lines = f.read_text(encoding="utf-8-sig").splitlines()
            i = 0
            while i < len(lines):
                m = re.match(r"--\s*@khoi\s+(\w+)", lines[i])
                if not m:
                    i += 1
                    continue
                j = i + 1
                body = []
                while j < len(lines):
                    body.append(lines[j])
                    if lines[j].rstrip().endswith(";") and not lines[j].lstrip().startswith("--"):
                        break
                    j += 1
                sql = "\n".join(body).replace("/*MOC*/", MOC_SQL)
                if m.group(1) in out:
                    raise SystemExit(f"Mã khối {m.group(1)} xuất hiện hai lần ({out[m.group(1)][0]} và {f.name})")
                out[m.group(1)] = (f.name, sql)
                i = j + 1
    return out


def doc_khoi_dax():
    return re.findall(r"(?m)^// @khoi\s+(\w+)", DAX_FILE.read_text(encoding="utf-8-sig"))


def so(v):
    """Chuẩn hóa một giá trị về (kiểu, giá trị): None, số nguyên, số thực, hoặc chuỗi."""
    if v is None:
        return None
    if isinstance(v, bool):
        return int(v)
    if isinstance(v, (int, float)):
        return v
    s = str(v).strip()
    if s == "":
        return None
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    if re.fullmatch(r"-?\d+(\.\d+)?([eE][-+]?\d+)?", s):
        return float(s)
    return s


def bang(a, b):
    """True nếu hai giá trị đã chuẩn hóa bằng nhau theo quy tắc dung sai."""
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, str) or isinstance(b, str):
        return str(a) == str(b)
    if isinstance(a, int) and isinstance(b, int):
        return a == b
    d = abs(a - b)
    return d <= ABS_TOL or d <= REL_TOL * max(abs(a), abs(b))


def khoa(row, kcols):
    out = []
    for c in kcols:
        v = so(row.get(c))
        if isinstance(v, float) and v == int(v):
            v = int(v)
        out.append("" if v is None else str(v))
    return tuple(out)


def hien(v):
    if v is None:
        return "(rỗng)"
    if isinstance(v, float):
        return f"{v:.10g}"
    return str(v)


def so_sanh(cols_sql, rows_sql, dax):
    """Trả (kết quả, số dòng so, số ô so, chi tiết lệch, mẫu để in)."""
    if "loi" in dax:
        return "LỖI DAX", 0, 0, [("-", "-", "-", dax["loi"][:300])], []
    cols_dax = dax["cols"]
    kcols = [c for c in cols_sql if c.startswith("k_")]
    vcols = [c for c in cols_sql if not c.startswith("k_")]
    thieu = [c for c in cols_sql if c not in cols_dax] + [c for c in cols_dax if c not in cols_sql]
    if thieu:
        return "LỆCH CẤU TRÚC", 0, 0, [("-", c, "cột chỉ có ở một bên", "") for c in thieu], []
    s = {khoa(r, kcols): r for r in rows_sql}
    d = {khoa(r, kcols): r for r in dax["rows"]}
    lech, mau, n_o, n_dong = [], [], 0, 0
    for k in sorted(set(s) | set(d)):
        rs, rd = s.get(k), d.get(k)
        ten = ", ".join(k) if kcols else "(một dòng)"
        if all(so((rs or {}).get(c)) is None and so((rd or {}).get(c)) is None for c in vcols):
            continue            # dòng rỗng ở cả hai bên (ví dụ tổ hợp không có dữ liệu): không tính
        n_dong += 1
        if rs is None or rd is None:
            r = rs or rd
            if all(so(r.get(c)) is None for c in vcols):
                continue            # dòng chỉ có một bên nhưng toàn rỗng: coi như khớp
            lech.append((ten, "(cả dòng)", "chỉ có ở SQL" if rd is None else "(không có)", "chỉ có ở DAX" if rs is None else "(không có)"))
            continue
        row_sql = {}
        for c in vcols:
            a, b = so(rs.get(c)), so(rd.get(c))
            n_o += 1
            row_sql[c] = (a, b)
            if not bang(a, b):
                lech.append((ten, c, hien(a), hien(b)))
        if len(mau) < 40:
            mau.append((ten, row_sql))
    return ("KHỚP" if not lech else "LỆCH"), n_dong, n_o, lech, mau


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--chi", default="", help="chỉ chạy các khối này, ví dụ 12a,12b")
    ap.add_argument("--luu-json", default="", help="lưu giá trị thô hai bên (để so trước/sau khi sửa)")
    ap.add_argument("--gia-lap-moc", default="", help="YYYY-MM-DD: thay ngày mốc ở CẢ HAI bên để thử hệ thống có theo ngày mốc không (bỏ qua khối 12g, 12h vì bảng tính sẵn lúc Refresh)")
    ap.add_argument("--host", default=os.environ.get("PGHOST_PBI", "localhost"))
    args = ap.parse_args()
    psql = os.environ.get("PSQL_EXE", r"C:\Program Files\PostgreSQL\18\bin\psql.exe")
    env = doc_env()
    chi = [x.strip() for x in args.chi.split(",") if x.strip()]
    global MOC_SQL
    if args.gia_lap_moc:
        MOC_SQL = f"moc AS (SELECT DATE '{args.gia_lap_moc}' AS ngay_moc),"

    sql_blocks = doc_khoi_sql()
    dax_codes = doc_khoi_dax()
    hanh_vi = json.loads(HANH_VI.read_text(encoding="utf-8")) if HANH_VI.exists() else {}
    codes = [c for c in dax_codes if (not chi or c in chi) and not (args.gia_lap_moc and c in BANG_TINH_SAN)]
    thieu_dax = [c for c in sql_blocks if c not in dax_codes and (not chi or c in chi)]

    # --- 1. SQL
    meta_cols, meta_rows = chay_sql(META_SQL, env, psql, args.host)
    meta = meta_rows[0] if meta_rows else {}
    sql_res, sql_loi = {}, {}
    for c in codes:
        if c in sql_blocks:
            try:
                sql_res[c] = chay_sql(sql_blocks[c][1], env, psql, args.host)
            except Exception as ex:  # noqa: BLE001
                sql_loi[c] = str(ex)

    # --- 2. DAX
    fd, out_json = tempfile.mkstemp(suffix=".json")
    os.close(fd)
    cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(TOOLS / "adomd_chay.ps1"), "-DaxFile", str(DAX_FILE), "-OutFile", out_json]
    if chi:
        cmd += ["-Chi", ",".join(chi)]
    if args.gia_lap_moc:
        cmd += ["-Moc", args.gia_lap_moc]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0 or os.path.getsize(out_json) == 0:
        print("Không chạy được DAX:", (r.stderr or r.stdout).decode("utf-8", "replace")[:800])
        sys.exit(2)
    dax_res = json.loads(Path(out_json).read_text(encoding="utf-8-sig"))
    os.unlink(out_json)

    # --- 3. So sánh
    ket, chi_tiet, chay_thoi, cham = [], {}, [], []
    for c in codes:
        dax = dax_res.get(c, {"loi": "không có kết quả"})
        giay = dax.get("giay", 0)
        if giay >= CHAM:
            cham.append((c, giay))
        if c in sql_blocks:
            if c in sql_loi:
                ket.append((c, "LỖI SQL", 0, 0, sql_blocks[c][0], giay))
                chi_tiet[c] = ([("-", "-", "-", sql_loi[c])], [])
                continue
            cols_sql, rows_sql = sql_res[c]
            kq, n_dong, n_o, lech, mau = so_sanh(cols_sql, rows_sql, dax)
            ket.append((c, kq, n_dong, n_o, sql_blocks[c][0], giay))
            chi_tiet[c] = (lech, mau)
        elif c in hanh_vi:
            if "loi" in dax:
                ket.append((c, "LỖI DAX", 0, 0, "khoi_hanh_vi.json", giay))
                chi_tiet[c] = ([("-", "-", "-", dax["loi"][:300])], [])
                continue
            row = dax["rows"][0] if dax["rows"] else {}
            lech = [("(một dòng)", k, hien(so(v)), hien(so(row.get(k)))) for k, v in hanh_vi[c].items() if not bang(so(v), so(row.get(k)))]
            ket.append((c, "KHỚP" if not lech else "LỆCH", 1, len(hanh_vi[c]), "khoi_hanh_vi.json", giay))
            chi_tiet[c] = (lech, [])
        else:
            n = len(dax.get("rows", [])) if "loi" not in dax else None
            chay_thoi.append((c, "LỖI DAX: " + dax["loi"][:200] if n is None else f"chạy được, {n} dòng", giay))
    if thieu_dax:
        for c in thieu_dax:
            ket.append((c, "THIẾU KHỐI DAX", 0, 0, sql_blocks[c][0], 0))

    if args.luu_json:
        Path(args.luu_json).write_text(json.dumps({"dax": dax_res, "sql": {k: {"cols": v[0], "rows": v[1]} for k, v in sql_res.items()}}, ensure_ascii=False, indent=1), encoding="utf-8")

    # --- 4. Báo cáo
    now = dt.datetime.now()
    moc_dax = next((x for x in (dax_res.get("0", {}).get("rows") or [{}])), {}).get("ngay_moc")
    moc_sql = next((x for x in (sql_res.get("0", ([], [{}]))[1] or [{}])), {}).get("ngay_moc")
    L = [f"# Kết quả kiểm số Power BI ({now:%d/%m/%Y %H:%M})" + (f" - GIẢ LẬP ngày mốc {args.gia_lap_moc} ở cả hai bên" if args.gia_lap_moc else ""), "",
         f"- Ngày mốc: SQL {moc_sql or '?'} | DAX {moc_dax or '?'} (cùng nguồn etl.etl_run_log).",
         f"- Lượt chạy thành công gần nhất: {meta.get('run_id', '?')}, xong lúc {meta.get('xong_luc', '?')}, dữ liệu đến {meta.get('ngay_du_lieu', '?')}, "
         f"Silver {meta.get('silver_rows', '?')} dòng, Gold {meta.get('gold_fact_rows', '?')} dòng.",
         f"- Dung sai: số nguyên bằng tuyệt đối; số thực sai số tương đối {REL_TOL:g} (hoặc tuyệt đối {ABS_TOL:g} gần 0).", "",
         "## Tóm tắt", "", "| Khối | Kết quả | Dòng so | Ô so | Nguồn đáp án | DAX (giây) |", "|---|---|---|---|---|---|"]
    for c, kq, nd, no, nguon, giay in ket:
        L.append(f"| {c} | {kq} | {nd} | {no} | {nguon} | {giay} |")
    tot = sum(1 for k in ket if k[1] == "KHỚP")
    bad = [k for k in ket if k[1] != "KHỚP"]
    L += ["", f"**{tot}/{len(ket)} khối KHỚP, {len(bad)} khối không khớp.**", ""]
    if chay_thoi:
        L += ["## Khối chưa có đáp án SQL độc lập (chỉ chạy xem có lỗi)", "", "| Khối | Tình trạng | DAX (giây) |", "|---|---|---|"]
        L += [f"| {c} | {t} | {g} |" for c, t, g in chay_thoi]
        L.append("")
    if cham:
        L += ["## Khối DAX từ " + f"{CHAM:g}" + " giây trở lên", ""] + [f"- {c}: {g} giây" for c, g in cham] + [""]
    for c, kq, *_ in ket:
        lech, mau = chi_tiet.get(c, ([], []))
        if kq != "KHỚP":
            L += [f"## Khối {c}: {kq}", "", "| Dòng (khóa) | Cột | SQL | DAX |", "|---|---|---|---|"]
            L += [f"| {a} | {b} | {x} | {y} |" for a, b, x, y in lech[:60]]
            if len(lech) > 60:
                L.append(f"| ... | ... | ... | còn {len(lech) - 60} chỗ lệch nữa |")
            L.append("")
    L += ["## Giá trị hai bên (tối đa 40 dòng mỗi khối KHỚP; định dạng SQL / DAX)", ""]
    for c, kq, *_ in ket:
        lech, mau = chi_tiet.get(c, ([], []))
        if kq == "KHỚP" and mau:
            L += [f"### Khối {c}", ""]
            vc = list(mau[0][1].keys())
            L += ["| Khóa | " + " | ".join(vc) + " |", "|---|" + "---|" * len(vc)]
            for ten, vals in mau:
                L.append(f"| {ten} | " + " | ".join(hien(vals[k][0]) if bang(vals[k][0], vals[k][1]) and vals[k][0] == vals[k][1] else f"{hien(vals[k][0])} / {hien(vals[k][1])}" for k in vc) + " |")
            L.append("")
    path = OUT_DIR / f"ket_qua_kiem_{now:%Y%m%d_%H%M}.md"
    path.write_text("\n".join(L), encoding="utf-8")
    print(f"{tot}/{len(ket)} khối KHỚP; chưa có SQL độc lập: {len(chay_thoi)}; báo cáo: {path.relative_to(ROOT)}")
    for c, kq, nd, no, nguon, giay in ket:
        if kq != "KHỚP":
            print(f"  {c}: {kq}")
    sys.exit(1 if bad or any("LỖI" in t for _, t, _ in chay_thoi) else 0)


if __name__ == "__main__":
    main()
