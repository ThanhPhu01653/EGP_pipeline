"""Đo lại 11/12 (chỉ đọc), nhóm (d): lỗi tên gốc của hãng / model / tên sản phẩm, cùng cách đo với reports/display_names_v2/do_loi.py (Bảng 3.10).
Dùng lại nguyên build_work.py (Gold đóng băng qua PostgreSQL chỉ đọc + Silver), tinh_moi.py (tên hiển thị tính bằng đúng hàm của gold_load) và do_loi.py; chỉ đổi đường dẫn
bảng làm việc sang data/work_display_1112.duckdb và thư mục đầu ra. Không sửa luật, config, src, sql.
Gold đóng băng đã mang tên hiển thị MỚI, nên "trước" = tên theo luật cũ (cột ten_cu của tinh_moi.py, ở 06/12 trùng 100% với Gold lúc đó: 20.238/20.238 hãng, 213.343/213.343 sản phẩm)
và model gốc (g_sp.model_goc); "sau" = giá trị mới tính lại, đối chiếu với Gold đóng băng.
Chạy: PGHOST=host.docker.internal PYTHONPATH=src:reports/powerbi_check:reports/display_names_v2 .venv-docker/bin/python reports/danh_gia_1912/do_lai_1112_d.py
Ghi: reports/danh_gia_1912/do_lai_1112_d/{do_truoc.md, do_sau.md}, so_do_lai_1112_d.json (DuckDB 1GB, 1 luồng)."""
import json
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "reports" / "powerbi_check"), str(ROOT / "reports" / "display_names_v2")]
import duckdb   # noqa: E402

import build_work as BW   # noqa: E402
import do_loi as DL   # noqa: E402
import tinh_moi as TM   # noqa: E402

OUT = Path(__file__).resolve().parent
SUB = OUT / "do_lai_1112_d"
SUB.mkdir(exist_ok=True)
WORK = ROOT / "data" / "work_display_1112.duckdb"
BW.WORK = TM.WORK = DL.WORK = WORK
DL.OUT = SUB

# 1) bảng làm việc: Gold đóng băng + Silver đóng băng
BW.main()
cur = BW.pgq.con
cur.execute("create table w.g_sp_gold as select * from postgres_query('pg', $$select comparison_key, ten_hien_thi, model_hien_thi, model_goc from gold.dim_san_pham where product_key <> -1$$)")
cur.execute("create table w.g_hang_gold as select * from postgres_query('pg', $$select manufacturer_key, ten_hien_thi, la_nhieu_hang from gold.dim_hang where manufacturer_key is not null$$)")
cur.execute("DETACH w")

# 2) tên hiển thị mới tính bằng hàm của gold_load (+ ten_cu = luật cũ)
TM.main()

# 3) đưa g_hang/g_sp về giá trị theo luật cũ ("trước") và đối chiếu "sau" với Gold đóng băng
con = duckdb.connect(str(WORK))
con.execute("SET memory_limit='1GB'")
con.execute("SET threads=1")
chk = {}
chk["hang_so_hang_gold"] = con.execute("select count(*) from g_hang_gold").fetchone()[0]
chk["hang_sau_khop_gold"] = con.execute("select count(*) filter (where g.ten_hien_thi is not distinct from n.ten_hien_thi) from g_hang_gold g join n_hang n using (manufacturer_key)").fetchone()[0]
chk["sp_so_sp_gold"] = con.execute("select count(*) from g_sp_gold").fetchone()[0]
chk["sp_ten_sau_khop_gold"] = con.execute("select count(*) filter (where g.ten_hien_thi is not distinct from n.ten_moi) from g_sp_gold g join n_sp n using (comparison_key)").fetchone()[0]
chk["sp_model_sau_khop_gold"] = con.execute("select count(*) filter (where g.model_hien_thi is not distinct from n.model_hien_thi) from g_sp_gold g join n_sp n using (comparison_key)").fetchone()[0]
chk["sp_model_goc_khop_gold"] = con.execute("select count(*) filter (where g.model_goc is not distinct from m.model_goc) from g_sp_gold g join g_sp m using (comparison_key)").fetchone()[0]
chk["hang_gold_hien_tai_khac_ten_cu"] = con.execute("select count(*) filter (where h.ten_hien_thi is distinct from n.ten_cu) from g_hang h join n_hang n using (manufacturer_key)").fetchone()[0]
con.execute("update g_hang set ten_hien_thi = n.ten_cu from n_hang n where n.manufacturer_key = g_hang.manufacturer_key")
con.execute("update g_sp set ten_hien_thi = n.ten_cu from n_sp n where n.comparison_key = g_sp.comparison_key")
chk["hang_so_hang_work"] = con.execute("select count(*) from g_hang").fetchone()[0]
chk["sp_so_sp_work"] = con.execute("select count(*) from g_sp where product_key <> -1").fetchone()[0]
con.close()
print("đối chiếu Gold đóng băng:", chk, flush=True)

