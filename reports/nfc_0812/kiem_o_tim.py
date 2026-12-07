"""task_0812_chuan_hoa_nfc.md, mục Kiểm: các truy vấn của powerbi/tools/do_o_tim.py (20 từ khóa, 20 hãng nhiều dòng nhất, 7 kiểu gõ dở, 13 kiểu gõ không dấu) chạy trên ba ô tìm.
TRƯỚC = SQL ILIKE trên cột nguồn của Gold đang chạy (dim_san_pham.ten_hien_thi, dim_hang.ten_hien_thi, dim_san_pham.model_goc), chạy thật trên PostgreSQL.
SAU   = ILIKE trên cột mới của lượt dựng mới trên TOÀN Silver (bảng n_sp, n_hang của data/work_display_0612.duckdb, do tinh_moi.py gọi đúng hàm của gold_load): ten_tim_kiem_gold, hang_tim_kiem, model_tim_kiem.
ILIKE của PostgreSQL trên cơ sở dữ liệu này đổi cả chữ hoa có dấu; phần SAU mô phỏng bằng str.lower() của Python và phép mô phỏng được kiểm bằng cách tái hiện TRƯỚC: mọi số phải bằng số PostgreSQL.
Chạy: PGHOST=host.docker.internal PYTHONPATH=src:reports/powerbi_check .venv-docker/bin/python reports/nfc_0812/kiem_o_tim.py   (chỉ đọc). Ghi reports/nfc_0812/kiem_o_tim.csv và .md."""
import ast
import csv
from pathlib import Path

import duckdb

import pgq

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
src = ast.parse((ROOT / "powerbi" / "tools" / "do_o_tim.py").read_text(encoding="utf-8"))
consts = {}
for node in src.body:
    if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name) and node.targets[0].id in ("TU_KHOA", "GO_DO", "KHONG_DAU", "SQL_HANG_TOP"):
        consts[node.targets[0].id] = ast.literal_eval(node.value)
hang_top = [r[0] for r in pgq.q(consts["SQL_HANG_TOP"].replace("gold.", "gold."))[1]]
queries = ([("từ khóa", k) for k in consts["TU_KHOA"]] + [("hãng top 20", h) for h in hang_top] + [("gõ dở", k) for k in consts["GO_DO"]] + [("không dấu", k) for k in consts["KHONG_DAU"]])


def esc(kw):
    return "'%" + kw.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_").replace("'", "''") + "%'"


PG = {"Tên": "SELECT p.product_key FROM gold.dim_san_pham p WHERE p.product_key <> -1 AND p.ten_hien_thi ILIKE {m}",
      "Hãng": "SELECT DISTINCT f.product_key FROM gold.fact_trung_thau f JOIN gold.dim_hang h ON h.manufacturer_id = f.manufacturer_id WHERE f.product_key <> -1 AND h.ten_hien_thi ILIKE {m}",
      "Model": "SELECT p.product_key FROM gold.dim_san_pham p WHERE p.product_key <> -1 AND p.model_goc ILIKE {m}"}
con = duckdb.connect(str(ROOT / "data" / "work_display_0612.duckdb"), read_only=True)
con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
UP = None


def low(s):                       # ILIKE của PostgreSQL trên cơ sở dữ liệu UTF-8 này đổi cả chữ hoa có dấu (kiểm bằng cách tái hiện số PostgreSQL)
    return s.lower()


sp = {r[0]: r for r in con.execute("select comparison_key, product_key, manufacturer_key, ten_hien_thi, model_goc from g_sp").fetchall()}
new_sp = {r[0]: r for r in con.execute("select comparison_key, ten_tim_kiem_gold, model_tim_kiem, ten_moi from n_sp").fetchall()}
new_hang = dict(con.execute("select manufacturer_key, hang_tim_kiem from n_hang").fetchall())
old_hang = dict(con.execute("select manufacturer_key, ten_hien_thi from g_hang").fetchall())
# sản phẩm có trong fact theo hãng của dòng fact: dùng hãng của sản phẩm (kiểm bằng số PostgreSQL ở TRƯỚC)
by_pk = {v[1]: k for k, v in sp.items()}


