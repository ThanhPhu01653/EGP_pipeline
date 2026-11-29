from common import *
import sys; sys.path.insert(0, "reports/hospital_orientation")
con = connect()
P = lambda t: f"pg.gold.{t}"
print("dim_nhom_hang:"); 
for r in con.execute(f"select * from {P('dim_nhom_hang')} order by 1").fetchall(): print(r)
print("\nfact theo nhóm: dòng | % | sản phẩm phân biệt | dòng identified")
tot = con.execute(f"select count(*) from {P('fact_trung_thau')}").fetchone()[0]
for r in con.execute(f"""select coalesce(g.nhom_cap_1,'?')||' / '||coalesce(g.nhom_cap_2,'?') n, count(*) c, round(100.0*count(*)/{tot},2), count(distinct f.product_key) filter (where f.product_key<>-1),
   count(*) filter (where f.identity_tier='identified')
   from {P('fact_trung_thau')} f left join {P('dim_nhom_hang')} g using(group_key) group by 1 order by 2 desc""").fetchall(): print(r)
print("\nsản phẩm gắn nhóm (nhóm nhiều nhất của sản phẩm là gì)?")
print(con.execute(f"select count(*) from {P('v_tra_cuu_gia')}").fetchone(), con.execute(f"select count(*) filter (where nhom_cap_1 is not null), count(*) filter (where nhom_cap_2 like '%Chưa phân loại') , count(*) filter (where nhom_cap_1 is null) from {P('v_tra_cuu_gia')}").fetchone())
print("group_key=-1 dòng:", con.execute(f"select count(*) from {P('fact_trung_thau')} where group_key=-1").fetchone())
