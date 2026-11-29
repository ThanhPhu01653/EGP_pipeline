"""Q3 (mức mua lặp lại, khoảng giá, model nhiều mã theo nhóm hàng) và Q4 (xuất xứ). Chỉ đọc: Gold qua ATTACH READ_ONLY, Silver parquet (model_raw). DuckDB 1GB, 1 luồng.
Chạy: PGHOST=host.docker.internal PYTHONPATH=src:reports/hospital_orientation .venv-docker/bin/python reports/hospital_orientation/q3q4_groups_origin.py"""
import sys
sys.path.insert(0, "reports/hospital_orientation")
from common import *
con = connect()
silver = g.select_silver_files(g.SILVER_DIR)
paths = ", ".join(g.sql_literal(Path(f).as_posix()) for f in silver)
con.execute(f"create view s_model as select source_id, model_raw from read_parquet([{paths}], union_by_name=true)")
con.execute("""create table w as
  select f.source_id, f.product_key, f.group_key, f.origin_key, f.identity_tier, f.price_flag, f.don_gia::double don_gia, f.so_luong::double so_luong
  from pg.gold.fact_trung_thau f""")
con.execute("""create table gr as select group_key, nhom_cap_1||' / '||nhom_cap_2 nhom from pg.gold.dim_nhom_hang""")
con.execute("""create table ori as select origin_key, ten_nuoc from pg.gold.dim_xuat_xu""")
con.execute("""create table prod as select product_key, ten_thiet_bi, unit_compare, comparison_key from pg.gold.dim_san_pham""")
# sản phẩm: số dòng sạch toàn cục
con.execute("""create table pc as select product_key, count(*) filter (where price_flag='none') sach, count(*) tong from w where product_key<>-1 group by 1""")
# model nhiều mã: dấu , ; / hoặc xuống dòng giữa các mã (trên model_raw; "/" có thể nằm trong một mã => cận trên)
con.execute("""create table mm as select w.source_id, m.model_raw is not null and trim(m.model_raw)<>'' co_model,
   regexp_matches(coalesce(m.model_raw,''), '[^\\s][\\s]*[,;/\\n\\r][\\s]*[^\\s]') nhieu_ma
   from w left join s_model m using(source_id)""")
print("== Q3 theo nhóm hàng (mọi dòng nhóm đó). Cột: nhóm | dòng | dòng sạch | SP identified | SP>=3 sạch | SP>=10 sạch | %dòng thuộc SP>=3 sạch | %dòng thuộc SP>=10 sạch | trung vị đơn giá sạch | P25 | P75 của trung vị theo SP | %dòng nhiều mã (trên dòng có model) | %nhiều mã (trên mọi dòng)")
rows = con.execute("""
 with x as (select w.*, gr.nhom, pc.sach, mm.co_model, mm.nhieu_ma from w join gr using(group_key) left join pc using(product_key) join mm using(source_id)),
 sp as (select nhom, product_key, median(don_gia) filter (where price_flag='none') med, count(*) filter (where price_flag='none') n_sach_nhom from x where product_key<>-1 group by 1,2)
 select x.nhom, count(*) n, count(*) filter (where price_flag='none') n_sach,
   count(distinct product_key) filter (where product_key<>-1) n_sp,
   count(distinct product_key) filter (where sach>=3), count(distinct product_key) filter (where sach>=10),
   round(100.0*count(*) filter (where sach>=3)/count(*),1), round(100.0*count(*) filter (where sach>=10)/count(*),1),
   round(median(don_gia) filter (where price_flag='none')), 
   (select round(quantile_cont(med,0.25)) from sp where sp.nhom=x.nhom and med is not null), (select round(quantile_cont(med,0.75)) from sp where sp.nhom=x.nhom and med is not null),
   round(100.0*count(*) filter (where nhieu_ma)/nullif(count(*) filter (where co_model),0),1), round(100.0*count(*) filter (where nhieu_ma)/count(*),1)
 from x group by x.nhom order by n desc""").fetchall()
