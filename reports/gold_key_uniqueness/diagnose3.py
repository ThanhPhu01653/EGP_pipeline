"""Chẩn đoán 3 (chỉ đọc): (a) --sample 24 có bắt được lỗi không; (b) dự đoán số base_key nếu base_unit khớp unit_compare sau A;
(c) tái lập Windows = sandbox: so Silver hiện hành (Windows) với bản sao Silver trước đổi đại diện (sandbox run 142158). DuckDB 1GB, 1 luồng."""
import csv
import json
from pathlib import Path
import duckdb
c = duckdb.connect()
c.execute("SET memory_limit='1GB'")
c.execute("SET threads=1")
files = sorted(Path('data/silver/equipments').rglob('*.parquet'), key=lambda p: p.name)
print("so file:", len(files), "| 24 file dau:", files[0].name, "->", files[23].name)
q = lambda sql: c.execute(sql).fetchall()
cols = "source_id, comparison_key, manufacturer_key, model_loose, unit_compare, base_unit, identity_tier"
c.execute(f"create view n as select {cols}, filename from read_parquet('data/silver/equipments/**/*.parquet', union_by_name=true, filename=true)")
first24 = ", ".join("'" + p.as_posix() + "'" for p in files[:24])
c.execute(f"create view s24 as select {cols} from read_parquet([{first24}], union_by_name=true)")
print("(a) key vi pham trong 24 file dau:", q("select count(*) from (select comparison_key from s24 where identity_tier='identified' group by 1 having count(distinct coalesce(base_unit,''))>1)")[0][0], "| tren toan bo:", q("select count(*) from (select comparison_key from n where identity_tier='identified' group by 1 having count(distinct coalesce(base_unit,''))>1)")[0][0])
print("    dong identified trong 24 file dau:", q("select count(*) from s24 where identity_tier='identified'")[0][0])
c.execute("create view o as select source_id, unit_compare ucp from read_parquet('data/silver_backup_20261031_222552_210629/equipments/**/*.parquet', union_by_name=true)")
r = q("""with x as (select n.manufacturer_key mk, n.model_loose ml, n.base_unit bu,
         case when n.unit_compare is distinct from o.ucp then n.unit_compare else n.base_unit end bu_fix
         from n join o using(source_id) where n.identity_tier='identified')
       select (select count(*) from (select distinct mk, ml, bu from x)), (select count(*) from (select distinct mk, ml, bu_fix from x))""")[0]
print("(b) base_key phan biet (hang|model|base_unit) hien tai:", r[0], "| du doan sau sua:", r[1])
r = q("""with x as (select n.comparison_key ck, n.base_unit bu, case when n.unit_compare is distinct from o.ucp then n.unit_compare else n.base_unit end bu_fix
         from n join o using(source_id) where n.identity_tier='identified')
       select count(*) from (select ck from x group by 1 having count(distinct bu_fix)>1)""")[0][0]
print("    key vi pham sau sua (du doan):", r)
# (c) Windows vs sandbox: bản sao trước đổi đại diện (142158) -> chỉ nhãn hãng đổi như v5_rep
c.execute("create view p as select source_id, manufacturer_key mkp, comparison_key ckp, unit_compare ucp2, model_loose mlp, identity_tier itp from read_parquet('data/silver_backup_20261115_142158_233364_pre_rep/**/*.parquet', union_by_name=true)")
exp = {(r['manufacturer_key_truoc'], r['manufacturer_key_sau']): int(r['so_dong']) for r in csv.DictReader(open('reports/identity_fix_sim/v5_rep/silver_label_changes.csv', encoding='utf-8-sig'))}
got = {(a, b): int(n) for a, b, n in q("select p.mkp, n.manufacturer_key, count(*) from n join p using(source_id) where p.mkp is distinct from n.manufacturer_key group by 1,2")}
print("(c) cap nhan cu->moi khop file v5_rep/silver_label_changes.csv (sandbox):", got == exp, len(got), sum(got.values()))
print("    dong khac unit_compare/model_loose/identity_tier so voi ban sao:", q("select count(*) from n join p using(source_id) where n.unit_compare is distinct from p.ucp2 or n.model_loose is distinct from p.mlp or n.identity_tier is distinct from p.itp")[0][0])