LOW = {}                          # chuỗi đã đổi chữ hoa ASCII, tính một lần cho mỗi cột


def col(o, version):
    if (o, version) not in LOW:
        d = {}
        for ck, (_, pk, mk, ten, model) in sp.items():
            if o == "Tên":
                s = ten if version == "truoc" else (new_sp[ck][1] if ck in new_sp else None)
            elif o == "Model":
                s = model if version == "truoc" else (new_sp[ck][2] if ck in new_sp else None)
            else:
                s = (old_hang if version == "truoc" else new_hang).get(mk)
            d[ck] = low(s) if s else ""
        LOW[(o, version)] = d
    return LOW[(o, version)]


def hits(o, kw, version):
    k = low(kw)
    return {ck for ck, s in col(o, version).items() if k in s}


rows, bad_emul = [], 0
for i, (nhom, kw) in enumerate(queries):
    print(i, kw, flush=True)
    for o in PG:
        pg_keys = {r[0] for r in pgq.q(PG[o].format(m=esc(kw)))[1]}
        truoc = hits(o, kw, "truoc")
        truoc_pk = {sp[c][1] for c in truoc}
        match = truoc_pk == pg_keys
        bad_emul += not match
        sau = hits(o, kw, "sau")
        rows.append({"nhom": nhom, "truy_van": kw, "o_tim": o, "truoc_postgres": len(pg_keys), "truoc_mo_phong": len(truoc), "mo_phong_khop_postgres": "đúng" if match else f"LỆCH {len(truoc_pk ^ pg_keys)}",
                     "sau": len(sau), "doi": len(sau) - len(pg_keys), "mat": len(pg_keys - {sp[c][1] for c in sau}), "them": len({sp[c][1] for c in sau} - pg_keys),
                     "vi_du_mat": " || ".join(f"{col(o, 'truoc')[c][:60]} => {col(o, 'sau')[c][:80]}" for c in sorted(truoc - sau)[:2])})
with open(OUT / "kiem_o_tim.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\r\n")
    w.writeheader(); w.writerows(rows)
md = ["# Kiểm ô tìm sau NFC (task_0812_chuan_hoa_nfc)", "", f"{len(queries)} truy vấn x 3 ô = {len(rows)} phép đo. Phép mô phỏng ILIKE khớp PostgreSQL ở mọi phép đo: {'có' if not bad_emul else f'KHÔNG ({bad_emul} lệch)'}.", "",
      "| ô | tổng sản phẩm trước | tổng sau | truy vấn ít hơn | truy vấn nhiều hơn | truy vấn bằng nhau |", "|---|---:|---:|---:|---:|---:|"]
for o in PG:
    d = [r for r in rows if r["o_tim"] == o]
    md.append(f"| {o} | {sum(r['truoc_postgres'] for r in d)} | {sum(r['sau'] for r in d)} | {sum(r['mat'] > 0 for r in d)} | {sum(r['them'] > 0 for r in d)} | {sum(r['mat'] == 0 and r['them'] == 0 for r in d)} |")
md += ["", "Truy vấn có sản phẩm MẤT (có ở trước, không có ở sau):"]
lost = [r for r in rows if r["mat"] > 0]
md += [f"- [{r['o_tim']}] `{r['truy_van']}`: trước {r['truoc_postgres']}, sau {r['sau']}, mất {r['mat']}; ví dụ (cũ => cột tìm mới): {r['vi_du_mat']}" for r in lost] or ["- (không có)"]
md += ["", "Truy vấn có số đổi (nhiều hơn, top 40 theo chênh):"]
for r in sorted([r for r in rows if r["them"] > 0], key=lambda r: -r["them"])[:40]:
    md.append(f"- [{r['o_tim']}] `{r['truy_van']}`: trước {r['truoc_postgres']} -> sau {r['sau']} (+{r['them']})")
(OUT / "kiem_o_tim.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print("\n".join(md))