for r in rows: print(r)
print("\n== Tổng toàn bộ (sạch): dòng sạch, % dòng sạch ở SP>=3, >=10")
print(con.execute("select count(*) filter (where price_flag='none'), round(100.0*count(*) filter (where price_flag='none' and sach>=3)/count(*) filter (where price_flag='none'),1), round(100.0*count(*) filter (where price_flag='none' and sach>=10)/count(*) filter (where price_flag='none'),1) from w left join pc using(product_key)").fetchone())
print("\n== số nhóm khác nhau mà một sản phẩm xuất hiện (identified): phân bố")
print(con.execute("select ng, count(*) from (select product_key, count(distinct group_key) ng from w where product_key<>-1 group by 1) group by 1 order by 1").fetchall())

print("\n\n== Q4a: độ phủ xuất xứ trên dòng identified")
print(con.execute("""select count(*), count(*) filter (where origin_key<>-1 and ten_nuoc<>'Không xác định'), count(*) filter (where origin_key=-1 or ten_nuoc='Không xác định') from w left join ori using(origin_key) where identity_tier='identified'""").fetchone())
print("\n== Q4b: vùng xuất xứ trên dòng sạch (identified)")
REG = """case when ten_nuoc in ('việt nam') then '1_VN' when ten_nuoc='trung quốc' then '2_TQ'
 when ten_nuoc in ('mỹ','nhật bản','canada','đức','pháp','ý','vương quốc anh','tây ban nha','ai-len','séc','thụy sĩ','hungary','ba lan','bỉ','áo','hy lạp','hà lan','thụy điển','đan mạch','phần lan','bồ đào nha','luxembourg','na uy','úc','new zealand','slovenia','slovakia','estonia','latvia','lithuania','romania','bulgaria','croatia') then '3_Au_My_Nhat_Uc'
 when ten_nuoc='Không xác định' then '9_KXD' else '4_Khac' end"""
con.execute(f"create table wr as select w.*, gr.nhom, prod.ten_thiet_bi, prod.unit_compare, lower(trim(prod.ten_thiet_bi)) ten_l, {REG} vung from w join gr using(group_key) join ori using(origin_key) join prod using(product_key) where w.price_flag='none' and w.identity_tier='identified'")
print(con.execute("select vung, count(*), round(median(don_gia)) from wr group by 1 order by 1").fetchall())
top = [r[0] for r in rows[:10]]
print("\n== Q4c: 10 nhóm lớn nhất (theo dòng). (A) CÙNG sản phẩm (product_key) có dòng sạch ở >= 2 vùng, mỗi vùng >=3 dòng: median của (trung vị vùng / trung vị VN-cùng-sản-phẩm) và số sản phẩm. (B) CÙNG tên hàng hóa + đơn vị (lower(tên) và unit_compare) khác sản phẩm/hãng: median của tỷ lệ trung vị vùng / trung vị VN, số cặp tên-đơn vị.")
for vs in ("2_TQ", "3_Au_My_Nhat_Uc", "4_Khac"):
    print(f"\n-- so với Việt Nam: vùng {vs}")
    for nhom in top + [None]:
        cond = "true" if nhom is None else f"nhom = {g.sql_literal(nhom)}"
        a = con.execute(f"""with p as (select product_key, vung, median(don_gia) m, count(*) n from wr where {cond} group by 1,2 having count(*)>=3)
          select count(*), round(median(b.m/a.m),2), round(quantile_cont(b.m/a.m,0.25),2), round(quantile_cont(b.m/a.m,0.75),2) from p a join p b on a.product_key=b.product_key and a.vung='1_VN' and b.vung='{vs}'""").fetchone()
        b = con.execute(f"""with p as (select ten_l, unit_compare, vung, median(don_gia) m, count(*) n, count(distinct product_key) k from wr where {cond} group by 1,2,3 having count(*)>=3)
          select count(*), round(median(b.m/a.m),2), round(quantile_cont(b.m/a.m,0.25),2), round(quantile_cont(b.m/a.m,0.75),2) from p a join p b on a.ten_l=b.ten_l and a.unit_compare=b.unit_compare and a.vung='1_VN' and b.vung='{vs}'""").fetchone()
        print(f"{(nhom or 'TẤT CẢ'):75s} (A) sp={a[0]:5d} med={a[1]} [{a[2]}-{a[3]}]   (B) cặp={b[0]:5d} med={b[1]} [{b[2]}-{b[3]}]")