# 4) đo kiểu lỗi trước/sau (do_loi.py)
for which in ("truoc", "sau"):
    sys.argv = ["do_loi.py", which]
    DL.main()
    md = (SUB / f"do_{which}.md").read_text(encoding="utf-8").split("\n")
    md[0] = f"# Lỗi tên gốc: đo {'TRƯỚC' if which == 'truoc' else 'SAU'} trên dữ liệu đóng băng 11/12/2026 (do_lai_1112_d.py)"
    md[2] = ("Nguồn: Silver `20261213_022504_307584` + Gold đóng băng (`20261213_021701`) đọc bằng PostgreSQL chỉ đọc vào `data/work_display_1112.duckdb`. "
             "TRƯỚC = tên theo luật cũ (ten_cu của tinh_moi.py) và model gốc; SAU = tên mới tính bằng đúng hàm của `gold_load.py`, đã đối chiếu với Gold. "
             "Số dòng = số dòng fact (1.041.138). Kiểu lỗi: `src/display_clean.py::error_kinds`. Nhãn kiểu lỗi là nhận định của máy, chưa ai duyệt.")
    (SUB / f"do_{which}.md").write_text("\n".join(md), encoding="utf-8")

# 5) ngoặc hở, ký tự thừa cuối ở model (cùng biểu thức với reports/display_names_v2/sua_sau_cham.py) + NFD
con = duckdb.connect(str(WORK), read_only=True)
con.execute("SET memory_limit='1GB'")
con.execute("SET threads=1")
UNBAL = "(len(regexp_replace(m, '[^(\\[]', '', 'g')) <> len(regexp_replace(m, '[^)\\]]', '', 'g')))"
TRAIL = "(regexp_matches(m, '[/;,\\-–]\\s*(\\(\\+[0-9]+ mã\\))?$'))"
extra = {}
for lab, cond in (("ngoac_ho", UNBAL), ("ky_tu_thua_cuoi", TRAIL)):
    sau = con.execute(f"select count(*), coalesce(sum(g.n_fact),0) from (select comparison_key, model_hien_thi m from n_sp) o join g_sp g using(comparison_key) where m is not null and {cond}").fetchone()
    goc = con.execute(f"select count(*), coalesce(sum(g.n_fact),0) from (select comparison_key, model_goc m from g_sp where product_key <> -1) o join g_sp g using(comparison_key) where m is not null and {cond}").fetchone()
    extra[lab] = {"sau_gia_tri": sau[0], "sau_dong": int(sau[1]), "model_goc_gia_tri": goc[0], "model_goc_dong": int(goc[1])}
nfd = {}
for lab, sql in (("ten_san_pham_truoc_ten_cu", "select ten_cu from n_sp"), ("ten_san_pham_sau", "select ten_moi from n_sp"), ("hang_truoc_ten_cu", "select ten_cu from n_hang"), ("hang_sau", "select ten_hien_thi from n_hang")):
    vals = [v for (v,) in con.execute(sql).fetchall() if v is not None]
    nfd[lab] = {"khac_NFC": sum(1 for v in vals if not unicodedata.is_normalized("NFC", v)), "tong": len(vals)}
extra["nfd"] = nfd
meta = dict(con.execute("select k, v from meta").fetchall())
(OUT / "so_do_lai_1112_d.json").write_text(json.dumps({"meta": meta, "doi_chieu_gold": chk, "extra": extra}, ensure_ascii=False, indent=1), encoding="utf-8")
print(json.dumps(extra, ensure_ascii=False), flush=True)
print("xong")
