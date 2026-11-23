"""Dựng bảng làm việc từ Silver mới (run hiện hành): fact (1 dòng/source_id, kèm price_flag tính như gold_load) và prod (1 dòng/comparison_key identified).
Tên sản phẩm = equipment_name_raw xuất hiện nhiều nhất của key, hòa thì theo thứ tự chữ (cùng luật dim_san_pham.ten_thiet_bi)."""
from common import *
if WORK.exists(): WORK.unlink()
con = connect()
src = f"read_parquet('{SILVER}/**/*.parquet', union_by_name=true)"
con.execute(f"""create table fact as
 select s.source_id, s.comparison_key, s.identity_tier, s.manufacturer_key, s.origin_standard, s.base_unit, s.base_factor, s.price_per_base_unit,
        s.unit_price, s.quantity, s.published_date, s.equipment_name_raw, s.model_nhieu_ma,
        case when s.identity_tier <> 'identified' or s.unit_price is null or s.unit_price <= 0 then 'not_evaluated'
             when m.n < 3 then 'no_group'
             when s.quantity >= 3 and abs(s.unit_price::double / m.med / s.quantity::double - 1) <= 0.1 then 'suspected_total'
             when s.unit_price::double / m.med >= 10 or s.unit_price::double / m.med <= 0.1 then 'price_outlier'
             else 'none' end price_flag
 from {src} s
 left join (select comparison_key, count(*) n, median(unit_price::double) med from {src} where identity_tier='identified' and unit_price > 0 group by 1) m using (comparison_key)""")
con.execute("""create table prod as
 with nm as (select comparison_key k, equipment_name_raw v from (
        select comparison_key, equipment_name_raw, row_number() over (partition by comparison_key order by count(*) desc, equipment_name_raw) rn
        from fact where identity_tier='identified' and comparison_key is not null and equipment_name_raw is not null and trim(equipment_name_raw)<>'' group by 1,2) where rn=1)
 select f.comparison_key, any_value(f.manufacturer_key) manufacturer_key, any_value(f.base_unit) base_unit, count(*) n_rows,
        sum((price_flag='none')::int) n_clean, any_value(nm.v) ten_thiet_bi, max(published_date) last_date
 from fact f left join nm on nm.k=f.comparison_key where f.identity_tier='identified' group by 1""")
print(con.execute("select count(*), sum(n_rows), sum(n_clean), count(ten_thiet_bi), count(base_unit) from prod").fetchall())
print(con.execute("select price_flag, count(*) from fact group by 1 order by 2 desc").fetchall())
