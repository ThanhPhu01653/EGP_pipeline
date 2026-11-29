"""So sánh run Silver trước (bản sao lưu pre_2311) với run mới; tách phần do DỮ LIỆU MỚI và phần do LUẬT MỚI. Ghi compare_run.md.
 A = run trước (toàn bộ); B = run mới chỉ trên các source_id có ở CẢ HAI run (B - A = tác động của LUẬT); C = run mới (toàn bộ) (C - B = tác động của DỮ LIỆU).
Cũng kiểm: số dòng = số id duy nhất của Bronze; bất biến gold_load trên toàn Silver mới; identified không giảm quá 1 điểm so với run trước.
Chạy: PYTHONPATH=src:reports/silver_rerun_prep .venv-docker/bin/python reports/silver_rerun_prep/compare_run.py"""
import sys
from pathlib import Path
import duckdb
sys.path.insert(0, "src")
import gold_load as g
ROOT = Path(".")
OLD, NEW = "data/silver_backup_20261115_184419_043679_pre_2311/equipments", "data/silver/equipments"
OUT = Path(__file__).resolve().parent
con = duckdb.connect(); con.execute("SET memory_limit='1GB'"); con.execute("SET threads=1")
cols = "source_id, comparison_key, identity_tier, product_group_source, product_group_l2, manufacturer_key, model_loose, unit_compare, base_unit, base_factor"
con.execute(f"create table n as select {cols}, manufacturer_nhieu_hang, model_nhieu_ma from read_parquet('{NEW}/**/*.parquet', union_by_name=true)")
con.execute(f"create table o as select {cols} from read_parquet('{OLD}/**/*.parquet', union_by_name=true)")
con.execute("create table nb as select * from n where source_id in (select source_id from o)")
con.execute("create table ob as select * from o where source_id in (select source_id from n)")   # run trước trên id chung (để kiểm tra id chung giống nhau)
lines = []
P = lambda s="": (lines.append(s), print(s))
one = lambda q: con.execute(q).fetchone()

def metrics(t):
    r = one(f"select count(*), count(distinct source_id), sum((identity_tier='identified')::int), count(distinct comparison_key), "
            f"sum((product_group_l2='Chưa phân loại')::int), sum((product_group_source='unclassified')::int) from {t}")
    k = one(f"with k as (select comparison_key, count(*) c from {t} where identity_tier='identified' group by 1) select sum(c), sum(case when c>=10 then c else 0 end), sum((c>=10)::int), sum((c>=100)::int), count(*), sum((c>=3)::int) from k")
    return dict(rows=r[0], uniq=r[1], ident=r[2], keys=r[3], unclass_l2=r[4], unclass_src=r[5], ident_rows=k[0], rows_ge10=k[1], keys_ge10=k[2], keys_ge100=k[3], keys_ident=k[4], keys_ge3=k[5])
A, B, C = metrics("o"), metrics("nb"), metrics("n")
P("# So sánh run Silver: trước (20261115_184419_043679) → mới (20261123_125221_299319)\n")
P("A = run trước, toàn bộ. B = run mới chỉ trên các source_id có ở cả hai run (B−A = tác động của LUẬT MỚI). C = run mới, toàn bộ (C−B = tác động của DỮ LIỆU MỚI).\n")
common = one("select count(*) from o where source_id in (select source_id from n)")[0]
P(f"- id chung 2 run: {common:,}; chỉ có ở run trước (biến mất khỏi Bronze): {A['rows']-common:,}; chỉ có ở run mới (id mới): {C['rows']-common:,}\n")
def pct(a, b): return f"{100.0*a/b:.2f}%" if b else "-"
fmt = lambda v: f"{v:,}"
rows = [
 ("số dòng", "rows", None), ("dòng identified", "ident", "rows"), ("số comparison_key (identified; toàn bộ có thể có key null)", "keys_ident", None),
 ("% dòng identified nằm trong key có ≥ 10 dòng", "rows_ge10", "ident_rows"), ("số key identified có ≥ 10 dòng", "keys_ge10", None), ("số key identified có ≥ 100 dòng", "keys_ge100", None),
 ("số key identified có ≥ 3 dòng", "keys_ge3", None), ("dòng nhóm hàng 'Chưa phân loại' (l2)", "unclass_l2", "rows"), ("dòng nguồn nhóm 'unclassified'", "unclass_src", "rows")]
P("| chỉ tiêu | A trước | B mới (id chung) | C mới (toàn bộ) | luật (B−A) | dữ liệu (C−B) |\n|---|---:|---:|---:|---:|---:|")
for label, k, den in rows:
    if den:
        f = lambda M: f"{fmt(M[k])} ({pct(M[k], M[den])})"
        d = lambda x, y: f"{100.0*x[k]/x[den]-100.0*y[k]/y[den]:+.2f} đ.%"
    else:
        f = lambda M: fmt(M[k]); d = lambda x, y: f"{x[k]-y[k]:+,}"
    P(f"| {label} | {f(A)} | {f(B)} | {f(C)} | {d(B, A)} | {d(C, B)} |")
