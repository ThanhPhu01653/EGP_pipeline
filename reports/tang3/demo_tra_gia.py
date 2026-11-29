"""Demo tra cứu giá trên Gold (Tầng 3): đọc .env, truy vấn gold.v_tra_cuu_gia cho 3 sản phẩm tiêu biểu + bảng đếm price_flag toàn bộ.
CHỈ ĐỌC (ATTACH ... READ_ONLY). Sản phẩm được chọn bằng truy vấn có tiêu chí (không viết cứng mã):
  1. hóa chất/vật tư của Roche có nhiều dòng sạch nhất (manufacturer_key bắt đầu bằng 'roche', >= 10 dòng sạch);
  2. vật tư tiêu hao phổ biến: không dùng chung model, >= 50 dòng sạch, nhiều đơn vị mua nhất (loại Roche);
  3. sản phẩm có nhiều dòng bị price_outlier/suspected_total nhất (>= 5 dòng sạch, không dùng chung model), kèm các dòng bị gắn cờ.
Chạy (Windows, sau khi nạp Gold đầy đủ):  .\\.venv\\Scripts\\python.exe reports\\tang3\\demo_tra_gia.py
Tùy chọn: --schema gold (mặc định; thử trên mẫu: gold_staging), --env-file .env, --out đường_dẫn.md
In ra màn hình và ghi reports/tang3/demo_tra_gia.md."""
import argparse
import os
import re
import sys
from decimal import Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))
from project_paths import project_root  # noqa: E402

import duckdb  # noqa: E402

ROOT = project_root()
FLAG_ORDER = ("none", "price_outlier", "suspected_total", "no_group", "not_evaluated")
FLAG_MEANING = {"none": "sạch: dùng cho thống kê giá", "price_outlier": "giá lệch >= 10 lần hoặc <= 0,1 lần trung vị nhóm",
                "suspected_total": "nghi nhập thành tiền vào ô đơn giá", "no_group": "nhóm dưới 3 dòng, chưa đủ để so",
                "not_evaluated": "chưa định danh hoặc không có đơn giá > 0"}


def read_env(path):
    values = {}
    for line in Path(path).read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def lit(text):
    return "'" + str(text).replace("'", "''") + "'"


def quote(value):
    return "'" + str(value).replace("\\", "\\\\").replace("'", "\\'") + "'"