# nhóm nguồn
P("\n## Nguồn gán nhóm hàng (số dòng)\n\n| nguồn | A trước | B (id chung) | C mới |\n|---|---:|---:|---:|")
srcs = [r[0] for r in con.execute("select distinct product_group_source from (select * from o union all select * exclude (manufacturer_nhieu_hang, model_nhieu_ma) from n)").fetchall()]
for s in sorted(srcs, key=str):
    P(f"| {s} | " + " | ".join(fmt(one(f"select count(*) from {t} where product_group_source = '{s}'")[0]) for t in ("o", "nb", "n")) + " |")
# thay đổi trên id chung
chg = {}
for col in ("comparison_key", "manufacturer_key", "identity_tier", "product_group_l2", "model_loose"):
    chg[col] = one(f"select count(*) from nb join o using (source_id) where nb.{col} is distinct from o.{col}")[0]
P("\n## Dòng đổi giá trị trên các id chung (luật mới; cùng dữ liệu thô)\n")
for c, v in chg.items(): P(f"- {c}: {v:,} dòng ({pct(v, common)})")
P(f"- hãng đổi mà tier không đổi: {one('select count(*) from nb join o using (source_id) where nb.manufacturer_key is distinct from o.manufacturer_key and nb.identity_tier = o.identity_tier')[0]:,}")
P("- nhóm hàng đổi từ nhóm có sẵn sang nhóm khác (kỳ vọng 0): " + fmt(one("select count(*) from nb join o using (source_id) where o.product_group_source <> 'unclassified' and o.product_group_source <> 'key_majority' and nb.product_group_l2 is distinct from o.product_group_l2")[0]))
P("- nhóm hàng đổi ở dòng hs/keyword cũ (chi tiết): " + str(con.execute("select o.product_group_source, nb.product_group_source, count(*) from nb join o using (source_id) where nb.product_group_l2 is distinct from o.product_group_l2 group by 1,2 order by 3 desc limit 8").fetchall()))
# cờ
P("\n## Dòng gắn mỗi cờ mới (run mới)\n\n| cờ | toàn bộ | identified | trong id chung | id mới |\n|---|---:|---:|---:|---:|")
for fl in ("manufacturer_nhieu_hang", "model_nhieu_ma"):
    P(f"| {fl} | {fmt(one(f'select sum({fl}::int) from n')[0])} | {fmt(one(f'select sum({fl}::int) from n where identity_tier=chr(105)||chr(100)||chr(101)||chr(110)||chr(116)||chr(105)||chr(102)||chr(105)||chr(101)||chr(100)')[0])} | {fmt(one(f'select sum({fl}::int) from nb')[0])} | {fmt(one(f'select sum({fl}::int) from n where source_id not in (select source_id from o)')[0])} |")
# kiểm tra DỪNG
P("\n## Kiểm tra (DỪNG nếu sai)\n")
bi = con.execute("select count(distinct id) from read_json('data/bronze/equipments/**/*.jsonl', format='newline_delimited', columns={'id':'VARCHAR'})").fetchone()[0]
miss = con.execute("select count(*) from (select distinct id from read_json('data/bronze/equipments/**/*.jsonl', format='newline_delimited', columns={'id':'VARCHAR'})) b where id not in (select source_id from n)").fetchone()[0]
ok1 = (bi == C["rows"] == C["uniq"] and miss == 0)
P(f"- [{'OK' if ok1 else 'LỖI'}] số dòng Silver ({C['rows']:,}) = số id duy nhất trong Bronze ({bi:,}); id Bronze không có trong Silver: {miss:,}; source_id trùng trong Silver: {C['rows']-C['uniq']:,}")
paths = sorted(Path(NEW).rglob("*.parquet"), key=g.chunk_order_key)
runs = [r[0] for r in con.execute(f"select distinct transform_run_id from read_parquet('{NEW}/**/*.parquet')").fetchall()]
P(f"- [{'OK' if len(runs)==1 else 'LỖI'}] Silver mới chỉ có một run: {runs}")
g.make_silver_view(con, "silver_all", paths)
inv = g.silver_invariant_checks(con)
for c in inv: P(f"- [{'OK' if c['ok'] else 'LỖI'}] {c['name']}: {c['value']:,}")
ok2 = all(c["ok"] for c in inv if not c["name"].startswith("  -"))
d_ident = 100.0*C["ident"]/C["rows"] - 100.0*A["ident"]/A["rows"]
ok3 = d_ident > -1.0
P(f"- [{'OK' if ok3 else 'LỖI'}] tỷ lệ identified {pct(A['ident'], A['rows'])} → {pct(C['ident'], C['rows'])} ({d_ident:+.2f} điểm %); không giảm quá 1 điểm")
P(f"\nKẾT LUẬN: {'ĐẠT cả 3 điều kiện' if (ok1 and ok2 and ok3 and len(runs)==1) else 'KHÔNG ĐẠT – DỪNG'}")
(OUT / "compare_run.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