def fmt(v):
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "có" if v else "không"
    if isinstance(v, (Decimal, float)):
        v = float(v)
        if v.is_integer() or abs(v) >= 1000:
            return f"{v:,.0f}".replace(",", ".")
        return f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    if isinstance(v, int):
        return f"{v:,}".replace(",", ".")
    return str(v)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--schema", default="gold")
    ap.add_argument("--env-file", default=str(ROOT / ".env"))
    ap.add_argument("--out", default=str(ROOT / "reports/tang3/demo_tra_gia.md"))
    args = ap.parse_args()
    if not re.fullmatch(r"[a-z_]+", args.schema):
        sys.exit("--schema chỉ gồm chữ thường và gạch dưới")
    S = args.schema
    cfg = read_env(args.env_file)
    missing = [k for k in ("PGDATABASE", "PGUSER", "PGPASSWORD") if not cfg.get(k)]
    if missing:
        sys.exit(f"Thiếu {', '.join(missing)} trong {args.env_file}")
    host = os.environ.get("PGHOST") or cfg.get("PGHOST") or "localhost"
    port = os.environ.get("PGPORT") or cfg.get("PGPORT") or "5432"
    conninfo = " ".join(f"{k}={quote(v)}" for k, v in (("host", host), ("port", port), ("dbname", cfg["PGDATABASE"]), ("user", cfg["PGUSER"]),
                                                      ("password", cfg["PGPASSWORD"]), ("connect_timeout", "10")))
    con = duckdb.connect()
    con.execute("SET memory_limit='1GB'")
    con.execute("SET threads=1")
    try:
        con.execute("LOAD postgres")
    except duckdb.Error:
        con.execute("INSTALL postgres")
        con.execute("LOAD postgres")
    con.execute("ATTACH " + lit(conninfo) + " AS pg (TYPE postgres, READ_ONLY)")

    def q(sql):
        cur = con.execute("select * from postgres_query('pg', " + lit(sql) + ")")
        names = [d[0] for d in cur.description]
        return names, cur.fetchall()

    lines = [f"# Demo tra cứu giá (Tầng 3) — schema `{S}`", "",
             "Truy vấn chỉ đọc trên `v_tra_cuu_gia`. Giá thống kê (trung vị, P25, P75, nhỏ nhất, lớn nhất) chỉ tính trên dòng sạch (`price_flag = 'none'`); "
             "số dòng, số tỉnh, số đơn vị mua và ngày gần nhất tính trên mọi dòng của sản phẩm. Đơn vị tiền: đồng.", ""]

    def show(title, why, where_sql, order_sql):
        names, rows = q(f"select * from {S}.v_tra_cuu_gia v where {where_sql} order by {order_sql} limit 1")
        lines.append(f"## {title}")
        lines.append(f"Tiêu chí chọn: {why}")
        lines.append("")
        if not rows:
            lines.append("Không có sản phẩm nào thỏa tiêu chí trong schema này.")
            lines.append("")
            return None
        row = dict(zip(names, rows[0]))
        lines.extend(["| Trường | Giá trị |", "|---|---|"] + [f"| {k} | {fmt(v)} |" for k, v in row.items()])
        lines.append("")
        return row

    p1 = show("1. Hóa chất / vật tư Roche nhiều dòng sạch", "`manufacturer_key` bắt đầu bằng `roche`, từ 10 dòng sạch trở lên, nhiều dòng sạch nhất",
              "v.manufacturer_key like 'roche%' and v.so_dong_sach >= 10", "v.so_dong_sach desc, v.product_key")
    p2 = show("2. Vật tư tiêu hao phổ biến", "không dùng chung model, từ 50 dòng sạch trở lên, không phải Roche, nhiều đơn vị mua nhất",
              "not v.is_generic_model and v.so_dong_sach >= 50 and v.manufacturer_key not like 'roche%'", "v.so_don_vi_mua desc, v.so_dong_sach desc, v.product_key")
    flagged = f"""select f.product_key from {S}.fact_trung_thau f join {S}.v_tra_cuu_gia v on v.product_key = f.product_key
                  where f.price_flag in ('price_outlier', 'suspected_total') and v.so_dong_sach >= 5 and not v.is_generic_model group by f.product_key order by count(*) desc, f.product_key limit 1"""
    _, fl = q(flagged)
    if fl:
        pk = fl[0][0]
        p3 = show("3. Sản phẩm có nhiều dòng bị gắn cờ nhất", "nhiều dòng `price_outlier` + `suspected_total` nhất trong các sản phẩm có từ 5 dòng sạch và không dùng chung model",
                  f"v.product_key = {int(pk)}", "v.product_key")
        names, rows = q(f"""select t.ngay, f.so_luong, f.don_gia, f.price_flag, round((f.don_gia / nullif(v.trung_vi_sach, 0))::numeric, 3) as ty_le_so_voi_trung_vi_sach
                            from {S}.fact_trung_thau f join {S}.v_tra_cuu_gia v on v.product_key = f.product_key
                            left join {S}.dim_thoi_gian t on t.date_key = f.date_key
                            where f.product_key = {int(pk)} and f.price_flag in ('price_outlier', 'suspected_total')
                            order by f.price_flag, abs(ln(nullif(f.don_gia / nullif(v.trung_vi_sach, 0), 0))) desc nulls last limit 6""")
        lines += ["Các dòng bị gắn cờ của sản phẩm này (tối đa 6):", "", "| " + " | ".join(names) + " |", "|" + "---|" * len(names)]
        lines += ["| " + " | ".join(fmt(x) for x in r) + " |" for r in rows]
        lines.append("")
    else:
        lines += ["## 3. Sản phẩm có nhiều dòng bị gắn cờ nhất", "", "Không có dòng `price_outlier`/`suspected_total` trong sản phẩm có từ 5 dòng sạch.", ""]

    _, counts = q(f"select price_flag, count(*) from {S}.fact_trung_thau group by 1")
    counts = {k: int(n) for k, n in counts}
    total = sum(counts.values())
    lines += ["## Bảng đếm `price_flag` toàn bộ", "", "| price_flag | Số dòng | Tỷ lệ | Ý nghĩa |", "|---|---|---|---|"]
    for flag in (*FLAG_ORDER, *sorted(set(counts) - set(FLAG_ORDER))):
        n = counts.get(flag, 0)
        pct = f"{100 * n / total:.2f}".replace(".", ",")
        lines.append(f"| {flag} | {fmt(n)} | {pct}% | {FLAG_MEANING.get(flag, 'không thuộc luật (lỗi)')} |")
    lines.append(f"| **Tổng** | **{fmt(total)}** | 100% | số dòng `fact_trung_thau` |")
    _, view_n = q(f"select count(*) from {S}.v_tra_cuu_gia")
    lines += ["", f"`v_tra_cuu_gia` có {fmt(view_n[0][0])} dòng (một dòng mỗi sản phẩm). `nhom_phan_tan` chưa làm (ngưỡng chưa chốt).", ""]
    text = "\n".join(lines)
    print(text)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(text + "\n", encoding="utf-8")
    print(f"\nĐã ghi {args.out}")


if __name__ == "__main__":
    main()
